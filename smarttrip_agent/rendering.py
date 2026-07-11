from __future__ import annotations

from smarttrip_agent.models import WorkflowResult


def render_cli_output(result: WorkflowResult) -> str:
    lines = [
        _cli_title(result),
        f"人数: {result.requirement.travelers} 人",
        f"预算: {result.requirement.budget} 元",
        f"偏好: {'、'.join(result.requirement.preferences)}",
        f"节奏: {result.requirement.pace}",
        f"行程第 1 天: {result.requirement.start_date.isoformat()}",
    ]
    lines.extend(_render_failure_notice(result))
    lines.extend(["", "费用估算"])
    lines.extend(_render_cost_lines(result))
    lines.extend([
        "",
        _plan_section_title(result),
    ])
    lines.extend(_render_plan_lines(result))
    lines.extend(_render_manual_adjustment_lines(result))
    lines.extend(["", "检查摘要"])
    lines.extend(_render_check_lines(result))
    lines.append(f"最终状态: {result.status}")
    return "\n".join(lines)


def render_markdown(result: WorkflowResult) -> str:
    segment = result.plan.current_segment
    lines = [
        f"# {_markdown_title(result)}",
        "",
        f"- 人数: {result.requirement.travelers} 人",
        f"- 预算: {result.requirement.budget} 元",
        f"- 偏好: {'、'.join(result.requirement.preferences)}",
        f"- 节奏: {result.requirement.pace}",
        f"- 行程第 1 天: {result.requirement.start_date.isoformat()}",
        f"- 住宿区域建议: {segment.lodging_base}",
        f"- 费用估算: {result.plan.budget_estimate}",
    ]
    lines.extend(_render_failure_notice(result))
    lines.extend(["", "## 费用估算"])
    lines.extend(_render_cost_lines(result))
    lines.extend([
        "",
        f"## {_plan_section_title(result)}",
    ])
    lines.extend(_render_plan_lines(result))
    lines.extend(_render_manual_adjustment_lines(result))
    lines.extend(["", "## 检查摘要"])
    lines.extend(_render_check_lines(result))
    lines.extend(["", f"最终状态: {result.status}", ""])
    return "\n".join(lines)


def _cli_title(result: WorkflowResult) -> str:
    anchor = result.plan.current_segment.travel_anchor
    if result.risky_candidate:
        return f"规划未通过：{anchor} {result.requirement.days} 日风险候选计划"
    return f"智慧旅行计划：{anchor} {result.requirement.days} 日"


def _markdown_title(result: WorkflowResult) -> str:
    anchor = result.plan.current_segment.travel_anchor
    if result.risky_candidate:
        return f"{anchor} {result.requirement.days} 日规划未通过"
    return f"{anchor} {result.requirement.days} 日智慧旅行计划"


def _plan_section_title(result: WorkflowResult) -> str:
    if result.risky_candidate:
        return "行程安排（风险候选计划）"
    return "行程安排"


def _render_failure_notice(result: WorkflowResult) -> list[str]:
    if not result.risky_candidate:
        return []
    return [
        "",
        "风险提示: 以下候选计划未通过必需检查，请不要当作已确认行程。",
    ]


def _render_plan_lines(result: WorkflowResult) -> list[str]:
    lines: list[str] = []
    for day in result.plan.current_segment.days:
        lines.append("")
        date_text = f"（{day.calendar_date.isoformat()}）" if day.calendar_date else ""
        lines.append(f"第 {day.number} 天{date_text}：{day.theme}")
        for block in day.time_blocks:
            lines.append(f"- {block.name}: {block.main_activity.name}")
            lines.append(f"  理由: {block.main_activity.rationale}")
            if block.meal_suggestion:
                lines.append(f"  用餐建议: {block.meal_suggestion}")
    return lines


def _render_manual_adjustment_lines(result: WorkflowResult) -> list[str]:
    if not result.manual_adjustment_suggestions:
        return []
    lines = ["", "人工调整建议"]
    lines.extend(
        f"- {suggestion}"
        for suggestion in result.manual_adjustment_suggestions
    )
    return lines


def _render_cost_lines(result: WorkflowResult) -> list[str]:
    estimate = result.plan.cost_estimate
    if not estimate:
        return [result.plan.budget_estimate]

    lines = [f"总计: {estimate.total_low}-{estimate.total_high} 元"]
    lines.extend(
        f"- {category.category}: {category.low}-{category.high} 元"
        for category in estimate.categories
    )
    return lines


def _render_check_lines(result: WorkflowResult) -> list[str]:
    return [
        f"- {check.name}: {check.status}，{check.message}"
        for check in result.check_summary
    ]
