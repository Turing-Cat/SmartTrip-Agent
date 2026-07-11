# First Web Planning Tracer

Status: resolved

## Parent

`.scratch/web-planning-console/PRD.md`

## What to build

Create the smallest complete Web Planning Console path: a user enters a supported Demo Mode Travel Requirement in the Web Client, submits it to the Planning API, and sees the plan title returned by the existing Planning Workflow. This slice establishes the React/FastAPI project shape and the initial dedicated Web Contract without implementing the full result surface.

## Acceptance criteria

- [x] The Web Client is a React, TypeScript, and Vite application with a Travel Requirement form.
- [x] The Planning API exposes `POST /api/plans` with a dedicated Planning Request and initial Planning Response.
- [x] Demo Mode is selected explicitly through backend configuration for deterministic local development.
- [x] Submitting the supported Chengdu requirement invokes the existing Planning Workflow rather than static browser data.
- [x] The Web Client displays the returned destination and day count.
- [x] Backend behavior is tested through the HTTP endpoint, and frontend behavior is tested through the user-facing form seam.
- [x] Existing Python tests continue to pass.

## Blocked by

None — can start immediately.

## Comments

## Answer

Added the first complete Web Planning tracer. The React form submits a dedicated Planning Request to FastAPI, the API converts it into the existing `TravelRequirement`, runs the existing LangGraph Planning Workflow in explicit Demo Mode, and returns an initial dedicated Planning Response. The Web Client renders the returned destination and day count.

The behavior is covered at the agreed public seams: a FastAPI endpoint test and a Testing Library user-flow test. All Python tests, the frontend test, TypeScript production build, and frontend lint pass. Browser server startup could not be exercised inside the current restricted sandbox because local port binding was unavailable; the documented local commands remain the manual acceptance path.
