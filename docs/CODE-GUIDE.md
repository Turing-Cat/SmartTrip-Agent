# Code Guide

Read the code in this order:

1. `smarttrip_agent/models.py`

   Defines the project data shapes: travel requirements, activities, time blocks, travel days, budget ranges, opening-hours findings, structured plans, checks, and workflow results.

2. `smarttrip_agent/providers.py`

   Owns plan generation. `DemoPlanningProvider` is the fake provider for deterministic local runs. `DeepSeekPlanningProvider` is the real API-backed provider and converts model JSON into `StructuredTravelPlan`. It can also interpret free-text preferences into supported project tags before generation. This is also where common LLM JSON shape drift is normalized, such as `time_blocks` arriving as a named object or text list instead of the preferred object array.

3. `smarttrip_agent/preferences.py`

   Defines the supported preference tag vocabulary, validates model-returned tags, and provides keyword fallback normalization for raw preference text.

4. `smarttrip_agent/activity_filters.py`

   Defines shared activity filters for travel-data checks. It marks arrival, return, hotel rest, transit, and other non-POI itinerary actions as not searchable, so Amap POI search and distance checks only reason about real activity locations.

5. `smarttrip_agent/requirements.py`

   Collects missing travel requirements for the CLI clarification flow and normalizes pace aliases such as `relaxed`, `standard`, and `compact`.

6. `smarttrip_agent/workflow.py`

   Coordinates the current planning flow as a LangGraph `StateGraph`: normalize the requirement, ask a provider for a plan, run deterministic budget and preference checks, collect external travel data, run weather/distance/opening-hours checks, revise blocking failures up to three times, and return a `WorkflowResult`. During normalization, it uses provider-backed preference interpretation when available and falls back to rule normalization otherwise. Weather checks now distinguish blocking weather from advisory light-rain or shower risk. Distance checks ignore non-POI endpoints such as arrival, return, hotel rest, and transit. If blocking failures remain, the status is `planning_failure` and the plan is treated as a risky candidate rather than a successful itinerary.

7. `smarttrip_agent/travel_data.py`

   Owns Amap-backed external travel data collection. It converts Amap geocoding, weather, POI search, and distance responses into `TravelDataBundle`. Before searching activity POIs, it skips non-POI itinerary actions so "抵达拉萨" or "酒店休息" cannot poison the distance chain.

8. `smarttrip_agent/rendering.py`

   Converts the structured workflow result into Chinese CLI text or Markdown. This keeps raw model JSON away from the user-facing output.

9. `main.py`

   Wires the CLI flags to the workflow. `--demo chengdu`, `--demo shanghai`, and `--demo difficult` run fixed local scenarios. `--demo none` collects and confirms custom requirements before provider setup. `--provider demo` needs no credentials. `--provider deepseek` reads `DEEPSEEK_API_KEY`, `DEEPSEEK_BASE_URL`, and `DEEPSEEK_MODEL`. `--travel-data amap` reads `AMAP_KEY` and `AMAP_BASE_URL`.

## Test Map

- `tests/test_cli_planning_workflow.py` verifies the visible CLI and structured workflow skeleton.
- `tests/test_deepseek_generation.py` verifies the DeepSeek request shape, clear configuration failures, DeepSeek-backed preference interpretation, and preference normalization through the workflow.
- `tests/test_amap_travel_data.py` verifies fake Amap responses, clear Amap configuration failures, structured travel data collection, and non-POI activity filtering before Amap distance estimation.
- `tests/test_budget_workflow.py` verifies budget ranges, over-budget revision, retry limits, missing budget, missing estimates, and range-crossing advisory behavior.
- `tests/test_travel_data_checks.py` verifies weather risk grading, distance filtering, confirmed-closure, and opening-hours advisory behavior through the public workflow.
- `tests/test_clarification_workflow.py` verifies requirement clarification, complete input, CLI interactive collection, confirmation behavior, and pace behavior.
- `tests/test_planning_failure.py` verifies retry-limit failure, risky candidate marking, manual adjustment suggestions, and the intentionally difficult demo scenario.
- `tests/test_preference_checks.py` verifies provider-backed preference interpretation, rule fallback, and full, partial, and missing preference coverage behavior.
- `tests/test_langgraph_workflow.py` verifies the public LangGraph node structure and public workflow result behavior.

Run tests with:

```bash
uv run python -m unittest
```
