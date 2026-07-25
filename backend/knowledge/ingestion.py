from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re

from backend.knowledge.geography import normalize_region_key


_EXCLUDED_SECTION_TITLES = {
    "不进入推荐的材料",
    "仅作进一步检索的线索",
    "明确淘汰的材料",
    "来源",
}


@dataclass(frozen=True)
class KnowledgeChunk:
    id: str
    title: str
    content: str
    source_path: str
    region: str
    knowledge_type: str
    review_status: str
    captured_at: str

    @property
    def region_key(self) -> str:
        return normalize_region_key(self.region)

    @property
    def embedding_text(self) -> str:
        return f"{self.title}\n\n{self.content}"


@dataclass(frozen=True)
class DestinationKnowledgeDocument:
    source_path: Path
    content_hash: str
    chunks: tuple[KnowledgeChunk, ...]


def load_destination_document(path: Path) -> DestinationKnowledgeDocument:
    """Read one stable Markdown snapshot and parse its recommendation-ready chunks."""
    content = path.read_bytes()
    return DestinationKnowledgeDocument(
        source_path=path,
        content_hash=f"sha256:{sha256(content).hexdigest()}",
        chunks=_parse_destination_chunks(path, content.decode("utf-8")),
    )


def load_destination_chunks(path: Path) -> tuple[KnowledgeChunk, ...]:
    return load_destination_document(path).chunks


def _parse_destination_chunks(path: Path, text: str) -> tuple[KnowledgeChunk, ...]:
    metadata, body = _split_front_matter(text)
    sections = re.split(r"(?m)^##\s+", body)
    chunks: list[KnowledgeChunk] = []

    for section in sections[1:]:
        title, _, content = section.partition("\n")
        title = title.strip()
        content = content.strip()
        if title in _EXCLUDED_SECTION_TITLES:
            continue
        if not title or not content:
            continue
        chunks.append(
            KnowledgeChunk(
                id=f"{path.stem}:{title}",
                title=title,
                content=content,
                source_path=path.as_posix(),
                region=metadata.get("region", ""),
                knowledge_type=metadata.get("knowledge_type", ""),
                review_status=metadata.get("review_status", ""),
                captured_at=metadata.get("captured_at", ""),
            )
        )

    return tuple(chunks)


def _split_front_matter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    closing = text.find("\n---\n", 4)
    if closing == -1:
        return {}, text

    metadata: dict[str, str] = {}
    for line in text[4:closing].splitlines():
        key, separator, value = line.partition(":")
        if separator:
            metadata[key.strip()] = value.strip().strip('"\'')
    return metadata, text[closing + 5 :]
