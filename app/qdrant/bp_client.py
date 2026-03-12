from typing import Any, Dict, List, Optional

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from app.core.config import get_settings

COLLECTION_NAME = "business_priorities"


class BusinessPriorityVectorStore:
    def __init__(self) -> None:
        settings = get_settings()
        self.client = QdrantClient(url=settings.qdrant_url, timeout=60)

    def ensure_collection(self, vector_size: int) -> None:
        if self.client.collection_exists(COLLECTION_NAME):
            return
        self.client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=qmodels.VectorParams(
                size=vector_size, distance=qmodels.Distance.COSINE
            ),
        )

    def upsert_priority(
        self, priority_id: str, vector: List[float], payload: Dict[str, Any]
    ) -> None:
        point = qmodels.PointStruct(id=priority_id, vector=vector, payload=payload)
        self.client.upsert(collection_name=COLLECTION_NAME, points=[point])

    def upsert_priorities(
        self,
        ids: List[str],
        vectors: List[List[float]],
        payloads: List[Dict[str, Any]],
    ) -> None:
        points = [
            qmodels.PointStruct(id=ids[i], vector=vectors[i], payload=payloads[i])
            for i in range(len(ids))
        ]
        self.client.upsert(collection_name=COLLECTION_NAME, points=points)

    def delete_priority(self, priority_id: str) -> None:
        self.client.delete(
            collection_name=COLLECTION_NAME,
            points_selector=qmodels.PointIdsList(points=[priority_id]),
        )

    def search(
        self,
        query_vector: List[float],
        top_k: int,
        product_name: Optional[str] = None,
    ) -> list:
        qfilter = None
        if product_name:
            qfilter = qmodels.Filter(
                must=[
                    qmodels.FieldCondition(
                        key="product_name",
                        match=qmodels.MatchValue(value=product_name),
                    )
                ]
            )
        if hasattr(self.client, "search"):
            return self.client.search(
                collection_name=COLLECTION_NAME,
                query_vector=query_vector,
                limit=top_k,
                query_filter=qfilter,
            )
        if hasattr(self.client, "query_points"):
            response = self.client.query_points(
                collection_name=COLLECTION_NAME,
                query=query_vector,
                limit=top_k,
                query_filter=qfilter,
            )
            if hasattr(response, "points"):
                return list(response.points)
            return list(response)
        raise AttributeError("Qdrant client does not support search methods")
