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

MAP_OVERVIEW_ACTIVITY_KINDS: tuple[str, ...] = (
    "历史文化",
    "文化体验",
    "城市地标",
    "城市体验",
    "山地",
    "山岳",
    "水域",
    "湖泊",
    "海滨",
    "自然风景",
    "自然体验",
)

MAP_OVERVIEW_LANDMARK_KEYWORDS: tuple[str, ...] = (
    "博物馆",
    "纪念馆",
    "展览馆",
    "遗址",
    "故居",
    "寺",
    "宫",
    "教堂",
    "公园",
    "景区",
    "基地",
    "动物园",
    "海洋馆",
    "湖",
    "山",
    "草原",
    "峡谷",
    "大桥",
)

MAP_OVERVIEW_EXCLUDED_KINDS: tuple[str, ...] = (
    "美食",
    "购物",
    "夜生活",
    "亲子",
    "亲子活动",
    "家庭活动",
)

MAP_OVERVIEW_EXCLUDED_KEYWORDS: tuple[str, ...] = (
    "小吃",
    "夜市",
    "美食街",
    "商圈",
    "购物",
    "餐厅",
    "酒吧",
)


def is_searchable_activity(activity: Activity) -> bool:
    if activity.kind in NON_POI_ACTIVITY_KINDS:
        return False
    return not is_non_poi_activity_name(activity.name)


def is_non_poi_activity_name(name: str) -> bool:
    return any(keyword in name for keyword in NON_POI_ACTIVITY_KEYWORDS)


def is_map_overview_activity(activity: Activity) -> bool:
    if not is_searchable_activity(activity):
        return False
    if activity.kind in MAP_OVERVIEW_EXCLUDED_KINDS:
        return False
    if any(keyword in activity.name for keyword in MAP_OVERVIEW_EXCLUDED_KEYWORDS):
        return False
    return activity.kind in MAP_OVERVIEW_ACTIVITY_KINDS or any(
        keyword in activity.name for keyword in MAP_OVERVIEW_LANDMARK_KEYWORDS
    )
