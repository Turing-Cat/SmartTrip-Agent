# Decisions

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
