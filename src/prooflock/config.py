from pathlib import Path
from typing import Literal
import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ProviderMode = Literal["local", "api", "google"]


class IngestionConfig(BaseModel):
    chunk_size_tokens: int = 512
    chunk_overlap_tokens: int = 64
    dedup_strategy: str = "content_hash"


class RetrievalConfig(BaseModel):
    top_k_dense: int = 20
    top_k_bm25: int = 20
    rrf_k: int = 60
    top_k_rerank: int = 5
    min_relevance_score: float = 0.35

class GenerationConfig(BaseModel):
    temperature: float = 0.1
    max_context_tokens: int = 4000
    require_citations: bool = True
    abstain_on_low_confidence: bool = True
    timeout_seconds: int = 60


class PipelineConfig(BaseModel):
    ingestion: IngestionConfig = IngestionConfig()
    retrieval: RetrievalConfig = RetrievalConfig()
    generation: GenerationConfig = GenerationConfig()


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    prooflock_env: str = "dev"
    prooflock_config_path: Path = Path("configs/pipeline.yaml")

    llm_provider: ProviderMode = "local"
    llm_model: str = "qwen3:8b"
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: str = Field(default="")

    embedding_provider: ProviderMode = "local"
    embedding_model: str = "nomic-embed-text"
    embedding_base_url: str = "http://localhost:11434/v1"
    embedding_api_key: str = Field(default="")

    qdrant_path: Path = Path("data/qdrant")
    qdrant_collection_name: str = "prooflock_chunks"


def load_pipeline_config(config_path: Path) -> PipelineConfig:
    if not config_path.exists():
        return PipelineConfig()
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    return PipelineConfig.model_validate(raw)