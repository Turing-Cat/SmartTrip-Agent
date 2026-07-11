from __future__ import annotations

from dataclasses import replace
from datetime import date
import unittest

from smarttrip_agent.demo import chengdu_demo_requirement
from smarttrip_agent.requirements import validate_travel_date_range
from smarttrip_agent.workflow import run_planning_workflow


class DateAwareRequirementTests(unittest.TestCase):
    def test_inclusive_horizon_handles_month_transition(self) -> None:
        today = date(2026, 1, 30)

        validate_travel_date_range(
            start_date=date(2026, 2, 28),
            days=2,
            today=today,
        )

        with self.assertRaisesRegex(ValueError, "2026-03-01"):
            validate_travel_date_range(
                start_date=date(2026, 3, 1),
                days=2,
                today=today,
            )

        with self.assertRaisesRegex(ValueError, "不能早于今天"):
            validate_travel_date_range(
                start_date=date(2026, 1, 29),
                days=1,
                today=today,
            )

    def test_windows_constrain_boundary_days_and_days_receive_calendar_dates(self) -> None:
        requirement = replace(
            chengdu_demo_requirement(),
            arrival_window="下午",
            departure_window="上午",
        )

        result = run_planning_workflow(requirement)
        days = result.plan.current_segment.days

        self.assertEqual(days[0].calendar_date, date(2026, 7, 15))
        self.assertEqual(days[-1].calendar_date, date(2026, 7, 18))
        self.assertEqual(days[0].time_blocks[0].name, "下午")
        self.assertEqual(days[0].time_blocks[0].main_activity.name, "抵达并入住酒店")
        self.assertEqual(len(days[-1].time_blocks), 1)
        self.assertEqual(days[-1].time_blocks[0].main_activity.name, "整理行李并返程准备")
        boundary_check = next(check for check in result.check_summary if check.name == "首尾日时间")
        self.assertEqual(boundary_check.status, "passed")

    def test_missing_windows_keep_conservative_logistics_and_an_advisory(self) -> None:
        result = run_planning_workflow(chengdu_demo_requirement())
        days = result.plan.current_segment.days

        self.assertEqual(days[0].time_blocks[0].main_activity.name, "抵达并入住酒店")
        self.assertEqual(days[-1].time_blocks[-1].main_activity.name, "整理行李并返程准备")
        boundary_check = next(check for check in result.check_summary if check.name == "首尾日时间")
        self.assertEqual(boundary_check.status, "advisory")

    def test_demo_requirement_uses_a_fixed_date(self) -> None:
        self.assertEqual(chengdu_demo_requirement().start_date, date(2026, 7, 15))


if __name__ == "__main__":
    unittest.main()
