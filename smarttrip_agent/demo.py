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


def shanghai_demo_requirement() -> TravelRequirement:
    return TravelRequirement(
        destination="上海",
        days=3,
        travelers=1,
        budget=3000,
        preferences=("历史文化", "本地体验"),
        pace="标准",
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
