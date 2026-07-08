# Travel Planning

This context defines the domain language for a demonstrable smart travel planning agent. The first version focuses on planning and self-checking an itinerary, not booking, payment, login, or real travel commerce workflows.

## Language

**Smart Travel Planning Agent**:
An agent that turns a user's travel requirements into an executable travel plan and checks that plan against constraints before presenting it.
_Avoid_: Travel booking product, OTA, booking agent

**Demonstrable Agent**:
The first product boundary for this project: an agent built to show a complete planning loop for resume and learning purposes, without production commerce features.
_Avoid_: Production travel product, booking platform

**CLI Demo**:
The first interaction surface for demonstrating the agent. The user interacts through a command-line flow rather than a web or mobile interface.
_Avoid_: Web app, mobile app, production UI

**Plan Export**:
A Markdown version of the final travel plan and check summary that can be saved after a CLI demo run.
_Avoid_: Long-term session history, account history

**Demo Scenario**:
A fixed travel-planning input used to validate and present the first-version agent. Demo scenarios should cover both normal planning and automatic revision after check failures.
_Avoid_: Full market coverage, arbitrary-city guarantee

**Travel Commerce Workflow**:
Real-world transaction capabilities such as booking, payment, login, order management, refunds, and merchant inventory.
_Avoid_: Trip planning, itinerary generation

**Reference Recommendation**:
A hotel, restaurant, attraction, or activity suggestion shown to help the user plan manually. It is not a purchase path, booking path, or commercial offer.
_Avoid_: Booking option, orderable item, purchase link

**Booking Action**:
Any action that starts or completes a real travel transaction, such as booking a hotel, buying a ticket, reserving a restaurant, paying, or redirecting to checkout. The first version explicitly excludes booking actions.
_Avoid_: Reference recommendation, planning suggestion

**Executable Travel Plan**:
A trip plan detailed enough for a user to follow at a day and time-block level, including activities, meal suggestions, rough timing, and rationale. In the first version, it does not include city-transport routing.
_Avoid_: Navigation itinerary, booking-ready itinerary

**Structured Travel Plan**:
A machine-readable representation of an executable travel plan that plan checks can inspect reliably before a user-facing version is shown.
_Avoid_: Natural-language-only itinerary

**User-Facing Travel Plan**:
A Chinese natural-language presentation of the checked travel plan for the CLI demo user.
_Avoid_: Internal JSON, raw model output

**Time Block**:
One coarse part of a travel day used to structure the plan. The first version uses morning, afternoon, and evening blocks, with at most one main activity and optional meal suggestions per block.
_Avoid_: Minute-level schedule, calendar slot

**Cost Estimate**:
A rough budget check for a travel plan, expressed as totals or ranges when exact prices are not knowable. It is not a guaranteed quote or an itemized invoice.
_Avoid_: Exact quote, itemized cost, live price

**Budget Category**:
A coarse spending group used to make a cost estimate explainable, such as lodging, meals, tickets and activities, local transport buffer, and miscellaneous buffer.
_Avoid_: Line item, invoice item

**Budget Range**:
A low-to-high estimate for a budget category or whole trip, used when exact costs are unavailable or unreliable.
_Avoid_: Fixed price, exact cost

**External Travel Data**:
Real data fetched from outside the agent to check or improve a travel plan, such as weather, attraction details, opening hours, location, or distance information.
_Avoid_: Mock data, static sample data

**Weather Check**:
A constraint check that uses real weather data to decide whether activities should be kept, moved, or replaced.
_Avoid_: Weather display

**Opening-Hours Check**:
A constraint check that verifies whether a planned attraction, restaurant, or activity is likely to be open at the planned time. If opening-hours data is unavailable, the result is advisory rather than blocking.
_Avoid_: Business listing display

**Distance Check**:
A constraint check that uses location or distance data to find plans with unreasonable movement between activities. It does not require turn-by-turn route planning in the first version.
_Avoid_: Navigation routing

**Lodging Area**:
A recommended city area for staying during the trip, chosen for convenience relative to the planned activities and user preferences.
_Avoid_: Hotel booking

**Hotel Candidate**:
A hotel POI shown as a reference option in the CLI demo. It is not a bookable offer and does not include guaranteed live price or inventory.
_Avoid_: Hotel offer, room inventory, booking option

**Domestic China Trip**:
The first-version travel scope: trips within mainland China, planned primarily in Chinese, using RMB budget assumptions and domestic travel data where possible.
_Avoid_: Global trip, international trip

**Single-City Trip**:
A trip whose destination is one city. The first version does not plan cross-city transfers or multi-city itineraries.
_Avoid_: Multi-city trip, cross-city itinerary

**Travel Requirement**:
Information the user gives the agent to shape a travel plan, including destination, trip length, traveler count, budget, preferences, and pace.
_Avoid_: Form field, query parameter

**Key Missing Requirement**:
A travel requirement that must be clarified before the agent can produce a credible first plan. In the first version, the key requirements are destination, trip length, traveler count, budget, preferences, and pace.
_Avoid_: Optional detail, nice-to-have input

**Clarification Turn**:
A follow-up question the agent asks to collect a key missing requirement before generating or revising a travel plan.
_Avoid_: Validation error, form prompt

**User Preference**:
A natural-language statement about what the traveler likes, dislikes, wants to prioritize, or wants to avoid.
_Avoid_: Preference tag, filter

**Preference Tag**:
A normalized label inferred from user preferences so the agent can plan, check, and explain consistently. The first-version tags are food, history and culture, nature, family-friendly, shopping, nightlife, local experience, and avoiding influencer hotspots.
_Avoid_: Raw preference text, keyword

**Travel Pace**:
The user's desired density of activities in the plan. The first-version paces are relaxed, standard, and compact.
_Avoid_: Speed, intensity

**Plan Check**:
A self-check the agent runs against a travel plan before presenting it, such as budget, weather, opening-hours, distance, preference, or pace checks.
_Avoid_: Unit test, validation only

**Check Summary**:
A concise user-facing summary of plan check results and important revisions, shown without exposing full internal workflow logs.
_Avoid_: Debug log, trace dump

**Planning Workflow**:
The end-to-end loop that turns travel requirements into a checked travel plan, revises the plan when blocking checks fail, and ends in either an acceptable plan or a planning failure.
_Avoid_: Script, single prompt

**Generation Step**:
A workflow step where the language model interprets travel requirements, creates a travel plan, revises a plan, or writes user-facing explanations.
_Avoid_: Constraint check

**Deterministic Check**:
A rule-based or data-based plan check whose result should not depend on the language model's self-assessment.
_Avoid_: LLM judgment, subjective review

**Blocking Check Failure**:
A failed plan check that must trigger a revision attempt before the plan can be presented as acceptable. First-version examples include exceeding budget range, confirmed closure, weather-incompatible outdoor activities, unreasonable distance, and pace overload.
_Avoid_: Warning, suggestion

**Advisory Check Finding**:
A plan check result that should be shown to the user without forcing a revision, usually because the data is uncertain, incomplete, or only weakly affects plan quality.
_Avoid_: Blocking failure, hard error

**Revision Attempt**:
One automatic attempt to change a travel plan after a plan check fails. The first version allows at most three revision attempts before reporting failure.
_Avoid_: Infinite retry, manual edit

**Planning Failure**:
A final state where the agent cannot produce a travel plan that passes the required checks within the allowed revision attempts, so it explains the failing constraints and suggests manual adjustments.
_Avoid_: Crash, silent fallback

**Risky Candidate Plan**:
A travel plan shown after planning failure that may still be useful to the user but is explicitly marked as not passing required checks.
_Avoid_: Successful plan, fallback success

**Data Availability Gap**:
A case where external travel data is missing, stale, incomplete, or unavailable, so the agent must explain the limitation instead of pretending the check is certain.
_Avoid_: API error only, missing field only
