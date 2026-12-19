import httpx

from prooflock.config import AppSettings

def embed_texts(texts: list[str], settings: AppSettings) -> list[list[float]]:
    if not texts:
        return []

    if settings.embedding_provider == "google":
        return _embed_google(texts, settings)

    url = f"{settings.embedding_base_url.rstrip('/')}/embeddings"
    headers = {"Content-Type": "application/json"}
    if settings.embedding_api_key:
        headers["Authorization"] = f"Bearer {settings.embedding_api_key}"
    payload = {"model": settings.embedding_model, "input": texts}
    with httpx.Client(timeout=60.0) as client:
        response = client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
    items = sorted(data["data"], key=lambda item: item["index"])
    return [item["embedding"] for item in items]


def _embed_google(texts: list[str], settings: AppSettings) -> list[list[float]]:
    model = settings.embedding_model.removeprefix("models/")
    url = (
        f"{settings.embedding_base_url.rstrip('/')}/models/{model}:batchEmbedContents"
        f"?key={settings.embedding_api_key}"
    )
    requests = [
        {
            "model": f"models/{model}",
            "content": {"parts": [{"text": text}]},
        }
        for text in texts
    ]
    with httpx.Client(timeout=60.0) as client:
        response = client.post(
            url,
            headers={"Content-Type": "application/json"},
            json={"requests": requests},
        )
        response.raise_for_status()
        data = response.json()

    embeddings = data.get("embeddings")
    if not isinstance(embeddings, list) or len(embeddings) != len(texts):
        raise RuntimeError("Google embedding API returned an unexpected response.")
    return [item["values"] for item in embeddings]
