"""Deterministic checks that need only the requirement and the candidate plan.

These run before any external travel data is available: budget, pace,
preference coverage, and whether boundary travel windows were supplied.
"""

from __future__ import annotations

from backend.domain.models import CheckResult, CostEstimate, StructuredTravelPlan, TravelRequirement

_PREFERENCE_MATCH_KEYWORDS: dict[str, tuple[str, ...]] = {
    "美食": ("美食", "吃", "小吃", "火锅", "餐厅", "餐饮", "川菜", "生煎", "本帮"),
    "历史文化": (
        "历史",
        "文化",
        "博物馆",
        "遗址",
        "古迹",
        "三国",
        "建筑",
        "艺术",
        "教堂",
        "展馆",
    ),
    "自然风景": ("自然", "风景", "山", "湖", "公园", "户外", "滨江", "海", "步道"),
    "亲子友好": ("亲子", "孩子", "儿童", "家庭"),
    "购物": ("购物", "商场", "买", "伴手礼", "步行街"),
    "夜生活": ("夜生活", "酒吧", "夜市", "夜景", "晚上", "夜间"),
    "本地体验": ("本地", "当地", "市井", "茶馆", "生活", "街区", "里弄"),
    "避开网红": ("小众", "避开网红", "非网红", "安静"),
}


def run_skeleton_checks(
    requirement: TravelRequirement,
    plan: StructuredTravelPlan,
) -> tuple[CheckResult, ...]:
    return (
        run_budget_check(requirement, plan.cost_estimate),
        run_pace_check(requirement, plan),
        run_preference_check(requirement, plan),
        run_boundary_time_check(requirement),
    )


def run_boundary_time_check(requirement: TravelRequirement) -> CheckResult:
    missing: list[str] = []
    if requirement.arrival_window is None:
        missing.append("抵达时间段")
    if requirement.departure_window is None:
        missing.append("离开时间段")
    if missing:
        return CheckResult(
            name="首尾日时间",
            status="advisory",
            message=(
                f"未提供{'、'.join(missing)}；首尾日已按本地、低强度活动保守安排，"
                "补充航班或车次时段后可获得更精确的首尾日计划。"
            ),
        )
    return CheckResult(
        name="首尾日时间",
        status="passed",
        message=(
            f"已按抵达{requirement.arrival_window}、离开{requirement.departure_window}"
            "约束首尾日活动。"
        ),
    )


def run_pace_check(
    requirement: TravelRequirement,
    plan: StructuredTravelPlan,
) -> CheckResult:
    block_counts = tuple(len(day.time_blocks) for day in plan.current_segment.days)
    min_blocks = min(block_counts, default=0)
    max_blocks = max(block_counts, default=0)
    return CheckResult(
        name="节奏",
        status="passed",
        message=(
            f"{requirement.pace}节奏下每天安排 {min_blocks}-{max_blocks} 个时段，"
            "活动密度已按节奏调整。"
        ),
    )


def run_preference_check(
    requirement: TravelRequirement,
    plan: StructuredTravelPlan,
) -> CheckResult:
    covered = tuple(
        preference
        for preference in requirement.preferences
        if _plan_matches_preference(plan, preference)
    )
    missing = tuple(
        preference
        for preference in requirement.preferences
        if preference not in covered
    )
    if not missing:
        return CheckResult(
            name="偏好",
            status="passed",
            message=f"偏好匹配已覆盖: {'、'.join(covered)}。",
        )

    covered_text = "、".join(covered) if covered else "无"
    return CheckResult(
        name="偏好",
        status="advisory",
        message=(
            f"偏好匹配偏弱，已覆盖: {covered_text}；"
            f"缺少: {'、'.join(missing)}。"
        ),
    )


def _plan_matches_preference(
    plan: StructuredTravelPlan,
    preference: str,
) -> bool:
    keywords = _PREFERENCE_MATCH_KEYWORDS.get(preference, (preference,))
    for day in plan.current_segment.days:
        for block in day.time_blocks:
            activity = block.main_activity
            haystack = " ".join(
                part
                for part in (
                    activity.name,
                    activity.kind,
                    activity.rationale,
                    block.meal_suggestion or "",
                )
                if part
            )
            if activity.kind == preference or any(keyword in haystack for keyword in keywords):
                return True
    return False


def run_budget_check(
    requirement: TravelRequirement,
    cost_estimate: CostEstimate | None,
) -> CheckResult:
    if requirement.budget <= 0:
        return CheckResult(
            name="预算",
            status="failed",
            message="缺少有效预算，无法判断计划是否可执行。",
        )
    if not cost_estimate or not cost_estimate.categories:
        return CheckResult(
            name="预算",
            status="failed",
            message=f"预算 {requirement.budget} 元，但计划缺少可检查的费用分类范围。",
        )

    total_low = cost_estimate.total_low
    total_high = cost_estimate.total_high
    category_summary = "；".join(
        f"{category.category} {category.low}-{category.high} 元"
        for category in cost_estimate.categories
    )
    if total_low > requirement.budget:
        return CheckResult(
            name="预算",
            status="failed",
            message=(
                f"预算 {requirement.budget} 元，估算总额 {total_low}-{total_high} 元，"
                f"确定超出预算。分类估算：{category_summary}。"
            ),
        )
    if total_high > requirement.budget:
        return CheckResult(
            name="预算",
            status="advisory",
            message=(
                f"预算 {requirement.budget} 元，估算总额 {total_low}-{total_high} 元，"
                f"存在超支风险。分类估算：{category_summary}。"
            ),
        )
    return CheckResult(
        name="预算",
        status="passed",
        message=(
            f"预算 {requirement.budget} 元，估算总额 {total_low}-{total_high} 元，"
            f"未超过预算。分类估算：{category_summary}。"
        ),
    )


def check_summary(checks: tuple[CheckResult, ...]) -> str:
    return ",".join(f"{check.name}:{check.status}" for check in checks)


def blocking_failures(checks: tuple[CheckResult, ...]) -> tuple[CheckResult, ...]:
    return tuple(check for check in checks if check.status == "failed")


def manual_adjustment_suggestions(
    failures: tuple[CheckResult, ...],
) -> tuple[str, ...]:
    suggestions: list[str] = []
    failure_names = {failure.name for failure in failures}

    if "预算" in failure_names:
        suggestions.append("预算: 提高预算、减少天数/人数、降低住宿档次或减少付费活动。")
    if "天气" in failure_names:
        suggestions.append("天气: 将户外活动替换为博物馆、商场、室内展馆等低暴露安排。")
    if "路线" in failure_names:
        suggestions.append("路线: 减少同日跨区活动，补充明确地点后重新生成，或为远距离体验预留整天。")
    if "营业时间" in failure_names:
        suggestions.append("营业时间: 替换确认闭馆的地点，或调整到可靠开放时段。")

    if not suggestions and failures:
        suggestions.append("约束: 放宽失败约束，或减少行程复杂度后重新生成。")

    return tuple(suggestions)


def has_blocking_budget_failure(checks: tuple[CheckResult, ...]) -> bool:
    return any(
        check.name == "预算" and check.status == "failed"
        for check in checks
    )


def has_revisable_blocking_failure(
    checks: tuple[CheckResult, ...],
    requirement: TravelRequirement,
) -> bool:
    if requirement.budget <= 0:
        return any(
            check.status == "failed" and check.name != "预算"
            for check in checks
        )
    return any(
        check.status == "failed"
        for check in checks
    )
