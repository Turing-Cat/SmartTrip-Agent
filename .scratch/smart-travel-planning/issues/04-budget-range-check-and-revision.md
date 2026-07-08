# Budget Range Check and Revision

Status: resolved

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Add budget category and budget range behavior to the planning workflow. The user-facing result should explain rough cost estimates using categories rather than exact itemized prices. If the estimate exceeds the user's budget, the workflow should create a blocking check failure and run revision attempts until the plan fits or the retry limit is reached.

This slice should preserve the LLM/check separation: the language model may revise a plan, but deterministic budget checks decide whether the revised plan passes.

## Acceptance criteria

- [x] The structured plan includes cost estimates as ranges, grouped by budget categories.
- [x] The check summary shows the trip budget, estimated total range, and budget result.
- [x] An over-budget plan creates a blocking check failure.
- [x] A blocking budget failure triggers automatic revision attempts.
- [x] The workflow stops after at most 3 revision attempts.
- [x] Tests cover within-budget, over-budget, missing budget, missing estimate, and range-based estimates.

## Blocked by

- `.scratch/smart-travel-planning/issues/01-cli-planning-workflow-skeleton.md`
- `.scratch/smart-travel-planning/issues/02-deepseek-generation-integration.md`

## Answer

Implemented structured budget range behavior and automatic budget revision attempts. `StructuredTravelPlan` now carries a `CostEstimate` made of category-level `CostRange` values, while the old `budget_estimate` text remains available for display compatibility.

The workflow now computes budget pass/fail deterministically from the structured range. A total range fully under budget passes, a range crossing the budget becomes advisory, and a range whose low end exceeds the budget becomes a blocking failure. Missing user budget fails without revision because the model cannot fix absent user input. Missing plan estimates and over-budget estimates trigger provider revision attempts up to the 3-attempt limit.

The CLI and Markdown output now include a visible category-level "费用估算" section. DeepSeek prompts and parsing now support `cost_estimate.categories`, and DeepSeek revision calls receive failed check messages so the model can produce a cheaper revised plan while deterministic checks still decide the outcome.
