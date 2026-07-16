from __future__ import annotations

import argparse
import os
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from backend.knowledge.ingestion import KnowledgeChunk, load_destination_chunks
from backend.integrations.embeddings import ModelScopeEmbeddingClient
from backend.runtime.config import load_dotenv


COLLECTION_NAME = "smarttrip_destination_knowledge"
EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"
EMBEDDING_DIMENSION = 1024
DEFAULT_SOURCES = (
    Path("data/knowledge/新疆目的地特色知识库.md"),
    Path("data/knowledge/西藏目的地特色知识库.md"),
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create the SmartTrip Qdrant collection and index reviewed destination knowledge."
    )
    parser.add_argument(
        "--create-only",
        action="store_true",
        help="Create the collection without loading the embedding model or indexing files.",
    )
    args = parser.parse_args()

    load_dotenv()
    load_dotenv(Path(".env.qdrant"))
    client = _qdrant_client()
    collection_name = os.getenv("QDRANT_COLLECTION", COLLECTION_NAME)
    _ensure_collection(client, collection_name)
    print(f"Qdrant collection ready: {collection_name}")

    if args.create_only:
        return

    chunks = tuple(
        chunk
        for source in DEFAULT_SOURCES
        for chunk in load_destination_chunks(source)
    )
    _upsert_chunks(client, collection_name, chunks)
    print(f"Indexed {len(chunks)} destination knowledge chunks from {len(DEFAULT_SOURCES)} files.")


def _qdrant_client():
    from qdrant_client import QdrantClient

    api_key = os.getenv("QDRANT_API_KEY")
    if not api_key:
        raise RuntimeError("QDRANT_API_KEY is required. Copy .env.qdrant.example to .env.qdrant.")
    return QdrantClient(
        url=os.getenv("QDRANT_URL", "http://127.0.0.1:6333"),
        api_key=api_key,
    )


def _ensure_collection(client, collection_name: str) -> None:
    from qdrant_client import models

    if client.collection_exists(collection_name):
        return
    client.create_collection(
        collection_name=collection_name,
        vectors_config=models.VectorParams(
            size=EMBEDDING_DIMENSION,
            distance=models.Distance.COSINE,
        ),
        metadata={
            "embedding_model": EMBEDDING_MODEL,
            "embedding_dimension": EMBEDDING_DIMENSION,
            "chunk_schema_version": 1,
        },
    )


def _upsert_chunks(client, collection_name: str, chunks: tuple[KnowledgeChunk, ...]) -> None:
    from qdrant_client import models

    embedding_client = ModelScopeEmbeddingClient(
        api_token=os.getenv("MODEL_SCOPE_API_KEY", ""),
        base_url=os.getenv(
            "MODELSCOPE_EMBEDDING_BASE_URL",
            "https://api-inference.modelscope.cn/v1",
        ),
    )
    vectors = embedding_client.embed_documents(
        tuple(chunk.embedding_text for chunk in chunks)
    )
    points = [
        models.PointStruct(
            id=str(uuid5(NAMESPACE_URL, chunk.id)),
            vector=list(vector),
            payload={
                "chunk_id": chunk.id,
                "title": chunk.title,
                "content": chunk.content,
                "source_path": chunk.source_path,
                "region": chunk.region,
                "knowledge_type": chunk.knowledge_type,
                "review_status": chunk.review_status,
                "captured_at": chunk.captured_at,
                "requires_realtime_verification": True,
            },
        )
        for chunk, vector in zip(chunks, vectors, strict=True)
    ]
    client.upsert(collection_name=collection_name, points=points, wait=True)


if __name__ == "__main__":
    main()
