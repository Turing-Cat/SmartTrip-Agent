from __future__ import annotations

import argparse
import os
from datetime import date

from backend.runtime.config import load_dotenv
from backend.runtime.logging import configure_logging
from backend.domain.models import TravelRequirement
from backend.agent.rendering import render_cli_output
from backend.runtime.planning_run import (
    PlanningRunConfigurationError,
    PlanningRunProviderError,
    PlanningRunTimeoutError,
    options_for_mode,
    run_planning,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one explicit SmartTrip real-provider smoke test.")
    parser.add_argument("--destination", default="成都")
    parser.add_argument("--days", type=int, default=3)
    parser.add_argument("--travelers", type=int, default=2)
    parser.add_argument("--budget", type=int, default=5000)
    parser.add_argument("--preferences", default="美食和历史文化")
    parser.add_argument("--pace", choices=("轻松", "标准", "紧凑"), default="轻松")
    parser.add_argument("--start-date", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()

    if os.environ.get("SMARTTRIP_SKIP_DOTENV") != "1":
        load_dotenv()
    configure_logging()

    try:
        result = run_planning(
            TravelRequirement(
                destination=args.destination,
                days=args.days,
                travelers=args.travelers,
                budget=args.budget,
                preferences=(args.preferences,),
                pace=args.pace,
                start_date=args.start_date,
            ),
            options_for_mode("real"),
        )
    except PlanningRunConfigurationError as exc:
        parser.exit(2, f"真实服务配置错误: {exc}\n")
    except PlanningRunTimeoutError:
        parser.exit(2, "真实服务响应超时，请稍后重试。\n")
    except PlanningRunProviderError as exc:
        parser.exit(2, f"真实服务调用失败: {exc}\n")

    print(render_cli_output(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
