from datetime import datetime
from pydantic import BaseModel, Field


class LoadedDocument(BaseModel):
    doc_id: str
    source_uri: str
    title: str
    content: str
    content_hash: str
    tenant_id: str = "default"
    acl: list[str] = Field(default_factory=list)
    updated_at: datetime


class DocumentChunk(BaseModel):
    chunk_id: str
    doc_id: str
    chunk_index: int
    content_hash: str
    tenant_id: str = "default"
    acl: list[str] = Field(default_factory=list)
    source_uri: str
    title: str
    section: str | None
    text: str
    token_count: int
    updated_at: datetime

class Citation(BaseModel):
    chunk_id: str
    doc_id: str
    title: str
    source_uri: str
    rrf_score: float


class QueryRequest(BaseModel):
    question: str
    tenant_id: str = "default"
    allowed_principals: list[str] = Field(default_factory=list)


class QueryResponse(BaseModel):
    answer: str
    abstained: bool
    citations: list[Citation] = Field(default_factory=list)


class DocumentStatus(BaseModel):
    doc_id: str
    title: str
    source_uri: str
    updated_at: datetime
    chunk_count: int
    status: str


class UploadResponse(BaseModel):
    doc_id: str
    title: str
    filename: str
    chunk_count: int
    indexed_chunks: int
    status: str
