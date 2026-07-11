# Date-Aware, Tool-Informed Travel Planning PRD

Status: ready-for-agent

## Problem Statement

SmartTrip-Agent can generate and check a Base-City Trip, but its current Travel Requirement has no trip date, its weather result is not matched to the actual travel days, and its fixed 15-kilometer Distance Check cannot distinguish an unreasonable attraction jump from a meaningful scenic route. It also assumes that every destination is a city with one global lodging area, which excludes trips organized around a specific scenic area such as Sayram Lake and makes the future Multi-Base direction expensive to introduce.

The Web Planning Console presents itinerary cards without a geographic view. Even when Amap resolves activity coordinates, travelers cannot easily understand where the places sit, how a day moves through them, or why the Agent warns about a long route. A hand-drawn schematic would look map-like without showing real roads or geography, while repeating POI and route lookup in the browser could disagree with the Agent's evidence.

## Solution

Extend the current single-segment planning loop with a required Trip Start Date, optional Arrival and Departure Windows, date-matched Amap weather, a city-or-scenic-area Travel Anchor, and an ordered Stay Segment contract that is currently constrained to exactly one segment. The entire Travel Date Range must fall inside a rolling 30-day Near-Term Planning Horizon. Weather collection remains a mandatory LangGraph step; only dates inside the provider's actual Forecast Coverage may receive a passed Weather Check.

Replace the fixed Distance Check with an Amap-backed Route Intelligence Tool. The planning model identifies Route-Critical Legs, resolves their Place References, calls the Tool selectively, and uses the returned distance and travel-time evidence to revise implausible arrangements or explain a Route Burden Advisory. Tool facts, POI resolution, transport-mode comparisons, caching, and call budgets remain internal. Deterministic code retains structural invariants and honest data-gap handling instead of fixed kilometer thresholds.

Return a dedicated Map Presentation derived from the same Resolved Places and route evidence reviewed by the Agent. The Web Client renders an optional Amap Itinerary Map below the result heading and any risk warning, with day filtering, numbered markers, and safe Route Overlays synchronized with itinerary cards. The map is progressive enhancement: structured cards remain authoritative, and missing map configuration or SDK failure never changes the Planning Result.

## User Stories

1. As a traveler, I want to enter the date on which Day 1 activities begin, so that the plan reflects when I will actually travel.
2. As a traveler, I want the start date to mean my first itinerary day rather than the time I leave home, so that overnight transport does not shift the plan incorrectly.
3. As a traveler, I want the complete trip to stay within the supported future window, so that the Agent does not promise data it cannot credibly check.
4. As a traveler, I want past dates rejected before Provider calls, so that I can correct the requirement without wasting time or quota.
5. As a traveler, I want an optional arrival window, so that Day 1 does not contain activities before I am available.
6. As a traveler, I want an optional departure window, so that the final day preserves time for luggage and station or airport travel.
7. As a traveler, I want conservative boundary-day plans when I omit arrival or departure timing, so that the Agent does not assume two full sightseeing days.
8. As a traveler, I want missing boundary timing shown as guidance rather than a failed plan, so that optional information remains optional.
9. As a traveler, I want the original calendar date shown with each travel day, so that I can connect the itinerary to weather and opening information.
10. As a traveler, I want weather matched to my actual travel dates, so that today's weather is not presented as a future trip check.
11. As a traveler, I want the Agent to use every daily forecast actually returned by the Provider, so that a multi-day trip is not checked against only the first forecast day.
12. As a traveler, I want dates outside Forecast Coverage identified clearly, so that unavailable weather is not displayed as passed.
13. As a traveler, I want to rerun planning closer to departure, so that newly available forecasts can improve the same requirement.
14. As a traveler, I want seasonal suitability to shape activity suggestions without being described as an exact forecast, so that the plan remains useful and honest.
15. As a traveler, I want a concrete city to remain a valid Travel Anchor, so that ordinary city trips stay simple.
16. As a traveler, I want a specific scenic area to be a valid Travel Anchor, so that trips can be organized around lakes, mountains, and cultural sites.
17. As a traveler, I want the Agent to derive a practical Lodging Base near a scenic anchor, so that I do not need to know the surrounding administrative geography first.
18. As a traveler, I want broad region inputs to remain insufficient, so that the Agent does not silently choose a core destination for me.
19. As a traveler, I want one current Stay Segment to group the anchor, lodging base, and consecutive days, so that the plan has a clear geographic center.
20. As a future long-trip traveler, I want the plan contract to leave room for multiple Stay Segments, so that Multi-Base Trips can be added without replacing the whole response shape.
21. As a traveler, I want ordinary arrival, hotel, luggage, and return activities preserved, so that geographic checks do not erase real logistics.
22. As a traveler, I want the Agent to distinguish a Transfer Leg from Experience Movement, so that scenic cycling or driving is not treated as wasted travel.
23. As a traveler, I want long but meaningful scenic routes retained when they fit the day, so that fixed kilometer rules do not flatten the experience.
24. As a traveler, I want the Agent to check only Route-Critical Legs, so that routine local movement does not consume unnecessary Provider calls.
25. As a traveler, I want place names resolved in the correct regional context, so that route evidence does not point to a same-named attraction elsewhere.
26. As a traveler, I want ambiguous place matches reported as data gaps, so that precise-looking numbers are not based on the wrong POI.
27. As a traveler, I want route judgment grounded in Amap distance and travel-time evidence, so that the model does not invent geographic feasibility.
28. As a traveler, I want travel time to matter more than raw kilometers, so that mountain roads, high-speed transit, and scenic loops are interpreted differently.
29. As a traveler, I want the Agent to choose route modes internally, so that I am not required to solve local transportation before requesting a plan.
30. As a traveler, I want material route assumptions stated when they affect feasibility, so that a driving estimate is not mistaken for verified public transport.
31. As a traveler, I want normal local movement omitted from the result, so that route evidence does not overwhelm the itinerary.
32. As a traveler, I want a concise Route Burden Advisory for a long but feasible day, so that I can choose whether the travel time is worthwhile.
33. As a traveler, I want an unresolved Route-Critical Leg to trigger revision, so that the Agent tries to repair the plan before presenting it.
34. As a traveler, I want unresolved critical routes to produce a Risky Candidate Plan after revisions are exhausted, so that they are not disguised as accepted.
35. As a traveler, I want non-critical route gaps to remain advisory, so that one minor missing connection does not discard an otherwise useful plan.
36. As a traveler, I want an interactive map of my checked itinerary, so that I can understand the spatial shape of the trip quickly.
37. As a traveler, I want numbered markers grouped by day, so that the map order matches the itinerary order.
38. As a traveler, I want to select a day on the map or an itinerary card, so that both views focus on the same activities.
39. As a traveler, I want verified route geometry visually distinct from a simple endpoint relationship, so that a straight line is not presented as a real road.
40. As a traveler, I want a map failure to leave the full itinerary readable, so that presentation infrastructure cannot destroy a completed plan.
41. As a traveler, I want risky-candidate warnings to appear before the map, so that an attractive visualization cannot hide failed checks.
42. As a project owner, I want the server Web Service key kept separate from the browser map key, so that backend credentials are not exposed.
43. As a project owner, I want browser map configuration controlled by the operator, so that travelers never enter Provider keys or settings.
44. As a developer, I want route facts shared by Agent review and map presentation, so that the browser cannot display a different route from the one checked.
45. As a developer, I want repeated route lookups cached and bounded, so that revisions do not exhaust quota through duplicate calls.
46. As a developer, I want real Amap calls excluded from default automation, so that tests remain deterministic and free to run.
47. As a developer, I want explicit real-service smoke paths for weather, route, and map configuration, so that integration wiring can be verified deliberately.

## Implementation Decisions

- Structured Travel Plan becomes an ordered list of Stay Segments. The current workflow and contracts require exactly one segment; multiple segments and Transfer Days remain deferred.
- A Stay Segment owns one Travel Anchor, one Lodging Base, and consecutive Travel Days.
- Travel Anchor accepts a concrete city or a specific scenic area. Broad regions remain invalid because the system must not invent a core destination.
- Travel Requirement adds a required Trip Start Date and optional Arrival and Departure Windows using morning, afternoon, and evening vocabulary.
- Travel Date Range is inclusive and must fit entirely between the current local date and the next 30 calendar days.
- Missing arrival or departure windows produce conservative, local boundary-day arrangements and advisory guidance.
- Weather collection is mandatory and workflow-owned. It occurs after requirement normalization and before candidate generation.
- Weather data is represented per forecast date. Only date-matched entries inside Forecast Coverage may drive a passed or failed Weather Check.
- Seasonal suitability may guide model generation but cannot impersonate an actual Weather Check.
- A shared Amap client owns authentication, request pacing, retries, error conversion, and safe logging across Amap capabilities.
- Route Intelligence Tool accepts contextual Place References rather than model-generated coordinates.
- Only unambiguously Resolved Places may become trusted route endpoints or map markers.
- The model identifies and queries Route-Critical Legs selectively. Meals, hotel rest, luggage handling, and ordinary movement inside one attraction do not each require route calls.
- Route calls are cached and governed by a configurable per-run budget. Budget exhaustion creates a Route Evidence Gap.
- Route Tool requests one mode at a time. The model chooses and may query a fallback mode when the first result does not establish feasibility.
- Cross-attraction route review focuses on driving and public transport. Walking and cycling remain primarily scenic-area experience semantics in this slice.
- Route Tool returns facts and availability, not a pass/fail judgment.
- Tool-Informed Route Review may revise route content and write advisories. Code retains one-base-per-segment structure, Provider error boundaries, and the rule that missing critical evidence cannot become passed.
- Provider-wide failures remain service errors. Critical route gaps use revision and risky-candidate behavior; non-critical gaps remain advisory.
- Route mode selection, raw Provider data, coordinates, POI IDs, caching, retries, and call budgets remain internal.
- Planning Response adds a deliberate Map Presentation rather than exposing the internal Travel Data Bundle or raw Amap responses.
- Map Presentation includes day-ordered display places and safe route overlays derived from Agent-reviewed evidence.
- The Web Client uses Amap JavaScript API only for rendering. It does not repeat POI search or route planning.
- The browser map key is separate from the server Web Service key and is operator-configured with appropriate client restrictions.
- The Itinerary Map is a full-width result band below the heading and any Web Risk Banner. It defaults to the current Stay Segment and synchronizes day selection with itinerary cards.
- Structured itinerary cards remain authoritative. Map configuration or SDK failure degrades only the visualization.
- Markdown export remains textual and includes route guidance but no map image in this phase.

## Testing Decisions

- The primary backend test seam remains the complete Planning API request and response. Tests submit date-aware requests with fake planning, weather, place, and route capabilities and assert success, risky candidate, validation, service error, and Map Presentation behavior.
- Existing workflow tests remain the source of truth for revision counts, planning failure, advisory findings, and Markdown semantics.
- Stay Segment migration tests assert the public plan behavior and exactly-one-segment invariant rather than internal conversion helpers.
- Date tests use an injected clock so rolling 30-day boundaries, leap/month transitions, and past-date rejection remain deterministic.
- Weather tests use multi-day fake casts and assert exact date matching, partial Forecast Coverage, unavailable dates, and conservative advisories.
- Route Tool tests use fake HTTP responses for successful resolution, ambiguous places, missing routes, mode fallback, caching, call-budget exhaustion, retries, and Provider errors.
- LangGraph tests assert observable Tool-Informed Route Review outcomes rather than graph implementation details: selected route evidence, revision, advisory, and risky-candidate status.
- Web component tests cover date fields, boundary errors, map loading, map-unavailable fallback, day selection, marker ordering, route-overlay labels, and preservation of risk warnings.
- Browser end-to-end tests use Demo Mode and a controlled map adapter. They cover one successful date-aware plan, one route-driven risky candidate, and one map SDK failure that leaves the itinerary usable.
- Default tests never call real DeepSeek, Amap Web Service, or Amap JavaScript API.
- Explicit smoke tests verify real date-matched weather and route Tool wiring when credentials are present. Browser map configuration is verified separately and deliberately.
- Responsive verification covers desktop and mobile map dimensions, day controls, marker/card synchronization, overflow, reduced motion, and map failure states.

## Out of Scope

- Multiple active Stay Segments, Multi-Base Trip generation, or Transfer Day checks.
- Trips whose Travel Date Range extends beyond the next 30 calendar days.
- Exact long-range weather forecasting or historical climate guarantees.
- International weather, routing, or non-Amap map rendering.
- User-required structured transport-mode selection.
- Guaranteed taxi, charter vehicle, inventory, fare, or booking availability.
- Turn-by-turn navigation, live vehicle location, live route following, or route editing.
- Detailed walking and cycling checks inside a scenic area.
- Exact minute-by-minute activity schedules.
- Browser-side POI search or route recomputation.
- Map images embedded in Markdown exports.
- Offline map tiles, native mobile maps, or independent frontend deployment.
- Booking, payment, reservation, accounts, plan history, or public anonymous deployment safeguards.

## Further Notes

- The current Distance Check remains active until the Tool-Informed Route Review slice replaces it with tested behavior; intermediate tickets must keep the suite green.
- Map rendering depends on Provider licensing, quotas, and client-key security configuration. These are operator concerns and must not become traveler-facing settings.
- The approved blue-green workbench visual direction remains. The map is the result area's signature visual element, while controls, cards, and checks remain quiet and work-focused.
- The existing CLI remains a diagnostic surface. Date-aware fields should be supported there where practical, but the Web Planning Console is the primary acceptance surface for this effort.
