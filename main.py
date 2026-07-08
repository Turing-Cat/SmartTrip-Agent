from __future__ import annotations

import argparse
import os
from pathlib import Path

from smarttrip_agent.demo import chengdu_demo_requirement
from smarttrip_agent.providers import (
    DeepSeekConfigurationError,
    DeepSeekGenerationError,
    DeepSeekPlanningProvider,
)
from smarttrip_agent.rendering import render_cli_output, render_markdown
from smarttrip_agent.travel_data import (
    AmapConfigurationError,
    AmapDataError,
    AmapTravelDataProvider,
)
from smarttrip_agent.workflow import run_planning_workflow


def main() -> None:
    if os.environ.get("SMARTTRIP_SKIP_DOTENV") != "1":
        _load_dotenv(Path(".env"))

    parser = argparse.ArgumentParser(description="SmartTrip Agent CLI demo")
    parser.add_argument(
        "--demo",
        choices=("chengdu",),
        default="chengdu",
        help="Run a built-in demo scenario.",
    )
    parser.add_argument(
        "--provider",
        choices=("demo", "deepseek"),
        default="demo",
        help="Generation provider to use.",
    )
    parser.add_argument(
        "--travel-data",
        choices=("none", "amap"),
        default="none",
        help="External travel data provider to use.",
    )
    parser.add_argument(
        "--export",
        type=Path,
        help="Write the final travel plan and check summary to a Markdown file.",
    )
    args = parser.parse_args()

    requirement = chengdu_demo_requirement()
    try:
        provider = (
            DeepSeekPlanningProvider.from_env()
            if args.provider == "deepseek"
            else None
        )
        travel_data_provider = (
            AmapTravelDataProvider.from_env()
            if args.travel_data == "amap"
            else None
        )
    except (DeepSeekConfigurationError, AmapConfigurationError) as exc:
        parser.exit(2, f"配置错误: {exc}\n")

    try:
        result = run_planning_workflow(
            requirement,
            provider=provider,
            travel_data_provider=travel_data_provider,
        )
    except (DeepSeekGenerationError, AmapDataError) as exc:
        parser.exit(2, f"生成错误: {exc}\n")

    print(render_cli_output(result))
    if args.export:
        args.export.parent.mkdir(parents=True, exist_ok=True)
        args.export.write_text(render_markdown(result), encoding="utf-8")
        print(f"\n已导出 Markdown: {args.export}")


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key and key not in os.environ:
            os.environ[key] = value


if __name__ == "__main__":
    main()
