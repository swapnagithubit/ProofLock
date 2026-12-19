import hashlib
import re

from prooflock.schemas import DocumentChunk, LoadedDocument


def estimate_tokens(text: str) -> int:
    words = len(re.findall(r"\S+", text))
    return max(1, int(words * 1.33)) if text.strip() else 0


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _split_blocks(text: str) -> list[tuple[str | None, str]]:
    blocks: list[tuple[str | None, str]] = []
    current_heading: str | None = None
    buffer: list[str] = []

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            if buffer:
                block = "\n".join(buffer).strip()
                if block:
                    blocks.append((current_heading, block))
                buffer = []
            current_heading = stripped.lstrip("#").strip() or None
            continue
        buffer.append(line)

    if buffer:
        block = "\n".join(buffer).strip()
        if block:
            blocks.append((current_heading, block))

    return blocks


def chunk_document(
    doc: LoadedDocument,
    chunk_size_tokens: int = 512,
    chunk_overlap_tokens: int = 64,
) -> list[DocumentChunk]:
    if not doc.content.strip():
        return []

    max_chars = max(200, chunk_size_tokens * 4)
    overlap_chars = max(0, min(chunk_overlap_tokens * 4, max_chars // 2))

    raw_chunks: list[tuple[str | None, str]] = []
    for section, block in _split_blocks(doc.content):
        if len(block) <= max_chars:
            raw_chunks.append((section, block))
            continue

        start = 0
        step = max(1, max_chars - overlap_chars)
        while start < len(block):
            end = min(len(block), start + max_chars)
            piece = block[start:end].strip()
            if piece:
                raw_chunks.append((section, piece))
            if end >= len(block):
                break
            start += step

    chunks: list[DocumentChunk] = []
    for idx, (section, text) in enumerate(raw_chunks):
        content_hash = _sha256_text(text)
        chunk_id = hashlib.sha256(
            f"{doc.tenant_id}:{doc.doc_id}:{idx}:{content_hash[:16]}".encode("utf-8")
        ).hexdigest()[:20]

        chunks.append(
            DocumentChunk(
                chunk_id=chunk_id,
                doc_id=doc.doc_id,
                chunk_index=idx,
                content_hash=content_hash,
                tenant_id=doc.tenant_id,
                acl=list(doc.acl),
                source_uri=doc.source_uri,
                title=doc.title,
                section=section,
                text=text,
                token_count=estimate_tokens(text),
                updated_at=doc.updated_at,
            )
        )

    return chunks
