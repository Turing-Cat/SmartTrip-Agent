# Weather, Distance, and Opening-Hours Checks

Status: ready-for-agent

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Add weather, distance, and opening-hours plan checks to the end-to-end planning workflow. Weather-incompatible outdoor activities and unreasonable intra-city movement should become blocking check failures when the data is clear. Opening-hours checks should block when a closure is reliable, and produce advisory findings when data is missing or uncertain.

The final CLI output should show important revisions and advisory findings in the check summary without exposing full internal logs.

## Acceptance criteria

- [ ] Rain or unsuitable weather can cause an outdoor activity to be moved or replaced.
- [ ] Unreasonable intra-city movement can cause the plan to be revised.
- [ ] Confirmed closure can create a blocking check failure.
- [ ] Missing or uncertain opening-hours data creates an advisory check finding.
- [ ] The check summary includes weather, distance, and opening-hours outcomes.
- [ ] Tests cover clear pass, blocking failure, and advisory data-gap cases for these checks.

## Blocked by

- `.scratch/smart-travel-planning/issues/02-deepseek-generation-integration.md`
- `.scratch/smart-travel-planning/issues/03-amap-travel-data-integration.md`
