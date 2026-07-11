from __future__ import annotations

import argparse
import os
from datetime import date
from pathlib import Path

from smarttrip_agent.config import load_dotenv
from smarttrip_agent.logging_config import configure_logging
from smarttrip_agent.demo import (
    chengdu_demo_requirement,
    difficult_demo_requirement,
    shanghai_demo_requirement,
)
from smarttrip_agent.models import TravelRequirement
from smarttrip_agent.providers import (
    DemoPlanningProviderError,
    DeepSeekConfigurationError,
    DeepSeekGenerationError,
    DeepSeekPlanningProvider,
)
from smarttrip_agent.preferences import normalize_preference_tags
from smarttrip_agent.rendering import render_cli_output, render_markdown
from smarttrip_agent.requirements import collect_travel_requirement
from smarttrip_agent.travel_data import (
    AmapConfigurationError,
    AmapDataError,
    AmapTravelDataProvider,
)
from smarttrip_agent.workflow import run_planning_workflow


def main() -> None:
    if os.environ.get("SMARTTRIP_SKIP_DOTENV") != "1":
        load_dotenv(Path(".env"))
    configure_logging()

    parser = argparse.ArgumentParser(description="SmartTrip Agent CLI demo")
    parser.add_argument(
        "--demo",
        choices=("chengdu", "shanghai", "difficult", "none"),
        default="chengdu",
        help="Run a built-in demo scenario.",
    )
    parser.add_argument("--destination", help="Trip destination city.")
    parser.add_argument("--days", type=int, help="Trip length in days.")
    parser.add_argument("--travelers", type=int, help="Traveler count.")
    parser.add_argument("--budget", type=int, help="Total trip budget in RMB.")
    parser.add_argument("--preferences", help="Free-text travel preferences.")
    parser.add_argument(
        "--start-date",
        type=date.fromisoformat,
        help="Date of the first activity day (YYYY-MM-DD).",
    )
    parser.add_argument(
        "--arrival-window",
        choices=("上午", "下午", "晚上"),
        help="Optional arrival availability window on Day 1.",
    )
    parser.add_argument(
        "--departure-window",
        choices=("上午", "下午", "晚上"),
        help="Optional departure availability window on the final day.",
    )
    parser.add_argument(
        "--pace",
        choices=("轻松", "标准", "紧凑", "relaxed", "standard", "compact"),
        help="Travel pace.",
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

    try:
        if args.demo == "chengdu":
            requirement = chengdu_demo_requirement()
        elif args.demo == "shanghai":
            requirement = shanghai_demo_requirement()
        elif args.demo == "difficult":
            requirement = difficult_demo_requirement()
        else:
            requirement = collect_travel_requirement(
                destination=args.destination,
                days=args.days,
                travelers=args.travelers,
                budget=args.budget,
                preferences=(args.preferences,) if args.preferences else None,
                pace=args.pace,
                start_date=args.start_date,
                arrival_window=args.arrival_window,
                departure_window=args.departure_window,
            )
            if not _confirm_requirement(requirement):
                print("已取消生成。")
                return
    except EOFError:
        parser.exit(2, "输入错误: 缺少用于补齐旅行需求的交互输入。\n")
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
    except (DeepSeekGenerationError, AmapDataError, DemoPlanningProviderError) as exc:
        parser.exit(2, f"生成错误: {exc}\n")

    print(render_cli_output(result))
    if args.export:
        args.export.parent.mkdir(parents=True, exist_ok=True)
        args.export.write_text(render_markdown(result), encoding="utf-8")
        print(f"\n已导出 Markdown: {args.export}")


def _confirm_requirement(
    requirement: TravelRequirement,
    input_fn=input,
    output_fn=print,
) -> bool:
    normalized_preferences = normalize_preference_tags(requirement.preferences)
    output_fn("")
    output_fn("请确认旅行需求")
    output_fn(f"- 目的地: {requirement.destination}")
    output_fn(f"- 天数: {requirement.days}")
    output_fn(f"- 行程第 1 天: {requirement.start_date.isoformat()}")
    output_fn(f"- 抵达时间段: {requirement.arrival_window or '未提供（首日按保守安排）'}")
    output_fn(f"- 离开时间段: {requirement.departure_window or '未提供（末日按保守安排）'}")
    output_fn(f"- 人数: {requirement.travelers}")
    output_fn(f"- 预算: {requirement.budget} 元")
    output_fn(f"- 偏好原文: {'、'.join(requirement.preferences)}")
    output_fn(f"- 偏好初步识别: {'、'.join(normalized_preferences)}")
    output_fn(f"- 节奏: {requirement.pace}")
    output_fn("")

    while True:
        answer = input_fn("确认生成吗？(y/n) ").strip().lower()
        if answer in {"y", "yes", "是", "确认", "好"}:
            return True
        if answer in {"n", "no", "否", "不", "取消"}:
            return False
        output_fn("请输入 y 或 n。")


if __name__ == "__main__":
    main()
