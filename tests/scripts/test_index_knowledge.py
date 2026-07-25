from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from qdrant_client import models

from scripts.index_knowledge import (
    CHUNK_SCHEMA_VERSION,
    _delete_source_points,
    _ensure_collection,
    _load_environment,
    _point_payload,
    _validate_existing_collection,
    _validate_sources,
    main,
)


class IndexKnowledgeScriptTests(unittest.TestCase):
    @patch("scripts.index_knowledge.load_dotenv")
    def test_qdrant_environment_loads_before_general_environment(self, load_dotenv) -> None:
        _load_environment()

        self.assertEqual(
            [call.args[0] for call in load_dotenv.call_args_list],
            [Path(".env.qdrant"), Path(".env")],
        )

    def test_missing_sources_have_an_actionable_error(self) -> None:
        sources = (Path("data/knowledge/missing.md"),)

        with self.assertRaisesRegex(FileNotFoundError, "Pass Markdown paths"):
            _validate_sources(sources)

    def test_existing_collection_must_match_embedding_schema(self) -> None:
        info = unittest.mock.Mock()
        info.config.params.vectors = models.VectorParams(
            size=384,
            distance=models.Distance.COSINE,
        )
        info.config.metadata = {}

        with self.assertRaisesRegex(RuntimeError, "incompatible"):
            _validate_existing_collection(info)

    def test_chunk_payload_contains_normalized_region_filter_key(self) -> None:
        from backend.knowledge.ingestion import KnowledgeChunk

        chunk = KnowledgeChunk(
            id="新疆:喀什古城",
            title="喀什古城",
            content="街巷观察",
            source_path="data/knowledge/新疆.md",
            region="新疆维吾尔自治区",
            knowledge_type="destination_character",
            review_status="agent_reviewed",
            captured_at="2026-07-16",
        )

        payload = _point_payload(chunk)

        self.assertEqual(CHUNK_SCHEMA_VERSION, 2)
        self.assertEqual(payload["region_key"], "新疆")
        self.assertEqual(payload["review_status"], "agent_reviewed")

    def test_reindex_deletes_points_owned_by_the_source(self) -> None:
        client = unittest.mock.Mock()
        source = Path("data/knowledge/新疆目的地特色知识库.md")

        _delete_source_points(client, "knowledge", source)

        selector = client.delete.call_args.kwargs["points_selector"]
        condition = selector.filter.must[0]
        self.assertEqual(condition.key, "source_path")
        self.assertEqual(condition.match.value, source.as_posix())
        self.assertTrue(client.delete.call_args.kwargs["wait"])

    def test_explicit_recreate_replaces_the_old_collection_schema(self) -> None:
        client = unittest.mock.Mock()
        client.collection_exists.return_value = True

        _ensure_collection(client, "knowledge", recreate=True)

        client.delete_collection.assert_called_once_with("knowledge")
        self.assertEqual(
            client.create_collection.call_args.kwargs["metadata"]["chunk_schema_version"],
            CHUNK_SCHEMA_VERSION,
        )

    def test_status_does_not_create_missing_qdrant_or_sqlite_state(self) -> None:
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "知识库.md"
            database = root / "manifest.sqlite3"
            source.write_text("# 知识库", encoding="utf-8")
            client = unittest.mock.Mock()
            client.collection_exists.return_value = False

            with (
                patch("scripts.index_knowledge._load_environment"),
                patch("scripts.index_knowledge._qdrant_client", return_value=client),
                patch("scripts.index_knowledge.INDEX_MANIFEST_PATH", database),
                patch("sys.argv", ["index_knowledge", "--status", str(source)]),
                redirect_stdout(StringIO()) as output,
            ):
                main()

        client.create_collection.assert_not_called()
        self.assertFalse(database.exists())
        self.assertIn("not_indexed", output.getvalue())


if __name__ == "__main__":
    unittest.main()
