from __future__ import annotations

from smarttrip_agent.models import Activity


NON_POI_ACTIVITY_KINDS: tuple[str, ...] = (
    "交通住宿",
)

NON_POI_ACTIVITY_KEYWORDS: tuple[str, ...] = (
    "抵达",
    "到达",
    "返程",
    "返回",
    "离开",
    "入住",
    "退房",
    "酒店休息",
    "酒店",
    "休息",
    "整理行李",
    "准备返程",
    "自由活动",
    "机场",
    "车站",
    "火车",
    "飞机",
    "乘车",
    "驱车",
)


def is_searchable_activity(activity: Activity) -> bool:
    if activity.kind in NON_POI_ACTIVITY_KINDS:
        return False
    return not is_non_poi_activity_name(activity.name)


def is_non_poi_activity_name(name: str) -> bool:
    return any(keyword in name for keyword in NON_POI_ACTIVITY_KEYWORDS)
