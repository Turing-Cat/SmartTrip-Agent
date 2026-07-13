# Code Guide

Read the code in this order:

1. `smarttrip_agent/models.py`

   Defines the project data shapes: travel requirements, activities, time blocks, travel days, budget ranges, opening-hours findings, Stay Segments, structured plans, checks, and workflow results. A `StructuredTravelPlan` now owns an ordered `stay_segments` list; the current workflow enforces exactly one segment, whose Travel Anchor, Lodging Base, and days replace the previous global plan fields.

2. `smarttrip_agent/providers.py`

   Owns plan generation. `DemoPlanningProvider` is the fake provider for deterministic local runs. `DeepSeekPlanningProvider` is the real API-backed provider and converts model JSON into a one-segment `StructuredTravelPlan`; it continues to accept the older single-city JSON shape during the migration. It can also interpret free-text preferences into supported project tags before generation. This is also where common LLM JSON shape drift is normalized: a single `stay_segments` object, segment-scoped budget metadata, and named or text time blocks all become the project-owned structure. A response that is JSON but still fails the plan contract gets exactly one structure-repair call; a second invalid response remains a real provider error rather than an unchecked plan.

3. `smarttrip_agent/preferences.py`

   Defines the supported preference tag vocabulary, validates model-returned tags, and provides keyword fallback normalization for raw preference text.

4. `smarttrip_agent/activity_filters.py`

   Defines shared activity filters for travel-data checks. It marks arrival, return, hotel rest, transit, and other non-POI itinerary actions as not searchable, so Amap POI search and distance checks only reason about real activity locations.

5. `smarttrip_agent/requirements.py`

   Collects missing travel requirements for the CLI clarification flow, including the required Day 1 date and optional arrival/departure windows, normalizes pace aliases such as `relaxed`, `standard`, and `compact`, and owns the injectable rolling 30-day date-range guard.

6. `smarttrip_agent/workflow.py`

   Coordinates the current planning flow as a LangGraph `StateGraph`: normalize the requirement, collect available dated weather coverage, ask a provider for a plan, attach calendar dates, run deterministic budget and preference checks, collect plan-dependent external data, run weather/opening-hours checks, review route-critical legs, revise blocking failures up to three times, and return a `WorkflowResult`. It keeps a complete date-stamped candidate for checks and a separately constrained presentation plan for conservative arrival/return activities, so external checks retain the original POIs. During normalization, it uses provider-backed preference interpretation when available and falls back to rule normalization otherwise. The Weather node runs before generation when the active provider supports it; later checks match each Travel Day only to its own forecast date and treat forecast gaps as advisory. The Route Review node selects at most two explicitly long-distance legs, treats missing route evidence as advisory, and revises only verified routes over four hours. If blocking failures remain, the status is `planning_failure` and the plan is treated as a risky candidate rather than a successful itinerary.

7. `smarttrip_agent/travel_data.py`

   Owns travel-data collection. `AmapTravelDataProvider` first geocodes and converts every date-bearing Amap daily cast into `WeatherCoverage`, then later converts the same coverage plus POI and distance responses into `TravelDataBundle`; this avoids a duplicate weather call. `DemoTravelDataProvider` supplies fixed Major Place coordinates only in explicit Demo Mode so browser automation exercises the complete API-to-SVG path without network access. Before searching activity POIs, both paths use the shared Major Place filter so logistics, food, shopping, nightlife, and generic family activities do not enter the diagram.

8. `smarttrip_agent/route_tool.py`

   Defines the standalone Amap Route Intelligence Tool. It prefers one exact contextual name among multiple Amap POIs, caches resolved places independently from route mode, then returns driving or public-transit route facts, cached results, or an explicit data gap. It intentionally does not judge route feasibility; that is the next workflow slice.

8. `smarttrip_agent/rendering.py`

   Converts the structured workflow result into Chinese CLI text or Markdown. This keeps raw model JSON away from the user-facing output.

9. `smarttrip_agent/api/schemas.py`

   Defines the dedicated Web Contract. `PlanningRequest` validates required and positive values, the Day 1 ISO date, optional arrival/departure windows, allowed pace, nonblank text, and the first-phase Base-City destination boundary before the workflow can run. `app.py` applies the rolling horizon check before it builds real Providers. Region-level inputs such as `西藏` receive a correction asking for a city such as `拉萨`. `PlanningResponse` contains the date provenance, calendar date for every travel day, structured itinerary, cost estimate, checks, candidate status, adjustment guidance, and Markdown without exposing `WorkflowResult` directly.

10. `smarttrip_agent/api/presenters.py`

   Maps the existing `WorkflowResult` into `PlanningResponse` and calls the existing Markdown renderer. It also selects at most nine Major Places, accepts only parseable in-range Provider coordinates, preserves the original coordinate strings and global order, assigns one controlled Place Motif, and reports omitted Major Place names. This is the Web boundary that prevents raw Provider data, invented coordinates, viewport coordinates, prompts, and LangGraph state from leaking into the browser.

11. `smarttrip_agent/logging_config.py`, `smarttrip_agent/config.py`, `smarttrip_agent/api/amap_proxy.py`, and `smarttrip_agent/api/app.py`

   `logging_config.py` configures concise console logs through `SMARTTRIP_LOG_LEVEL`; `config.py` loads project-local `.env` values without overwriting explicit shell variables. `amap_proxy.py` is the restricted same-origin proxy that appends the server-only JS security code for allowed Amap paths. `app.py` defines the FastAPI application factory, `POST /api/plans`, and `/_AMapService`: Real Mode is the default and constructs DeepSeek plus Amap Providers; explicit Demo Mode constructs both deterministic planning and display-data Providers. Normal API, workflow, and provider logs provide lifecycle summaries plus Agent-stage and provider-call elapsed time without credentials or raw upstream payloads; `SMARTTRIP_LOG_PAYLOADS=1` is an opt-in local JSON snapshot of application request, state, and response. Request validation and configuration/provider/timeout/unexpected failures use one `{ "error": { "code", "message" } }` response shape.

12. `web/src/planning.ts` and `web/src/PlanResult.tsx`

   `planning.ts` owns the browser-side Planning API client, turns non-success HTTP responses into readable request errors, and downloads Markdown. `PlanResult.tsx` renders both accepted plans and clearly marked risky candidates as structured itinerary cards, cost categories, preference interpretation, checks, and adjustment suggestions. Its semantic cover and daily-card labels remain useful outside CSS; decorative `D1` badges are hidden from assistive technology so they do not change heading names. Its PDF action opens the browser print dialog; `App.css` uses `@media print` to hide the workbench form and controls and reshape the same checked result into a short warm cover, dominant spatial diagram, two-column summaries, and coordinated daily cards. The print rules never introduce photos, attraction-specific artwork, or a second source of itinerary content.

13. `web/src/ItinerarySpatialDiagram.tsx`

   Owns the deterministic illustrated SVG layout. It parses the Provider coordinate strings, applies monotonic `asinh` compression independently to longitude and latitude, places labels through a fixed candidate-and-overlap scoring pass, splits visible names across at most two lines, and draws one curved Sequence Connector without consulting Route Overlays. Six reusable `<symbol>` definitions render controlled Place Motifs; abstract contour, mountain, and water marks are atmospheric only. A mobile-only number index keeps full names readable at narrow widths. One place is centered without a connector, while `PlanResult.tsx` owns omitted-name and zero-place Spatial Evidence Fallbacks.

14. `web/src/ItineraryMap.tsx`

   This is the legacy Amap browser renderer retained temporarily during the expand-contract migration. `PlanResult` no longer uses it; the final migration ticket removes it together with the browser map key and security proxy after every caller uses the SVG contract.

15. `web/src/App.tsx`

   Defines the React workbench shell. It collects the Travel Requirement, relies on native required/minimum controls for immediate feedback, shows explanatory waiting stages for a single active request, shows request errors without clearing form inputs, and chooses between the empty state and structured success result.

16. `main.py`

   Wires the CLI flags to the workflow. `--demo chengdu`, `--demo shanghai`, and `--demo difficult` run fixed local scenarios. `--demo none` collects and confirms custom requirements before provider setup. `--provider demo` needs no credentials. `--provider deepseek` reads `DEEPSEEK_API_KEY`, `DEEPSEEK_BASE_URL`, and `DEEPSEEK_MODEL`. `--travel-data amap` reads `AMAP_KEY` and `AMAP_BASE_URL`.

## Test Map

- `tests/test_stay_segment_contract.py` verifies the exactly-one Stay Segment domain invariant.
- `tests/test_cli_planning_workflow.py` verifies the visible CLI and structured workflow skeleton.
- `tests/test_deepseek_generation.py` verifies the DeepSeek request shape, one-shot structure repair, clear configuration failures, DeepSeek-backed preference interpretation, and preference normalization through the workflow.
- `tests/test_amap_travel_data.py` verifies fake Amap responses, clear Amap configuration failures, structured travel data collection, and non-POI activity filtering before Amap distance estimation.
- `tests/test_budget_workflow.py` verifies budget ranges, over-budget revision, retry limits, missing budget, missing estimates, and range-crossing advisory behavior.
- `tests/test_travel_data_checks.py` verifies weather risk grading, distance filtering, confirmed-closure, and opening-hours advisory behavior through the public workflow.
- `tests/test_clarification_workflow.py` verifies requirement clarification, complete input, CLI interactive collection, confirmation behavior, and pace behavior.
- `tests/test_planning_failure.py` verifies retry-limit failure, risky candidate marking, manual adjustment suggestions, and the intentionally difficult demo scenario.
- `tests/test_preference_checks.py` verifies provider-backed preference interpretation, rule fallback, and full, partial, and missing preference coverage behavior.
- `tests/test_langgraph_workflow.py` verifies the public LangGraph node structure and public workflow result behavior.
- `tests/test_date_aware_requirements.py` verifies inclusive date-range boundaries across a month transition, deterministic Demo dates, calendar dates on days, boundary windows, and conservative missing-window guidance.
- `tests/test_weather_coverage.py` verifies Amap multi-day cast parsing, weather-before-generation ordering, DeepSeek weather context, full/partial/empty forecast coverage, and date-specific hazardous weather checks.
- `tests/test_route_review.py` verifies that ordinary urban legs do not call the Route Tool, missing critical-route evidence stays advisory, and verified long routes retain advisory/failure thresholds.
- `tests/test_route_tool.py` verifies exact contextual POI selection, place caching across route modes, route parsing, ambiguity, and query-budget gaps.
- `tests/test_amap_js_proxy.py` verifies the server-only Amap JS security code boundary and same-origin proxy route.
- `tests/test_planning_api.py` verifies the complete successful Planning Response, including its one Stay Segment, Date Range rejection before workflow/provider calls, API request validation, Real Mode provider construction, and stable configuration/provider/timeout error bodies at the FastAPI route boundary. It intentionally avoids the deprecated `TestClient` path in the installed FastAPI/httpx combination and directly invokes the validated route function.
- `web/src/ItineraryMap.test.tsx` verifies that the browser configures the same-origin Amap security proxy before loading the SDK, then renders every overview marker and its cross-day relationship line.
- `web/src/App.test.tsx` verifies that a user can submit the form and read structured itinerary, recognize the semantic booklet cover and daily-card boundaries, correct a rejected region-level destination, see a single active request's explanatory progress, manually retry a service error, and read omitted-name, one-place, zero-place, and Risky Candidate spatial states through the Web Client. It also guards the image-free booklet boundary.
- `web/src/ItinerarySpatialDiagram.test.tsx` verifies compass ordering, nonlinear cluster spacing, all six reusable Place Motifs, global numbering, Route Overlay isolation, and two-line long-name accessibility through the rendered component boundary. Playwright screenshot baselines cover deterministic collision layout as traveler-visible output.
- `tests/test_docker_build_run_script.py` verifies that the one-command Docker workflow rejects missing keys before invoking Docker, builds and replaces the named container with complete configuration, and reads `.env` as data without executing it as a shell script.

## Running and Verification

All commands for local startup, real and Demo modes, Docker build/run, testing, smoke checks, and diagnostic logs live in [RUNBOOK.md](RUNBOOK.md). `scripts/docker-build-run.sh` is the safe one-command local Docker path: it validates required configuration before building and replaces only the named SmartTrip container. Keep the runbook as the single source of truth when commands change.

`npm run test:e2e` starts an explicit Demo API and Vite server, then uses Playwright Chromium to verify a desktop success plan, a mobile risky candidate, deterministic one-place/zero-place Spatial Evidence Fallbacks in print, and a nine-place stress diagram with clustered coordinates, a distant outlier, and long Chinese names on desktop screen, mobile screen, desktop print, and mobile print. Screenshot baselines live under `web/e2e/planning-workbench.spec.ts-snapshots/`; boundary fixtures derive from the real Demo API response and never call external Providers.

The `Dockerfile` is a two-stage build: Node produces `web/dist`; the final Python image copies it to `web/dist`, and `smarttrip_agent/api/app.py` mounts its assets and SPA fallback only after `/api` routes are registered.
