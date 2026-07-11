# Base-City Trip Requirement Guardrail

Status: resolved

## Parent

`.scratch/web-planning-console/PRD.md`

## What to build

Make the first Web Planning Console honest about Base-City Trip scope. Users can submit a concrete city and correct invalid input without losing their requirement, while broad region-level destinations receive clear guidance instead of silent city inference.

## Acceptance criteria

- [x] Frontend and backend validate required fields, numeric bounds, pace, and destination shape.
- [x] A concrete supported city can start a Planning Run.
- [x] A broad region-level destination such as “西藏” receives a clear request correction message asking for a base city such as “拉萨”.
- [x] Validation happens before real Provider calls.
- [x] Form values remain available after validation or service errors.
- [x] The corrected requirement can be resubmitted through the same workbench.
- [x] Tests cover accepted city input, region-level rejection, and corrected resubmission.

## Blocked by

- `01-first-web-planning-tracer.md`

## Comments

`PlanningRequest` now acts as the API boundary: Pydantic rejects missing or invalid fields and known province/region-level destinations before `run_planning_workflow` can be invoked. The React request client turns the HTTP 422 detail into a visible form error without resetting browser inputs; a traveler can correct `西藏` to `拉萨` and submit again. The public HTTP and Web Client tests cover the accepted demo city, invalid request fields, regional rejection, and correction/resubmission.
