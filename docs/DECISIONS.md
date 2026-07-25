# Decisions

## 2026-07-22: Preserve Preference Nuance and Reject Weak Provider Identity

Decision: The normalized Travel Requirement keeps the user's original preference text beside Preference Tags. Tavily searches use both. Weather evidence requires a parseable publication date no more than seven days old at retrieval. Amap activity resolution limits search to the requested city and accepts only an exact normalized place-name match; otherwise the activity stays off the spatial diagram.

Reasoning: Review found three ways precise-looking output could outrun its evidence: normalization erased dislikes and nuance, a first fuzzy POI match could inherit the planned name and coordinates, and an old or undated weather page could become a forecast. Each fix preserves uncertainty rather than manufacturing certainty.

Lesson: Normalization should add a stable interpretation without destroying user input, and Provider evidence needs identity and freshness checks before presentation.

## 2026-07-21: Split Tavily Web Evidence From Amap Geographic Evidence

Decision: Tavily now supplies source-linked Destination Research and exact-date Weather Coverage before generation. Amap remains authoritative for place identity, hotel/restaurant POIs, coordinates and routes. Search snippets never supply trusted coordinates, and missing or conflicting date evidence remains advisory.

Reasoning: Discovery, weather evidence, and geographic identity fail differently. One broad Provider interface made a successful search look stronger than it was and encouraged Amap weather wording throughout the workflow. Separate interfaces let each source own only the facts it can support.

Lesson: Provider boundaries should follow evidence semantics, not the convenience of having one API client.

## 2026-07-21: Recompute Explainable Costs After Geographic Collection

Decision: The Planning Provider no longer owns the authoritative Cost Estimate. A pure Cost Estimation module derives rooms, nights, meal assumptions, five category ranges, calculation bases, evidence types, and confidence/fallback labels from the requirement and Amap consumption evidence. Every revision recollects plan-dependent Amap data and recomputes costs before budget checking.

Reasoning: A model-written total cannot prove its own budget compliance, and a revised lodging area cannot be checked with the old area's price evidence. Central formulas make odd traveler counts, one-day trips, outliers, and missing samples testable without network access.

Lesson: Generation proposes; evidence informs; deterministic code calculates and judges.

## 2026-07-19: Split Check Rules Out of `backend/agent/workflow.py`

Decision: Move the six deterministic check rules (budget, pace, preference, boundary-time, weather, route review, opening hours) and the boundary-day/date-plan shaping helpers out of `backend/agent/workflow.py` into `backend/domain/checks/core_checks.py`, `backend/domain/checks/travel_data_checks.py`, and `backend/domain/plan_shaping.py`. `workflow.py` keeps only the LangGraph `StateGraph` definition and thin node functions that read/write State and call these pure functions.

Reasoning: The LangGraph topology itself (9 linear nodes, one bounded revise loop, two deterministic routing predicates) was already simple and predictable; the actual complexity was a 1065-line file mixing that topology with unrelated business-rule implementations. Splitting by responsibility, not by weakening the graph, keeps the orchestration easy to read on its own and makes each check domain independently testable without scrolling past unrelated rules. All existing public-API tests (`run_planning_workflow`, `build_planning_graph`) passed unchanged after the split, confirming it was a pure refactor.

Lesson: "Agent design is too complex" can mean two different things: an unpredictable graph (dynamic routing, unbounded loops, LLM-decided control flow) or an oversized file. Diagnose which one before changing anything — simplifying the wrong layer would have meant removing genuinely useful guardrails (the bounded revise loop, deterministic routing) instead of fixing the real problem (module boundaries).

## 2026-07-17: Cool the Plan and Map Without Recoloring the Whole Workbench

Decision: Keep the nature-led page shell, typography, layout, and organic SVG language, but move the generated plan, Spatial Diagram, and print booklet from warm paper to a spring-atlas palette. Scope seven journey colors to `.result`: mist white, map mist, card white, leaf green, lake gray-green, forest emphasis, and a pale green border. Use clay only for small food and warning cues; use the named journey colors for day numbers, costs, map nodes, terrain, and print borders.

Reasoning: The earlier sand surfaces, translucent olive layers, and clay accents blended into a yellow-brown result because the warm colors occupied most of the generated-plan area. Recoloring the entire workbench would discard the preferred organic identity, while changing only isolated accents would not overcome the large warm backgrounds. A scoped result palette changes the perceived season without changing information architecture or geographic meaning.

Lesson: Perceived color is driven mainly by surface area and color interaction, not by the number of green tokens in a stylesheet. When screen and PDF share a visual component, update their palette contract and screenshot baselines together.

## 2026-07-17: Restore the Nature-Led Organic Workbench

Decision: Restore the complete workbench and itinerary booklet presentation from commit `080f82e`, the final morning version before the Material redesign. Use warm sand and paper surfaces, forest and olive greens, restrained clay accents, irregular botanical geometry, layered hills, and the organic Spatial Diagram across screen, mobile, and print. Preserve all later service, Agent Guide, RAG, and workflow changes.

Reasoning: The nature-led interface fits a travel-planning product more specifically than the later generic purple route-board system, and it is the preferred product direction. Git history already contains a coherent implementation and matching visual baselines, so restoring that known state is safer and smaller than manually recreating its appearance.

Lesson: When a visual direction changes but behavior does not, restore the complete tested presentation layer as one unit. Theme tokens, SVG language, empty/loading states, result cards, mobile layout, and PDF baselines must move together, while unrelated product logic remains forward-only.

## 2026-07-17: Move the Agent Guide Outside the Runtime Service

Decision: Supersede the deployed `/agent-guide` route with a standalone document under `docs/agent-guide/`, built only with HTML, CSS, and JavaScript. The Docker frontend returns 404 for the retired route; readers open `index.html` directly in a browser without starting React, FastAPI, Qdrant, or Compose.

Reasoning: The guide is project documentation, not application behavior. Publishing it through the product made a learning aid part of the runtime surface and required the whole service stack for content that has no API dependency. A self-contained local page keeps the interaction and responsive presentation while making its ownership and operating cost explicit.

Lesson: Documentation can be interactive without becoming a product route. Put executable product behavior in the service and code-aligned explanations beside the repository documentation, then test the boundary so an SPA fallback cannot silently republish a retired path.

## 2026-07-17: Explain the Agent Through a Code-Aligned Web Route

Decision: Add a standalone newcomer explanation at `/agent-guide`, implemented under `web/src/agent-guide/` and built with the existing Vite application. Mirror the nine current LangGraph nodes as interactive explanation data: each node exposes the State it reads, the State it writes, and why it exists. Present design rationale and known limitations alongside the graph, and link the guide bidirectionally with the planning workbench.

Reasoning: A static Mermaid diagram explains topology to developers but does not give a first-time visitor enough context to understand product boundaries, provider responsibilities, State mutation, or why a failed plan is still returned. A page inside the deployed web client is discoverable, responsive, and tested with the same toolchain without creating a second frontend that can drift. The State inspector is deliberately described as a static contract because the current synchronous Planning API does not stream real LangGraph events.

Lesson: An architecture explanation earns trust only when it teaches both the reason for the design and the edges it does not cover. Tie visible node names to executable code, and label a conceptual visualization before users can mistake it for runtime telemetry.

## 2026-07-17: Retry Transient Compose Build Failures at the One-Command Boundary

Decision: Let `scripts/docker-build-run.sh` retry the complete Compose build/start command up to three times, with short 4-second and 8-second delays. Preserve the final nonzero exit status after three failures; direct `docker compose` commands remain unchanged.

Reasoning: Resolving an unchanged official Nginx image failed once because Docker Hub timed out, then the exact same pull succeeded. That failure is outside the application and is safe to retry, while retrying at the one-command boundary also covers transient registry and dependency-download failures without adding provider-specific mirror configuration. A small fixed limit prevents a genuine Dockerfile or compilation error from looping indefinitely.

Lesson: Retry a transient infrastructure operation at the boundary users actually invoke, but keep the retry bounded and keep persistent failures visible.

## 2026-07-11: Repair One Structurally Invalid Model Plan Before Failing

Decision: When DeepSeek returns content that is valid JSON but cannot be converted into the project's `StructuredTravelPlan`, `DeepSeekPlanningProvider` makes exactly one additional structure-repair request using that candidate as input. The repaired result must still parse into the same strict dataclasses and then pass the ordinary LangGraph checks. A second invalid result remains a 502 provider error; network, configuration, and timeout errors do not enter this repair path or fall back to Demo data.

Reasoning: `response_format: json_object` ensures JSON syntax more reliably than it ensures the nested travel-plan contract. Real responses followed an earlier example by placing budget metadata inside the only Stay Segment, while the parser expected it at the top level; a repair response also used a single Stay Segment object instead of an array. Rejecting every equivalent shape immediately made the real product brittle; accepting it without normalization and revalidation would make later budget, weather, and route checks unreliable. The Provider now normalizes these unambiguous single-segment forms first, and keeps one bounded repair only for remaining structural drift.

Lesson: JSON validity and domain-schema validity are different guarantees. Let the model correct a small external-format drift once, but let project-owned parsing and checks remain the final authority.

## 2026-07-11: Render Maps From Reviewed Server Evidence

Decision: The Planning API returns a dedicated Map Presentation with display-safe, day-ordered resolved places and overlay type. The browser loads Amap JavaScript using a separately built public browser Key, configures a same-origin `serviceHost`, and lets FastAPI append `AMAP_JS_SECURITY_CODE` through a restricted `/_AMapService` proxy. It never calls Amap place search or route planning. Missing configuration or map failure degrades only the visualization.

Reasoning: Repeating provider calls in the browser would spend duplicate quota and could render a route different from the one reviewed by the Agent. Separating the public browser Key from `AMAP_KEY`, while retaining the paired JS security code on the server, preserves both provider boundaries and supports current Amap JS API authentication.

Lesson: Maps are persuasive, so their evidence boundary needs to be stricter than a decorative visualization. The textual itinerary remains authoritative when map data is incomplete.

## 2026-07-11: Review Route Burden With Time Evidence, Not Fixed Distance

Decision: LangGraph reviews at most two consecutive activity legs whose names or rationales contain explicit long-distance signals such as cross-region travel, one-way distance, kilometers, journey duration, or a same-day return. More than two hours is a Route Burden Advisory and verified travel over four hours enters the revision loop. Missing or ambiguous route evidence, including query-budget exhaustion, is advisory rather than failed. Meals, ordinary urban legs, arrivals, hotel/rest, luggage, and return activities are excluded. Natural-scenery legs ask transit first, then may use a clearly labeled driving-time assumption.

Reasoning: Raw kilometers cannot distinguish a scenic experience from an accidental cross-region jump, but querying every adjacent city attraction makes ordinary POI ambiguity consume the whole route budget and incorrectly fail the plan. Travel time is closer to the daily feasibility question, while absent provider evidence is uncertainty rather than proof of an unreasonable route.

Lesson: Replacing a simple rule does not mean removing guardrails. Keep an explicit evidence threshold and present long-but-feasible trade-offs as choices rather than automatic failures.

## 2026-07-11: Keep Route Facts Separate From Route Judgment

Decision: Introduce `AmapRouteIntelligenceTool` as a standalone capability that accepts contextual place references and returns resolved endpoints, route distance, duration, optional geometry, or an explicit evidence gap. It caches identical queries per run and enforces a logical query budget. It does not decide whether an itinerary passes.

Reasoning: Amap can establish facts about one route, but whether a route is worthwhile depends on the day's activities, scenic intent, and return-to-base burden. Selecting the first same-named POI would also create precise-looking but untrustworthy evidence, so missing or ambiguous place matches become data gaps.

Lesson: A tool should be narrow enough to make its facts auditable. Let deterministic code protect provider use and let the later planning review interpret facts in context.

## 2026-07-11: Match Weather Facts to Travel Dates

Decision: Amap weather is collected as a dated coverage set before real plan generation. The planning model receives only those dated facts and explicit gaps. After generation, the workflow matches every calendar-dated Travel Day to its own forecast; absent coverage is advisory, never passed.

Reasoning: The earlier implementation took the first forecast cast and used it for the entire itinerary. That could label a future multi-day plan as weather-safe using a forecast for a different date. Separating early weather coverage from later POI/distance collection preserves the model context without duplicating Amap weather calls.

Lesson: A Provider response is not automatically evidence for every question in a plan. Evidence has a scope, and code must retain that scope all the way to the user-facing check.

## 2026-07-11: Treat Day 1 as a Required, Near-Term Activity Date

Decision: `TravelRequirement` and the Web/CLI API contract require a `start_date` for the first activity day at the destination. The full inclusive range must be from today through the following 30 calendar days. Arrival and departure availability are optional and use the shared `上午` / `下午` / `晚上` vocabulary.

Reasoning: A trip without its activity date cannot honestly connect itinerary, weather, seasonal suitability, or opening information. Limiting the initial version to a short rolling horizon keeps the product inside a period where later weather coverage can be handled credibly. The API validates the range with an injectable clock before constructing the real DeepSeek or Amap Providers, so an invalid form cannot consume quota.

Lesson: A date field is not a display detail. Once it controls what external information can be trusted, it belongs in the core requirement contract and must be validated at the earliest boundary.

## 2026-07-11: Separate Checked Candidate Content From Boundary-Day Presentation

Decision: The workflow keeps a date-stamped candidate plan for preference, weather, distance, and opening-hours checks, while a separate presentation copy reserves first-day arrival and final-day departure logistics.

Reasoning: The first implementation applied conservative boundary transformation before external checks. That made a one-day weather test stop seeing its outdoor activity because it had been replaced by arrival logistics. The user-facing itinerary should be conservative, but deterministic checks still need the full proposed activity set to make a meaningful decision.

Lesson: Presentation transforms must not silently change the evidence used by validation. When the two purposes differ, represent both deliberately rather than relying on mutation order.

## 2026-07-11: Present Checked Itineraries on an Amap Itinerary Map

Decision: Add an optional interactive Itinerary Map with Amap JavaScript API. The map will show day-filtered, numbered Resolved Places and provider-backed Route Overlays, while structured itinerary cards remain the authoritative plan. The Planning API returns a dedicated Map Presentation derived from the same evidence reviewed by the Agent; the browser renders it without repeating POI search or route planning. It appears as a stable full-width band below the result heading and any risk warning, and synchronizes day selection with itinerary cards. A separate operator-configured browser map key is used instead of exposing the server Web Service key or asking travelers for credentials. Missing map configuration, SDK failure, or an unresolved marker degrades only the visualization and never changes the Planning Result.

Reasoning: A hand-drawn Canvas can show relative points but cannot honestly represent roads, terrain, or route geometry. Amap already supplies the project's domestic place and route facts, and its JavaScript API can render the matching base map, markers, and polylines. Keeping cards authoritative prevents a visualization or client-map failure from changing planning semantics.

Lesson: A route visualization should share the coordinate system and provider identity of its evidence. Use a schematic only when it is clearly labeled as one.

## 2026-07-11: Collect Weather Deterministically Before Model Route Tools

Decision: LangGraph will always collect available Amap forecast data after normalizing the Travel Anchor and Travel Date Range and before candidate generation. The model cannot skip weather collection. Route lookup remains post-generation because the relevant place pairs and their long-distance signals emerge only after a candidate itinerary exists.

Reasoning: Weather lookup inputs are already known from the requirement, so delegating whether to query them to the model would add cost and allow accidental omission. Route inputs are discovered during planning and need semantic selection. Keeping those triggers separate makes forecast coverage reliable while reserving route calls for explicit long-distance legs.

Lesson: Tool ownership should follow when its inputs become knowable. Fixed facts belong in deterministic collection; emergent questions belong in the Agent loop.

## 2026-07-11: Use Amap Route Tools With Model Review and Structural Guardrails

Decision: Replace the fixed 15-kilometer Distance Check with a Route Intelligence Tool backed by Amap route planning. The Tool returns structured route facts without judging them; the workflow selects a bounded set of explicit long-distance legs and the planning model receives verified over-four-hour failures during revision. Provider-wide failures remain service errors, while missing or ambiguous route evidence remains advisory. Tool calls, mode comparisons, POI identifiers, and raw routes stay internal; users see only material long-route guidance.

Reasoning: Fixed distance cannot distinguish a scenic loop from an accidental cross-city jump, while a model without real route evidence can invent travel feasibility. Letting the same model declare an unsupported route passed would also erase the project's generation/check boundary. The hybrid keeps semantic travel judgment flexible, grounds it in provider facts, and reserves hard failures for structural contradictions rather than arbitrary kilometer limits.

Lesson: Tools should provide evidence, models should interpret intent, and code should protect invariants. None of the three should pretend to own the others' knowledge.

## 2026-07-11: Structure Plans as Stay Segments Before Supporting Multi-Base Trips

Decision: Change the structured plan and web contract to contain an ordered Stay Segment list. Each segment owns one Travel Anchor, one Lodging Base, and consecutive Travel Days. The current workflow must still produce and validate exactly one segment; multiple segments and Transfer Days remain deferred.

Reasoning: The existing top-level destination, lodging area, and day list make one lodging base a permanent structural assumption. Introducing the segment boundary while there is no stored-plan database or external API consumer costs less than migrating the Provider output, workflow, API, renderer, and Web Client after they have accumulated more dependencies. A one-element list is a small present cost that preserves the already agreed Multi-Base direction without implementing it early.

Lesson: Reserving a boundary is different from building the future feature. Model the stable unit now, then keep current behavior narrow through validation.

## 2026-07-10: Ship the First Web Version as One FastAPI Service

Decision: Build the React client in a Node Docker stage, copy `web/dist` into the final Python image, and let FastAPI serve `/assets` plus the SPA fallback after registering `/api`. Development remains Vite plus FastAPI with a proxy; the deployed artifact is one Docker service and one origin.

Reasoning: One production origin removes CORS configuration and makes the public contract clear: API routes remain API routes, while all client paths receive the React entry document. Separating the build stage keeps Node tooling out of the final runtime image. Runtime mode and provider credentials remain environment variables so neither is embedded in compiled browser assets or the image.

Lesson: A combined deployment should combine delivery, not responsibilities. The browser still owns interaction and FastAPI still owns secrets and planning; Docker simply packages their verified boundary together.

## 2026-07-10: Render Planning Failure as a Risky Candidate, Not a Broken Page

Decision: A `planning_failure` response remains HTTP 200 and renders its candidate itinerary beneath a prominent `风险候选计划` banner. The result uses no successful wording, exposes failed checks and manual adjustment suggestions, and keeps generated cards read-only. Requirement editing and a new workflow run are the sole correction path.

Reasoning: The workflow may complete honestly while still failing budget, weather, distance, or opening constraints. Hiding its candidate loses useful work, while styling it like a passing plan would make deterministic checks meaningless. Editing a generated card locally would create an unchecked hybrid result.

Lesson: A completed domain failure is still valuable information. Preserve it for explanation, but make its safety status impossible to confuse with acceptance.

## 2026-07-10: Test the API Boundary Without the Deprecated TestClient Adapter

Decision: Planning API tests validate `PlanningRequest` directly and invoke the registered `POST /api/plans` route function after request validation. They no longer use FastAPI's deprecated `TestClient` adapter in this environment; known service errors return their stable `JSONResponse` directly from the route.

Reasoning: The installed FastAPI/httpx combination warns that its `TestClient` adapter is deprecated and blocked on exception-response tests, even though the route's Provider and error-mapping logic is deterministic. The test boundary remains the API contract, but it no longer depends on an unstable in-process transport implementation.

Lesson: A framework test helper is not the product boundary. When an adapter becomes unreliable, test the request model and registered route behavior directly rather than accepting slow or hanging automation.

## 2026-07-10: Log Planning Lifecycle Events Without Logging Sensitive Provider Data

Decision: The backend uses standard Python logging for API request boundaries, LangGraph workflow nodes, DeepSeek request summaries, and Amap collection/retry summaries. `SMARTTRIP_LOG_LEVEL` controls console verbosity, defaulting to `INFO`; `DEBUG` adds endpoint and retry detail. Logs include safe operational context such as destination, day count, provider class, node outcome, check status, revision count, and error category, but exclude API keys, authorization headers, full preference text, prompts, raw model output, and raw Amap payloads.

Reasoning: Agent runs cross several layers, so a terminal error alone cannot show whether the issue occurred during requirement normalization, model generation, external data collection, checking, or revision. Logging the whole request would make debugging easier at the cost of exposing secrets and private user intent. Event summaries provide the useful causal trail while keeping the provider boundary safe to share in a terminal log or bug report.

Lesson: Observability is part of product reliability. Record the decision path and the category of failure, not every byte that passed through the system.

## 2026-07-10: Make Web Service Errors Stable and Human-Actionable

Decision: The Planning API returns every non-domain error as `{ "error": { "code", "message" } }`. Validation uses 422; unavailable real-service configuration uses 503; provider failures use 502; timeouts use 504; unexpected server failures use 500. Real Mode is the default and explicitly constructs DeepSeek plus Amap; it never falls back to Demo Mode. The Web Client shows explanatory stages while a single synchronous request is active, then leaves the requirement in place for manual retry after an error.

Reasoning: A real planning service has failure modes that are different from `planning_failure`: the latter is a completed, inspectable planning result, while the former has no trustworthy itinerary to show. A stable error shape keeps the browser free of provider-specific parsing and prevents a missing key or rate-limited upstream call from masquerading as a normal plan. Keeping the form values is especially important after a request that may have taken time or cost money.

Lesson: Reliability starts with honest boundaries. The UI can make waiting understandable, but it must neither invent live progress nor hide a real service problem behind sample data.

## 2026-07-10: Exclude Specific Hotel and Restaurant Candidates From the First Web Response

Decision: The first Planning Response includes the recommended lodging area and itinerary meal suggestions, but excludes specific hotel candidates, restaurant POI candidates, and raw POI lists. The Web Client does not present those candidates as recommendation cards in the first phase.

Reasoning: The current provider can collect candidate POIs, but the product does not have reliable price, inventory, complete opening-hours coverage, or a ranking model that proves suitability. Displaying specific businesses would visually imply a stronger recommendation than the checks can support. Lodging area and meal suggestions remain useful planning guidance without making transaction-like claims.

Lesson: Data availability is not recommendation quality. Only expose a candidate when the product can explain why it is suitable and what has or has not been verified.

## 2026-07-10: Keep Automated Tests Deterministic and Real API Smoke Tests Explicit

Decision: Planning API tests use fake providers, Web Client tests use controlled fixtures, and browser end-to-end tests run with an explicitly configured Demo Mode. Calls to real DeepSeek and Amap services run only through an explicit smoke-test command or manual acceptance flow, not through the default test suite or CI.

Reasoning: Automated tests must be repeatable, fast, free from provider quotas, and safe to run without secrets. Real integrations still require proof, but network variability and model nondeterminism make them unsuitable as the default correctness signal. Separating deterministic automation from opt-in smoke tests preserves both reliability and integration confidence.

Lesson: Test the contract continuously and the external service deliberately. A stable fake proves application behavior; an explicit smoke test proves the provider wiring.

## 2026-07-10: Keep the First Web Planning Run Single and Non-Cancellable

Decision: The first Web Client allows one active Synchronous Planning Run at a time, disables repeat submission while waiting, does not expose a cancel action, and does not automatically retry failed requests. Provider failures and timeouts produce a clear error, after which the user may manually retry.

Reasoning: The existing workflow and provider clients perform blocking calls. A browser cancel control could stop waiting without reliably stopping the server-side provider call, while automatic retries could duplicate paid model or travel-data requests. Honest progress messaging and manual retry preserve the simple synchronous boundary without claiming cancellation guarantees the system does not have.

Lesson: A control should only promise behavior the whole stack can honor. True cancellation belongs with a cancellable asynchronous job model, not a cosmetic button around blocking work.

## 2026-07-10: Make Local and Docker Execution the First Web Acceptance Target

Decision: The first web phase is complete when the real Planning Workflow runs end to end through the local Web Client and Planning API and the built application can start as one Docker service. Anonymous public access, rate limiting, usage quotas, and internet abuse protection are deferred to a later deployment phase.

Reasoning: Real provider credentials create financial and operational exposure when an unauthenticated endpoint is published. Adding public-access safeguards now would expand the first front-end/back-end integration into an identity, quota, and operations project. Local and protected Docker execution still proves the complete product path without pretending the service is ready for unrestricted traffic.

Lesson: "Deployable" and "safe for anonymous public use" are different milestones. State the acceptance environment explicitly so infrastructure scope cannot expand unnoticed.

## 2026-07-10: Develop Separately but Deploy the Web Client With FastAPI

Decision: During development, run Vite and FastAPI as separate processes and proxy `/api` calls from Vite to FastAPI. For a built deployment, FastAPI serves both the Planning API and the compiled React files from `web/dist`, so users access one origin and one service.

Reasoning: Separate development processes preserve normal frontend tooling and fast refresh. A single built deployment avoids production CORS configuration, keeps provider secrets behind the server boundary, and gives a portfolio reviewer one URL to run or visit. Independent frontend scaling is unnecessary for the current demonstrable-agent scope.

Lesson: Development topology and deployment topology can serve different needs. Optimize the former for feedback speed and the latter for operational clarity.

## 2026-07-10: Never Silently Replace Real API Failures With Demo Data

Decision: Backend Runtime Configuration explicitly selects `real` or `demo`, with `real` as the default. Missing credentials, provider failures, and timeouts in Real API Mode return clear service errors. Demo Mode runs only when a developer explicitly configures it. The Web Client exposes neither mode/provider controls nor secret inputs.

Reasoning: Silent fallback would make a fixed itinerary look like a successful real planning result, undermining the project's main claim and hiding operational failures. Explicit modes preserve trust: Real API Mode proves the actual integration, while Demo Mode remains a deliberate tool for offline walkthroughs and deterministic tests.

Lesson: Resilience must not falsify provenance. A fallback is only honest when the system and its operator intentionally select it rather than quietly substituting it for a failed real result.

## 2026-07-10: Include Server-Rendered Markdown in the Planning Response

Decision: The Planning API uses the existing Python `render_markdown` function to produce the Plan Export and includes it in the Planning Response as a `markdown` field. The Web Client downloads that string without reconstructing the itinerary. The first version does not add a separate export endpoint.

Reasoning: The Python renderer already covers successful plans and strongly marked risky candidates and is protected by existing tests. Keeping export rendering on the server gives structured cards and Markdown one source workflow result. A separate `GET /export` would require persistent plan identifiers or rerunning the workflow, neither of which belongs in the first version without plan storage.

Lesson: Keep presentation formats close to the structured result that defines their meaning. A client should not independently recreate domain-sensitive wording such as planning-failure warnings.

## 2026-07-10: Defer Multi-Base Trips to the Second Web Phase

Decision: The first Web Planning Console phase supports Base-City Trips: one lodging base city plus reasonable nearby outings that return the same day. Multi-Base Trips are an explicit second-phase capability for longer travel, dividing the journey into regional stays of two to four consecutive nights before moving to the next base city.

Reasoning: The current domain and code represent one destination, one lodging area, and one city-centered travel-data bundle. Multi-base planning additionally requires regional segmentation, stay-night allocation, inter-region transfer activities, per-region travel data, and checks across transfer days. Building the Web Client and Planning API against the proven base-city workflow first keeps the initial integration small without discarding the longer-trip product direction.

Lesson: A future capability is safest when it is named and bounded, not vaguely postponed. Preserve the intended travel behavior in the domain model while keeping the first delivery aligned with the system that exists.

## 2026-07-10: Validate the Web Base-City Boundary Before the Workflow

Decision: `POST /api/plans` validates required fields, positive numeric bounds, pace vocabulary, nonblank text, and destination shape before invoking the Planning Workflow. The first Web phase rejects known region-level destinations such as `西藏` and `云南` with a request to enter a concrete base city such as `拉萨`; the Web Client displays that request error while retaining the form values for correction and resubmission.

Reasoning: The workflow currently models one destination, one lodging area, and one city-centered travel-data bundle. Silently choosing a city from a region would fabricate a major travel decision, while sending the region to a Provider creates ambiguous plans and unnecessary paid calls. Native browser validation is useful for speed, but the API must enforce the same core boundary because HTTP callers need not be the browser.

Lesson: Product scope should appear as an explicit input contract. Clear rejection plus retained user input is more respectful than implicit guessing or a late provider-specific failure.

## 2026-07-10: Return Planning Failure as a Successful HTTP Exchange

Decision: When the Planning Workflow reaches `planning_failure`, `POST /api/plans` returns HTTP `200` with a Planning Response whose status identifies the failure and whose risky candidate, failed checks, and adjustment suggestions remain available. HTTP error statuses are reserved for invalid requests, unavailable configuration, provider failures, timeouts, and unexpected server errors.

Reasoning: Planning failure means the system completed its job but could not satisfy the requested constraints within the allowed revisions. Treating that outcome as a transport or server failure would prevent the Web Client from presenting the useful candidate and explaining which constraints blocked acceptance. Conversely, provider or configuration errors have no trustworthy planning result and should not be disguised as domain outcomes.

Lesson: Separate "the planning answer is no" from "the service could not answer." Domain outcomes belong in the response body; transport and infrastructure failures belong in HTTP status and a dedicated error body.

## 2026-07-10: Preserve Preference Text Alongside Interpreted Tags

Decision: The Planning Request accepts one natural-language preference text value. The Planning Response returns both that original text and the validated Preference Tags interpreted by the planning workflow.

Reasoning: The original wording is the user's actual intent, while normalized tags are the agent's structured interpretation for generation, checks, and concise display. Keeping both makes the transformation visible and prevents the Web Client from duplicating preference interpretation rules or silently replacing the user's meaning.

Lesson: Derived labels should not erase their source. Preserve user intent at the boundary and return normalized meaning as an additional, explainable representation.

## 2026-07-10: Give the Planning API a Dedicated Web Contract

Decision: Define dedicated Planning Request and Planning Response schemas for `POST /api/plans`. Convert between those schemas and the existing `TravelRequirement` and `WorkflowResult` models at the API boundary instead of serializing internal dataclasses directly.

Reasoning: `WorkflowResult` contains application and provider-facing structures such as travel-data bundles, POI references, distance estimates, and revision metadata. The Web Client needs a smaller, stable representation designed around itinerary cards, check summaries, success or risky-candidate status, adjustment guidance, and export. A conversion boundary prevents internal workflow changes and provider quirks from becoming accidental browser contracts.

Lesson: Internal structure and public contract serve different readers. Keep the workflow model rich for planning logic and the web response deliberate for product behavior.

## 2026-07-10: Use React and FastAPI for the Web Planning Console

Decision: Build the Web Client with React, TypeScript, and Vite under `web/`. Add the Planning API with FastAPI under `backend/api/`. Keep LangGraph orchestration, provider integrations, travel-data collection, and plan checks in the existing application modules; the API layer should translate HTTP requests and responses rather than duplicate planning behavior.

Reasoning: The approved interface has several meaningful states: editable requirements, synchronous generation, displayed planning stages, successful structured results, strongly marked risky candidates, and export actions. React gives those states explicit component boundaries, while TypeScript can mirror the structured Python result contract. FastAPI keeps secrets and provider configuration on the server and can call the existing Python workflow directly.

Lesson: A web layer should wrap the agent rather than become a second agent implementation. The browser owns interaction state, the API owns the HTTP boundary, and the existing workflow remains the source of planning behavior.

## 2026-07-09: Build the First Web Surface as a Planning Console

Decision: The first web version targets portfolio demo users and should be designed as a Web Planning Console, not a booking site, marketing landing page, or travel marketplace.

Reasoning: The agent's current strength is the checked planning loop: collect requirements, generate a structured plan, run deterministic checks, revise when needed, and present either a successful itinerary or an honest planning failure. A console-style interface makes that loop visible and testable while avoiding unrelated product scope such as login, payment, hotel inventory, or order management.

Lesson: A web product should expose the strongest existing domain loop before adding commerce features. For this project, the differentiator is not "book a trip"; it is "watch an agent produce and verify a plan."

## 2026-07-09: Use a Single-Page Planning Workbench

Decision: The first Web Planning Console will use a single-page workbench layout instead of a multi-step wizard. Requirement input, confirmation, generation state, itinerary output, check summary, planning failure guidance, and export actions should stay in one coherent workspace.

Reasoning: The core learning and portfolio value is seeing the full agent loop: requirement in, structured plan out, deterministic checks applied, and failure handled honestly. A multi-step wizard would make the flow feel like a normal form submit and hide the agent's reasoning loop.

Lesson: UI structure teaches the user what the product is. Keeping inputs and checked output together makes the agent feel inspectable rather than magical.

## 2026-07-09: Show Agent Progress Without Exposing Debug Traces

Decision: The Web Planning Console should show a user-facing Agent Progress Track for the major planning milestones, but it should not expose LangGraph internals, raw JSON, provider prompts, or debug logs as the primary experience.

Reasoning: Portfolio demo users need to understand that the itinerary was generated, checked, and either accepted or rejected. They do not need to read internal state objects to trust the result. A visible progress track makes the agent legible while keeping the interface approachable.

Lesson: Explainability is not the same as dumping internals. Product UI should translate workflow state into user concepts.

## 2026-07-09: Make Real API Mode the Primary Web Path

Decision: The Web Planning Console should default to Real API Mode and treat DeepSeek plus Amap-backed planning as the main product path. Demo Mode remains available as a fallback for stable presentations or missing credentials, but the web app must not be only a static showcase.

Reasoning: The purpose of the web version is to turn the existing agent into a complete usable project. If the first screen only replays canned data, it would hide the hardest and most valuable part of the system: real provider setup, real planning latency, real travel-data checks, and honest failure states.

Lesson: A portfolio project should still be real software. Demo data is useful for resilience, but the default experience should prove the actual integration works.

## 2026-07-09: Start Web Planning With Synchronous Requests

Decision: The first Web Planning Console should run a planning request synchronously: the backend completes the planning workflow and returns one final response. The frontend should still show clear displayed planning stages while the user waits. Real-time streaming, SSE, or WebSocket progress can be added later.

Reasoning: The highest-risk first milestone is proving that the web app can drive the real DeepSeek plus Amap workflow end to end. A synchronous request keeps the backend API small while still letting the UI explain that provider calls, travel-data collection, checks, and rendering may take time.

Lesson: Do the simplest thing that proves the real integration. A progress-looking UI can help the user wait, but it should not pretend to be a precise live trace until the backend actually emits progress events.

## 2026-07-09: Present Web Results as Structured Itinerary Cards

Decision: The Web Planning Console should present generated plans primarily as structured itinerary cards, with Markdown export as a secondary action.

Reasoning: The CLI can work well as text because the terminal is linear. The web surface should help users scan days, time blocks, budget ranges, check statuses, and failure guidance quickly. Markdown remains useful for export, copying, and sharing, but it should not be the primary reading experience.

Lesson: Reusing CLI output in a web app is tempting, but it wastes the web's ability to show structure. The backend should return enough structured data for cards, while rendering can still produce Markdown for export.

## 2026-07-09: Show Risky Candidate Plans With Strong Failure Marking

Decision: When the workflow returns `planning_failure`, the Web Planning Console should still show the candidate itinerary if available, but it must be strongly marked as a Risky Candidate Plan with a Web Risk Banner and highlighted failed checks.

Reasoning: A failed candidate can teach the user what the agent tried and what constraints could not be satisfied. Hiding it loses useful context, but presenting it like a successful itinerary would undermine the check system and could mislead the user.

Lesson: Planning failure is a first-class product state. The UI should preserve useful output while making failed constraints impossible to miss.

## 2026-07-09: Regenerate From Requirements Instead of Editing Plans

Decision: The first Web Planning Console should not support manual editing of generated itinerary cards. If a user wants a different or fixed plan, they should edit the travel requirement and run the workflow again.

Reasoning: The current trust boundary is the checked workflow: requirements go in, the provider generates a structured plan, deterministic checks inspect it, and the result is presented. Manual card editing would create a new product problem: whether edited output has been rechecked and how to show mixed generated/manual responsibility.

Lesson: Keep the first editable surface at the input boundary. Direct plan editing can be added later when the app has a clear recheck model for user edits.

## 2026-07-09: Keep Runtime Mode and Provider Selection in Backend Configuration

Decision: The first Web Planning Console should not expose runtime mode or provider selection in the front end. The backend should choose the operating mode and provider integrations from server-side configuration.

Reasoning: The web product's user-facing job is travel planning, not infrastructure selection. Real API Mode should remain the main configured path, with Demo Mode available as a backend-controlled fallback when needed. Keeping provider names, model names, base URLs, credentials, and mode switches out of the browser protects secrets and makes the page feel like a product instead of a developer settings panel.

Lesson: Runtime configuration belongs behind the backend boundary. If a user cannot make a meaningful product decision with a setting, do not put it in the interface.

## 2026-07-09: Prototype the Web Planning Console Before Implementation

Decision: Before creating the production frontend and backend, the project should use a disposable single-file interface prototype to validate the first Web Planning Console experience.

Reasoning: The web version has several product states that need to feel coherent together: requirement input, real API mode, displayed planning stages, structured itinerary cards, check summaries, planning failure, risky candidate plans, and export. A prototype lets those states be judged visually before hardening API contracts and React components.

Lesson: A prototype is not a detour when the interaction model is still new. It protects implementation time by making the product shape visible early.

## 2026-07-08: Keep Provider Boundary Between Workflow and LLM

Decision: The workflow depends on a `PlanningProvider` protocol. The demo provider and DeepSeek provider both return `StructuredTravelPlan`.

Reasoning: Tests need to run without network access or API keys, while the real demo still needs an API-backed generation path. A provider boundary gives both without changing the workflow.

Lesson: Put unstable external services behind a small interface. Beginners often wire APIs directly into orchestration code; that makes tests brittle and makes later replacement harder.

## 2026-07-08: Parse Model Output Before Rendering

Decision: DeepSeek output is requested as JSON and parsed into dataclasses before any user-facing rendering.

Reasoning: Downstream checks need reliable fields such as days, time blocks, activity kind, lodging area, and budget estimate. Raw natural language is not inspectable enough for deterministic checks.

Lesson: An agent can still have a friendly Chinese final answer, but internally it should pass around structured data whenever later code must inspect or validate the result.

## 2026-07-08: Normalize Preferences Early

Decision: The workflow normalizes free-text preferences before provider generation and checks.

Reasoning: Tags such as "美食" and "历史文化" give generation, checking, and rendering a shared vocabulary. This is easier to reason about than carrying arbitrary wording everywhere.

Lesson: Normalize user language at the boundary where it becomes product behavior, but keep the original domain concept visible in docs so future developers understand why the mapping exists.

## 2026-07-08: Put Amap Behind a Travel Data Provider

Decision: Amap geocoding, weather, POI, and distance calls live behind `AmapTravelDataProvider`, while the workflow depends only on a `TravelDataProvider` protocol.

Reasoning: External travel data is needed for later deterministic checks, but tests must remain fast and offline. The provider boundary lets tests use fake responses while production-like runs use Amap credentials.

Lesson: External data should become project-owned structures before the rest of the app uses it. That keeps API quirks, missing fields, and advisory data gaps from leaking through the workflow.

## 2026-07-08: Make Budget Checking Deterministic

Decision: The model outputs category-level cost ranges, but workflow code computes whether the budget passes, fails, or has advisory risk.

Reasoning: Budget is a constraint, not a wording preference. Letting the model declare "within budget" would make the agent self-certify. Structured `CostEstimate` data gives the workflow something stable to inspect and makes revision attempts measurable.

Lesson: When a generated plan has to satisfy a hard constraint, ask the model for data and let code decide the result.

## 2026-07-08: Treat Missing Opening Hours as Advisory

Decision: Confirmed closures are blocking failures, but missing or uncertain opening-hours data is advisory.

Reasoning: Amap POI data is useful, but opening-hours coverage is not reliable enough to claim every planned activity definitely passes. Blocking only on confirmed closure keeps the agent honest without making every data gap a planning failure.

Lesson: External data checks need confidence levels. Clear data can block a plan; uncertain data should be visible without pretending to be certain.

## 2026-07-08: Keep Clarification Before Generation

Decision: The CLI collects key missing travel requirements before invoking a planning provider.

Reasoning: Destination, trip length, traveler count, budget, preferences, and pace are product inputs, not details the model should invent. Asking for them up front makes the first candidate plan more credible and keeps revision attempts focused on fixing failed checks rather than guessing user intent.

Lesson: Clarification and revision are different workflow states. Clarification fills missing user intent; revision changes a candidate plan after deterministic checks fail.

## 2026-07-09: Normalize LLM JSON Shape Drift at the Provider Boundary

Decision: `DeepSeekPlanningProvider` still asks for strict `time_blocks` arrays, but it also accepts common equivalent shapes such as named time-block objects and text time-block lists.

Reasoning: Real model output can drift slightly even when `response_format` requests JSON. The workflow should not need to know about those provider quirks; it should receive a stable `StructuredTravelPlan` or a clear generation error.

Lesson: Prompts reduce drift, but parsers own safety. Keep the tolerant parsing at the external-service boundary, then pass project-owned dataclasses to the rest of the code.

## 2026-07-09: Separate Planning Failure From Successful Plans

Decision: When blocking failures remain after three revision attempts, the workflow returns `planning_failure`, marks the last plan as a risky candidate, and renders manual adjustment suggestions.

Reasoning: A candidate plan can still be useful after checks fail, but only if the UI makes the risk impossible to miss. Reusing the same wording as a successful itinerary would teach users to trust an invalid plan.

Lesson: Failure is a product state, not just an exception. Agent workflows need honest terminal states for "we tried, checked, and still cannot satisfy the constraints."

## 2026-07-09: Confirm Custom Requirements Before Provider Setup

Decision: `--demo none` shows a requirement summary and asks for confirmation before initializing DeepSeek or Amap providers.

Reasoning: Custom CLI input is vulnerable to typing mistakes and terminal rendering artifacts, especially with Chinese text. Confirmation gives the user one last checkpoint before spending real API calls or hitting provider configuration errors.

Lesson: Put cheap human confirmation before expensive external side effects. The right boundary is after clarification has produced a requirement, but before provider setup and generation.

## 2026-07-09: Keep Multiple Fixed Demo Scenarios Offline

Decision: The demo provider supports both Chengdu and Shanghai fixed plans, while the difficult demo reuses the fixed provider with an intentionally impossible budget.

Reasoning: Demo scenarios should be reliable without API keys, network access, or model variability. Chengdu shows food and history with relaxed pace; Shanghai shows history and local experience with standard pace; the difficult scenario shows the failure path.

Lesson: A credible portfolio demo needs stable story paths. Real APIs prove integration, but fixed demos make walkthroughs repeatable.

## 2026-07-09: Treat Weak Preference Match as Advisory

Decision: Preference checks inspect activity kind, name, rationale, and meal suggestions. Missing preference coverage is advisory rather than blocking.

Reasoning: Preference matching is important, but first-version keyword coverage is not precise enough to force replanning. Showing weak coverage keeps the user informed without overclaiming certainty.

Lesson: Not every imperfect match should block the workflow. Use advisory status when the signal is useful but not strong enough to reject a plan.

## 2026-07-09: Use LangGraph for Workflow Orchestration

Decision: `run_planning_workflow` now invokes a compiled LangGraph `StateGraph` with explicit nodes for normalization, generation, checks, travel data, revision, and finalization.

Reasoning: The project already had a real state machine hidden inside ordinary Python control flow. LangGraph makes those transitions inspectable while preserving the existing provider boundaries and test seams.

Lesson: Add orchestration tooling after the domain states are understood. The graph should clarify the workflow, not hide business logic inside framework glue.

## 2026-07-09: Use Model-Assisted Preference Interpretation With Rule Fallback

Decision: Preference normalization now asks a provider to interpret free-text preferences when the provider exposes `interpret_preferences`; `DeepSeekPlanningProvider` implements this with a constrained JSON prompt. The workflow validates returned tags against the supported preference vocabulary and falls back to keyword rules if model interpretation fails.

Reasoning: User preference text is semantic. A phrase like "体验西藏的文化和路途中的美景" should map to both "历史文化" and "自然风景", but a pure keyword list can miss natural wording. At the same time, the rest of the product needs a stable tag vocabulary for checks and rendering. The CLI confirmation page still uses rule-based initial recognition because provider setup intentionally happens only after confirmation.

Lesson: Let the model handle fuzzy language understanding, but let code own the product contract: allowed labels, de-duplication, fallback, and downstream checks.

## 2026-07-09: Separate Itinerary Actions From Searchable POIs

Decision: Arrival, return, hotel rest, transit, and similar itinerary actions are filtered out before Amap activity POI search. Distance checks also ignore estimates whose endpoints look like non-POI itinerary actions.

Reasoning: Real plans often include sensible logistics such as "抵达拉萨" or "酒店休息". Those are valid activities for a traveler, but they are not attractions. Searching them as POIs can match unrelated places and produce bogus long-distance failures, such as "抵达 到 西藏博物馆 约 378 公里".

Lesson: Not every itinerary activity is a geographic attraction. External-data checks need a domain filter before using text as a POI query.

## 2026-07-09: Grade Weather Risk Instead of Treating All Rain as Blocking

Decision: Weather checks now distinguish blocking weather from advisory weather. Medium/heavy rain, thunder, snow, dust, hail, and high temperature can still block outdoor activities. Light rain or showers produce advisory backup guidance instead of triggering revision.

Reasoning: A travel product should not invalidate a whole itinerary just because of showers, especially for low-exposure stops, short viewpoints, or drive-by scenery. But clearly dangerous or highly disruptive weather should still block plans with outdoor activities.

Lesson: Checks should encode confidence and severity. Some signals should stop the plan; others should warn the user and ask for backup options.

## 2026-07-11: Make the Map a Major-Place Trip Overview

Decision: The Web result shows one full-trip map containing up to six major attractions, cultural landmarks, and natural destinations. Map order is global across days; food streets, shopping districts, restaurants, nightlife, generic family activities, lodging, and itinerary logistics remain in the detailed cards but are omitted from the map. This supersedes ADR-0010's day filtering and day-specific overlay presentation while retaining its Amap integration, evidence boundary, and graceful fallback decisions.

Reasoning: A travel overview should answer "where are the important places relative to each other?" Plotting every small stop consumes POI queries, crowds the map, and makes the visual less useful. Day filters also fragment the spatial story when the intended view is the whole trip.

Lesson: A map is a projection of the itinerary, not a duplicate of it. Choose information according to the question the view answers, and keep a stable plan-name key when an external POI provider returns a different display name.

## 2026-07-13: Make a Visual Itinerary PDF the Primary Plan Export

Decision: The Web Planning Console exports a dedicated Visual Itinerary PDF from the same structured Planning Response shown on screen. Print-specific HTML/CSS hides the requirement form and controls, adds a trip cover, uses a mobile-readable single-column itinerary, preserves ordered places, daily cards, costs, checks, and risky-candidate warnings, and delegates file creation to the browser print dialog. When Map Presentation is unavailable, the export plainly lists the first scheduled activity of each Travel Day rather than implying a separate place ranking or leaving an empty map panel. The existing server-rendered Markdown remains available as a secondary text format, superseding its earlier role as the only Plan Export.

Reasoning: Travelers found a long Markdown document too textual even though the web result was already structured and scannable. Printing the workbench unchanged would include irrelevant controls and weak pagination, while introducing a server PDF renderer would create a second presentation pipeline before the layout had proved useful. A dedicated print view reuses the checked response without duplicating domain content or adding infrastructure.

Lesson: Sharing the same data does not require sharing the same layout. Interactive workspaces and portable travel booklets serve different reading situations, so each needs its own presentation while preserving one source of planning truth.

## 2026-07-13: Expand the Map Presentation Contract Before Retiring Amap Rendering

Decision: The first Itinerary Spatial Diagram slice expands Map Presentation with a controlled Place Motif and an enforced nine-Major-Place capacity, then makes a static responsive SVG the main Web Client and PDF renderer. Explicit Demo Mode pairs fixed plan content with fixed Major Place coordinates so Playwright exercises the complete API-to-SVG boundary without live Amap. The legacy Route Overlay fields, browser Amap component, key configuration, and security proxy remain temporarily so later tickets can migrate fallbacks and the finished illustrated layout before one final contract step removes the old surface.

Reasoning: Replacing the API contract, renderer, edge states, print design, and browser-map infrastructure in one change would make failures hard to isolate. A narrow end-to-end SVG proves the new evidence boundary first: Amap supplies coordinates in the backend, the API supplies display facts, and the frontend supplies drawing coordinates without external tiles.

Lesson: For a wide presentation migration, add and exercise the new vertical path before deleting the old horizontal infrastructure. A deliberately plain tracer bullet is valuable when it proves every layer and leaves visual sophistication to an explicitly separate slice.

## 2026-07-13: Degrade Missing Spatial Evidence Without Inventing Geography

Decision: Map Presentation accepts only parseable, finite, in-range Provider longitude/latitude strings and returns unresolved Major Place names separately. The Web Client keeps one resolved place as a centered, categorized diagram without a Sequence Connector; zero resolved places become a designed Key Place List rather than an empty SVG. Every omitted name is explained below the visual, while the same activity remains in its daily card and every Risky Candidate warning remains earlier in reading order.

Reasoning: Missing coordinates are an evidence limitation, not permission to estimate a location and not a reason to erase an otherwise useful activity. The fallback must distinguish “we know this place belongs in the itinerary” from “we know where to draw it.” A list preserves the first fact without falsely claiming the second.

Lesson: Honest visualization includes honest non-visual states. When the evidence needed for a spatial relationship is absent, changing the representation is safer than filling the gap with plausible-looking geometry.

## 2026-07-13: Use Deterministic Illustrated Layout Instead of Map Geometry

Decision: The Web Client projects Provider coordinates with monotonic nonlinear compression, keeps numbered nodes at those projected positions, and places label cards through a deterministic candidate-and-overlap scoring pass. Six reusable SVG Place Motifs communicate broad category. One dotted, no-arrow Sequence Connector reads only global itinerary order; thinner solid leader lines connect displaced labels to nodes. Abstract contour, mountain, water, and paper marks are decorative, and narrow screens add a number-to-full-name index rather than requiring travelers to zoom.

Reasoning: Linear projection makes a city cluster unreadable whenever one place is far away, while random or browser-measured placement would make screenshots and PDFs unstable. Separating node position, label position, and reading-order connection preserves approximate compass truth without pretending to know roads or exact scale. Reusable category symbols add character without falsely illustrating a named attraction.

Lesson: A useful spatial overview does not need cartographic completeness. It needs stable evidence boundaries, an explicit visual grammar, and deterministic compromises that remain legible across screen and print.

## 2026-07-13: Make the Spatial Diagram Dominant in a Warm Travel Booklet

Decision: The Visual Itinerary PDF uses a compact warm-paper cover, then gives the full-width Itinerary Spatial Diagram the largest first-page region. Ink green, SmartTrip teal, and restrained orange continue through summaries and daily cards, with one orange day-number badge per card. The print layout preserves cost, checks, preference interpretation, adjustment guidance, and all daily time blocks, but adds no photographs or attraction-specific generated images. Mobile print adds a numbered full-name key, while the SVG itself remains the same deterministic component used on screen.

Reasoning: The earlier dark 68 mm cover looked like a corporate report and forced the diagram into a 92 mm height cap, creating a small map and excessive whitespace—the opposite of the traveler's requested visual overview. A shorter cover and uncapped aspect-ratio SVG give the spatial story priority without inventing richer geographic evidence. Reusing palette and card grammar across the remaining information makes the long PDF feel like one booklet rather than a map followed by unrelated text.

Lesson: Visual hierarchy should express the document's main question. Here that question is “where are the important places across the whole trip?”, so decoration supports the spatial overview while checked planning details remain complete and readable below it.

## 2026-07-13: Retire the Browser Amap Presentation Surface

Decision: Remove the Amap JavaScript renderer, browser key, JS security code, same-origin proxy, and Route Overlay fields from the traveler-facing Map Presentation. The Web Client receives only ordered Major Places, Provider-backed coordinates, controlled motifs, and omitted names, then derives its Sequence Connector from reading order. Backend `AMAP_KEY` integrations remain responsible for place resolution, weather, travel facts, and Route Evidence inside the Planning Workflow.

Reasoning: Once the deterministic SVG served screen and PDF, the old SDK and proxy were dead operational surface: extra credentials, routes, build arguments, tests, and failure modes with no traveler value. Keeping Route Overlay in the web response would also invite future code to mistake planning evidence for a decorative line. Contracting the migration makes the trust boundary enforceable in code.

Lesson: An expand-contract migration is incomplete until the old path is removed. “Amap provides facts; SmartTrip provides expression” now means the browser has no Provider runtime at all, while backend evidence capabilities remain intact.

## 2026-07-13: Suggest a Plan-Specific PDF Filename

Decision: Immediately before opening the browser print dialog, the Web Client temporarily sets the document title to a sanitized name built from the travel anchor, trip length, and result kind, such as `成都4日旅行计划`; it restores the normal workbench title when printing returns.

Reasoning: Browser print APIs do not expose a PDF filename parameter, but browsers commonly derive the suggested Save-as-PDF name from the document title. A temporary title supplies traveler-specific context without introducing a second PDF-generation service or leaving the browser tab mislabeled.

Lesson: When a platform owns the final save dialog, shape the platform metadata it already consumes and test that metadata at the exact handoff boundary.

## 2026-07-15: Organize the Agent as a Backend Module

Decision: Move all Python application code under one top-level `backend` package. Keep `agent`, `api`, `cli`, `domain`, `integrations`, and `runtime` as peer modules, remove the old package path without a compatibility shim, and make `runtime/planning_run.py` the shared place that selects adapters and executes one Planning Run for FastAPI or CLI.

Reasoning: The Agent and FastAPI already ran in one Python process, but source ownership was obscured by a package named only after the Agent while HTTP delivery, CLI entry points, domain types, and provider adapters lived beside it. FastAPI and CLI also duplicated knowledge about DeepSeek/Amap construction and failure categories. The new layout makes the Agent visibly part of the backend and centralizes runtime assembly without moving HTTP concerns into LangGraph.

Lesson: Combining deployment does not require combining responsibilities. Put related code under one backend tree, then preserve explicit modules so each interaction path crosses the same Planning Run seam.

## 2026-07-15: Retire the Pre-LangGraph Notebook Prototype

Decision: Remove the root `state.py` and `state.qmd` experiments and keep `docs/AGENT-WORKFLOW.md` as the single Agent flow explanation. Remove their unused Jupyter, IPython, and PyYAML development dependencies, along with unreferenced Vite starter artwork and generated local analysis artifacts.

Reasoning: The experiments modeled only a hard-coded budget loop and no longer represented `backend/agent/workflow.py`. Keeping two outdated State explanations made it easy to learn the wrong execution model, while the notebook toolchain added a large dependency tree that the application and tests never imported.

Lesson: A learning artifact should either track the real system or be retired. One maintained diagram beside the code guide is more useful than several increasingly stale prototypes.

## 2026-07-15: Install Only Third-Party Dependencies in the Docker Dependency Layer

Decision: Run Docker's locked production sync with `--no-install-project`, a BuildKit cache mounted at uv's cache directory, a 30-second HTTP timeout, and managed Python downloads disabled. Copy `backend/` only after that dependency layer completes.

Reasoning: The application runs directly from copied source and has no wheel that the image needs to install. Asking uv to install the project before its source was copied caused the build to remain in `uv sync` indefinitely, while an otherwise identical dependency-only sync completed in seconds. The cache also prevents every source-only rebuild from downloading the same wheels again.

Lesson: A Docker dependency layer should contain only inputs already copied into that layer. Separate third-party dependency installation from application source, and put an explicit bound around network waits.

## 2026-07-16: Deploy the Complete Local Runtime with Docker Compose

Decision: Make Docker Compose the canonical local deployment boundary. Run the built React client in an Nginx `frontend` service, FastAPI in a `backend` service, and Qdrant in its database service. Keep the document index manifest as a SQLite file bind-mounted from `data/runtime`, and expose indexing as an opt-in `knowledge-indexer` tool profile rather than an automatic startup job.

Reasoning: Separate frontend and backend containers make their runtime boundary visible while Nginx preserves one browser origin by proxying `/api`. Qdrant requires a long-running database process, but SQLite is an embedded file library and gains nothing from a pretend server container. Automatic indexing would make normal restarts slow, depend on ModelScope availability, and consume embedding quota unnecessarily.

Lesson: “Everything is containerized” does not mean every persistence mechanism becomes a network service. Containerize the process that reads SQLite and mount its durable file; keep rebuildable vectors and index metadata outside replaceable containers.

## 2026-07-16: Keep Destination Knowledge Separate from Itineraries

Decision: Store Xinjiang and Tibet research as destination-character knowledge organized around each place's strongest evidence-backed features, such as landscape, historical space, living culture, food or street life. Do not require fixed category quotas and do not pre-compose the material into multi-day routes. Preserve source evidence and rejected material in `.scratch/`, while formal Markdown keeps compact provenance, evidence boundaries and live-check requirements.

Reasoning: The earlier route-shaped structure answered “how might a trip be scheduled” before the traveler had asked for a plan, and it flattened different destinations into the same template. Social posts are valuable for discovering specific experiences but cannot establish historical facts or stable operating information by popularity alone.

Lesson: Retrieval knowledge and plan generation are different layers. Let local character determine the knowledge structure, use official material to anchor durable facts, and defer schedules plus changing operational details to the planning and live-data layers.

## 2026-07-16: Audit Geographic Coverage Before Declaring Regional Research Complete

Decision: For province- or autonomous-region-scale knowledge, maintain a geographic coverage matrix in addition to source-quality checks. Search large regions by subregion and transport corridor, then split corridor discoveries into independently retrievable places and experiences. G318 and G219 are discovery axes, not itinerary templates or single destination chunks.

Reasoning: The first Tibet pass used only broad high-engagement queries. Strict rejection removed weak posts correctly, but the workflow stopped without noticing that Namtso, most of Nyingchi, Shannan, Shigatse and Ngari were still absent. The same audit found that the first Xinjiang pass overrepresented Urumqi and a few northern destinations while Altay, the Pamirs, Kuqa, Hotan, Turpan, Hami and most of Bayingolin were absent. High source quality inside a small sample does not imply adequate regional coverage.

Lesson: Quality and coverage are separate dimensions. Rejection should create a visible coverage gap and trigger a narrower search, not silently shrink a large destination to whichever five posts survived first.

## 2026-07-16: Model Regional Food as Place-Specific Evidence, Not a Province-Wide Checklist

Decision: Store Xinjiang food knowledge under the place where the evidence was observed, and record food categories, preparation outlines and local combinations rather than permanent restaurant rankings. Shared foods such as roast meat, pilaf and naan do not by themselves prove local distinctiveness; a regional block needs a more specific preparation, ingredient, setting or combination. Historical origin, ethnic attribution and intangible-heritage status remain unverified until an authoritative source supports them.

Reasoning: A province-wide “must-eat” list flattened materially different food environments and caused Urumqi restaurant content to stand in for Xinjiang. Targeted Xiaohongshu details instead surfaced dairy breakfasts in Altay, varied naan and apricots in Kuqa, baking and preserves in Tacheng, upright fish roasting around Yuli, and lamb-bread dishes in the Hami area. The same posts also contained volatile shops, prices, taste rankings and unsupported origin claims that should not become retrieval truth.

Lesson: Food coverage has the same quality-versus-coverage problem as attractions. Preserve the geographic unit and the observable food form, isolate commercial snapshots, and keep cultural history on a stronger evidence tier.

## 2026-07-16: Use Qdrant with ModelScope-Hosted Qwen3 Embeddings for the First RAG Index

Decision: Run Qdrant 1.18.2 as a local Docker Compose dependency with one persistent `smarttrip_destination_knowledge` collection. Encode reviewed destination chunks through ModelScope API-Inference using `Qwen/Qwen3-Embedding-0.6B` at 1024 dimensions and Cosine distance. Keep model inference remote and keep Qdrant bound to `127.0.0.1`; do not add PyTorch or a local model to the SmartTrip runtime.

Reasoning: The current corpus contains only 36 reviewed Xinjiang and Tibet chunks, so a single-node database is sufficient. Qdrant supplies payload filtering and a future server deployment path without requiring PostgreSQL or Milvus-scale infrastructure. The existing ModelScope credential avoids downloading a 1.21 GB model and a heavy local inference stack onto a 12 GiB CPU-only development machine. The provider currently accepts four document inputs per request and may rate-limit consecutive calls, so the embedding adapter hides four-item batching and bounded 429-only backoff.

Lesson: Embedding inference and vector storage are separate modules. Keep provider limits inside the embedding adapter, treat the vector index as rebuildable runtime data, and preserve Markdown plus provenance metadata as the source of truth.

## 2026-07-16: Store Document Index State in SQLite, Not Every Chunk Payload

Decision: Store one local SQLite manifest row per knowledge source with its full-file SHA-256, last successful UTC indexing time, and expected Chunk count. Keep Qdrant Payloads focused on Chunk content and provenance. Update the manifest only after that source's Qdrant delete-and-upsert operation succeeds, and ignore the rebuildable SQLite file in Git.

Reasoning: Hash, indexing time, and total Chunk count describe one Markdown document. Repeating them in every vector Payload wastes space and blurs the document/Chunk boundary. A small SQLite manifest supports exact status checks without adding a server dependency, while Qdrant remains responsible for vector retrieval and filtered point counts.

Lesson: Verification needs three facts: the current source hash, the last successful document record, and the vector store's actual count. No single count or timestamp can prove that an index is both complete and current.

## 2026-07-16: Use One Organic Visual Language for Workbench and PDF

Decision: Redesign the complete Web Client as a “mountain journey notebook” using the specified warm beige, olive green, warm brown, and deep green palette. Use one restrained signature—a winding Sequence Connector with leaf-like nodes—across the hero, empty/progress states, itinerary diagram, result cards, and print layout. The itinerary diagram uses layered rounded terrain, paper texture, botanical marks, a warm Connector backing, small coordinate anchors, curved leaders, irregular number badges, and journal-like place cards instead of sharp mountain silhouettes or exposed technical lines. Keep the browser-print PDF pipeline, but replace its previous mixed teal/orange report styling with the same Organic tokens, fully rounded geometry, and subtle warm card shadows used on screen.

Reasoning: The former UI mixed cool technical colors, small hard-edged cards, and a print booklet with a separate visual personality. A shared visual system makes empty, loading, success, risk, mobile, and export states feel like one product. CSS/SVG-native scenery keeps the interface lightweight and deterministic; it does not introduce photographs or new factual claims into the itinerary.

Lesson: A redesign is not a palette swap. The identity must survive every product state and the exported artifact, while semantic headings, risk prominence, keyboard focus, reduced motion, responsive layout, and factual boundaries remain intact.

## 2026-07-16: Reject Past Trip Dates Before Calling the Planning API

Decision: Set the Day 1 input's minimum to the user's local current date and repeat the same comparison in the React submit handler with a clear Chinese error. Run the remaining native form validity checks before making the API request. Keep the backend rolling-horizon validation authoritative.

Reasoning: A date input's `required` attribute alone allowed past trips to reach the server, and an ISO UTC date can disagree with the traveler's local day around midnight. The browser boundary improves correction speed, while server validation remains necessary because clients can be bypassed.

Lesson: Validation belongs at more than one boundary. Use local-time UI validation for immediate guidance and server-side domain validation for trust; never treat a disabled calendar cell as the only enforcement mechanism.

## 2026-07-17: Supersede the Organic Theme with One Material Design System

Decision: Replace the complete Organic workbench and booklet styling with the requested Material Design system. Use white cards on `#F0F0F0`, deep purple `#6200EA` for primary actions and the Sequence Connector, light purple `#B388FF` for supporting states, one 12 px radius, an 8 px spacing grid, and three named elevation levels. Apply the same system to the hero route board, form, empty/loading/error/risk states, result plan, Spatial Diagram, mobile layout, and browser-print A4 PDF. Replace organic SVG scenery and irregular nodes with a regular map grid, geometric surface blocks, circular anchors, and elevated white place cards.

Reasoning: The Organic theme was internally coherent but no longer matched the explicit product direction. Material Design requires more than recoloring: spacing, component geometry, interaction feedback, shadow levels, map graphics, responsive behavior, and the exported artifact must all use the same system. Keeping the deterministic coordinate projection and shared SVG preserves factual and testing boundaries while allowing the presentation layer to change completely.

Lesson: A theme migration is complete only when every state and exported surface changes together. Tokens prevent random spacing and shadows; shared semantic content and deterministic map layout allow visual redesign without creating a second planning truth.

## 2026-07-22: Keep Travel Intelligence Sources Internal to the Result Page

Decision: Remove the traveler-facing “来源可核对” Destination Research and weather-source panel from the Web result. Continue collecting, retaining, and using Tavily evidence in the Planning Workflow, API contract, generation context, and deterministic checks; keep the visible result focused on the itinerary, cost estimate, and concise Check Summary.

Reasoning: The full source list duplicated internal evidence detail inside an already long itinerary and competed with the user's primary task of reading the plan. Removing its presentation is narrower than removing evidence: weather coverage and recommendation provenance still protect planning quality and remain available to other trusted consumers of the API.

Lesson: Evidence collection and evidence presentation are separate product decisions. A UI can reduce cognitive load without weakening verification, provided the evidence boundary remains intact and tests prove that only the presentation changed.

## 2026-07-25: Hard-Filter Destination Knowledge Before LLM Relevance Review

Decision: Add normalized province/autonomous-region `region_key` metadata to Qdrant schema 2 Payloads. Resolve the requested Travel Anchor through Amap, count and retrieve only `agent_reviewed` records in the same region, then let DeepSeek keep only chunks directly relevant to the requested destination and User Preference. Treat malformed or failed LLM review as an empty knowledge result. Run the knowledge and Tavily branches in parallel, join them before candidate generation, and reuse the resulting Planning Context during revision.

Reasoning: A vector store always has a nearest neighbor, even when the corpus does not cover the requested destination. Letting semantic similarity—or an LLM alone—decide geographic eligibility could make Chengdu retrieve plausible-sounding Xinjiang material. Province metadata gives code a cheap, repeatable exclusion rule without requiring manual city tags on every Chunk; the model remains useful for the genuinely semantic question of whether same-province material belongs to this city and trip.

Lesson: Metadata decides which evidence is eligible; embeddings rank eligible evidence; models interpret relevance. An uncovered region is a normal empty result, while a model-review failure must never grant evidence permission.
