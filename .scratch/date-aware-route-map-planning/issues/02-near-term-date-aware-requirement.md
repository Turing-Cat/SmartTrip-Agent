# Near-Term Date-Aware Travel Requirement

Status: resolved

## Parent

`.scratch/date-aware-route-map-planning/PRD.md`

## What to build

Let a traveler submit a Trip Start Date plus optional Arrival and Departure Windows through the CLI and Web Planning Console, receive clear rolling-horizon validation, and see calendar dates and conservative boundary-day behavior in the generated plan.

## Acceptance criteria

- [x] Travel Requirement, Planning Request, Planning Response, CLI confirmation, and Web form carry a required Trip Start Date.
- [x] Optional Arrival and Departure Windows use morning, afternoon, or evening vocabulary consistently.
- [x] The inclusive Travel Date Range must fit entirely between today and the next 30 calendar days, using an injectable clock in tests.
- [x] Past, malformed, and over-horizon dates fail before paid Provider calls and preserve Web form input for correction.
- [x] Travel Days expose their calendar dates without replacing morning, afternoon, and evening structure.
- [x] Arrival and departure windows constrain the corresponding boundary-day content.
- [x] Missing optional windows produce conservative local activities and advisory guidance rather than failure.
- [x] Existing Demo Mode has deterministic dates without depending on the wall clock.
- [x] Python, Web component, and request-validation tests cover boundary dates and month transitions.

## Blocked by

- `01-stay-segment-contract.md`

## Comments

Implemented the date-aware requirement across the domain model, CLI, Planning API, LangGraph workflow, Markdown renderer, and React Planning Console. The API validates the entire date range before it constructs real Providers. The workflow keeps a full date-stamped candidate for checks and separately creates conservative user-facing boundary days, so arrival/return presentation does not erase POIs used by weather and distance validation. Verified with 67 Python tests plus Web component tests, Vite build, and lint. The Playwright screenshot suite could not be rerun because the execution environment rejected its local-server launch after hitting an external usage limit; rerun `cd web && npm run test:e2e` when that environment is available.
