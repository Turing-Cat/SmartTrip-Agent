from __future__ import annotations

import argparse
import os
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from backend.knowledge.ingestion import (
    DestinationKnowledgeDocument,
    load_destination_document,
)
from backend.knowledge.index_manifest import SQLiteIndexManifest
from backend.integrations.embeddings import ModelScopeEmbeddingClient
from backend.runtime.config import load_dotenv


COLLECTION_NAME = "smarttrip_destination_knowledge"
EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"
EMBEDDING_DIMENSION = 1024
CHUNK_SCHEMA_VERSION = 2
INDEX_MANIFEST_PATH = Path("data/runtime/knowledge-index.sqlite3")
DEFAULT_SOURCES = (
    Path("data/knowledge/新疆目的地特色知识库.md"),
    Path("data/knowledge/西藏目的地特色知识库.md"),
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create the SmartTrip Qdrant collection and index reviewed destination knowledge."
    )
    operation = parser.add_mutually_exclusive_group()
    operation.add_argument(
        "--create-only",
        action="store_true",
        help="Create the collection without loading the embedding model or indexing files.",
    )
    operation.add_argument(
        "--status",
        action="store_true",
        help="Compare source files with the SQLite manifest and Qdrant point counts.",
    )
    operation.add_argument(
        "--recreate",
        action="store_true",
        help="Delete and rebuild only the configured knowledge collection for a schema upgrade.",
    )
    parser.add_argument(
        "sources",
        nargs="*",
        metavar="MARKDOWN",
        help="Knowledge Markdown paths; defaults to the reviewed Xinjiang and Tibet files.",
    )
    args = parser.parse_args()

    _load_environment()
    client = _qdrant_client()
    collection_name = os.getenv("QDRANT_COLLECTION", COLLECTION_NAME)
    if args.status:
        sources = tuple(Path(source) for source in args.sources) or DEFAULT_SOURCES
        try:
            _validate_sources(sources)
        except FileNotFoundError as exc:
            parser.error(str(exc))
        manifest = SQLiteIndexManifest(INDEX_MANIFEST_PATH)
        _print_source_statuses(client, collection_name, sources, manifest)
        return

    _ensure_collection(client, collection_name, recreate=args.recreate)
    print(f"Qdrant collection ready: {collection_name}")

    if args.create_only:
        return

    sources = tuple(Path(source) for source in args.sources) or DEFAULT_SOURCES
    try:
        _validate_sources(sources)
    except FileNotFoundError as exc:
        parser.error(str(exc))
    documents = tuple(
        load_destination_document(source)
        for source in sources
    )
    manifest = SQLiteIndexManifest(INDEX_MANIFEST_PATH)
    _replace_documents(client, collection_name, documents, manifest)
    chunk_count = sum(len(document.chunks) for document in documents)
    print(f"Indexed {chunk_count} destination knowledge chunks from {len(sources)} files.")


def _load_environment() -> None:
    # The Qdrant file owns local database credentials; general settings fill gaps only.
    load_dotenv(Path(".env.qdrant"))
    load_dotenv(Path(".env"))


def _validate_sources(sources: tuple[Path, ...]) -> None:
    missing = tuple(source for source in sources if not source.is_file())
    if missing:
        names = ", ".join(source.as_posix() for source in missing)
        raise FileNotFoundError(
            f"Knowledge source file(s) not found: {names}. "
            "Pass Markdown paths explicitly after the command or add the reviewed default files."
        )


def _qdrant_client():
    from qdrant_client import QdrantClient

    api_key = os.getenv("QDRANT_API_KEY")
    if not api_key:
        raise RuntimeError("QDRANT_API_KEY is required. Copy .env.qdrant.example to .env.qdrant.")
    return QdrantClient(
        url=os.getenv("QDRANT_URL", "http://127.0.0.1:6333"),
        api_key=api_key,
    )


def _ensure_collection(
    client,
    collection_name: str,
    recreate: bool = False,
) -> None:
    from qdrant_client import models

    collection_exists = client.collection_exists(collection_name)
    if recreate and collection_exists:
        client.delete_collection(collection_name)
        collection_exists = False
    if collection_exists:
        _validate_existing_collection(client.get_collection(collection_name))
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
            "chunk_schema_version": CHUNK_SCHEMA_VERSION,
        },
    )


def _validate_existing_collection(info) -> None:
    from qdrant_client import models

    vectors = info.config.params.vectors
    metadata = info.config.metadata or {}
    compatible = (
        isinstance(vectors, models.VectorParams)
        and vectors.size == EMBEDDING_DIMENSION
        and vectors.distance == models.Distance.COSINE
        and metadata.get("embedding_model") == EMBEDDING_MODEL
        and metadata.get("embedding_dimension") == EMBEDDING_DIMENSION
        and metadata.get("chunk_schema_version") == CHUNK_SCHEMA_VERSION
    )
    if not compatible:
        raise RuntimeError(
            f"Existing Qdrant collection is incompatible with {EMBEDDING_MODEL} "
            f"({EMBEDDING_DIMENSION}-dimensional Cosine vectors, "
            f"schema {CHUNK_SCHEMA_VERSION}). "
            "Use a different QDRANT_COLLECTION or recreate the local collection."
        )


def _replace_documents(
    client,
    collection_name: str,
    documents: tuple[DestinationKnowledgeDocument, ...],
    manifest: SQLiteIndexManifest,
) -> None:
    from qdrant_client import models

    embedding_client = ModelScopeEmbeddingClient(
        api_token=os.getenv("MODEL_SCOPE_API_KEY", ""),
        base_url=os.getenv(
            "MODELSCOPE_EMBEDDING_BASE_URL",
            "https://api-inference.modelscope.cn/v1",
        ),
    )
    chunks = tuple(chunk for document in documents for chunk in document.chunks)
    vectors = embedding_client.embed_documents(tuple(chunk.embedding_text for chunk in chunks))
    points_by_source: dict[str, list[models.PointStruct]] = {
        document.source_path.as_posix(): [] for document in documents
    }
    for chunk, vector in zip(chunks, vectors, strict=True):
        points_by_source[chunk.source_path].append(
            models.PointStruct(
                id=str(uuid5(NAMESPACE_URL, chunk.id)),
                vector=list(vector),
                payload=_point_payload(chunk),
            )
        )

    for document in documents:
        source = document.source_path
        _delete_source_points(client, collection_name, source)
        points = points_by_source[source.as_posix()]
        if points:
            client.upsert(collection_name=collection_name, points=points, wait=True)
        manifest.record_success(
            source,
            content_hash=document.content_hash,
            chunk_count=len(points),
        )


def _point_payload(chunk) -> dict[str, object]:
    return {
        "chunk_id": chunk.id,
        "title": chunk.title,
        "content": chunk.content,
        "source_path": chunk.source_path,
        "region": chunk.region,
        "region_key": chunk.region_key,
        "knowledge_type": chunk.knowledge_type,
        "review_status": chunk.review_status,
        "captured_at": chunk.captured_at,
        "requires_realtime_verification": True,
    }


def _print_source_statuses(
    client,
    collection_name: str,
    sources: tuple[Path, ...],
    manifest: SQLiteIndexManifest,
) -> None:
    collection_exists = client.collection_exists(collection_name)
    if collection_exists:
        _validate_existing_collection(client.get_collection(collection_name))
    for source in sources:
        count = (
            _source_point_count(client, collection_name, source)
            if collection_exists
            else 0
        )
        status = manifest.get_status(source, actual_chunk_count=count)
        print(
            f"{source.as_posix()}: {status.state.value}; "
            f"qdrant_chunks={count}; indexed_at={status.indexed_at or '-'}"
        )


def _source_point_count(client, collection_name: str, source: Path) -> int:
    result = client.count(
        collection_name=collection_name,
        count_filter=_source_filter(source),
        exact=True,
    )
    return result.count


def _delete_source_points(client, collection_name: str, source: Path) -> None:
    from qdrant_client import models

    client.delete(
        collection_name=collection_name,
        points_selector=models.FilterSelector(filter=_source_filter(source)),
        wait=True,
    )


def _source_filter(source: Path):
    from qdrant_client import models

    return models.Filter(
        must=[
            models.FieldCondition(
                key="source_path",
                match=models.MatchValue(value=source.as_posix()),
            )
        ]
    )


if __name__ == "__main__":
    main()
