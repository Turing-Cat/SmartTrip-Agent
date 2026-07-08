# Code Guide

Read the code in this order:

1. `smarttrip_agent/models.py`

   Defines the project data shapes: travel requirements, activities, time blocks, travel days, structured plans, checks, and workflow results.

2. `smarttrip_agent/providers.py`

   Owns plan generation. `DemoPlanningProvider` is the fake provider for deterministic local runs. `DeepSeekPlanningProvider` is the real API-backed provider and converts model JSON into `StructuredTravelPlan`.

3. `smarttrip_agent/preferences.py`

   Normalizes raw preference text into the first-version preference tags used by checks and output.

4. `smarttrip_agent/workflow.py`

   Coordinates the current planning flow: normalize the requirement, ask a provider for a plan, run skeleton checks, and return a `WorkflowResult`.

5. `smarttrip_agent/rendering.py`

   Converts the structured workflow result into Chinese CLI text or Markdown. This keeps raw model JSON away from the user-facing output.

6. `main.py`

   Wires the CLI flags to the workflow. `--provider demo` needs no credentials. `--provider deepseek` reads `DEEPSEEK_API_KEY`, `DEEPSEEK_BASE_URL`, and `DEEPSEEK_MODEL`.

## Test Map

- `tests/test_cli_planning_workflow.py` verifies the visible CLI and structured workflow skeleton.
- `tests/test_deepseek_generation.py` verifies the DeepSeek request shape, clear configuration failures, and preference normalization through the workflow.

Run tests with:

```bash
uv run python -m unittest
```
