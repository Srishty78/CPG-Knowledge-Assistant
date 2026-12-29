import logfire
from qdrant_client import QdrantClient
from qdrant_client.http import models

from app.config import settings
from app.services.retrieval.embedding import embed_query


def _build_client() -> QdrantClient:
    if settings.QDRANT_URL:
        return QdrantClient(
            url=settings.QDRANT_URL,
            api_key=settings.QDRANT_API_KEY,
            check_compatibility=False,
        )
    # Free local mode: on-disk storage, no server/key needed.
    return QdrantClient(path=settings.QDRANT_PATH)


# Initialize Qdrant Client
client = _build_client()


def search_knowledge(query: str, limit: int = 8, domain: str | None = None):
    """
    Performs a high-precision search in the CPG knowledge base.
    Optionally restricts retrieval to a single CPG domain/category.
    """
    try:
        query_vector = embed_query(query)
        query_filter = None
        if domain and domain != "All domains":
            query_filter = models.Filter(
                must=[
                    models.FieldCondition(
                        key="category",
                        match=models.MatchValue(value=domain),
                    )
                ]
            )

        response = client.query_points(
            collection_name=settings.QDRANT_COLLECTION,
            query=query_vector,
            limit=limit,
            with_payload=True,
            query_filter=query_filter,
        )

        results = []
        for res in response.points:
            results.append({
                "content": res.payload.get("text", ""),
                "source": res.payload.get("source", "Unknown"),
                "category": res.payload.get("category", "General"),
                "score": res.score,
            })

        return results
    except Exception as e:  # noqa: BLE001
        logfire.error(f"Qdrant Search Failed: {e}")
        return []
