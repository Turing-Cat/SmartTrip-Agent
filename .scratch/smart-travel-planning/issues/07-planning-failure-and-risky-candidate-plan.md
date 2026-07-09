# Planning Failure and Risky Candidate Plan

Status: resolved

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Add the final failure path for cases where the planning workflow cannot produce an acceptable plan within 3 revision attempts. The workflow should end in planning failure, explain the remaining blocking check failures, suggest manual adjustments, and optionally show a risky candidate plan that is clearly marked as not passing required checks.

This slice should include at least one intentionally difficult demo scenario that demonstrates automatic revision attempts and final failure behavior.

## Acceptance criteria

- [x] A scenario with unresolved blocking check failures stops after at most 3 revision attempts.
- [x] The final status is planning failure rather than success.
- [x] Remaining failed constraints are explained in the user-facing output.
- [x] The output includes practical manual adjustment suggestions.
- [x] If a risky candidate plan is shown, it is clearly marked as not passing required checks.
- [x] A risky candidate plan is never presented with the same status or wording as a successful plan.
- [x] Tests cover the retry limit, failure status, failed-constraint explanation, and risky candidate marking.

## Blocked by

- `.scratch/smart-travel-planning/issues/04-budget-range-check-and-revision.md`
- `.scratch/smart-travel-planning/issues/05-weather-distance-opening-hours-checks.md`
- `.scratch/smart-travel-planning/issues/06-clarification-turns-and-preference-pace-behavior.md`

## Answer

Implemented the terminal planning-failure path. When blocking checks still fail after at most three revision attempts, the workflow now returns `planning_failure` instead of generic failure or success. The last generated plan remains available as a risky candidate, but rendering clearly labels it as not passing required checks.

`WorkflowResult` now carries `risky_candidate` and `manual_adjustment_suggestions`, so CLI and Markdown output can show failed constraints, practical next steps, and a warning before the candidate itinerary. The difficult demo scenario is available through `--demo difficult`; it uses a deliberately impossible budget with the fixed demo provider to demonstrate the retry limit and final failure behavior without external API calls.

Tests cover retry limit behavior, failure status, failed-constraint explanation, risky candidate marking, Markdown export, and the difficult demo CLI path.
