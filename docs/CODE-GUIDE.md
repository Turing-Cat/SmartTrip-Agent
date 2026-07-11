# Code Guide

Read the code in this order:

1. `smarttrip_agent/models.py`

   Defines the project data shapes: travel requirements, activities, time blocks, travel days, budget ranges, opening-hours findings, Stay Segments, structured plans, checks, and workflow results. A `StructuredTravelPlan` now owns an ordered `stay_segments` list; the current workflow enforces exactly one segment, whose Travel Anchor, Lodging Base, and days replace the previous global plan fields.

2. `smarttrip_agent/providers.py`

   Owns plan generation. `DemoPlanningProvider` is the fake provider for deterministic local runs. `DeepSeekPlanningProvider` is the real API-backed provider and converts model JSON into a one-segment `StructuredTravelPlan`; it continues to accept the older single-city JSON shape during the migration. It can also interpret free-text preferences into supported project tags before generation. This is also where common LLM JSON shape drift is normalized, such as `time_blocks` arriving as a named object or text list instead of the preferred object array.

3. `smarttrip_agent/preferences.py`

   Defines the supported preference tag vocabulary, validates model-returned tags, and provides keyword fallback normalization for raw preference text.

4. `smarttrip_agent/activity_filters.py`

   Defines shared activity filters for travel-data checks. It marks arrival, return, hotel rest, transit, and other non-POI itinerary actions as not searchable, so Amap POI search and distance checks only reason about real activity locations.

5. `smarttrip_agent/requirements.py`

   Collects missing travel requirements for the CLI clarification flow, including the required Day 1 date and optional arrival/departure windows, normalizes pace aliases such as `relaxed`, `standard`, and `compact`, and owns the injectable rolling 30-day date-range guard.

6. `smarttrip_agent/workflow.py`

   Coordinates the current planning flow as a LangGraph `StateGraph`: normalize the requirement, collect available dated weather coverage, ask a provider for a plan, attach calendar dates, run deterministic budget and preference checks, collect plan-dependent external data, run weather/opening-hours checks, review route-critical legs, revise blocking failures up to three times, and return a `WorkflowResult`. It keeps a complete date-stamped candidate for checks and a separately constrained presentation plan for conservative arrival/return activities, so external checks retain the original POIs. During normalization, it uses provider-backed preference interpretation when available and falls back to rule normalization otherwise. The Weather node runs before generation when the active provider supports it; later checks match each Travel Day only to its own forecast date and treat forecast gaps as advisory. The Route Review node replaces the fixed-distance failure rule with Route Tool duration evidence, advisory route burden, and critical evidence gaps. If blocking failures remain, the status is `planning_failure` and the plan is treated as a risky candidate rather than a successful itinerary.

7. `smarttrip_agent/travel_data.py`

   Owns Amap-backed external travel data collection. It first geocodes and converts every date-bearing Amap daily cast into `WeatherCoverage`, then later converts the same coverage plus POI and distance responses into `TravelDataBundle`; this avoids a duplicate weather call. Before searching activity POIs, it skips non-POI itinerary actions so "抵达拉萨" or "酒店休息" cannot poison the distance chain.

8. `smarttrip_agent/route_tool.py`

   Defines the standalone Amap Route Intelligence Tool. It resolves a `PlaceReference` only when Amap returns one usable contextual match, then returns driving or public-transit route facts, cached results, or an explicit data gap. It intentionally does not judge route feasibility; that is the next workflow slice.

8. `smarttrip_agent/rendering.py`

   Converts the structured workflow result into Chinese CLI text or Markdown. This keeps raw model JSON away from the user-facing output.

9. `smarttrip_agent/api/schemas.py`

   Defines the dedicated Web Contract. `PlanningRequest` validates required and positive values, the Day 1 ISO date, optional arrival/departure windows, allowed pace, nonblank text, and the first-phase Base-City destination boundary before the workflow can run. `app.py` applies the rolling horizon check before it builds real Providers. Region-level inputs such as `西藏` receive a correction asking for a city such as `拉萨`. `PlanningResponse` contains the date provenance, calendar date for every travel day, structured itinerary, cost estimate, checks, candidate status, adjustment guidance, and Markdown without exposing `WorkflowResult` directly.

10. `smarttrip_agent/api/presenters.py`

   Maps the existing `WorkflowResult` into `PlanningResponse` and calls the existing Markdown renderer. This is the Web boundary that prevents raw Provider data, POIs, prompts, and LangGraph state from leaking into the browser.

11. `smarttrip_agent/logging_config.py`, `smarttrip_agent/config.py`, and `smarttrip_agent/api/app.py`

   `logging_config.py` configures concise console logs through `SMARTTRIP_LOG_LEVEL`; `config.py` loads project-local `.env` values without overwriting explicit shell variables. `app.py` defines the FastAPI application factory and `POST /api/plans`: Real Mode is the default and constructs DeepSeek plus Amap Providers; Demo Mode is explicit. API, workflow, and provider logs record safe lifecycle summaries without credentials, prompts, raw preferences, or provider payloads. Request validation and configuration/provider/timeout/unexpected failures use one `{ "error": { "code", "message" } }` response shape.

12. `web/src/planning.ts` and `web/src/PlanResult.tsx`

   `planning.ts` owns the browser-side Planning API client, turns non-success HTTP responses into readable request errors, and downloads Markdown. `PlanResult.tsx` renders both accepted plans and clearly marked risky candidates as structured itinerary cards, cost categories, preference interpretation, checks, and adjustment suggestions.

13. `web/src/ItineraryMap.tsx`

   Loads the optional Amap JavaScript API only when `VITE_AMAP_MAP_KEY` is configured. It renders the API's Map Presentation without recomputing routes, draws verified geometry differently from endpoint relationships, and falls back to a readable unavailable state when the key or SDK is unavailable.

13. `web/src/App.tsx`

   Defines the React workbench shell. It collects the Travel Requirement, relies on native required/minimum controls for immediate feedback, shows explanatory waiting stages for a single active request, shows request errors without clearing form inputs, and chooses between the empty state and structured success result.

14. `main.py`

   Wires the CLI flags to the workflow. `--demo chengdu`, `--demo shanghai`, and `--demo difficult` run fixed local scenarios. `--demo none` collects and confirms custom requirements before provider setup. `--provider demo` needs no credentials. `--provider deepseek` reads `DEEPSEEK_API_KEY`, `DEEPSEEK_BASE_URL`, and `DEEPSEEK_MODEL`. `--travel-data amap` reads `AMAP_KEY` and `AMAP_BASE_URL`.

## Test Map

- `tests/test_stay_segment_contract.py` verifies the exactly-one Stay Segment domain invariant.
- `tests/test_cli_planning_workflow.py` verifies the visible CLI and structured workflow skeleton.
- `tests/test_deepseek_generation.py` verifies the DeepSeek request shape, clear configuration failures, DeepSeek-backed preference interpretation, and preference normalization through the workflow.
- `tests/test_amap_travel_data.py` verifies fake Amap responses, clear Amap configuration failures, structured travel data collection, and non-POI activity filtering before Amap distance estimation.
- `tests/test_budget_workflow.py` verifies budget ranges, over-budget revision, retry limits, missing budget, missing estimates, and range-crossing advisory behavior.
- `tests/test_travel_data_checks.py` verifies weather risk grading, distance filtering, confirmed-closure, and opening-hours advisory behavior through the public workflow.
- `tests/test_clarification_workflow.py` verifies requirement clarification, complete input, CLI interactive collection, confirmation behavior, and pace behavior.
- `tests/test_planning_failure.py` verifies retry-limit failure, risky candidate marking, manual adjustment suggestions, and the intentionally difficult demo scenario.
- `tests/test_preference_checks.py` verifies provider-backed preference interpretation, rule fallback, and full, partial, and missing preference coverage behavior.
- `tests/test_langgraph_workflow.py` verifies the public LangGraph node structure and public workflow result behavior.
- `tests/test_date_aware_requirements.py` verifies inclusive date-range boundaries across a month transition, deterministic Demo dates, calendar dates on days, boundary windows, and conservative missing-window guidance.
- `tests/test_weather_coverage.py` verifies Amap multi-day cast parsing, weather-before-generation ordering, DeepSeek weather context, full/partial/empty forecast coverage, and date-specific hazardous weather checks.
- `tests/test_planning_api.py` verifies the complete successful Planning Response, including its one Stay Segment, Date Range rejection before workflow/provider calls, API request validation, Real Mode provider construction, and stable configuration/provider/timeout error bodies at the FastAPI route boundary. It intentionally avoids the deprecated `TestClient` path in the installed FastAPI/httpx combination and directly invokes the validated route function.
- `web/src/App.test.tsx` verifies that a user can submit the form and read structured itinerary, correct a rejected region-level destination, see a single active request's explanatory progress, and manually retry a service error through the Web Client.

Run tests with:

```bash
uv run python -m unittest
```

Run the Web Client checks with:

```bash
cd web
npm test
npm run build
npm run lint
npm run test:e2e
```

`npm run test:e2e` starts an explicit Demo API and Vite server, then uses Playwright Chromium to verify a desktop success plan and a mobile risky candidate. Screenshot baselines live under `web/e2e/planning-workbench.spec.ts-snapshots/`.

Run the Web Client locally in two terminals. The API defaults to Real Mode and reads `.env`:

```bash
uv run uvicorn smarttrip_agent.api.app:create_app --factory
```

```bash
cd web
npm run dev
```

For deterministic offline walkthroughs, select Demo Mode explicitly:

```bash
SMARTTRIP_MODE=demo uv run uvicorn smarttrip_agent.api.app:create_app --factory
```

For an opt-in real integration check, outside the default test suite:

```bash
uv run python -m smarttrip_agent.api.smoke --destination 成都 --days 3
```

Use debug-level lifecycle logs while diagnosing a real run:

```bash
SMARTTRIP_LOG_LEVEL=DEBUG uv run uvicorn smarttrip_agent.api.app:create_app --factory
```

To additionally print server-side request, Agent state, and response JSON during local debugging:

```bash
SMARTTRIP_LOG_PAYLOADS=1 uv run uvicorn smarttrip_agent.api.app:create_app --factory
```

For a single-service production-like check:

```bash
docker build -t smarttrip-agent:local .
docker run --rm -p 8000:8000 -e SMARTTRIP_MODE=demo smarttrip-agent:local
```

The `Dockerfile` is a two-stage build: Node produces `web/dist`; the final Python image copies it to `web/dist`, and `smarttrip_agent/api/app.py` mounts its assets and SPA fallback only after `/api` routes are registered.
