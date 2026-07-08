# Clarification Turns and Preference/Pace Behavior

Status: ready-for-agent

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Add multi-turn clarification behavior for key missing travel requirements, and make preference tags plus travel pace visibly affect the generated plan. The CLI should ask for destination, trip length, traveler count, budget, preferences, and pace when any of those key requirements are missing before producing a credible first plan.

The final plan and check summary should make it clear how preference tags and relaxed, standard, or compact pace influenced the executable travel plan.

## Acceptance criteria

- [ ] The CLI asks a clarification turn when destination is missing.
- [ ] The CLI asks a clarification turn when trip length is missing.
- [ ] The CLI asks a clarification turn when traveler count is missing.
- [ ] The CLI asks a clarification turn when budget is missing.
- [ ] The CLI asks a clarification turn when preferences are missing.
- [ ] The CLI asks a clarification turn when travel pace is missing.
- [ ] Free-text preferences are normalized into supported preference tags.
- [ ] Relaxed, standard, and compact pace produce visibly different activity density.
- [ ] Tests cover complete input, missing key requirements, preference normalization, and pace behavior.

## Blocked by

- `.scratch/smart-travel-planning/issues/02-deepseek-generation-integration.md`
