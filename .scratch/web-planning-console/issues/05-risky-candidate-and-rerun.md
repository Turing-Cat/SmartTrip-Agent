# Risky Candidate Plan and Requirement Rerun

Status: resolved

## Parent

`.scratch/web-planning-console/PRD.md`

## What to build

Present Planning Failure as a useful but unmistakably unsafe domain outcome. The Web Client shows the Risky Candidate Plan, failed checks, and adjustment guidance, then lets the user change the requirement and rerun the complete workflow.

## Acceptance criteria

- [x] Planning Failure returns HTTP 200 with `planning_failure` status and a risky-candidate flag.
- [x] The Web Client places a strong failure banner before candidate itinerary content.
- [x] Failed checks and manual adjustment suggestions are easy to identify.
- [x] A risky candidate never uses successful status wording or styling.
- [x] The user can modify the Travel Requirement and run a new checked plan.
- [x] Generated itinerary cards remain read-only.
- [x] API and component tests cover the risky-candidate path with the difficult Demo budget scenario.

## Blocked by

- `02-complete-success-plan-and-markdown.md`
- `03-base-city-requirement-guardrail.md`

## Comments

The existing workflow's `planning_failure` now reaches the browser as a normal HTTP 200 domain response. The workbench renders a strong `风险候选计划` alert before the candidate itinerary, uses failure wording instead of success wording, and adds a dedicated adjustment-suggestion section beside failed checks. The left requirement form remains the only editing surface: changing it and submitting again runs a new checked request. Automated coverage uses the Demo provider with a 500 RMB Chengdu budget to produce a deterministic risky candidate, then verifies a corrected 6000 RMB rerun returns to the accepted state.
