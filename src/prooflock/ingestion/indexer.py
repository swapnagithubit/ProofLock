import json
from pathlib import Path

from prooflock.config import AppSettings
from prooflock.ingestion.embeddings import embed_texts
from prooflock.schemas import DocumentChunk
from prooflock.vector_store import (
    collection_vector_size,
    ensure_collection,
    get_client,
    get_record,
    upsert_records,
)


def _migrate_json_index(
    settings: AppSettings,
    index_path: Path,
) -> int:
    if not index_path.exists():
        return 0
    records = json.loads(index_path.read_text(encoding="utf-8"))
    if not records:
        return 0

    client = get_client(settings.qdrant_path)
    if collection_vector_size(client, settings.qdrant_collection_name) is not None:
        return 0

    vectors = embed_texts([record["text"] for record in records], settings)
    ensure_collection(client, len(vectors[0]), settings.qdrant_collection_name)
    upsert_records(client, records, vectors, settings.qdrant_collection_name)
    return len(records)


def index_chunks(
    chunks: list[DocumentChunk],
    settings: AppSettings,
    index_path: Path = Path("data/processed/index.json"),
) -> dict[str, int]:
    migrated = _migrate_json_index(settings, index_path)
    client = get_client(settings.qdrant_path)
    to_embed: list[DocumentChunk] = []
    skipped = 0

    for chunk in chunks:
        previous = get_record(client, chunk.chunk_id, settings.qdrant_collection_name)
        if previous and previous.get("content_hash") == chunk.content_hash:
            skipped += 1
        else:
            to_embed.append(chunk)

    vectors = embed_texts([chunk.text for chunk in to_embed], settings) if to_embed else []
    if vectors:
        ensure_collection(client, len(vectors[0]), settings.qdrant_collection_name)
        records = [chunk.model_dump(mode="json") for chunk in to_embed]
        upsert_records(client, records, vectors, settings.qdrant_collection_name)

    total = (
        client.count(collection_name=settings.qdrant_collection_name).count
        if client.collection_exists(settings.qdrant_collection_name)
        else 0
    )
    return {
        "indexed": len(to_embed),
        "skipped": skipped,
        "total": total,
        "migrated": migrated,
    }
