# Budget Range Check and Revision

Status: ready-for-agent

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Add budget category and budget range behavior to the planning workflow. The user-facing result should explain rough cost estimates using categories rather than exact itemized prices. If the estimate exceeds the user's budget, the workflow should create a blocking check failure and run revision attempts until the plan fits or the retry limit is reached.

This slice should preserve the LLM/check separation: the language model may revise a plan, but deterministic budget checks decide whether the revised plan passes.

## Acceptance criteria

- [ ] The structured plan includes cost estimates as ranges, grouped by budget categories.
- [ ] The check summary shows the trip budget, estimated total range, and budget result.
- [ ] An over-budget plan creates a blocking check failure.
- [ ] A blocking budget failure triggers automatic revision attempts.
- [ ] The workflow stops after at most 3 revision attempts.
- [ ] Tests cover within-budget, over-budget, missing budget, missing estimate, and range-based estimates.

## Blocked by

- `.scratch/smart-travel-planning/issues/01-cli-planning-workflow-skeleton.md`
- `.scratch/smart-travel-planning/issues/02-deepseek-generation-integration.md`
