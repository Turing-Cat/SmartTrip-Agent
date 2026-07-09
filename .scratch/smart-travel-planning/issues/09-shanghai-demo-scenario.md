# Shanghai Demo Scenario

Status: resolved

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Add a built-in Shanghai demo scenario for the fixed offline demo provider. The scenario should demonstrate a 3-day, 1-traveler, 3000 RMB, history-and-culture plus local-experience trip with standard pace.

## Acceptance criteria

- [x] CLI supports `--demo shanghai`.
- [x] The Shanghai demo runs without API keys or network access.
- [x] The rendered output clearly shows Shanghai, 3 days, 1 traveler, 3000 RMB, standard pace, and relevant activities.
- [x] The demo provider supports Shanghai while still failing clearly for unsupported custom demo-provider cities.
- [x] Tests cover CLI output and structured workflow output for the Shanghai demo.

## Blocked by

- `.scratch/smart-travel-planning/issues/01-cli-planning-workflow-skeleton.md`
- `.scratch/smart-travel-planning/issues/04-budget-range-check-and-revision.md`

## Answer

Implemented a built-in Shanghai demo scenario. `--demo shanghai` now runs offline through the demo provider, using a 3-day, 1-traveler, 3000 RMB, history-and-culture plus local-experience requirement with standard pace.

The demo provider now supports both Chengdu and Shanghai fixed plans, while unsupported custom demo-provider destinations still fail with a clear message that points users to `--provider deepseek`.

Tests cover the Shanghai CLI output and structured workflow result, including destination, trip length, traveler count, budget, pace, and representative Shanghai activities.
