from __future__ import annotations

import argparse
from pathlib import Path

from smarttrip_agent.demo import chengdu_demo_requirement
from smarttrip_agent.providers import DeepSeekConfigurationError, DeepSeekPlanningProvider
from smarttrip_agent.rendering import render_cli_output, render_markdown
from smarttrip_agent.workflow import run_planning_workflow


def main() -> None:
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
    except DeepSeekConfigurationError as exc:
        parser.exit(2, f"配置错误: {exc}\n")

    result = run_planning_workflow(requirement, provider=provider)

    print(render_cli_output(result))
    if args.export:
        args.export.parent.mkdir(parents=True, exist_ok=True)
        args.export.write_text(render_markdown(result), encoding="utf-8")
        print(f"\n已导出 Markdown: {args.export}")


if __name__ == "__main__":
    main()
