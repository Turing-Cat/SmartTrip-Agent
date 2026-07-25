from __future__ import annotations

import os

from backend.domain.models import (
    DestinationKnowledgeResult,
    RetrievedKnowledgeChunk,
    TravelRequirement,
)
from backend.integrations.embeddings import ModelScopeEmbeddingClient
from backend.knowledge.geography import normalize_region_key


class DestinationKnowledgeConfigurationError(RuntimeError):
    pass


class DestinationKnowledgeRetrievalError(RuntimeError):
    pass


class QdrantDestinationKnowledgeRetriever:
    def __init__(
        self,
        embedding_client,
        qdrant_client,
        collection_name: str = "smarttrip_destination_knowledge",
        limit: int = 8,
    ) -> None:
        self._embedding_client = embedding_client
        self._qdrant_client = qdrant_client
        self._collection_name = collection_name
        self._limit = limit

    @classmethod
    def from_env(
        cls,
        env: dict[str, str] | None = None,
    ) -> "QdrantDestinationKnowledgeRetriever":
        values = env if env is not None else os.environ
        model_scope_key = values.get("MODEL_SCOPE_API_KEY", "")
        qdrant_key = values.get("QDRANT_API_KEY", "")
        if not model_scope_key:
            raise DestinationKnowledgeConfigurationError(
                "MODEL_SCOPE_API_KEY is required for online knowledge retrieval."
            )
        if not qdrant_key:
            raise DestinationKnowledgeConfigurationError(
                "QDRANT_API_KEY is required for online knowledge retrieval."
            )
        try:
            from qdrant_client import QdrantClient
        except ImportError as exc:
            raise DestinationKnowledgeConfigurationError(
                "qdrant-client is required for online knowledge retrieval."
            ) from exc
        return cls(
            embedding_client=ModelScopeEmbeddingClient(
                api_token=model_scope_key,
                base_url=values.get(
                    "MODELSCOPE_EMBEDDING_BASE_URL",
                    "https://api-inference.modelscope.cn/v1",
                ),
            ),
            qdrant_client=QdrantClient(
                url=values.get("QDRANT_URL", "http://127.0.0.1:6333"),
                api_key=qdrant_key,
            ),
            collection_name=values.get(
                "QDRANT_COLLECTION",
                "smarttrip_destination_knowledge",
            ),
        )

    def retrieve(
        self,
        requirement: TravelRequirement,
        region_key: str,
    ) -> DestinationKnowledgeResult:
        normalized_region = normalize_region_key(region_key)
        region_filter = _reviewed_region_filter(normalized_region)
        try:
            if not self._qdrant_client.collection_exists(self._collection_name):
                return _not_covered_result(normalized_region)
            coverage = self._qdrant_client.count(
                collection_name=self._collection_name,
                count_filter=region_filter,
                exact=True,
            )
            if coverage.count == 0:
                return _not_covered_result(normalized_region)
            vector = self._embedding_client.embed_documents(
                (_knowledge_query(requirement),)
            )[0]
            response = self._qdrant_client.query_points(
                collection_name=self._collection_name,
                query=list(vector),
                query_filter=region_filter,
                limit=self._limit,
                with_payload=True,
                with_vectors=False,
            )
        except Exception as exc:
            raise DestinationKnowledgeRetrievalError(
                "Destination knowledge retrieval failed."
            ) from exc

        chunks = _chunks_from_points(response.points, normalized_region)
        return DestinationKnowledgeResult(
            status="retrieved" if chunks else "not_covered",
            region_key=normalized_region,
            chunks=chunks,
        )


def _knowledge_query(requirement: TravelRequirement) -> str:
    return (
        f"目的地：{requirement.destination}\n"
        f"旅行偏好：{'、'.join(requirement.preferences)}\n"
        f"节奏：{requirement.pace}\n"
        f"行程天数：{requirement.days}"
    )


def _reviewed_region_filter(region_key: str):
    from qdrant_client import models

    return models.Filter(
        must=[
            models.FieldCondition(
                key="region_key",
                match=models.MatchValue(value=region_key),
            ),
            models.FieldCondition(
                key="review_status",
                match=models.MatchValue(value="agent_reviewed"),
            ),
        ]
    )


def _chunks_from_points(
    points,
    expected_region_key: str,
) -> tuple[RetrievedKnowledgeChunk, ...]:
    return tuple(
        chunk
        for point in points
        if (chunk := _chunk_from_point(point, expected_region_key)) is not None
    )


def _not_covered_result(region_key: str) -> DestinationKnowledgeResult:
    return DestinationKnowledgeResult(
        status="not_covered",
        region_key=region_key,
        chunks=(),
    )


def _chunk_from_point(point, expected_region_key: str) -> RetrievedKnowledgeChunk | None:
    payload = point.payload
    if not isinstance(payload, dict):
        return None
    region_key = payload.get("region_key")
    if (
        region_key != expected_region_key
        or payload.get("review_status") != "agent_reviewed"
    ):
        return None
    required = ("chunk_id", "title", "content", "source_path", "region")
    if any(not isinstance(payload.get(field), str) for field in required):
        return None
    score = point.score
    if not isinstance(score, (int, float)):
        return None
    return RetrievedKnowledgeChunk(
        id=payload["chunk_id"],
        title=payload["title"],
        content=payload["content"],
        source_path=payload["source_path"],
        region=payload["region"],
        region_key=region_key,
        score=float(score),
    )
