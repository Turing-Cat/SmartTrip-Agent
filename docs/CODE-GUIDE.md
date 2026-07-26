# Code Guide

Read the code in this order:

1. `backend/domain/models.py`

   Defines the project data shapes: travel requirements, activities, time blocks, travel days, budget ranges, opening-hours findings, Stay Segments, structured plans, checks, and workflow results. `TravelRequirement` keeps both normalized `preferences` tags and the tuple of `original_preferences`, because search needs every user-provided nuance while deterministic checks need stable labels. A `StructuredTravelPlan` now owns an ordered `stay_segments` list; the current workflow enforces exactly one segment, whose Travel Anchor, Lodging Base, and days replace the previous global plan fields.

2. `backend/integrations/planning.py`

   Owns plan generation. `DemoPlanningProvider` is the fake provider for deterministic local runs. `DeepSeekPlanningProvider` consumes an explicit `PlanningContext` containing source-linked Destination Research and Tavily Weather Coverage, then converts model JSON into a one-segment `StructuredTravelPlan`. Model-authored cost text is transitional only: the workflow replaces it before budget checking. Common LLM JSON shape drift is normalized here, and one invalid structure gets exactly one repair call.

3. `backend/domain/preferences.py`

   Defines the supported preference tag vocabulary, validates model-returned tags, and provides keyword fallback normalization for raw preference text.

4. `backend/domain/activity_filters.py`

   Defines shared activity filters for travel-data checks. It marks arrival, return, hotel rest, transit, and other non-POI itinerary actions as not searchable, so Amap POI search and distance checks only reason about real activity locations.

5. `backend/domain/requirements.py`

   Collects missing travel requirements for the CLI clarification flow, including the required Day 1 date and optional arrival/departure windows, normalizes pace aliases such as `relaxed`, `standard`, and `compact`, and owns the injectable rolling 30-day date-range guard.

6. `backend/integrations/web_intelligence.py`

   Defines the small Web Travel Intelligence seam. `TavilyWebTravelIntelligence` owns the Bearer-authenticated `/search` calls, five focused queries shaped by both original preference text and normalized tags, source ranking, exact-date/location weather parsing, publication-freshness filtering, conflict gaps, bounded retries, request limits, safe summary logging, and per-run cache. `DemoWebTravelIntelligence` provides the deterministic offline contract without network quota. Tavily result fields do not leak into workflow code.

7. `backend/domain/cost_estimation.py`

   Purely computes the five Budget Categories from a `TravelRequirement`, `StructuredTravelPlan`, and optional `TravelDataBundle`. It centralizes 2-person room occupancy, stay nights, robust hotel/restaurant baselines, missing-evidence fallbacks, calculation explanations, confidence labels, and total arithmetic. Tests call this function without network or model mocks.

8. `backend/agent/workflow.py`, `backend/domain/plan_shaping.py`, and `backend/domain/checks/`

   `workflow.py` coordinates the evidence order: normalize → collect Tavily Web Travel Intelligence → generate → collect plan-dependent Amap evidence → estimate costs → run deterministic budget/travel-data/route checks. A revision returns to Amap collection and Cost Estimation while reusing the unchanged Tavily context. Each node remains a thin adapter; check rules stay in the domain modules.

   `domain/plan_shaping.py` holds the pure `StructuredTravelPlan` transforms nodes call before checks or presentation use a plan: `date_plan` attaches calendar dates, and `constrain_boundary_days` reserves conservative arrival/return logistics on the presentation copy so external checks still see the original POIs.

   `domain/checks/core_checks.py` holds the checks that need only the requirement and candidate plan: budget, pace, preference coverage, and whether arrival/departure windows were supplied, plus the shared `blocking_failures`/`manual_adjustment_suggestions` result-shaping helpers.

   `domain/checks/travel_data_checks.py` holds the checks that need collected external data: date-matched weather (advisory on forecast gaps), opening hours, and Route Review, which selects at most two explicitly long-distance legs, treats missing route evidence as advisory, and revises only verified routes over four hours.

   This split exists so the graph topology (10 small nodes plus one bounded revision loop) stays easy to read separately from the check rules (six independently testable domains); see `docs/DECISIONS.md` for the reasoning.

9. `backend/integrations/travel_data.py`

   Owns geographic evidence. The active Amap path geocodes the Travel Anchor, resolves plan activities with city-limited search plus exact normalized identity checks, collects restaurants and hotels, retains optional consumption/rating evidence, and computes distance facts. Similar-name or wrong-city activity POIs are omitted rather than relabeled with the planned name. Hotel consumption is labeled as reference-only, never live room price or inventory. Weather is no longer collected from Amap in the Planning Workflow. `DemoTravelDataProvider` supplies fixed Major Place coordinates for offline runs.

10. `backend/integrations/route_tool.py`

   Defines the standalone Amap Route Intelligence Tool. It prefers one exact contextual name among multiple Amap POIs, caches resolved places independently from route mode, then returns driving or public-transit route facts, cached results, or an explicit data gap. It intentionally does not judge route feasibility; that is the next workflow slice.

11. `backend/agent/rendering.py`

   Converts the structured workflow result into Chinese CLI text or Markdown. This keeps raw model JSON away from the user-facing output.

12. `backend/api/schemas.py`

   Defines the dedicated Web Contract. `PlanningRequest` validates required and positive values, the Day 1 ISO date, optional arrival/departure windows, allowed pace, nonblank text, and the first-phase Base-City destination boundary before the workflow can run. `app.py` applies the rolling horizon check before it builds real Providers. Region-level inputs such as `西藏` receive a correction asking for a city such as `拉萨`. `PlanningResponse` contains the date provenance, calendar date for every travel day, structured itinerary, cost estimate, checks, candidate status, adjustment guidance, and Markdown without exposing `WorkflowResult` directly.

13. `backend/api/presenters.py`

   Maps the existing `WorkflowResult` into `PlanningResponse` and calls the existing Markdown renderer. It also selects at most nine Major Places, accepts only parseable in-range Provider coordinates, preserves the original coordinate strings and global order, assigns one controlled Place Motif, and reports omitted Major Place names. This is the Web boundary that prevents raw Provider data, invented coordinates, viewport coordinates, prompts, and LangGraph state from leaking into the browser.

14. `backend/runtime/config.py`, `backend/runtime/logging.py`, `backend/runtime/planning_run.py`, and `backend/api/app.py`

   `config.py` loads project-local `.env` values without overwriting explicit shell variables, and `logging.py` configures concise console logs through `SMARTTRIP_LOG_LEVEL`. `planning_run.py` is the shared runtime seam: it maps Real or Demo Mode to complete adapter options, constructs DeepSeek/Amap or Demo adapters, invokes the Planning Workflow, and translates integration failures into a small runtime failure taxonomy. `app.py` defines the FastAPI application factory and `POST /api/plans`, but now limits itself to HTTP validation, Planning Request/Response translation, and HTTP error mapping. There is no browser-map proxy route. `SMARTTRIP_LOG_PAYLOADS=1` remains an opt-in local JSON snapshot of application request, state, and response.

15. `web/src/planning.ts` and `web/src/PlanResult.tsx`

   `planning.ts` owns the browser-side Planning API client, turns non-success HTTP responses into readable request errors, and downloads Markdown. `PlanResult.tsx` renders both accepted plans and clearly marked risky candidates as structured itinerary cards, cost categories, preference interpretation, checks, and adjustment suggestions. It deliberately does not render the raw Destination Research and weather-source panel: those facts still ground generation and checks, while the traveler-facing result stays focused on the itinerary and concise Check Summary. Its semantic cover and daily-card labels remain useful outside CSS; decorative `D1` badges are hidden from assistive technology so they do not change heading names. Its PDF action temporarily changes `document.title` to a sanitized plan-specific name such as `成都4日旅行计划`, opens the browser print dialog, and restores the workbench title afterward; browsers use that temporary title as the suggested PDF filename. `App.css` uses `@media print` to hide the workbench form and controls and reshape the same checked result into a mist-green organic cover, dominant spatial diagram, two-column summaries, and coordinated daily cards. The print rules never introduce photos, attraction-specific artwork, or a second source of itinerary content.

16. `web/src/ItinerarySpatialDiagram.tsx`

   Owns the deterministic illustrated SVG layout. It parses the Provider coordinate strings, applies monotonic `asinh` compression independently to longitude and latitude, places labels through a fixed candidate-and-overlap scoring pass, splits visible names across at most two lines, and derives one curved Sequence Connector solely from global place order. Traveler-facing Map Presentation contains no Route Overlay fields. Six reusable `<symbol>` definitions render controlled Place Motifs. Mist-green paper texture, layered leaf terrain, botanical marks, lake-gray-green coordinate anchors and forest-green Sequence Connectors share the same visual tokens on screen and in print. A mobile-only number index keeps full names readable at narrow widths. One place is centered without a connector, while `PlanResult.tsx` owns omitted-name and zero-place Spatial Evidence Fallbacks.

17. `web/src/App.tsx`, `web/src/calendar.ts`, `web/src/index.css`, and `web/src/App.css`

   `App.tsx` defines the React workbench shell and its organic, nature-led identity. It collects the Travel Requirement, gives the Day 1 date both a browser `min` boundary and a submit-time Chinese error for dates before the user's local today, then calls the API only after the complete form is valid. `calendar.ts` formats the user's local calendar components as `YYYY-MM-DD`; it deliberately does not slice a UTC timestamp, which can become yesterday or tomorrow near a timezone boundary. The workbench shows explanatory waiting stages for a single active request, keeps request errors without clearing form inputs, and chooses between the landscape empty state and structured success result. `index.css` owns the page-wide sand, paper, olive, forest, and clay tokens. `App.css` scopes seven cooler journey tokens to `.result`, so generated plans and A4 print use mist white, leaf green, lake gray-green, forest emphasis, and pale green borders while the surrounding workbench keeps its warm natural shell.

18. `backend/cli/__main__.py`

   Wires CLI flags to the same Planning Run runtime used by FastAPI. `--demo chengdu`, `--demo shanghai`, and `--demo difficult` run fixed local scenarios. `--demo none` collects and confirms custom requirements before adapter setup. `--provider deepseek` reads the DeepSeek settings, `--travel-data amap` reads the Amap settings, and `--web-intelligence tavily` reads the Tavily settings; selecting DeepSeek defaults the last option to Tavily. Run it with `uv run python -m backend.cli`.

## Test Map

- `tests/domain/test_stay_segment_contract.py` verifies the exactly-one Stay Segment domain invariant.
- `tests/cli/test_cli_planning_workflow.py` verifies the visible CLI and structured workflow skeleton.
- `tests/integrations/test_deepseek_generation.py` verifies the DeepSeek request shape, one-shot structure repair, clear configuration failures, DeepSeek-backed preference interpretation, and preference normalization through the workflow.
- `tests/integrations/test_amap_travel_data.py` verifies fake Amap responses, clear Amap configuration failures, structured travel data collection, city-limited exact activity identity, and non-POI activity filtering before Amap distance estimation.
- `tests/integrations/test_tavily_web_intelligence.py` verifies bounded focused searches, original-text/tag retention, Bearer authentication, cache reuse, source retention/ranking, exact-date weather parsing, missing/stale publication gaps, equally authoritative conflicts, malformed responses, timeout behavior, transient retries, and HTTP quota errors.
- `tests/domain/test_cost_estimation.py` verifies occupancy/night arithmetic, local consumption baselines, outlier filtering, one-day lodging, fallbacks, provenance, confidence, and total arithmetic.
- `tests/agent/test_travel_intelligence_workflow.py` verifies the full evidence order, Tavily reuse, plan-dependent Amap recollection, model-cost replacement, and cost recomputation across revision.
- `tests/agent/test_budget_workflow.py` verifies budget ranges, over-budget revision, retry limits, missing budget, missing estimates, and range-crossing advisory behavior.
- `tests/agent/test_travel_data_checks.py` verifies weather risk grading, distance filtering, confirmed-closure, and opening-hours advisory behavior through the public workflow.
- `tests/cli/test_clarification_workflow.py` verifies requirement clarification through the CLI, complete input, interactive collection, confirmation behavior, and pace behavior.
- `tests/cli/test_cli_provider_errors.py` verifies that missing DeepSeek or Amap configuration exits cleanly without a traceback.
- `tests/agent/test_planning_failure.py` verifies retry-limit failure, risky candidate marking, manual adjustment suggestions, and the intentionally difficult demo scenario.
- `tests/agent/test_preference_checks.py` verifies provider-backed preference interpretation, rule fallback, and full, partial, and missing preference coverage behavior.
- `tests/agent/test_langgraph_workflow.py` verifies the public LangGraph node structure and public workflow result behavior.
- `tests/domain/test_date_aware_requirements.py` verifies inclusive date-range boundaries across a month transition, deterministic Demo dates, calendar dates on days, boundary windows, and conservative missing-window guidance.
- `tests/integrations/test_weather_coverage.py` verifies Web Travel Intelligence weather-before-generation ordering, DeepSeek planning context, full/partial/empty Forecast Coverage, and date-specific hazardous weather checks; one legacy Amap parser test remains only to guard backward-compatible utility behavior outside the active workflow.
- `tests/agent/test_route_review.py` verifies that ordinary urban legs do not call the Route Tool, missing critical-route evidence stays advisory, and verified long routes retain advisory/failure thresholds.
- `tests/integrations/test_route_tool.py` verifies exact contextual POI selection, place caching across route modes, route parsing, ambiguity, and query-budget gaps.
- `tests/api/test_planning_api.py` verifies the complete successful Planning Response, including its one Stay Segment, absence of traveler-facing Route Overlays and browser-map proxy routes, Date Range rejection before a Planning Run, API request validation, Real Mode runtime options, and stable configuration/provider/timeout error bodies at the FastAPI route seam. It intentionally avoids the deprecated `TestClient` path in the installed FastAPI/httpx combination and directly invokes the validated route function.
- `tests/runtime/test_planning_run.py` verifies Real/Demo adapter profiles, adapter assembly before workflow invocation, and the runtime configuration/provider/timeout failure taxonomy.
- `web/src/App.test.tsx` verifies that a user can submit the form and read structured itinerary, recognize the semantic booklet cover and daily-card boundaries, correct a rejected region-level destination, see a single active request's explanatory progress, manually retry a service error, and read omitted-name, one-place, zero-place, and Risky Candidate spatial states through the Web Client. It also guards the image-free booklet boundary and ensures internal Travel Intelligence sources are not rendered as a traveler-facing panel.
- `web/src/ItinerarySpatialDiagram.test.tsx` verifies compass ordering, nonlinear cluster spacing, all six reusable Place Motifs, global numbering, organic terrain and botanical layers, and two-line long-name accessibility through the rendered component boundary. Playwright screenshot baselines cover deterministic collision layout and the shared screen/print map styling as traveler-visible output.
- `tests/cli/test_docker_build_run_script.py` verifies that the one-command Docker workflow rejects missing keys before invoking Docker, retries a transient Compose failure, starts the stack on distinct frontend/backend ports, and reads environment files as data without executing them as shell scripts.

## Running and Verification

All commands for local startup, real and Demo modes, Docker build/run, testing, smoke checks, and diagnostic logs live in [RUNBOOK.md](RUNBOOK.md). `scripts/docker-build-run.sh` is the safe one-command local Docker path: it validates both environment files, retries a transient Compose build/start failure up to three times, and starts the frontend, backend, and Qdrant services. Keep the runbook as the single source of truth when commands change.

`npm run test:e2e` starts an explicit Demo API and Vite server, then uses Playwright Chromium to verify a desktop success plan, a mobile risky candidate, deterministic one-place/zero-place Spatial Evidence Fallbacks in print, and a nine-place stress diagram with clustered coordinates, a distant outlier, and long Chinese names on desktop screen, mobile screen, desktop print, and mobile print. Screenshot baselines live under `web/e2e/planning-workbench.spec.ts-snapshots/`; boundary fixtures derive from the real Demo API response and never call external Providers.

The `Dockerfile` is a multi-target build. Node first produces `web/dist`; the Compose `frontend` target copies it into Nginx, while the `backend` target installs locked Python and RAG dependencies and runs FastAPI. `--no-install-project` is intentional because this application runs directly from copied source rather than an installed wheel, and it prevents the dependency layer from trying to install a local project that has not been copied yet.

Read `compose.yaml` with `deploy/nginx.conf` to understand the deployed request path: browser → Nginx `frontend` → `/api` proxy → FastAPI `backend`. Qdrant uses a named volume; the SQLite manifest uses the `data/runtime` bind mount. `knowledge-indexer` is behind the `tools` profile so ordinary application startup cannot accidentally regenerate paid embeddings.

## Standalone Agent Guide

Start at `docs/agent-guide/index.html` when you want to understand or update the newcomer-facing project explanation. It is a plain HTML/CSS/JavaScript document and is deliberately independent of React, Vite, FastAPI, and Docker. `script.js` mirrors the thirteen nodes registered by the node table in `backend/agent/workflow.py`; each contract records the State fields read and written plus the reason the node exists. Keep those names and branch descriptions synchronized whenever the LangGraph topology changes. `styles.css` owns the isolated visual system and responsive graph rail.

Open `docs/agent-guide/workflow.drawio` for the editable engineering view. Its first page follows the complete Runtime → LangGraph → checked result flow, including the parallel Tavily/RAG join and both revision branches; its second page expands every network boundary from a workflow node through the concrete Python adapter to DeepSeek, Amap, Tavily, ModelScope, or Qdrant. The third page is the newcomer-friendly overview: it compresses the same behavior into five business stages and one revision loop while still naming each model, data source, and deterministic-code boundary. Keep all three pages aligned with `backend/runtime/planning_run.py`, `backend/agent/workflow.py`, and the integration methods named inside the diagram.

`tests/docs/test_agent_guide_static.py` protects the standalone-file and service-boundary contract. `web/e2e/agent-guide.spec.ts` opens the local `file://` document on desktop and mobile, proves the graph is discoverably scrollable on a narrow screen, and verifies that selecting a node changes its State contract. The deployed Nginx configuration explicitly returns 404 for the retired `/agent-guide` path. The page explains the current synchronous run; it must not present its selection interaction as a live backend trace.

## Destination Knowledge Data

Start with `data/knowledge/README.md`, then inspect `sources.json`. The Markdown files `05-新疆目的地特色知识库.md` and `06-西藏目的地特色知识库.md` are reviewed, RAG-ready destination knowledge. Files under `.scratch/xhs-*-destination-research.md` preserve the first-pass evidence cards. The `xhs-*-coverage-gap.md` files record geographic blind spots and search units; the `xhs-*-expansion-research.md` files record second-pass regional evidence and explicit rejections. `xhs-xinjiang-food-research.md` is a third, food-specific evidence layer: it keeps regional food names and preparation clues separate from volatile shop rankings, prices and addresses.

The important boundary is discovery versus fact. Social posts supply traveler observations and candidate topics; official sources support history, heritage and institutional claims; a later live-data layer must supply opening, weather, road, price and business status. Rejected or degraded evidence must not silently become a confident recommendation. Knowledge chunks follow each place's distinctive character rather than a fixed attraction/food/culture schema, and the planning workflow—not the knowledge file—owns itinerary construction.

Read `backend/knowledge/ingestion.py` next for the RAG ingestion seam. `load_destination_chunks()` parses scalar Markdown front matter, turns each recommendation-ready `##` section into one `KnowledgeChunk`, excludes source, rejected, and research-only sections, and derives a stable province/autonomous-region `region_key`. `backend/integrations/embeddings.py` is the ModelScope adapter: it calls the OpenAI-compatible Qwen3 Embedding endpoint, hides the provider-safe batch size, retries only explicit HTTP 429 responses with bounded backoff, and rejects wrong counts or non-1024-dimensional output.

`scripts/index_knowledge.py` is the operator entry point. It creates the schema 2 `smarttrip_destination_knowledge` Qdrant collection with 1024-dimensional Cosine vectors, reads the reviewed Xinjiang and Tibet Markdown, uses stable UUIDs, and upserts all 36 chunks with `region_key`, review state, content and provenance. Use `--recreate` only for an explicit collection schema upgrade.

Read `backend/integrations/destination_knowledge.py` for the online retrieval adapter. It first counts reviewed Payloads under the Amap-resolved `region_key`; an uncovered region returns no knowledge without an Embedding request. Covered regions use the same Qdrant filter for Top-K retrieval and re-check every returned Payload defensively. LangGraph runs this branch beside Tavily, asks the Planning Provider to fail-closed on destination/preference relevance, then joins both evidence streams into one `PlanningContext` before `generate_plan`.

`backend/knowledge/index_manifest.py` owns document-level index state in the ignored local SQLite file `data/runtime/knowledge-index.sqlite3`. One row per `source_path` stores the complete Markdown SHA-256, the successful UTC indexing time, and expected Chunk count. `scripts/index_knowledge.py --status` compares that row with the current file and an exact filtered Qdrant count; Chunk Payloads therefore do not duplicate document-level hash and timestamp fields.
