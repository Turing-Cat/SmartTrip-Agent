from __future__ import annotations

from typing import Protocol

from smarttrip_agent.models import (
    Activity,
    StructuredTravelPlan,
    TimeBlock,
    TravelDay,
    TravelRequirement,
)


class PlanningProvider(Protocol):
    def create_plan(self, requirement: TravelRequirement) -> StructuredTravelPlan:
        """Create a structured travel plan for downstream checks."""


class DemoPlanningProvider:
    def create_plan(self, requirement: TravelRequirement) -> StructuredTravelPlan:
        if requirement.destination != "成都":
            raise ValueError("The skeleton currently supports only the Chengdu demo scenario.")

        days = (
            TravelDay(
                number=1,
                theme="城市初识与川菜体验",
                time_blocks=(
                    TimeBlock(
                        name="上午",
                        main_activity=Activity(
                            name="宽窄巷子",
                            kind="历史文化",
                            rationale="用轻松步行了解成都老街区，符合历史文化偏好和轻松节奏。",
                        ),
                        meal_suggestion="在附近尝试担担面或钟水饺。",
                    ),
                    TimeBlock(
                        name="下午",
                        main_activity=Activity(
                            name="人民公园",
                            kind="本地体验",
                            rationale="茶馆和公园生活能展示成都本地体验，活动强度较低。",
                        ),
                        meal_suggestion="鹤鸣茶社盖碗茶。",
                    ),
                    TimeBlock(
                        name="晚上",
                        main_activity=Activity(
                            name="奎星楼街",
                            kind="美食",
                            rationale="集中安排成都小吃，呼应美食偏好。",
                        ),
                        meal_suggestion="串串、冒菜或甜水面。",
                    ),
                ),
            ),
            TravelDay(
                number=2,
                theme="三国文化与老成都街区",
                time_blocks=(
                    TimeBlock(
                        name="上午",
                        main_activity=Activity(
                            name="武侯祠",
                            kind="历史文化",
                            rationale="三国文化主题清晰，适合历史文化偏好。",
                        ),
                        meal_suggestion=None,
                    ),
                    TimeBlock(
                        name="下午",
                        main_activity=Activity(
                            name="锦里",
                            kind="历史文化",
                            rationale="与武侯祠相邻，减少移动并延续老街体验。",
                        ),
                        meal_suggestion="锦里小吃作为补充体验。",
                    ),
                    TimeBlock(
                        name="晚上",
                        main_activity=Activity(
                            name="玉林路",
                            kind="美食",
                            rationale="以轻松晚餐结束一天，避免安排过满。",
                        ),
                        meal_suggestion="火锅或社区小馆。",
                    ),
                ),
            ),
            TravelDay(
                number=3,
                theme="古蜀文明与城市散步",
                time_blocks=(
                    TimeBlock(
                        name="上午",
                        main_activity=Activity(
                            name="金沙遗址博物馆",
                            kind="历史文化",
                            rationale="补充古蜀文明内容，让历史主题更完整。",
                        ),
                        meal_suggestion=None,
                    ),
                    TimeBlock(
                        name="下午",
                        main_activity=Activity(
                            name="杜甫草堂",
                            kind="历史文化",
                            rationale="诗歌文化和园林散步兼具，符合轻松节奏。",
                        ),
                        meal_suggestion="附近茶点或简餐。",
                    ),
                    TimeBlock(
                        name="晚上",
                        main_activity=Activity(
                            name="建设路小吃街",
                            kind="美食",
                            rationale="用晚间美食补足成都特色体验。",
                        ),
                        meal_suggestion="烤苕皮、冰粉、钵钵鸡。",
                    ),
                ),
            ),
            TravelDay(
                number=4,
                theme="收尾与弹性体验",
                time_blocks=(
                    TimeBlock(
                        name="上午",
                        main_activity=Activity(
                            name="成都博物馆",
                            kind="历史文化",
                            rationale="室内安排稳定，适合旅程尾声低强度参观。",
                        ),
                        meal_suggestion=None,
                    ),
                    TimeBlock(
                        name="下午",
                        main_activity=Activity(
                            name="太古里周边散步",
                            kind="本地体验",
                            rationale="安排轻量城市散步和伴手礼时间，留出弹性。",
                        ),
                        meal_suggestion="咖啡或川式甜品。",
                    ),
                    TimeBlock(
                        name="晚上",
                        main_activity=Activity(
                            name="返程前自由晚餐",
                            kind="美食",
                            rationale="保留自由选择空间，符合轻松节奏。",
                        ),
                        meal_suggestion="选择住处附近餐厅，降低返程压力。",
                    ),
                ),
            ),
        )

        return StructuredTravelPlan(
            destination=requirement.destination,
            days=days,
            lodging_area="春熙路/太古里或宽窄巷子周边",
            budget_estimate="约 5200-5900 元",
        )
