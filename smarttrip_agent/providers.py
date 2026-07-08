from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Protocol

from smarttrip_agent.models import (
    Activity,
    StructuredTravelPlan,
    TimeBlock,
    TravelDay,
    TravelRequirement,
)


class DeepSeekConfigurationError(RuntimeError):
    pass


class DeepSeekGenerationError(RuntimeError):
    pass


HttpPost = Callable[[str, dict[str, str], dict[str, object]], dict[str, object]]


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


class DeepSeekPlanningProvider:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.deepseek.com",
        model: str = "deepseek-v4-pro",
        http_post: HttpPost | None = None,
    ) -> None:
        if not api_key:
            raise DeepSeekConfigurationError(
                "Missing DEEPSEEK_API_KEY. Set it to call DeepSeek, or use --provider demo."
            )
        if not base_url:
            raise DeepSeekConfigurationError("DEEPSEEK_BASE_URL cannot be empty.")
        if not model:
            raise DeepSeekConfigurationError("DEEPSEEK_MODEL cannot be empty.")

        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._http_post = http_post or _urllib_json_post

    @classmethod
    def from_env(cls, env: dict[str, str] | None = None) -> "DeepSeekPlanningProvider":
        values = env if env is not None else os.environ
        return cls(
            api_key=values.get("DEEPSEEK_API_KEY", ""),
            base_url=values.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
            model=values.get("DEEPSEEK_MODEL", "deepseek-v4-pro"),
        )

    def create_plan(self, requirement: TravelRequirement) -> StructuredTravelPlan:
        payload = {
            "model": self._model,
            "messages": _build_messages(requirement),
            "response_format": {"type": "json_object"},
            "max_tokens": 4000,
            "stream": False,
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }

        response = self._http_post(
            f"{self._base_url}/chat/completions",
            headers,
            payload,
        )
        content = _extract_message_content(response)
        try:
            plan_data = json.loads(content)
        except json.JSONDecodeError as exc:
            raise DeepSeekGenerationError("DeepSeek returned non-JSON plan content.") from exc

        return _structured_plan_from_dict(plan_data)


def _build_messages(requirement: TravelRequirement) -> list[dict[str, str]]:
    return [
        {
            "role": "system",
            "content": (
                "你是智慧旅行计划 Agent。必须只输出 json，不要输出 Markdown。"
                "JSON 结构必须包含 destination、lodging_area、budget_estimate、days。"
                "days 每项包含 number、theme、time_blocks。"
                "time_blocks 必须包含上午、下午、晚上，每项包含 name、main_activity、可选 meal_suggestion。"
                "main_activity 包含 name、kind、rationale。"
                "示例 json: {"
                '"destination":"成都","lodging_area":"春熙路周边",'
                '"budget_estimate":"约 5200-5900 元",'
                '"days":[{"number":1,"theme":"美食与历史",'
                '"time_blocks":[{"name":"上午","main_activity":{'
                '"name":"宽窄巷子","kind":"历史文化","rationale":"适合了解城市文化。"}}]}]}'
            ),
        },
        {
            "role": "user",
            "content": (
                f"请为{requirement.travelers}人生成{requirement.destination}"
                f"{requirement.days}日旅行计划。预算{requirement.budget}元，"
                f"偏好：{'、'.join(requirement.preferences)}，节奏：{requirement.pace}。"
                "只输出符合要求的 json。"
            ),
        },
    ]


def _extract_message_content(response: object) -> str:
    if not isinstance(response, dict):
        raise DeepSeekGenerationError("DeepSeek response was not a JSON object.")
    try:
        content = response["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise DeepSeekGenerationError("DeepSeek response did not contain message content.") from exc
    if not isinstance(content, str) or not content.strip():
        raise DeepSeekGenerationError("DeepSeek returned empty plan content.")
    return content


def _structured_plan_from_dict(plan_data: object) -> StructuredTravelPlan:
    if not isinstance(plan_data, dict):
        raise DeepSeekGenerationError("DeepSeek plan JSON must be an object.")

    try:
        days = tuple(_travel_day_from_dict(day) for day in plan_data["days"])
        return StructuredTravelPlan(
            destination=str(plan_data["destination"]),
            lodging_area=str(plan_data["lodging_area"]),
            budget_estimate=str(plan_data["budget_estimate"]),
            days=days,
        )
    except (KeyError, TypeError) as exc:
        raise DeepSeekGenerationError("DeepSeek plan JSON is missing required fields.") from exc


def _travel_day_from_dict(day_data: object) -> TravelDay:
    if not isinstance(day_data, dict):
        raise DeepSeekGenerationError("Each day in DeepSeek plan JSON must be an object.")
    try:
        return TravelDay(
            number=int(day_data["number"]),
            theme=str(day_data["theme"]),
            time_blocks=tuple(
                _time_block_from_dict(block)
                for block in day_data["time_blocks"]
            ),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise DeepSeekGenerationError("DeepSeek day JSON is missing required fields.") from exc


def _time_block_from_dict(block_data: object) -> TimeBlock:
    if not isinstance(block_data, dict):
        raise DeepSeekGenerationError("Each time block in DeepSeek plan JSON must be an object.")
    try:
        activity_data = block_data["main_activity"]
        if not isinstance(activity_data, dict):
            raise DeepSeekGenerationError("main_activity in DeepSeek plan JSON must be an object.")

        return TimeBlock(
            name=str(block_data["name"]),
            main_activity=Activity(
                name=str(activity_data["name"]),
                kind=str(activity_data["kind"]),
                rationale=str(activity_data["rationale"]),
            ),
            meal_suggestion=(
                str(block_data["meal_suggestion"])
                if block_data.get("meal_suggestion")
                else None
            ),
        )
    except (KeyError, TypeError) as exc:
        raise DeepSeekGenerationError("DeepSeek time block JSON is missing required fields.") from exc


def _urllib_json_post(
    url: str,
    headers: dict[str, str],
    payload: dict[str, object],
) -> dict[str, object]:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise DeepSeekGenerationError(
            f"DeepSeek request failed with HTTP {exc.code}: {body}"
        ) from exc
    except urllib.error.URLError as exc:
        raise DeepSeekGenerationError(f"DeepSeek request failed: {exc.reason}") from exc
