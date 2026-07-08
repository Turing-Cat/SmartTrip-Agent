# Planning Failure and Risky Candidate Plan

Status: ready-for-agent

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Add the final failure path for cases where the planning workflow cannot produce an acceptable plan within 3 revision attempts. The workflow should end in planning failure, explain the remaining blocking check failures, suggest manual adjustments, and optionally show a risky candidate plan that is clearly marked as not passing required checks.

This slice should include at least one intentionally difficult demo scenario that demonstrates automatic revision attempts and final failure behavior.

## Acceptance criteria

- [ ] A scenario with unresolved blocking check failures stops after at most 3 revision attempts.
- [ ] The final status is planning failure rather than success.
- [ ] Remaining failed constraints are explained in the user-facing output.
- [ ] The output includes practical manual adjustment suggestions.
- [ ] If a risky candidate plan is shown, it is clearly marked as not passing required checks.
- [ ] A risky candidate plan is never presented with the same status or wording as a successful plan.
- [ ] Tests cover the retry limit, failure status, failed-constraint explanation, and risky candidate marking.

## Blocked by

- `.scratch/smart-travel-planning/issues/04-budget-range-check-and-revision.md`
- `.scratch/smart-travel-planning/issues/05-weather-distance-opening-hours-checks.md`
- `.scratch/smart-travel-planning/issues/06-clarification-turns-and-preference-pace-behavior.md`
