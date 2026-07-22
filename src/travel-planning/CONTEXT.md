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

**Portfolio Demo User**:
The first web audience for the project: a reviewer, interviewer, teacher, or curious user who wants to understand and try the agent's planning loop. This user is evaluating the agent's reasoning and product clarity, not trying to complete a real booking.
_Avoid_: Paying traveler, platform customer, merchant

**Web Planning Console**:
The first web interaction surface for the project. It lets a portfolio demo user enter a travel requirement, confirm the requirement, generate a checked plan, inspect check results, see planning failures, and export the result. It does not include accounts, booking, payment, or long-term trip management.
_Avoid_: Travel marketplace, booking site, marketing landing page

**Web Client**:
The browser-based part of the Web Planning Console that collects a travel requirement and presents planning progress, itinerary cards, check results, failures, and exports.
_Avoid_: Static prototype, provider console, browser-side agent

**Planning API**:
The server-side web boundary that accepts a travel requirement, runs the Planning Workflow, and returns a structured planning result to the Web Client.
_Avoid_: DeepSeek API, Amap API, agent UI

**Planning Request**:
The stable web input contract sent by the Web Client to start one Planning Run. It carries the user's preference as original natural-language text rather than requiring the browser to infer Preference Tags.
_Avoid_: Internal workflow state, provider prompt, form payload

**Planning Response**:
The stable web result contract returned by the Planning API, containing the information needed to present a successful plan or a Risky Candidate Plan. It preserves the original User Preference alongside the interpreted Preference Tags without exposing internal workflow or provider data.
_Avoid_: WorkflowResult serialization, raw model output, provider response

**Interface Prototype**:
A disposable design artifact used to validate the Web Planning Console's layout, states, and vocabulary before building the production frontend and backend integration.
_Avoid_: Production web app, API implementation, permanent documentation page

**Real API Mode**:
The default operating mode for the Web Planning Console. It runs the existing planning workflow with real provider integrations, currently DeepSeek for planning and Amap for travel data, using server-side environment variables; failures remain visible and never silently switch to Demo Mode.
_Avoid_: Mock-only UI, static showcase, client-side secret entry

**Demo Mode**:
A backend-configured operating mode for stable offline demonstrations. It exercises the same user-facing workflow shape as Real API Mode, but runs only when a developer explicitly selects it.
_Avoid_: Automatic failure fallback, primary product mode, decorative sample page

**Backend Runtime Configuration**:
The server-side configuration that explicitly chooses Real API Mode or Demo Mode and configures provider integrations. Real API Mode is the default, and the Web Client never exposes mode selection, provider selection, or secret entry.
_Avoid_: Front-end provider switch, browser secret input, model settings form

**Single-Page Planning Workbench**:
The chosen layout model for the first Web Planning Console. The user can edit requirements, run planning, and inspect the generated plan and checks on one screen, so the planning loop stays visible.
_Avoid_: Multi-step wizard, separate result-only page

**Agent Progress Track**:
A user-facing summary of the planning workflow's major milestones, such as requirement confirmation, candidate generation, budget check, weather check, distance check, preference check, and final status. It helps users understand why the plan can be trusted without exposing internal graph state or debug logs.
_Avoid_: LangGraph trace, raw workflow state, developer log

**Synchronous Planning Run**:
The first web execution model for Real API Mode. The user starts one planning run, waits while the system completes provider calls and checks, then receives the final result in one response.
_Avoid_: Live event stream, multi-request workflow

**Displayed Planning Stage**:
A front-end status label that tells the user what kind of work is happening during a synchronous planning run, such as preparing requirements, calling providers, collecting travel data, running checks, or rendering results. It is an explanatory UI state, not a guarantee that the backend has emitted a live trace event.
_Avoid_: Backend trace event, exact internal node state

**Structured Itinerary Card**:
The primary web presentation unit for a checked travel plan. It displays one day, time block, activity, rationale, meal suggestion, or check finding in a scannable structured layout instead of relying on one long Markdown document as the main reading surface.
_Avoid_: Raw Markdown as primary UI, unstructured chat answer

**Itinerary Spatial Diagram**:
A single static, responsive whole-trip SVG that places only Major Places from provider-backed coordinates without splitting or grouping them by Travel Day or Stay Segment. It uses reusable Place Motifs and decorative terrain-like atmosphere, preserves approximate compass direction, and may compress distance or displace labels for legibility; it has no pan, zoom, hover dependency, or navigation interaction.
It is titled "全程关键地点" and always states that positions are illustrative, distances are not to scale, and Sequence Connectors are neither roads nor navigation routes. Its deterministic layout uses the same input to produce the same projection and label placement; a compact number-to-name index supports small-screen reading without introducing Travel Day groups.
_Avoid_: Itinerary Map, route map, 环线, real road route, navigation diagram

**Place Motif**:
A reusable visual symbol assigned by the backend from the controlled categories `culture`, `urban_landmark`, `mountain`, `water`, `nature`, and `generic`. It communicates broad place character without claiming to depict that specific attraction; uncertain classifications use `generic` rather than guessing from the place name.
_Avoid_: Unique attraction illustration, generated destination artwork, map marker icon

**Route Overlay**:
A provider-backed route geometry used internally as planning evidence, not as part of traveler-facing Map Presentation or the Itinerary Spatial Diagram. The diagram may connect places only to communicate trip order and must never present that connection as a road or verified route.
_Avoid_: Diagram connector, decorative route line, navigation instruction

**Sequence Connector**:
A subtle, single-style curve that visually guides the reader through globally numbered Major Places in itinerary order. It has no arrow or day-based color and represents neither a road, transport mode, verified route, nor distance.
_Avoid_: Route Overlay, road line, daily route, navigation path

**Map Presentation**:
The deliberate Planning Response subset used to render an Itinerary Spatial Diagram, containing globally ordered Major Places with provider-backed coordinates, backend-assigned Place Motifs, and the names omitted for missing evidence. It carries geographic and presentation facts but no viewport-specific drawing coordinates; projection, distance compression, collision handling, and SVG layout belong to the Web Client.
_Avoid_: Raw Amap response, browser-side route planning, internal Travel Data Bundle

**Spatial Evidence Fallback**:
The traveler-facing presentation used when some or all Major Places lack reliable Provider coordinates. Resolved places remain in the diagram, omitted names appear in an evidence note, one resolved place has no Sequence Connector, and zero resolved places become a Key Place List instead of an empty SVG or invented spatial relationship. Daily itinerary cards remain authoritative and unchanged.
_Avoid_: Fake map, imputed coordinate, silent omission, planning failure

**Major Place**:
One of at most nine attractions, cultural landmarks, or natural destinations selected to represent the whole trip spatially. Food, shopping, nightlife, generic family activities, lodging, and itinerary logistics are itinerary details rather than Major Places; the limit is a capacity, not a target.
_Avoid_: Every activity, every Resolved Place, map stop

**Plan Export**:
A portable presentation of the final travel plan and check summary. The Web Planning Console primarily exports a Visual Itinerary PDF and retains Markdown as a secondary text format.
_Avoid_: Long-term session history, account history

**Visual Itinerary PDF**:
A fixed-layout, mobile-readable travel booklet built from the same checked Planning Response as the Web Client. A short warm-paper cover leads into a dominant whole-trip Itinerary Spatial Diagram, followed by coordinated cost/check summaries and complete daily cards. It excludes workbench controls and attraction-specific imagery, and remains clearly marked when it contains a Risky Candidate Plan.
_Avoid_: Screenshot of the workbench, raw Markdown converted to PDF, booking document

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

**Daily Route**:
The ordered set of activities and movements for one Travel Day, normally beginning and ending at its Lodging Base unless the day is an explicit transfer day.
_Avoid_: Flat POI list, navigation instructions

**Transfer Leg**:
Movement whose main purpose is reaching the next activity or lodging base. Its travel time contributes to the day's transport burden.
_Avoid_: Experience Movement, attraction

**Route-Critical Leg**:
A Transfer Leg or experience connection whose route evidence can materially change whether a Daily Route is credible, such as travel between a Lodging Base and a remote anchor or between primary activities in different areas.
_Avoid_: Every adjacent activity pair, meal stop, hotel rest

**Experience Movement**:
Movement that is itself a primary travel experience, such as scenic cycling, hiking, or driving a landscape route. Its duration contributes to activity load rather than being treated only as transport overhead.
_Avoid_: Transfer Leg, incidental commute

**Cost Estimate**:
A code-computed set of Budget Ranges derived from traveler assumptions, trip shape, Pricing Evidence, and explicit fallbacks. It is not a guaranteed quote or an itemized invoice.
_Avoid_: Exact quote, itemized cost, live price

**Cost Calculation Basis**:
The traveler-safe explanation of the quantities, policy, and evidence used to calculate one Budget Category, such as nights, rooms, occupancy, travelers, meals, and reference consumption.
_Avoid_: Hidden formula, model rationale, raw provider payload

**Pricing Evidence**:
Optional Provider data such as hotel reference consumption or restaurant per-person consumption used to improve a Cost Estimate. Hotel Pricing Evidence is never a date-specific room quote, inventory result, or booking offer.
_Avoid_: Live hotel price, guaranteed menu price, commerce offer

**Budget Category**:
A coarse spending group used to make a cost estimate explainable, such as lodging, meals, tickets and activities, local transport buffer, and miscellaneous buffer.
_Avoid_: Line item, invoice item

**Budget Range**:
A low-to-high estimate for a budget category or whole trip, used when exact costs are unavailable or unreliable.
_Avoid_: Fixed price, exact cost

**External Travel Data**:
Real data fetched from outside the agent to check or improve a travel plan, such as weather, attraction details, opening hours, location, or distance information.
_Avoid_: Mock data, static sample data

**Web Travel Intelligence**:
Source-linked destination and dated weather research collected before plan generation. It supplies candidate knowledge and Forecast Coverage but never trusted coordinates or route facts.
_Avoid_: Raw Tavily response, geographic authority, model memory

**Destination Research**:
A set of attributable candidate places, reasons, and access notices shaped by the Travel Anchor, original User Preference, and normalized Preference Tags. A candidate becomes geographically trusted only after Provider-backed Place Resolution.
_Avoid_: Final itinerary, verified POI, unsourced recommendation

**Source Provenance**:
The title, URL, excerpt, retrieval time, source class, and optional publication date that let a traveler understand where one research claim or forecast came from.
_Avoid_: Raw search response, generated answer, hidden citation

**Weather Check**:
A constraint check that uses date-matched forecast data to decide whether activities should be kept, moved, or replaced. Dates outside Forecast Coverage cannot receive a passed weather result.
_Avoid_: Weather display, current weather used for a future trip

**Seasonal Suitability Guidance**:
Date-aware guidance used while generating activities that commonly fit the destination's season. It does not claim to know the trip's actual daily weather and does not by itself certify a Weather Check.
_Avoid_: Weather forecast, deterministic weather result

**Forecast Coverage**:
The subset of the Travel Date Range for which Web Travel Intelligence contains exact-date, location-matched, recently published, non-conflicting weather evidence. Dates outside it carry a Weather Evidence Gap until the traveler reruns planning closer to departure.
_Avoid_: Assumed forecast horizon, entire planning horizon

**Weather Evidence Gap**:
A Travel Date with missing, undated, stale, ambiguous, unparseable, or equally credible conflicting weather sources. It remains advisory and can never produce a passed Weather Check.
_Avoid_: Provider outage, inferred forecast, passed weather

**Opening-Hours Check**:
A constraint check that verifies whether a planned attraction, restaurant, or activity is likely to be open at the planned time. If opening-hours data is unavailable, the result is advisory rather than blocking.
_Avoid_: Business listing display

**Daily Route Feasibility Check**:
A check that evaluates whether a Daily Route is executable using travel time, activity duration, route continuity, mobility mode, daily load, and return-to-base requirements. It distinguishes Transfer Legs from Experience Movement instead of failing a route solely because two places exceed a fixed distance.
_Avoid_: Distance Check, fixed-kilometer threshold, turn-by-turn navigation

**Route Burden Advisory**:
A user-facing warning that a Daily Route appears executable but includes substantial movement that may reduce experience time. It exposes only the meaningful travel-time assumption and action needed, not provider calls, raw routes, or internal mode comparisons.
_Avoid_: Route failure, minute-level itinerary, raw distance output

**Route Intelligence Tool**:
An Agent-callable capability that returns structured Amap route facts for selected places and modes, including resolved endpoints, distance, estimated travel time, and data availability. It supplies evidence but does not decide whether the itinerary passes.
_Avoid_: Route judge, raw Amap response, fixed distance checker

**Place Reference**:
A human-readable place name plus its Travel Anchor or regional context, used as input for provider-backed place resolution. A model must not invent coordinates for it.
_Avoid_: Verified POI, raw coordinate, globally unique place name

**Resolved Place**:
A Place Reference matched unambiguously to provider-backed identity and location data, such as a POI ID, address, coordinates, and administrative area. Only Resolved Places may be used as endpoints for trusted route evidence.
_Avoid_: First search result, model-invented coordinate, ambiguous place match

**Route Evidence Gap**:
A missing, ambiguous, unsupported, or exhausted route lookup that prevents the Agent from claiming complete route evidence. A gap on a Route-Critical Leg drives revision and may end in a Risky Candidate Plan; a non-critical gap remains advisory.
_Avoid_: Passed route, provider-wide outage, invented route estimate

**Tool-Informed Route Review**:
Model reasoning that uses Route Intelligence Tool facts to understand route purpose, identify long but meaningful experiences, revise implausible arrangements, and explain Route Burden Advisories. Code retains structural guardrails and does not let missing route evidence become a passed check.
_Avoid_: Model self-certification, fixed-kilometer threshold, deterministic route calculation

**Lodging Area**:
A recommended city area for staying during the trip, chosen for convenience relative to the planned activities and user preferences.
_Avoid_: Hotel booking

**Travel Anchor**:
The city or specific scenic area that gives the trip its primary geographic and experiential focus. The planning workflow may derive a different Lodging Base when the anchor itself is not a practical place to stay.
_Avoid_: Administrative region, lodging address, arbitrary POI

**Lodging Base**:
The place from which a traveler begins and normally returns at the end of a travel day. It may match a city Travel Anchor or be derived near a scenic-area Travel Anchor.
_Avoid_: Travel Anchor, booked hotel, administrative destination

**Hotel Candidate**:
A hotel POI collected as possible reference data for a future recommendation surface. It is not included in the first Planning Response and does not represent guaranteed price, inventory, or suitability.
_Avoid_: Verified recommendation, hotel offer, room inventory, booking option

**Domestic China Trip**:
The first-version travel scope: trips within mainland China, planned primarily in Chinese, using RMB budget assumptions and domestic travel data where possible.
_Avoid_: Global trip, international trip

**Base-City Trip**:
A trip organized around one lodging base city, with city activities and reasonable nearby outings that return to the same base that day. This is the scope of the first Web Planning Console phase.
_Avoid_: Strict city-limits trip, Multi-Base Trip, cross-city overnight itinerary

**Experience-Anchored Trip**:
A trip organized around one specific scenic area or primary experience, with a practical Lodging Base derived nearby and related activities connected into meaningful daily routes.
_Avoid_: Base-City Trip, arbitrary collection of distant POIs, Multi-Base Trip

**Stay Segment**:
A consecutive portion of a trip organized around one Travel Anchor and one Lodging Base. Current planning contains exactly one Stay Segment; a future Multi-Base Trip may connect multiple segments with Transfer Days.
_Avoid_: Arbitrary date range, individual hotel night, entire trip assumed to have one base

**Multi-Base Trip**:
A longer trip divided into regional stays, each organized around a base city for two to four consecutive nights before an inter-region transfer. It belongs to the second web development phase.
_Avoid_: Base-City Trip, day trip, arbitrary daily hotel changes

**Transfer Day**:
An explicit Multi-Base Trip day whose primary purpose is moving from one Lodging Base to another. It may include light activities but must not be treated as an ordinary same-base sightseeing day.
_Avoid_: Day trip, long-distance attraction hop, hidden lodging change

**Travel Requirement**:
Information the user gives the agent to shape a travel plan, including Travel Anchor, Trip Start Date, trip length, traveler count, budget, original User Preference, derived Preference Tags, and pace, with optional arrival and departure windows. Normalization adds tags without deleting the original text.
_Avoid_: Form field, query parameter

**Trip Start Date**:
The calendar date assigned to Day 1 of the itinerary, when planned travel activities begin at the destination. It is not necessarily the date or time the traveler leaves home.
_Avoid_: Booking date, request date, transport departure timestamp

**Travel Date Range**:
The inclusive range derived from the Trip Start Date and trip length, used to reason about seasonal suitability and date-dependent conditions throughout the trip.
_Avoid_: Generation date, current forecast window

**Near-Term Planning Horizon**:
The supported request window from today through the next 30 calendar days. The entire Travel Date Range must fall inside this horizon.
_Avoid_: Forecast Coverage, unrestricted future planning

**Arrival Window**:
An optional coarse indication of when the traveler becomes available at the destination on Day 1, expressed as morning, afternoon, or evening rather than an exact transport time.
_Avoid_: Exact arrival timestamp, transport timetable

**Departure Window**:
An optional coarse indication of when the traveler must leave the Lodging Base on the final day, expressed as morning, afternoon, or evening. When absent, final-day activities remain light, local, and easy to cancel.
_Avoid_: Exact departure timestamp, assumed full final day

**Requirement Rerun**:
The first-version web recovery path after an unsatisfactory or failed plan. The user edits the travel requirement and starts a new planning run instead of directly editing generated itinerary cards.
_Avoid_: Manual itinerary editing, partial card rewrite

**Key Missing Requirement**:
A travel requirement that must be clarified before the agent can produce a credible first plan. The key requirements include Travel Anchor, Trip Start Date, trip length, traveler count, budget, preferences, and pace; Arrival Window and Departure Window remain optional.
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
A failed plan check that must trigger a revision attempt before the plan can be presented as acceptable. Examples include exceeding budget range, confirmed closure, weather-incompatible outdoor activities, an infeasible Daily Route, and pace overload.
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

**Web Risk Banner**:
A prominent warning shown in the Web Planning Console when a risky candidate plan is displayed. It explains that the plan failed required checks and highlights the blocking reasons before the user reads the itinerary cards.
_Avoid_: Subtle warning, hidden error, success styling

**Data Availability Gap**:
A case where external travel data is missing, stale, incomplete, or unavailable, so the agent must explain the limitation instead of pretending the check is certain.
_Avoid_: API error only, missing field only
