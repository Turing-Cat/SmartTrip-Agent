# Tavily and Amap Travel Intelligence Execution PRD

Status: ready-for-agent

Implementation: complete on the `workflow` branch; two-axis code review passed.

## Problem Statement

SmartTrip currently asks the Planning Provider to invent a candidate itinerary and category-level cost ranges, while one Amap-backed travel-data integration owns weather, activity POIs, restaurant POIs, hotel candidates, and distance evidence. This creates three credibility problems.

First, the Planning Provider has no current, source-linked destination research explaining why a place is worth visiting. A recommendation can sound plausible without showing whether it came from an official tourism source, a current attraction page, or general model knowledge. Second, accommodation and meal amounts are rough model outputs rather than explainable calculations grounded in traveler count, trip length, room assumptions, and local consumption evidence. Third, the broad Amap integration makes one Provider appear responsible for discovery, weather, hotel reference data, place identity, and geography even though these jobs have different evidence and failure semantics.

The project owner wants Tavily, configured through `TAVILY_API_KEY`, to become the source for both destination discovery and date-aware weather research. Amap should remain the domestic geographic source for hotel POIs, place verification, coordinates, route facts, and the Provider-backed evidence used by the Itinerary Spatial Diagram. This source split must preserve the project's existing honesty rules: search summaries are not automatically facts, unresolved place names never receive invented coordinates, missing date-matched weather never passes, hotel consumption fields are not live room quotes, and external-provider failure remains visible.

## Solution

Introduce one Web Travel Intelligence module whose external interface accepts a Travel Requirement and returns a source-linked Destination Research result plus normalized Weather Coverage. Its production adapter uses Tavily Search; its deterministic test adapter returns fixed results. Internally, the module may issue several focused searches, rank sources, parse exact dates, record provenance, and report partial evidence gaps, but callers do not learn Tavily response details.

Destination research uses the Travel Anchor, User Preference, Preference Tags, trip dates, and current year to find official or otherwise attributable recommendations and reasons. It retains source title, URL, relevant excerpt, retrieval time, and relevance information. The Planning Provider receives this checked planning context before generating a Structured Travel Plan. Tavily recommendations remain candidate knowledge until Amap resolves each selected Place Reference in geographic context.

Weather research also uses Tavily, but follows a stricter path than general attraction discovery. Queries include the exact Travel Anchor and Travel Date Range. Official meteorological and local-authority sources are preferred. Weather is normalized into dated forecasts with source provenance; only exact date matches enter Forecast Coverage. Conflicting, stale, undated, or unparseable results create an advisory evidence gap rather than a fabricated forecast or passed Weather Check.

After candidate generation, Amap resolves Major Places, collects hotel and restaurant POI evidence, supplies coordinates and route facts, and supports the existing Itinerary Spatial Diagram. A new Cost Estimation module converts the requirement, plan, and available POI consumption evidence into explainable Budget Ranges. Budget checking remains deterministic and separate from estimation. Revisions recollect plan-dependent Amap evidence and recompute costs, while the Tavily destination and weather context is cached for the Planning Run.

## User Stories

1. As a traveler, I want destination recommendations informed by current web sources, so that the itinerary is not based only on model memory.
2. As a traveler, I want each researched attraction to include a concise reason, so that I understand why it fits the trip.
3. As a traveler, I want recommendations shaped by my original preference text, so that broad searches do not erase the intent I expressed.
4. As a traveler, I want recommendations shaped by normalized Preference Tags, so that the system can search consistently across different wording.
5. As a traveler, I want official tourism and attraction sources preferred when available, so that promotional listicles do not dominate the plan.
6. As a traveler, I want source links retained with researched recommendations, so that I can understand where the claim came from.
7. As a traveler, I want generic destination searches split into focused themes, so that food, culture, nature, and local experiences are not collapsed into one popularity ranking.
8. As a traveler, I want recent closure, construction, reservation, and access notices discoverable, so that an otherwise popular place is not recommended blindly.
9. As a traveler, I want a Tavily recommendation treated as a candidate until its place identity is verified, so that a similarly named attraction in another city does not enter my plan.
10. As a traveler, I want unresolved recommendations omitted from the spatial diagram, so that the product never invents their location.
11. As a traveler, I want weather research to use my exact trip dates, so that current conditions are not presented as a future forecast.
12. As a traveler, I want weather research to use my concrete Travel Anchor, so that regional or same-named locations do not contaminate the forecast.
13. As a traveler, I want official meteorological or local-authority sources preferred for weather, so that an undated search snippet does not control outdoor activities.
14. As a traveler, I want the weather source and retrieval time retained, so that I can judge how current the evidence is.
15. As a traveler, I want only date-matched forecasts included in Forecast Coverage, so that missing dates are not silently inferred.
16. As a traveler, I want conflicting weather sources reported as an evidence gap, so that the Agent does not average incompatible descriptions into a false fact.
17. As a traveler, I want stale or undated weather results ignored, so that old pages cannot create a passed Weather Check.
18. As a traveler, I want uncovered dates to remain advisory, so that long-range uncertainty is visible.
19. As a traveler, I want weather evidence available before candidate generation, so that obviously unsuitable outdoor activities can be avoided early.
20. As a traveler, I want date-specific weather checked again against the generated Travel Days, so that generation guidance does not replace deterministic verification.
21. As a traveler, I want Amap to verify selected attractions and landmarks, so that the plan uses domestic geographic facts.
22. As a traveler, I want Amap coordinates to remain the only source of geographic placement, so that web prose cannot place markers.
23. As a traveler, I want Amap route evidence to remain separate from destination popularity, so that a highly recommended place can still be rejected when the Daily Route is infeasible.
24. As a traveler, I want hotel candidates collected near the Lodging Base, so that accommodation evidence reflects the itinerary's actual center.
25. As a traveler, I want hotel consumption data labeled as a reference rather than a live quote, so that I do not mistake it for room inventory or a bookable offer.
26. As a traveler, I want accommodation estimates to state assumed nights, rooms, occupancy, and reference rate, so that the result is explainable.
27. As a traveler, I want restaurant consumption evidence sampled from the destination or relevant lodging area, so that meal estimates reflect local price level.
28. As a traveler, I want extreme restaurant values filtered before calculating the local baseline, so that one luxury venue does not distort an ordinary trip.
29. As a traveler, I want meal estimates to state travelers, days, meal assumptions, and local per-person evidence, so that I can judge whether the budget fits my habits.
30. As a traveler, I want missing hotel or restaurant consumption data to trigger a labeled fallback, so that fallback assumptions are not presented as Provider facts.
31. As a traveler, I want lodging, meals, tickets and activities, local transport, and miscellaneous buffer kept as Budget Categories, so that the estimate remains scannable.
32. As a traveler, I want each Budget Category to carry provenance and confidence, so that rough and evidence-backed values are distinguishable.
33. As a traveler, I want the total Budget Range recomputed by code, so that the Planning Provider cannot self-certify its own cost claim.
34. As a traveler, I want a revised itinerary to receive fresh plan-dependent hotel, restaurant, place, and route evidence, so that a new plan is not checked with stale data.
35. As a traveler, I want destination and weather research reused during revision when its query inputs have not changed, so that retries do not waste search credits.
36. As a traveler, I want a Provider outage reported honestly, so that missing web or geographic evidence is not silently replaced by Demo data.
37. As a Portfolio Demo User, I want recommendation and weather provenance visible without raw Provider payloads, so that I can understand why the plan is trustworthy.
38. As a Portfolio Demo User, I want the Itinerary Spatial Diagram to retain its current honesty statement, so that Amap coordinates do not turn its Sequence Connector into a claimed road.
39. As a project owner, I want Tavily and Amap credentials read only from server-side runtime configuration, so that secrets never reach the browser.
40. As a project owner, I want Tavily usage bounded and observable per Planning Run, so that broad research does not create uncontrolled cost or latency.
41. As a project owner, I want queries and source metadata logged without credentials or full private user intent, so that provider failures can be diagnosed safely.
42. As a developer, I want one small Web Travel Intelligence interface, so that workflow code does not depend on Tavily response fields.
43. As a developer, I want one geographic evidence interface backed by Amap, so that place, hotel, coordinate, and route behavior has a clear owner.
44. As a developer, I want cost estimation to be pure domain computation, so that formulas can be tested without network access.
45. As a developer, I want external adapters replaceable by deterministic fakes, so that normal tests never consume Tavily or Amap quota.
46. As a developer, I want the complete Planning Workflow to remain the main behavioral test seam, so that tests cover evidence collection, generation, revision, checks, and result shaping together.
47. As a first-time project owner, I want the learning documents updated with the new source split and formulas, so that the code and teaching material explain the same system.

## Implementation Decisions

- Tavily becomes the primary Provider for Destination Research and Weather Coverage. This explicitly supersedes the earlier decision that Amap is the primary weather source.
- Amap remains the primary Provider for Resolved Places, hotel and restaurant POIs, geographic coordinates, route distance and duration, and internal route geometry.
- The traveler-facing visualization remains an Itinerary Spatial Diagram, not an interactive navigation map. Only Amap-backed coordinates may enter Map Presentation; the Sequence Connector continues to represent reading order rather than a road.
- Define a Web Travel Intelligence module with one interface that accepts a Travel Requirement and returns a partial-result-capable bundle containing Destination Research, Weather Coverage, source provenance, and evidence gaps.
- Provide a Tavily production adapter and a deterministic fake adapter at this seam. The Tavily adapter owns authentication, request construction, response parsing, retry behavior, timeouts, quota errors, safe logging, and per-run caching.
- Read `TAVILY_API_KEY` only from Backend Runtime Configuration. Never include it in prompts, logs, Planning Responses, browser configuration, or committed fixtures.
- Use Tavily Search results as evidence records. Do not treat the optional model-generated `answer` field as sufficient evidence for a recommendation or forecast.
- Destination Research uses multiple focused queries derived from Travel Anchor, current year, User Preference, and Preference Tags. At minimum, queries cover official destination recommendations, preference-specific places, local experiences, and current closure or access notices.
- Preserve source title, canonical URL, relevant content excerpt, relevance score when supplied, retrieval timestamp, and publish/update date when available.
- Deduplicate recommendations by normalized name and source identity without merging geographically distinct places merely because their names are similar.
- Rank official government, official tourism, official venue, recognized cultural institution, and official meteorological sources ahead of general editorial and user-generated sources when their evidence is relevant.
- Weather queries contain the Travel Anchor and exact Travel Date Range. Search recency parameters may narrow results, but an exact forecast date inside the source content remains mandatory for Forecast Coverage.
- Normalize Tavily weather evidence into the existing dated Weather Forecast concepts where possible, while adding source provenance and an explicit evidence-gap representation.
- Weather descriptions are never synthesized by averaging incompatible sources. Prefer a relevant official source; when equally credible sources conflict, omit the disputed date from Forecast Coverage and produce an advisory gap.
- Forecasts with no exact date, an ambiguous location, an unusable publication context, or an apparent stale observation are excluded from deterministic Weather Check inputs.
- The Web Travel Intelligence result is collected after requirement normalization and before candidate generation. Destination Research and Weather Coverage are supplied to the Planning Provider as planning context.
- Replace optional capability detection for weather-aware planning with an explicit planning-context interface so Real API Mode and tests exercise the same contract.
- Split plan-independent web intelligence from plan-dependent geographic intelligence. Tavily context is cached for the run; Amap evidence is recollected after each generated or revised plan.
- Amap Place Resolution remains authoritative for converting Place References selected by the plan into Resolved Places. Tavily never supplies trusted coordinates, POI identity, or route endpoints.
- Extend POI evidence with optional consumption, rating, Provider identity, and evidence provenance. Missing optional fields do not make a POI invalid.
- Treat Amap hotel consumption as a reference signal only. It is not a date-specific room rate, inventory result, room-type quote, or booking offer.
- Add a Cost Estimation module whose interface accepts the Travel Requirement, Structured Travel Plan, and available geographic/consumption evidence and returns an explainable Cost Estimate.
- Accommodation estimation uses an explicit occupancy policy, derived room count, derived stay nights, a reference nightly range when usable, and a labeled fallback when not. The occupancy policy must be centralized rather than inferred separately by callers.
- Meal estimation derives a robust local consumption baseline from usable restaurant evidence, applies explicit meal and traveler assumptions, and returns a range rather than false precision. Outlier handling and minimum sample coverage are centralized in the Cost Estimation module.
- Every Budget Category records its calculation explanation, evidence source type, and confidence or fallback status. The Planning Response exposes user-safe provenance but not raw Provider payloads.
- The Planning Provider may propose activities and lodging area but no longer owns the authoritative Cost Estimate. Any model-provided cost text is transitional display data until removed or normalized behind the Cost Estimation result.
- Budget checking remains deterministic. It consumes the computed Cost Estimate and preserves the current passed, advisory, and failed comparison rules.
- Reorder the Planning Workflow so plan-dependent Amap collection and Cost Estimation occur before the authoritative Budget Check. A revision loops back through Amap collection and Cost Estimation before checks run again.
- Weather Check continues to require exact date matching between Travel Days and Forecast Coverage. Missing Tavily evidence cannot become passed merely because the model used seasonal knowledge.
- Provider-wide authentication, quota, timeout, and malformed-response failures remain stable service errors in Real API Mode. Partial source coverage becomes an evidence gap only when the Provider call itself completed successfully and the missing dimension can be represented honestly.
- Set an explicit Tavily query budget, result limit, search depth, timeout, and cache key policy per Planning Run. Defaults should favor bounded synchronous latency; advanced search is reserved for queries whose evidence quality materially benefits.
- Update the domain glossary with Destination Research, Web Travel Intelligence, Source Provenance, Weather Evidence Gap, Pricing Evidence, and Cost Calculation Basis, or equivalent project-approved terms.
- Add a new ADR for the Tavily/Amap responsibility split and mark the earlier Amap-primary-weather decision as superseded rather than silently rewriting history.
- Update all three learning documents: domain behavior and limitations, code reading order and module ownership, and the decision/lesson record.

## Implementation Sequence

1. **Domain contracts and terminology** — Introduce source-linked Destination Research, weather provenance and gap concepts, POI consumption evidence, and explainable Cost Estimate fields. Update the context glossary and add the superseding architectural decision before provider wiring changes behavior.
2. **Tavily adapter and Web Travel Intelligence module** — Add runtime configuration, safe HTTP integration, focused destination queries, exact-date weather queries, source ranking, normalization, caching, bounded usage, and deterministic fake responses.
3. **Planning-context integration** — Collect Web Travel Intelligence before generation and give the Planning Provider structured recommendations plus Weather Coverage. Remove Amap-specific weather wording and replace optional weather capability discovery with an explicit interface.
4. **Amap geographic-role refinement** — Remove weather responsibility from the active Amap workflow path, retain place/hotel/restaurant/route collection, parse optional consumption and rating evidence, and preserve current Resolved Place and Map Presentation invariants.
5. **Explainable Cost Estimation** — Implement accommodation and meal formulas, sample-quality rules, fallbacks, category provenance, and totals as pure domain behavior.
6. **Workflow reorder and revision loop** — Run plan-dependent Amap collection, Cost Estimation, deterministic budget/weather/travel-data checks, and route review in evidence order. Ensure every revision recollects plan-dependent evidence but reuses unchanged Tavily context.
7. **Planning Response and Web Client presentation** — Show concise recommendation sources, weather source and coverage, category calculation bases, confidence/fallback labels, and existing risk states without exposing raw Provider data.
8. **Verification, observability, and teaching docs** — Add workflow-level acceptance tests, adapter contract tests, cost tests, explicit credentialed smoke commands, safe event summaries, and synchronized learning documentation.

## Testing Decisions

- The primary test seam is the complete Planning Workflow, exercised with fixed Planning, Web Travel Intelligence, Amap geographic, and Route adapters. Tests assert observable plans, provenance, Forecast Coverage, costs, checks, revision counts, Risky Candidate behavior, and Map Presentation.
- The highest web acceptance seam remains a Planning API request and Planning Response. It verifies that external evidence is transformed into stable user-facing contracts without leaking raw Tavily or Amap payloads.
- Default automation never calls real Tavily, Amap, or DeepSeek. Deterministic adapters provide dated search results, official and non-official sources, missing fields, conflicts, ambiguous names, consumption samples, and Provider failures.
- Tavily adapter contract tests cover authentication headers, focused query construction, exact date ranges, source metadata parsing, empty results, malformed responses, timeouts, quota errors, retries, cache reuse, and redacted logging.
- Destination Research behavior tests cover preference-sensitive queries, official-source prioritization, recommendation deduplication, source retention, current closure evidence, and exclusion of unsupported claims.
- Weather behavior tests cover complete and partial Forecast Coverage, exact date matching, ambiguous locations, stale observations, undated snippets, official-source preference, equally credible conflicts, and advisory gaps.
- Planning-context tests assert that generation receives source-linked destination and weather context while model output cannot manufacture passed evidence.
- Amap adapter tests extend existing POI fixtures with optional consumption and rating fields and verify that location identity remains valid when pricing evidence is absent.
- Place-resolution and Map Presentation tests preserve the existing rules for ambiguous POIs, omitted places, finite coordinates, Major Place capacity, and Sequence Connector meaning.
- Cost Estimation tests cover one and multiple travelers, odd traveler counts, room rounding, one-day trips, stay nights, sufficient and insufficient hotel evidence, restaurant sample medians, outliers, missing categories, fallbacks, and total range arithmetic.
- Budget tests continue to verify passed, advisory, and failed range boundaries, but use Cost Estimation output rather than Planning Provider self-reported categories.
- Revision tests prove that changed lodging areas or activities trigger new Amap and Cost Estimation results, while identical Travel Requirement web research is reused within the same run.
- Service-error tests distinguish Tavily authentication/quota/provider failure from successful searches with partial evidence gaps.
- Security tests assert that `TAVILY_API_KEY`, `AMAP_KEY`, Authorization headers, raw private preference text, and raw Provider payloads do not appear in logs or Planning Responses.
- Explicit smoke tests may call real Tavily and Amap only when credentials are deliberately supplied. They report source coverage and schema compatibility without asserting unstable recommendation rankings or exact live weather values.
- Tests should assert through module interfaces and user-visible behavior, not private parsers or LangGraph node names, except for a minimal graph topology smoke test where architectural ordering itself is the contract.

## Out of Scope

- Hotel booking, room inventory, date-specific availability, guaranteed room prices, reservations, payment, refunds, or OTA commerce integration.
- Treating Amap hotel consumption as a live nightly quote.
- Guaranteed restaurant menu prices or reservation availability.
- International trips or non-mainland-China Provider coverage.
- More than one active Stay Segment or full Multi-Base Trip generation.
- Turning Tavily search snippets into trusted coordinates, route geometry, or POI identity.
- Using Tavily's generated answer alone as deterministic destination or weather evidence.
- Inventing Forecast Coverage for dates with no exact, source-supported forecast.
- Long-range weather guarantees beyond what searched sources credibly publish.
- Reintroducing the browser Amap SDK, interactive map tiles, pan/zoom navigation, or turn-by-turn directions.
- Changing the Itinerary Spatial Diagram into a road map or presenting its Sequence Connector as route evidence.
- Publishing raw Provider responses, internal relevance scores, query traces, credentials, or unrestricted source excerpts to the Web Client.
- Public anonymous deployment, abuse prevention, account management, saved plans, or long-running asynchronous research jobs.
- Replacing the existing offline Destination Knowledge RAG corpus; Tavily web intelligence complements it and does not silently rewrite its curated sources.

## Further Notes

- Tavily Search is a web-retrieval mechanism, not a meteorological data contract. Making it the weather source is acceptable only because this specification preserves exact-date normalization, source provenance, conflict handling, and honest Forecast Coverage gaps. Search success alone is never a passed Weather Check.
- The current workflow and learning documents contain Amap-specific weather wording. Migration is incomplete until traveler-visible copy, prompts, check messages, smoke paths, glossary entries, and decisions consistently describe Tavily weather evidence.
- A single broad query such as “best attractions in a region” is insufficient for production behavior. Focused queries and source ranking are part of the module's implementation depth, not workflow configuration exposed to callers.
- External-search latency and credits are product constraints for the current Synchronous Planning Run. The implementation should measure Tavily request count and elapsed time before considering additional query breadth.
- Existing Demo Mode remains deterministic and must not require `TAVILY_API_KEY` or `AMAP_KEY`.
- Completion means the code, tests, ADR/domain vocabulary, and the three learning documents all describe the same Tavily/Amap responsibility split.
