from __future__ import annotations

import argparse
from dataclasses import asdict
import json
import os

from backend.runtime.config import load_dotenv
from backend.runtime.logging import configure_logging
from backend.domain.models import PlaceReference
from backend.integrations.route_tool import AmapRouteIntelligenceTool
from backend.integrations.travel_data import AmapConfigurationError, AmapDataError, AmapTravelDataProvider


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one explicit Amap route-tool smoke test.")
    parser.add_argument("--origin", required=True)
    parser.add_argument("--destination", required=True)
    parser.add_argument("--context", default="成都")
    parser.add_argument("--mode", choices=("driving", "transit"), default="driving")
    args = parser.parse_args()

    if os.environ.get("SMARTTRIP_SKIP_DOTENV") != "1":
        load_dotenv()
    configure_logging()

    try:
        tool = AmapRouteIntelligenceTool(AmapTravelDataProvider.from_env())
        evidence = tool.route(
            PlaceReference(name=args.origin, context=args.context),
            PlaceReference(name=args.destination, context=args.context),
            args.mode,
        )
    except AmapConfigurationError as exc:
        parser.exit(2, f"真实路线服务配置错误: {exc}\n")
    except AmapDataError as exc:
        parser.exit(2, f"真实路线服务调用失败: {exc}\n")

    print(json.dumps(asdict(evidence), ensure_ascii=False, default=str, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
