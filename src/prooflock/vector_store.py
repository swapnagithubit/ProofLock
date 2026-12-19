from pathlib import Path
from uuid import NAMESPACE_DNS, uuid5

from qdrant_client import QdrantClient, models


COLLECTION_NAME = "prooflock_chunks"


def point_id(chunk_id: str) -> str:
    return str(uuid5(NAMESPACE_DNS, chunk_id))


def get_client(path: Path) -> QdrantClient:
    path.mkdir(parents=True, exist_ok=True)
    return QdrantClient(path=str(path))


def collection_vector_size(client: QdrantClient, collection_name: str = COLLECTION_NAME) -> int | None:
    if not client.collection_exists(collection_name):
        return None
    vectors = client.get_collection(collection_name).config.params.vectors
    if isinstance(vectors, models.VectorParams):
        return vectors.size
    return None


def ensure_collection(
    client: QdrantClient,
    vector_size: int,
    collection_name: str = COLLECTION_NAME,
) -> None:
    current_size = collection_vector_size(client, collection_name)
    if current_size == vector_size:
        return
    if current_size is not None:
        client.delete_collection(collection_name)
    client.create_collection(
        collection_name=collection_name,
        vectors_config=models.VectorParams(
            size=vector_size,
            distance=models.Distance.COSINE,
        ),
    )


def upsert_records(
    client: QdrantClient,
    records: list[dict],
    vectors: list[list[float]],
    collection_name: str = COLLECTION_NAME,
) -> None:
    points = []
    for record, vector in zip(records, vectors):
        payload = {key: value for key, value in record.items() if key not in {"embedding", "mbedding"}}
        payload["acl_empty"] = not payload.get("acl")
        points.append(
            models.PointStruct(
                id=point_id(record["chunk_id"]),
                vector=vector,
                payload=payload,
            )
        )
    client.upsert(collection_name=collection_name, points=points)


def get_record(
    client: QdrantClient,
    chunk_id: str,
    collection_name: str = COLLECTION_NAME,
) -> dict | None:
    if not client.collection_exists(collection_name):
        return None
    points = client.retrieve(
        collection_name=collection_name,
        ids=[point_id(chunk_id)],
        with_payload=True,
        with_vectors=False,
    )
    return points[0].payload if points else None


def list_records(
    client: QdrantClient,
    collection_name: str = COLLECTION_NAME,
) -> list[dict]:
    if not client.collection_exists(collection_name):
        return []
    records: list[dict] = []
    offset = None
    while True:
        points, offset = client.scroll(
            collection_name=collection_name,
            limit=256,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )
        records.extend(point.payload or {} for point in points)
        if offset is None:
            break
    return records


def access_filter(
    tenant_id: str,
    allowed_principals: list[str] | None,
) -> models.Filter:
    should = [models.FieldCondition(key="acl_empty", match=models.MatchValue(value=True))]
    if allowed_principals:
        should.append(
            models.FieldCondition(
                key="acl",
                match=models.MatchAny(any=allowed_principals),
            )
        )
    return models.Filter(
        must=[
            models.FieldCondition(
                key="tenant_id",
                match=models.MatchValue(value=tenant_id),
            )
        ],
        should=should,
        min_should=models.MinShould(conditions=should, min_count=1),
    )


def search_records(
    client: QdrantClient,
    query_vector: list[float],
    limit: int,
    tenant_id: str,
    allowed_principals: list[str] | None,
    collection_name: str = COLLECTION_NAME,
) -> list[tuple[float, dict]]:
    if not client.collection_exists(collection_name):
        return []
    response = client.query_points(
        collection_name=collection_name,
        query=query_vector,
        query_filter=access_filter(tenant_id, allowed_principals),
        limit=limit,
        with_payload=True,
        with_vectors=False,
    )
    return [(point.score, point.payload or {}) for point in response.points]
