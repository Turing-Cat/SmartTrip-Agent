from __future__ import annotations

from smarttrip_agent.models import TravelRequirement


def chengdu_demo_requirement() -> TravelRequirement:
    return TravelRequirement(
        destination="成都",
        days=4,
        travelers=2,
        budget=6000,
        preferences=("美食", "历史文化"),
        pace="轻松",
    )


def difficult_demo_requirement() -> TravelRequirement:
    return TravelRequirement(
        destination="成都",
        days=4,
        travelers=2,
        budget=500,
        preferences=("美食", "历史文化"),
        pace="轻松",
    )
