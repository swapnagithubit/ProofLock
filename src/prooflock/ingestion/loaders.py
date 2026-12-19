from datetime import datetime, timezone
import hashlib
from pathlib import Path

from prooflock.ingestion.parsers import infer_title, normalize_text
from prooflock.schemas import LoadedDocument

SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf"}


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _extract_pdf_text(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError(
            "PDF support requires 'pypdf'. Install it with: pip install pypdf"
        ) from exc

    reader = PdfReader(str(path))
    pages: list[str] = []
    for idx, page in enumerate(reader.pages, start=1):
        extracted = page.extract_text() or ""
        if extracted.strip():
            pages.append(f"[Page {idx}]\n{extracted}")
    return "\n\n".join(pages)


def load_file(
    path: Path,
    tenant_id: str = "default",
    acl: list[str] | None = None,
) -> LoadedDocument:
    resolved = path.resolve()
    ext = resolved.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type '{ext}' for {resolved}")

    if ext == ".pdf":
        raw_content = _extract_pdf_text(resolved)
    else:
        raw_content = resolved.read_text(encoding="utf-8", errors="replace")

    content = normalize_text(raw_content)
    content_hash = _sha256_text(content)
    doc_id = hashlib.sha256(f"{tenant_id}:{resolved.as_posix()}".encode("utf-8")).hexdigest()[:16]
    updated_at = datetime.fromtimestamp(resolved.stat().st_mtime, tz=timezone.utc)

    return LoadedDocument(
        doc_id=doc_id,
        source_uri=resolved.as_uri(),
        title=infer_title(content, resolved.stem),
        content=content,
        content_hash=content_hash,
        tenant_id=tenant_id,
        acl=list(acl or []),
        updated_at=updated_at,
    )


def load_directory(
    directory: Path,
    tenant_id: str = "default",
    acl: list[str] | None = None,
) -> list[LoadedDocument]:
    if not directory.exists():
        return []

    docs: list[LoadedDocument] = []
    for path in sorted(directory.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
            docs.append(load_file(path, tenant_id=tenant_id, acl=acl))
    return docs