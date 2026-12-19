import httpx

from prooflock.config import AppSettings, PipelineConfig
from prooflock.retrieval.hybrid import hybrid_retrieve
from prooflock.schemas import Citation, QueryRequest, QueryResponse


def _build_context(hits: list[dict], max_chars: int = 12000) -> str:
    parts: list[str] = []
    used = 0
    for h in hits:
        block = f"[{h['chunk_id']}] ({h['title']}) {h['text']}"
        if used + len(block) > max_chars:
            break
        parts.append(block)
        used += len(block)
    return "\n\n".join(parts)


def answer_query(
    req: QueryRequest,
    settings: AppSettings,
    config: PipelineConfig,
) -> QueryResponse:
    hits = hybrid_retrieve(
        query=req.question,
        settings=settings,
        config=config,
        tenant_id=req.tenant_id,
        allowed_principals=req.allowed_principals,
    )

    if not hits and config.generation.abstain_on_low_confidence:
        return QueryResponse(
            answer="Insufficient authorized evidence to answer this question.",
            abstained=True,
            citations=[],
        )

    context = _build_context(hits, max_chars=config.generation.max_context_tokens * 4)
    if settings.llm_provider == "google":
        return _answer_google(hits, req, settings, config)

    url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
    headers = {"Content-Type": "application/json"}
    if settings.llm_api_key:
        headers["Authorization"] = f"Bearer {settings.llm_api_key}"

    system_prompt = (
        "You are ProofLock, a strict grounded QA assistant. "
        "Answer ONLY from the provided sources. Cite chunk IDs like [chunk_id]. "
        "If the sources do not contain the answer, respond exactly with ABSTAIN."
    )
    user_prompt = f"Question:\n{req.question}\n\nSources:\n{context}"

    payload = {
        "model": settings.llm_model,
        "temperature": config.generation.temperature,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    with httpx.Client(timeout=float(config.generation.timeout_seconds)) as client:
        resp = client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()

    content = (data["choices"][0]["message"]["content"] or "").strip()
    abstained = config.generation.abstain_on_low_confidence and content.upper().startswith("ABSTAIN")

    citations = [] if abstained else [
        Citation(
            chunk_id=h["chunk_id"],
            doc_id=h["doc_id"],
            title=h["title"],
            source_uri=h["source_uri"],
            rrf_score=float(h["rrf_score"]),
        )
        for h in hits
    ]

    return QueryResponse(
        answer="Insufficient grounded evidence in the indexed sources." if abstained else content,
        abstained=abstained,
        citations=citations,
    )


def _answer_google(
    hits: list[dict],
    req: QueryRequest,
    settings: AppSettings,
    config: PipelineConfig,
) -> QueryResponse:
    context = _build_context(hits, max_chars=config.generation.max_context_tokens * 4)
    model = settings.llm_model.removeprefix("models/")
    url = (
        f"{settings.llm_base_url.rstrip('/')}/models/{model}:generateContent"
        f"?key={settings.llm_api_key}"
    )
    system_prompt = (
        "You are ProofLock, a strict grounded QA assistant. "
        "Answer ONLY from the provided sources. Cite chunk IDs like [chunk_id]. "
        "If the sources do not contain the answer, respond exactly with ABSTAIN."
    )
    user_prompt = f"Question:\n{req.question}\n\nSources:\n{context}"
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {
            "temperature": config.generation.temperature,
        },
    }

    with httpx.Client(timeout=float(config.generation.timeout_seconds)) as client:
        response = client.post(
            url,
            headers={"Content-Type": "application/json"},
            json=payload,
        )
        response.raise_for_status()
        data = response.json()

    try:
        content = data["candidates"][0]["content"]["parts"][0]["text"].strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError("Google LLM API returned an unexpected response.") from exc

    abstained = config.generation.abstain_on_low_confidence and content.upper().startswith("ABSTAIN")
    citations = [] if abstained else [
        Citation(
            chunk_id=h["chunk_id"],
            doc_id=h["doc_id"],
            title=h["title"],
            source_uri=h["source_uri"],
            rrf_score=float(h["rrf_score"]),
        )
        for h in hits
    ]
    return QueryResponse(
        answer="Insufficient grounded evidence in the indexed sources." if abstained else content,
        abstained=abstained,
        citations=citations,
    )
