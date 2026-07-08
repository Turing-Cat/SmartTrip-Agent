# Weather, Distance, and Opening-Hours Checks

Status: resolved

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Add weather, distance, and opening-hours plan checks to the end-to-end planning workflow. Weather-incompatible outdoor activities and unreasonable intra-city movement should become blocking check failures when the data is clear. Opening-hours checks should block when a closure is reliable, and produce advisory findings when data is missing or uncertain.

The final CLI output should show important revisions and advisory findings in the check summary without exposing full internal logs.

## Acceptance criteria

- [x] Rain or unsuitable weather can cause an outdoor activity to be moved or replaced.
- [x] Unreasonable intra-city movement can cause the plan to be revised.
- [x] Confirmed closure can create a blocking check failure.
- [x] Missing or uncertain opening-hours data creates an advisory check finding.
- [x] The check summary includes weather, distance, and opening-hours outcomes.
- [x] Tests cover clear pass, blocking failure, and advisory data-gap cases for these checks.

## Blocked by

- `.scratch/smart-travel-planning/issues/02-deepseek-generation-integration.md`
- `.scratch/smart-travel-planning/issues/03-amap-travel-data-integration.md`

## Answer

Implemented deterministic weather, distance, and opening-hours checks using the structured travel data bundle. Weather checks now compare clear unsuitable weather, such as rain or high temperature, against outdoor activities in the plan. Distance checks fail when an activity transition is clearly unreasonable for a single-city itinerary. Opening-hours checks distinguish confirmed closures from uncertain or missing data: confirmed closures are blocking failures, while unknown or unavailable opening-hours data remains advisory.

Blocking weather, distance, and confirmed-closure failures now trigger provider revision attempts up to the shared 3-attempt limit. After each revision, the workflow reruns budget checks and recollects external travel data before deciding the final status, so an external-data revision cannot silently break budget constraints.

Tests cover rainy-weather revision from outdoor to indoor activity, unreasonable distance revision, confirmed closure revision, and missing opening-hours advisory behavior.
