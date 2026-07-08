# Code Guide

Read the code in this order:

1. `smarttrip_agent/models.py`

   Defines the project data shapes: travel requirements, activities, time blocks, travel days, budget ranges, structured plans, checks, and workflow results.

2. `smarttrip_agent/providers.py`

   Owns plan generation. `DemoPlanningProvider` is the fake provider for deterministic local runs. `DeepSeekPlanningProvider` is the real API-backed provider and converts model JSON into `StructuredTravelPlan`.

3. `smarttrip_agent/preferences.py`

   Normalizes raw preference text into the first-version preference tags used by checks and output.

4. `smarttrip_agent/workflow.py`

   Coordinates the current planning flow: normalize the requirement, ask a provider for a plan, run deterministic budget checks, revise over-budget plans up to three times, optionally collect external travel data, and return a `WorkflowResult`.

5. `smarttrip_agent/travel_data.py`

   Owns Amap-backed external travel data collection. It converts Amap geocoding, weather, POI search, and distance responses into `TravelDataBundle`.

6. `smarttrip_agent/rendering.py`

   Converts the structured workflow result into Chinese CLI text or Markdown. This keeps raw model JSON away from the user-facing output.

7. `main.py`

   Wires the CLI flags to the workflow. `--provider demo` needs no credentials. `--provider deepseek` reads `DEEPSEEK_API_KEY`, `DEEPSEEK_BASE_URL`, and `DEEPSEEK_MODEL`. `--travel-data amap` reads `AMAP_KEY` and `AMAP_BASE_URL`.

## Test Map

- `tests/test_cli_planning_workflow.py` verifies the visible CLI and structured workflow skeleton.
- `tests/test_deepseek_generation.py` verifies the DeepSeek request shape, clear configuration failures, and preference normalization through the workflow.
- `tests/test_amap_travel_data.py` verifies fake Amap responses, clear Amap configuration failures, and structured travel data collection.
- `tests/test_budget_workflow.py` verifies budget ranges, over-budget revision, retry limits, missing budget, missing estimates, and range-crossing advisory behavior.

Run tests with:

```bash
uv run python -m unittest
```
