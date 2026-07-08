from __future__ import annotations


_PREFERENCE_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("美食", ("美食", "吃", "小吃", "火锅", "餐厅", "川菜")),
    ("历史文化", ("历史", "文化", "博物馆", "遗址", "古迹", "三国")),
    ("自然风景", ("自然", "风景", "山", "湖", "公园", "户外")),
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
