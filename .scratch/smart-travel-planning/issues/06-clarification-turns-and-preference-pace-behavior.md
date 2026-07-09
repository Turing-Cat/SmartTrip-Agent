# Clarification Turns and Preference/Pace Behavior

Status: resolved

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Add multi-turn clarification behavior for key missing travel requirements, and make preference tags plus travel pace visibly affect the generated plan. The CLI should ask for destination, trip length, traveler count, budget, preferences, and pace when any of those key requirements are missing before producing a credible first plan.

The final plan and check summary should make it clear how preference tags and relaxed, standard, or compact pace influenced the executable travel plan.

## Acceptance criteria

- [x] The CLI asks a clarification turn when destination is missing.
- [x] The CLI asks a clarification turn when trip length is missing.
- [x] The CLI asks a clarification turn when traveler count is missing.
- [x] The CLI asks a clarification turn when budget is missing.
- [x] The CLI asks a clarification turn when preferences are missing.
- [x] The CLI asks a clarification turn when travel pace is missing.
- [x] Free-text preferences are normalized into supported preference tags.
- [x] Relaxed, standard, and compact pace produce visibly different activity density.
- [x] Tests cover complete input, missing key requirements, preference normalization, and pace behavior.

## Blocked by

- `.scratch/smart-travel-planning/issues/02-deepseek-generation-integration.md`

## Answer

Implemented a requirement-collection boundary for clarification turns. The CLI keeps the existing Chengdu demo as the default path, and `--demo none` now collects missing destination, trip length, traveler count, budget, preferences, and pace before running the planning workflow. The same collector can also receive complete values from CLI flags and will skip prompts for fields already provided.

Pace values are normalized from English or Chinese aliases into the first-version Chinese pace vocabulary. The demo provider now makes pace visible in the structured plan: relaxed keeps the lower-density base itinerary, standard adds one optional extra block per day, and compact adds two optional extra blocks per day. Free-text preferences continue to normalize through the workflow before generation and checks.

Tests cover all-missing clarification prompts, complete input without prompts, CLI interactive collection through `--demo none`, preference normalization in the visible output, and relaxed/standard/compact density differences.
