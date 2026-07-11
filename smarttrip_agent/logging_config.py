from __future__ import annotations

import logging
import os
import sys
import json
from collections.abc import Mapping


_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s %(message)s"


def log_json(logger: logging.Logger, event: str, payload: Mapping[str, object]) -> None:
    """Emit an opt-in, server-side JSON snapshot for local debugging."""
    if os.environ.get("SMARTTRIP_LOG_PAYLOADS") != "1":
        return
    logger.info("%s %s", event, json.dumps(payload, ensure_ascii=False, default=str))


def configure_logging() -> None:
    """Configure SmartTrip console logs for CLI and FastAPI entry points."""
    level_name = os.environ.get("SMARTTRIP_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(
        level=level,
        format=_LOG_FORMAT,
    )
    project_logger = logging.getLogger("smarttrip_agent")
    project_logger.setLevel(level)
    project_logger.propagate = False

    has_console_handler = any(
        isinstance(handler, logging.StreamHandler)
        and not isinstance(handler, logging.NullHandler)
        for handler in project_logger.handlers
    )
    if not has_console_handler:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter(_LOG_FORMAT))
        project_logger.addHandler(handler)


def configure_uvicorn_logging() -> None:
    """Configure a console root logger without coupling to Uvicorn internals."""
    if not any("uvicorn" in argument for argument in sys.argv):
        return
    level_name = os.environ.get("SMARTTRIP_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    logging.basicConfig(level=level, format=_LOG_FORMAT)
    project_logger = logging.getLogger("smarttrip_agent")
    project_logger.setLevel(level)
    project_logger.propagate = True
