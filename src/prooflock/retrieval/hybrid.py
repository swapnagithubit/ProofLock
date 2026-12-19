import math
import re
from pathlib import Path

from prooflock.config import AppSettings, PipelineConfig
from prooflock.ingestion.embeddings import embed_texts
from prooflock.vector_store import get_client, list_records, search_records


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9_]+", text.lower())


def _bm25_scores(query_terms: list[str], docs: list[dict], k1: float = 1.5, b: float = 0.75) -> list[float]:
    n = len(docs)
    if n == 0 or not query_terms:
        return [0.0] * n

    doc_tokens = [_tokenize(f"{d.get('title', '')} {d.get('section') or ''} {d.get('text', '')}") for d in docs]
    avg_len = sum(len(t) for t in doc_tokens) / n or 1.0

    df: dict[str, int] = {}
    unique_terms = set(query_terms)
    for term in unique_terms:
        df[term] = sum(1 for tokens in doc_tokens if term in tokens)

    scores: list[float] = []
    for tokens in doc_tokens:
        tf_map: dict[str, int] = {}
        for tok in tokens:
            tf_map[tok] = tf_map.get(tok, 0) + 1

        dl = len(tokens)
        score = 0.0
        for term in unique_terms:
            tf = tf_map.get(term, 0)
            if tf == 0:
                continue
            idf = math.log(1.0 + (n - df.get(term, 0) + 0.5) / (df.get(term, 0) + 0.5))
            denom = tf + k1 * (1.0 - b + b * (dl / avg_len))
            score += idf * ((tf * (k1 + 1.0)) / denom)
        scores.append(score)

    return scores


def _is_allowed(record: dict, tenant_id: str, allowed_principals: list[str] | None) -> bool:
    if record.get("tenant_id", "default") != tenant_id:
        return False
    acl = record.get("acl") or []
    if not acl:
        return True
    principals = set(allowed_principals or [])
    return bool(principals.intersection(acl))


def hybrid_retrieve(
    query: str,
    settings: AppSettings,
    config: PipelineConfig,
    index_path: Path = Path("data/processed/index.json"),
    tenant_id: str = "default",
    allowed_principals: list[str] | None = None,
) -> list[dict]:
    client = get_client(settings.qdrant_path)
    records = list_records(client, settings.qdrant_collection_name)
    eligible = [r for r in records if _is_allowed(r, tenant_id, allowed_principals)]
    if not eligible:
        return []

    query_vec = embed_texts([query], settings)[0]
    dense_scored = search_records(
        client,
        query_vec,
        config.retrieval.top_k_dense,
        tenant_id,
        allowed_principals,
        settings.qdrant_collection_name,
    )

    query_terms = _tokenize(query)
    bm25_vals = _bm25_scores(query_terms, eligible)
    bm25_scored = sorted(
        zip(bm25_vals, eligible),
        key=lambda item: item[0],
        reverse=True,
    )[: config.retrieval.top_k_bm25]

    rrf_k = config.retrieval.rrf_k
    rrf_scores: dict[str, float] = {}
    by_id: dict[str, dict] = {}

    for rank, (score, rec) in enumerate(dense_scored, start=1):
        cid = rec["chunk_id"]
        by_id[cid] = {**rec, "dense_score": round(score, 4)}
        rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)

    for rank, (score, rec) in enumerate(bm25_scored, start=1):
        cid = rec["chunk_id"]
        entry = by_id.setdefault(cid, {**rec, "dense_score": 0.0})
        entry["bm25_score"] = round(score, 4)
        rrf_scores[cid] = rrf_scores.get(cid, 0.0) + 1.0 / (rrf_k + rank)

    ranked = sorted(
        by_id.values(),
        key=lambda item: rrf_scores.get(item["chunk_id"], 0.0),
        reverse=True,
    )[: config.retrieval.top_k_rerank]

    for item in ranked:
        item["rrf_score"] = round(rrf_scores[item["chunk_id"]], 6)
        item.setdefault("bm25_score", 0.0)
        item.pop("embedding", None)

    return ranked
