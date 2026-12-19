from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from prooflock.config import AppSettings, load_pipeline_config
from prooflock.generation.generator import answer_query
from prooflock.ingestion.chunkers import chunk_document
from prooflock.ingestion.indexer import index_chunks
from prooflock.ingestion.loaders import SUPPORTED_EXTENSIONS, load_file
from prooflock.schemas import DocumentStatus, QueryRequest, QueryResponse, UploadResponse
from prooflock.vector_store import get_client, list_records

app = FastAPI(title="ProofLock RAG API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
    allow_private_network=True,
)
settings = AppSettings()
config = load_pipeline_config(settings.prooflock_config_path)
RAW_DATA_PATH = Path("data/raw")
INDEX_PATH = Path("data/processed/index.json")


@app.on_event("startup")
def migrate_existing_index() -> None:
    index_chunks([], settings, index_path=INDEX_PATH)


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "llm_provider": settings.llm_provider,
        "embedding_provider": settings.embedding_provider,
        "vector_database": "qdrant",
        "qdrant_collection": settings.qdrant_collection_name,
    }


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest) -> QueryResponse:
    return answer_query(req=req, settings=settings, config=config)


@app.post("/documents/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)) -> UploadResponse:
    filename = Path(file.filename or "").name
    suffix = Path(filename).suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file type '{suffix}'.")

    RAW_DATA_PATH.mkdir(parents=True, exist_ok=True)
    destination = RAW_DATA_PATH / f"{uuid4().hex}-{filename}"
    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="The uploaded file is empty.")
        destination.write_bytes(content)
        document = load_file(destination)
        chunks = chunk_document(
            document,
            chunk_size_tokens=config.ingestion.chunk_size_tokens,
            chunk_overlap_tokens=config.ingestion.chunk_overlap_tokens,
        )
        if not chunks:
            raise HTTPException(status_code=400, detail="No text could be extracted from the document.")
        result = index_chunks(chunks, settings, index_path=INDEX_PATH)
    except HTTPException:
        destination.unlink(missing_ok=True)
        raise
    except Exception as exc:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=f"Document ingestion failed: {exc}") from exc

    return UploadResponse(
        doc_id=document.doc_id,
        title=document.title,
        filename=filename,
        chunk_count=len(chunks),
        indexed_chunks=result["indexed"],
        status="indexed",
    )


@app.get("/documents", response_model=list[DocumentStatus])
def list_documents() -> list[DocumentStatus]:
    records = list_records(
        get_client(settings.qdrant_path),
        settings.qdrant_collection_name,
    )
    grouped: dict[str, dict] = {}
    for record in records:
        doc_id = record["doc_id"]
        entry = grouped.setdefault(doc_id, {
            "doc_id": doc_id,
            "title": record["title"],
            "source_uri": record["source_uri"],
            "updated_at": record["updated_at"],
            "chunk_count": 0,
            "status": "indexed",
        })
        entry["chunk_count"] += 1
    return [DocumentStatus(**entry) for entry in sorted(grouped.values(), key=lambda item: item["updated_at"], reverse=True)]
