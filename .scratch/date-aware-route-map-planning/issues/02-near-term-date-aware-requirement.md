# Near-Term Date-Aware Travel Requirement

Status: ready-for-agent

## Parent

`.scratch/date-aware-route-map-planning/PRD.md`

## What to build

Let a traveler submit a Trip Start Date plus optional Arrival and Departure Windows through the CLI and Web Planning Console, receive clear rolling-horizon validation, and see calendar dates and conservative boundary-day behavior in the generated plan.

## Acceptance criteria

- [ ] Travel Requirement, Planning Request, Planning Response, CLI confirmation, and Web form carry a required Trip Start Date.
- [ ] Optional Arrival and Departure Windows use morning, afternoon, or evening vocabulary consistently.
- [ ] The inclusive Travel Date Range must fit entirely between today and the next 30 calendar days, using an injectable clock in tests.
- [ ] Past, malformed, and over-horizon dates fail before paid Provider calls and preserve Web form input for correction.
- [ ] Travel Days expose their calendar dates without replacing morning, afternoon, and evening structure.
- [ ] Arrival and departure windows constrain the corresponding boundary-day content.
- [ ] Missing optional windows produce conservative local activities and advisory guidance rather than failure.
- [ ] Existing Demo Mode has deterministic dates without depending on the wall clock.
- [ ] Python, Web component, and request-validation tests cover boundary dates and month transitions.

## Blocked by

- `01-stay-segment-contract.md`
