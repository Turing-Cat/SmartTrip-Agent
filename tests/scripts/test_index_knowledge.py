from pathlib import Path
import unittest
from unittest.mock import patch

from qdrant_client import models

from scripts.index_knowledge import (
    _delete_source_points,
    _load_environment,
    _validate_existing_collection,
    _validate_sources,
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

    def test_reindex_deletes_points_owned_by_the_source(self) -> None:
        client = unittest.mock.Mock()
        source = Path("data/knowledge/新疆目的地特色知识库.md")

        _delete_source_points(client, "knowledge", source)

        selector = client.delete.call_args.kwargs["points_selector"]
        condition = selector.filter.must[0]
        self.assertEqual(condition.key, "source_path")
        self.assertEqual(condition.match.value, source.as_posix())
        self.assertTrue(client.delete.call_args.kwargs["wait"])


if __name__ == "__main__":
    unittest.main()
