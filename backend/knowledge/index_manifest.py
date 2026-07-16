from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum
from hashlib import sha256
from pathlib import Path
import sqlite3


class IndexState(StrEnum):
    CURRENT = "current"
    NOT_INDEXED = "not_indexed"
    SOURCE_CHANGED = "source_changed"
    CHUNK_COUNT_MISMATCH = "chunk_count_mismatch"


@dataclass(frozen=True)
class SourceIndexStatus:
    state: IndexState
    content_hash: str | None
    indexed_at: str | None
    chunk_count: int | None


class SQLiteIndexManifest:
    def __init__(self, database_path: Path) -> None:
        self._database_path = database_path

    def record_success(
        self,
        source_path: Path,
        content_hash: str,
        chunk_count: int,
        indexed_at: datetime | None = None,
    ) -> None:
        completed_at = indexed_at or datetime.now(timezone.utc)
        self._database_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self._database_path) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS knowledge_index_manifest (
                    source_path TEXT PRIMARY KEY,
                    content_hash TEXT NOT NULL,
                    indexed_at TEXT NOT NULL,
                    chunk_count INTEGER NOT NULL CHECK (chunk_count >= 0)
                )
                """
            )
            connection.execute(
                """
                INSERT INTO knowledge_index_manifest (
                    source_path, content_hash, indexed_at, chunk_count
                ) VALUES (?, ?, ?, ?)
                ON CONFLICT(source_path) DO UPDATE SET
                    content_hash = excluded.content_hash,
                    indexed_at = excluded.indexed_at,
                    chunk_count = excluded.chunk_count
                """,
                (
                    source_path.as_posix(),
                    content_hash,
                    completed_at.isoformat(),
                    chunk_count,
                ),
            )

    def get_status(
        self,
        source_path: Path,
        actual_chunk_count: int,
    ) -> SourceIndexStatus:
        if not self._database_path.is_file():
            return SourceIndexStatus(
                state=IndexState.NOT_INDEXED,
                content_hash=None,
                indexed_at=None,
                chunk_count=None,
            )
        with sqlite3.connect(self._database_path) as connection:
            row = connection.execute(
                """
                SELECT content_hash, indexed_at, chunk_count
                FROM knowledge_index_manifest
                WHERE source_path = ?
                """,
                (source_path.as_posix(),),
            ).fetchone()
        if row is None:
            return SourceIndexStatus(
                state=IndexState.NOT_INDEXED,
                content_hash=None,
                indexed_at=None,
                chunk_count=None,
            )
        content_hash, indexed_at, chunk_count = row
        if content_hash != _content_hash(source_path):
            state = IndexState.SOURCE_CHANGED
        elif chunk_count != actual_chunk_count:
            state = IndexState.CHUNK_COUNT_MISMATCH
        else:
            state = IndexState.CURRENT
        return SourceIndexStatus(
            state=state,
            content_hash=content_hash,
            indexed_at=indexed_at,
            chunk_count=chunk_count,
        )


def _content_hash(source_path: Path) -> str:
    return f"sha256:{sha256(source_path.read_bytes()).hexdigest()}"
