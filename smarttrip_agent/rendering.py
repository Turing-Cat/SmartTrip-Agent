from __future__ import annotations

from smarttrip_agent.models import WorkflowResult


def render_cli_output(result: WorkflowResult) -> str:
    lines = [
        f"智慧旅行计划：{result.plan.destination} {result.requirement.days} 日",
        f"人数: {result.requirement.travelers} 人",
        f"预算: {result.requirement.budget} 元",
        f"偏好: {'、'.join(result.requirement.preferences)}",
        f"节奏: {result.requirement.pace}",
        "",
        "费用估算",
    ]
    lines.extend(_render_cost_lines(result))
    lines.extend([
        "",
        "行程安排",
    ])
    lines.extend(_render_plan_lines(result))
    lines.extend(["", "检查摘要"])
    lines.extend(_render_check_lines(result))
    lines.append(f"最终状态: {result.status}")
    return "\n".join(lines)


def render_markdown(result: WorkflowResult) -> str:
    lines = [
        f"# {result.plan.destination} {result.requirement.days} 日智慧旅行计划",
        "",
        f"- 人数: {result.requirement.travelers} 人",
        f"- 预算: {result.requirement.budget} 元",
        f"- 偏好: {'、'.join(result.requirement.preferences)}",
        f"- 节奏: {result.requirement.pace}",
        f"- 住宿区域建议: {result.plan.lodging_area}",
        f"- 费用估算: {result.plan.budget_estimate}",
        "",
        "## 费用估算",
    ]
    lines.extend(_render_cost_lines(result))
    lines.extend([
        "",
        "## 行程安排",
    ])
    lines.extend(_render_plan_lines(result))
    lines.extend(["", "## 检查摘要"])
    lines.extend(_render_check_lines(result))
    lines.extend(["", f"最终状态: {result.status}", ""])
    return "\n".join(lines)


def _render_plan_lines(result: WorkflowResult) -> list[str]:
    lines: list[str] = []
    for day in result.plan.days:
        lines.append("")
        lines.append(f"第 {day.number} 天：{day.theme}")
        for block in day.time_blocks:
            lines.append(f"- {block.name}: {block.main_activity.name}")
            lines.append(f"  理由: {block.main_activity.rationale}")
            if block.meal_suggestion:
                lines.append(f"  用餐建议: {block.meal_suggestion}")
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
