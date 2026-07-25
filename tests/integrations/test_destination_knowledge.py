from datetime import date
from types import SimpleNamespace
import unittest

from backend.domain.models import TravelRequirement
from backend.integrations.destination_knowledge import (
    QdrantDestinationKnowledgeRetriever,
)


class DestinationKnowledgeRetrieverTests(unittest.TestCase):
    def test_filters_qdrant_by_region_and_review_status(self) -> None:
        qdrant = _FakeQdrant(
            (
                _point(
                    "xinjiang:kashgar",
                    region_key="新疆",
                    title="喀什古城",
                ),
            )
        )
        retriever = QdrantDestinationKnowledgeRetriever(
            embedding_client=_FakeEmbeddings(),
            qdrant_client=qdrant,
            collection_name="knowledge",
        )

        result = retriever.retrieve(_requirement("喀什"), region_key="新疆")

        self.assertEqual(result.status, "retrieved")
        self.assertEqual(tuple(chunk.id for chunk in result.chunks), ("xinjiang:kashgar",))
        conditions = qdrant.query_kwargs["query_filter"].must
        self.assertEqual(
            {(condition.key, condition.match.value) for condition in conditions},
            {
                ("region_key", "新疆"),
                ("review_status", "agent_reviewed"),
            },
        )

    def test_discards_foreign_region_payload_even_if_qdrant_returns_it(self) -> None:
        qdrant = _FakeQdrant(
            (
                _point(
                    "xinjiang:kashgar",
                    region_key="新疆",
                    title="喀什古城",
                ),
            )
        )
        retriever = QdrantDestinationKnowledgeRetriever(
            embedding_client=_FakeEmbeddings(),
            qdrant_client=qdrant,
            collection_name="knowledge",
        )

        result = retriever.retrieve(_requirement("成都"), region_key="四川")

        self.assertEqual(result.status, "not_covered")
        self.assertEqual(result.chunks, ())

    def test_skips_embedding_when_the_region_has_no_reviewed_payloads(self) -> None:
        embeddings = _FakeEmbeddings()
        retriever = QdrantDestinationKnowledgeRetriever(
            embedding_client=embeddings,
            qdrant_client=_FakeQdrant((), covered_count=0),
            collection_name="knowledge",
        )

        result = retriever.retrieve(_requirement("成都"), region_key="四川")

        self.assertEqual(result.status, "not_covered")
        self.assertEqual(embeddings.calls, 0)

    def test_missing_collection_is_a_normal_empty_knowledge_result(self) -> None:
        embeddings = _FakeEmbeddings()
        retriever = QdrantDestinationKnowledgeRetriever(
            embedding_client=embeddings,
            qdrant_client=_FakeQdrant((), collection_exists=False),
            collection_name="knowledge",
        )

        result = retriever.retrieve(_requirement("成都"), region_key="四川")

        self.assertEqual(result.status, "not_covered")
        self.assertEqual(embeddings.calls, 0)


class _FakeEmbeddings:
    def __init__(self) -> None:
        self.calls = 0

    def embed_documents(self, texts):
        self.calls += 1
        return ((0.1, 0.2, 0.3),)


class _FakeQdrant:
    def __init__(
        self,
        points,
        covered_count: int | None = None,
        collection_exists: bool = True,
    ) -> None:
        self.points = points
        self.covered_count = len(points) if covered_count is None else covered_count
        self._collection_exists = collection_exists
        self.query_kwargs = {}

    def collection_exists(self, collection_name):
        return self._collection_exists

    def count(self, **kwargs):
        return SimpleNamespace(count=self.covered_count)

    def query_points(self, **kwargs):
        self.query_kwargs = kwargs
        return SimpleNamespace(points=list(self.points))


def _point(chunk_id: str, *, region_key: str, title: str):
    return SimpleNamespace(
        id=chunk_id,
        score=0.8,
        payload={
            "chunk_id": chunk_id,
            "title": title,
            "content": "知识正文",
            "source_path": "data/knowledge/source.md",
            "region": f"{region_key}地区",
            "region_key": region_key,
            "review_status": "agent_reviewed",
        },
    )


def _requirement(destination: str) -> TravelRequirement:
    return TravelRequirement(
        destination,
        3,
        2,
        5000,
        ("历史文化",),
        "轻松",
        date(2026, 8, 1),
    )


if __name__ == "__main__":
    unittest.main()
