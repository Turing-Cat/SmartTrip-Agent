from __future__ import annotations


_REGION_ALIASES = {
    "新疆维吾尔自治区": "新疆",
    "西藏自治区": "西藏",
    "内蒙古自治区": "内蒙古",
    "广西壮族自治区": "广西",
    "宁夏回族自治区": "宁夏",
    "香港特别行政区": "香港",
    "澳门特别行政区": "澳门",
}


def normalize_region_key(region: str) -> str:
    value = "".join(region.split())
    if value in _REGION_ALIASES:
        return _REGION_ALIASES[value]
    if value.endswith(("省", "市")):
        return value[:-1]
    return value
