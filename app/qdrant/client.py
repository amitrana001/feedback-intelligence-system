from datetime import datetime
from typing import Any, Dict, List, Optional

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from app.core.config import get_settings
from app.qdrant.schema import QueryFilters


class QdrantVectorStore:
    def __init__(self) -> None:
        settings = get_settings()
        self.collection = settings.qdrant_collection
        self.client = QdrantClient(url=settings.qdrant_url, timeout=60)

    def ensure_collection(self, vector_size: int) -> None:
        if self.client.collection_exists(self.collection):
            return
        self.client.create_collection(
            collection_name=self.collection,
            vectors_config=qmodels.VectorParams(
                size=vector_size, distance=qmodels.Distance.COSINE
            ),
        )

    def upsert(self, ids: List[str], vectors: List[List[float]], payloads: List[Dict[str, Any]]) -> None:
        points = [
            qmodels.PointStruct(id=ids[i], vector=vectors[i], payload=payloads[i])
            for i in range(len(ids))
        ]
        self.client.upsert(collection_name=self.collection, points=points)

    def search(
        self,
        query_vector: List[float],
        top_k: int,
        dataset_id: str,
        filters: Optional[QueryFilters] = None,
    ) -> List[qmodels.ScoredPoint]:
        qfilter = self._build_filter(dataset_id, filters)
        if hasattr(self.client, "search"):
            return self.client.search(
                collection_name=self.collection,
                query_vector=query_vector,
                limit=top_k,
                query_filter=qfilter,
            )
        if hasattr(self.client, "search_points"):
            return self.client.search_points(
                self.collection,
                query_vector,
                top_k,
                qfilter,
            )
        if hasattr(self.client, "query_points"):
            response = self.client.query_points(
                collection_name=self.collection,
                query=query_vector,
                limit=top_k,
                query_filter=qfilter,
            )
            if hasattr(response, "points"):
                return list(response.points)
            if isinstance(response, tuple) and response:
                return list(response[0])
            return list(response)
        raise AttributeError("Qdrant client does not support search methods")

    def delete_dataset(self, dataset_id: str) -> None:
        qfilter = qmodels.Filter(
            must=[
                qmodels.FieldCondition(
                    key="dataset_id", match=qmodels.MatchValue(value=dataset_id)
                )
            ]
        )
        if hasattr(self.client, "delete"):
            self.client.delete(
                collection_name=self.collection,
                points_selector=qfilter,
            )
            return
        if hasattr(self.client, "delete_points"):
            self.client.delete_points(
                collection_name=self.collection,
                points_selector=qfilter,
            )
            return
        raise AttributeError("Qdrant client does not support delete methods")

    def _build_filter(
        self, dataset_id: str, filters: Optional[QueryFilters]
    ) -> qmodels.Filter:
        must_conditions = [
            qmodels.FieldCondition(
                key="dataset_id", match=qmodels.MatchValue(value=dataset_id)
            )
        ]
        if filters:
            if filters.rating_min is not None or filters.rating_max is not None:
                must_conditions.append(
                    qmodels.FieldCondition(
                        key="rating",
                        range=qmodels.Range(
                            gte=filters.rating_min, lte=filters.rating_max
                        ),
                    )
                )
            if filters.timestamp_start or filters.timestamp_end:
                start_epoch = _parse_timestamp(filters.timestamp_start)
                end_epoch = _parse_timestamp(filters.timestamp_end)
                if start_epoch is not None or end_epoch is not None:
                    must_conditions.append(
                        qmodels.FieldCondition(
                            key="timestamp_epoch",
                            range=qmodels.Range(gte=start_epoch, lte=end_epoch),
                        )
                    )
        return qmodels.Filter(must=must_conditions)


def _parse_timestamp(value: Optional[str]) -> Optional[float]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).timestamp()
    except ValueError:
        return None
