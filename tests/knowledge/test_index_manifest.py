from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from backend.knowledge.index_manifest import IndexState, SQLiteIndexManifest
from backend.knowledge.ingestion import load_destination_document


class SQLiteIndexManifestTests(unittest.TestCase):
    def test_successful_index_is_recorded_as_current(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "新疆知识库.md"
            source.write_text("# 新疆\n\n最新内容", encoding="utf-8")
            manifest = SQLiteIndexManifest(root / "manifest.sqlite3")

            manifest.record_success(
                source,
                content_hash="sha256:d46d6a29c20e49211d0efc5dc1d6f06e41fe283633edaa5c78f6081078cd60b0",
                chunk_count=20,
                indexed_at=datetime(2026, 7, 16, 8, 30, tzinfo=timezone.utc),
            )
            status = manifest.get_status(source, actual_chunk_count=20)

        self.assertEqual(status.state, IndexState.CURRENT)
        self.assertEqual(status.chunk_count, 20)
        self.assertEqual(status.indexed_at, "2026-07-16T08:30:00+00:00")
        self.assertTrue(status.content_hash.startswith("sha256:"))

    def test_status_detects_missing_changed_and_incomplete_sources(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "西藏知识库.md"
            source.write_text("# 西藏\n\n初始内容", encoding="utf-8")
            manifest = SQLiteIndexManifest(root / "manifest.sqlite3")

            missing = manifest.get_status(source, actual_chunk_count=0)
            self.assertFalse((root / "manifest.sqlite3").exists())
            manifest.record_success(
                source,
                content_hash="sha256:ebf184a619562b46cc4e2e13fe3dd5d645e07b6089845b5745806b512289cb29",
                chunk_count=16,
                indexed_at=datetime(2026, 7, 16, 9, 0, tzinfo=timezone.utc),
            )
            incomplete = manifest.get_status(source, actual_chunk_count=15)
            source.write_text("# 西藏\n\n修改后的内容", encoding="utf-8")
            changed = manifest.get_status(source, actual_chunk_count=16)

        self.assertEqual(missing.state, IndexState.NOT_INDEXED)
        self.assertEqual(incomplete.state, IndexState.CHUNK_COUNT_MISMATCH)
        self.assertEqual(changed.state, IndexState.SOURCE_CHANGED)

    def test_status_compares_against_the_content_snapshot_that_was_indexed(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "新疆知识库.md"
            source.write_text(
                "# 新疆\n\n## 喀什生活\n\n茶馆与街巷。",
                encoding="utf-8",
            )
            document = load_destination_document(source)
            source.write_text("# 新疆\n\n后来修改的内容", encoding="utf-8")
            manifest = SQLiteIndexManifest(root / "manifest.sqlite3")

            manifest.record_success(
                source,
                content_hash=document.content_hash,
                chunk_count=len(document.chunks),
                indexed_at=datetime(2026, 7, 16, 10, 0, tzinfo=timezone.utc),
            )
            status = manifest.get_status(
                source,
                actual_chunk_count=len(document.chunks),
            )

        self.assertEqual(status.state, IndexState.SOURCE_CHANGED)


if __name__ == "__main__":
    unittest.main()
