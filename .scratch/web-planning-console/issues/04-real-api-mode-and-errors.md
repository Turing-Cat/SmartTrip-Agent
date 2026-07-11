# Real API Mode and Honest Service Errors

Status: resolved

## Parent

`.scratch/web-planning-console/PRD.md`

## What to build

Make Real API Mode the default Web Planning Console path and represent its waiting and service-error behavior honestly. DeepSeek and Amap run through server-side configuration, failures remain visible, and the Web Client prevents duplicate paid submissions.

## Acceptance criteria

- [x] Backend Runtime Configuration explicitly supports `real` and `demo`, with `real` as the default.
- [x] Real API Mode constructs the existing DeepSeek and Amap Providers using server-side environment variables.
- [x] A real failure never silently returns Demo data.
- [x] Validation, configuration, Provider, timeout, and unexpected errors use a stable API error body with appropriate HTTP status.
- [x] The Web Client shows explanatory Displayed Planning Stages while waiting.
- [x] Only one Planning Run can be active in the workbench; repeat submission is disabled.
- [x] Failed requests preserve the requirement and offer manual retry without automatic retry or a false cancellation promise.
- [x] An explicit smoke path verifies real Provider wiring without entering the default test suite.

## Blocked by

- `02-complete-success-plan-and-markdown.md`
- `03-base-city-requirement-guardrail.md`

## Comments

`SMARTTRIP_MODE` now accepts `real` or `demo` and defaults to `real`. The API loads project `.env` values server-side, creates DeepSeek and Amap Providers only for Real Mode, and never catches a real failure by substituting Demo data. Every failure body uses `{ "error": { "code", "message" } }`: validation is 422, configuration 503, provider 502, timeout 504, and unexpected errors 500. The React workbench disables duplicate submissions, shows explanatory stages while the synchronous request is active, preserves inputs after failure, and requires a manual resubmit. `python -m smarttrip_agent.api.smoke` is the explicit paid real-integration path; it is excluded from default tests. API regression tests now validate the request model and registered route function directly because the installed FastAPI/httpx `TestClient` adapter is deprecated and blocked during exception-response tests; the replacement suite runs in under a second.
