from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from backend.knowledge.ingestion import load_destination_chunks


class MarkdownKnowledgeIngestionTests(unittest.TestCase):
    def test_loads_recommendation_sections_and_excludes_research_only_sections(self) -> None:
        markdown = """---
title: 测试目的地知识库
region: 测试地区
knowledge_type: destination_character
review_status: agent_reviewed
captured_at: 2026-07-16
---

# 测试目的地知识库

## 老城：观察街巷生活

这里是值得进入检索的正文。

- 实时核验：开放时间。

## 仅作进一步检索的线索

这部分不能进入推荐索引。

## 来源

- https://example.com
"""
        with TemporaryDirectory() as directory:
            path = Path(directory) / "测试知识库.md"
            path.write_text(markdown, encoding="utf-8")

            chunks = load_destination_chunks(path)

        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0].title, "老城：观察街巷生活")
        self.assertEqual(chunks[0].region, "测试地区")
        self.assertEqual(chunks[0].region_key, "测试地区")
        self.assertEqual(chunks[0].knowledge_type, "destination_character")
        self.assertEqual(chunks[0].review_status, "agent_reviewed")
        self.assertEqual(chunks[0].captured_at, "2026-07-16")
        self.assertIn("值得进入检索", chunks[0].content)
        self.assertNotIn("进一步检索", chunks[0].content)

    def test_normalizes_province_and_autonomous_region_names_for_payload_filters(self) -> None:
        markdown = """---
region: 新疆维吾尔自治区
review_status: agent_reviewed
---

## 喀什古城

街巷观察。
"""
        with TemporaryDirectory() as directory:
            path = Path(directory) / "新疆.md"
            path.write_text(markdown, encoding="utf-8")

            chunk = load_destination_chunks(path)[0]

        self.assertEqual(chunk.region_key, "新疆")


if __name__ == "__main__":
    unittest.main()
