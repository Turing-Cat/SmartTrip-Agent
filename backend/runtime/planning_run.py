from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import os
from typing import Literal

from backend.agent.workflow import run_planning_workflow
from backend.domain.models import TravelRequirement, WorkflowResult
from backend.integrations.planning import (
    DeepSeekConfigurationError,
    DeepSeekGenerationError,
    DeepSeekPlanningProvider,
    DemoPlanningProvider,
    DemoPlanningProviderError,
    PlanningProvider,
)
from backend.integrations.travel_data import (
    AmapConfigurationError,
    AmapDataError,
    AmapTravelDataProvider,
    DemoTravelDataProvider,
)
from backend.integrations.web_intelligence import (
    DemoWebTravelIntelligence,
    TavilyConfigurationError,
    TavilyDataError,
    TavilyWebTravelIntelligence,
)


RuntimeMode = Literal["demo", "real"]
PlanningProviderName = Literal["demo", "deepseek"]
TravelDataProviderName = Literal["none", "demo", "amap"]
WebIntelligenceProviderName = Literal["demo", "tavily"]
PlanningWorkflowRunner = Callable[..., WorkflowResult]


@dataclass(frozen=True)
class PlanningRunOptions:
    planning_provider: PlanningProviderName
    travel_data_provider: TravelDataProviderName
    web_intelligence_provider: WebIntelligenceProviderName = "demo"


class PlanningRunConfigurationError(RuntimeError):
    """A configured runtime adapter cannot be constructed."""


class PlanningRunProviderError(RuntimeError):
    """A runtime adapter failed while producing a planning result."""


class PlanningRunTimeoutError(RuntimeError):
    """A runtime adapter did not complete within its timeout."""


def options_for_mode(mode: RuntimeMode) -> PlanningRunOptions:
    if mode == "demo":
        return PlanningRunOptions(
            planning_provider="demo",
            travel_data_provider="demo",
            web_intelligence_provider="demo",
        )
    if mode == "real":
        return PlanningRunOptions(
            planning_provider="deepseek",
            travel_data_provider="amap",
            web_intelligence_provider="tavily",
        )
    raise ValueError("Runtime mode must be 'demo' or 'real'.")


def runtime_mode_from_env(env: dict[str, str] | None = None) -> RuntimeMode:
    values = env if env is not None else os.environ
    value = values.get("SMARTTRIP_MODE", "real")
    if value in {"demo", "real"}:
        return value
    raise RuntimeError("SMARTTRIP_MODE must be 'demo' or 'real'.")


def run_planning(
    requirement: TravelRequirement,
    options: PlanningRunOptions,
    workflow_runner: PlanningWorkflowRunner = run_planning_workflow,
) -> WorkflowResult:
    try:
        provider = _planning_provider(options.planning_provider)
        travel_data_provider = _travel_data_provider(options.travel_data_provider)
        web_intelligence_provider = _web_intelligence_provider(
            options.web_intelligence_provider
        )
        return workflow_runner(
            requirement,
            provider=provider,
            travel_data_provider=travel_data_provider,
            web_intelligence_provider=web_intelligence_provider,
        )
    except (DeepSeekConfigurationError, AmapConfigurationError, TavilyConfigurationError) as exc:
        raise PlanningRunConfigurationError(str(exc)) from exc
    except TimeoutError as exc:
        raise PlanningRunTimeoutError(str(exc)) from exc
    except (DeepSeekGenerationError, AmapDataError, TavilyDataError, DemoPlanningProviderError) as exc:
        if _caused_by_timeout(exc):
            raise PlanningRunTimeoutError(str(exc)) from exc
        raise PlanningRunProviderError(str(exc)) from exc


def _planning_provider(name: PlanningProviderName) -> PlanningProvider:
    if name == "demo":
        return DemoPlanningProvider()
    if name == "deepseek":
        return DeepSeekPlanningProvider.from_env()
    raise ValueError(f"Unsupported planning provider: {name}")


def _travel_data_provider(
    name: TravelDataProviderName,
) -> AmapTravelDataProvider | DemoTravelDataProvider | None:
    if name == "none":
        return None
    if name == "demo":
        return DemoTravelDataProvider()
    if name == "amap":
        return AmapTravelDataProvider.from_env()
    raise ValueError(f"Unsupported travel-data provider: {name}")


def _web_intelligence_provider(
    name: WebIntelligenceProviderName,
) -> DemoWebTravelIntelligence | TavilyWebTravelIntelligence:
    if name == "demo":
        return DemoWebTravelIntelligence()
    if name == "tavily":
        return TavilyWebTravelIntelligence.from_env()
    raise ValueError(f"Unsupported web-intelligence provider: {name}")


def _caused_by_timeout(error: BaseException) -> bool:
    current: BaseException | None = error
    while current is not None:
        if isinstance(current, TimeoutError):
            return True
        if isinstance(getattr(current, "reason", None), TimeoutError):
            return True
        current = current.__cause__
    return False
