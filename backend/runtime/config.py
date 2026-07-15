from __future__ import annotations

import os
from collections.abc import MutableMapping
from pathlib import Path


def load_dotenv(
    path: Path = Path(".env"),
    environment: MutableMapping[str, str] | None = None,
) -> None:
    """Load project-local settings without overwriting explicit environment values."""
    if not path.exists():
        return

    values = environment if environment is not None else os.environ
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key and key not in values:
            values[key] = value
