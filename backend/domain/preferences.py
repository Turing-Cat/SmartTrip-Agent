from __future__ import annotations


SUPPORTED_PREFERENCE_TAGS: tuple[str, ...] = (
    "美食",
    "历史文化",
    "自然风景",
    "亲子友好",
    "购物",
    "夜生活",
    "本地体验",
    "避开网红",
)

_PREFERENCE_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("美食", ("美食", "吃", "小吃", "火锅", "餐厅", "川菜")),
    ("历史文化", ("历史", "文化", "博物馆", "遗址", "古迹", "三国")),
    (
        "自然风景",
        (
            "自然",
            "风景",
            "美景",
            "景色",
            "沿途",
            "路途",
            "山",
            "湖",
            "公园",
            "户外",
            "雪山",
            "高原风光",
        ),
    ),
    ("亲子友好", ("亲子", "孩子", "儿童", "家庭")),
    ("购物", ("购物", "商场", "买", "伴手礼")),
    ("夜生活", ("夜生活", "酒吧", "夜市", "晚上")),
    ("本地体验", ("本地", "当地", "市井", "茶馆", "生活")),
    ("避开网红", ("避开网红", "别太网红", "不网红", "小众")),
)


def normalize_preference_tags(preferences: tuple[str, ...]) -> tuple[str, ...]:
    tags: list[str] = []
    combined = " ".join(preferences)

    for tag, keywords in _PREFERENCE_KEYWORDS:
        if tag in preferences or any(keyword in combined for keyword in keywords):
            tags.append(tag)

    return tuple(tags or preferences)


def supported_preference_tags_text() -> str:
    return "、".join(SUPPORTED_PREFERENCE_TAGS)


def validate_preference_tags(
    tags: tuple[str, ...],
    fallback_preferences: tuple[str, ...],
) -> tuple[str, ...]:
    valid_tags: list[str] = []
    for tag in tags:
        stripped = tag.strip()
        if stripped in SUPPORTED_PREFERENCE_TAGS and stripped not in valid_tags:
            valid_tags.append(stripped)

    return tuple(valid_tags) or normalize_preference_tags(fallback_preferences)
