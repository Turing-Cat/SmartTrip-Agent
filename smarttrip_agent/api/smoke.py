from __future__ import annotations

import argparse
import os
from datetime import date

from smarttrip_agent.api.app import _providers_for_mode
from smarttrip_agent.config import load_dotenv
from smarttrip_agent.logging_config import configure_logging
from smarttrip_agent.models import TravelRequirement
from smarttrip_agent.providers import DeepSeekConfigurationError, DeepSeekGenerationError
from smarttrip_agent.rendering import render_cli_output
from smarttrip_agent.travel_data import AmapConfigurationError, AmapDataError
from smarttrip_agent.workflow import run_planning_workflow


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
        provider, travel_data_provider = _providers_for_mode("real")
        result = run_planning_workflow(
            TravelRequirement(
                destination=args.destination,
                days=args.days,
                travelers=args.travelers,
                budget=args.budget,
                preferences=(args.preferences,),
                pace=args.pace,
                start_date=args.start_date,
            ),
            provider=provider,
            travel_data_provider=travel_data_provider,
        )
    except (DeepSeekConfigurationError, AmapConfigurationError) as exc:
        parser.exit(2, f"真实服务配置错误: {exc}\n")
    except TimeoutError:
        parser.exit(2, "真实服务响应超时，请稍后重试。\n")
    except (DeepSeekGenerationError, AmapDataError) as exc:
        parser.exit(2, f"真实服务调用失败: {exc}\n")

    print(render_cli_output(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
