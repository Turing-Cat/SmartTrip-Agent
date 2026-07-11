# Unified Build, Docker, and Run Documentation

Status: resolved

## Parent

`.scratch/web-planning-console/PRD.md`

## What to build

Package the complete Web Planning Console as one locally verifiable deployment. Development keeps normal Vite and FastAPI processes, while the built application and Planning API run from one Docker service and one origin.

## Acceptance criteria

- [x] Development commands run Vite and FastAPI separately with `/api` proxying.
- [x] The production frontend build is served by FastAPI without interfering with `/api` routes.
- [x] One Docker image builds and starts the complete application.
- [x] Demo and Real runtime configuration is documented without exposing secrets to the browser.
- [x] Local, Docker, automated-test, and explicit real-smoke commands are documented.
- [x] A container acceptance check verifies both the page and Planning API.
- [x] Learning docs and the code guide describe the new Web Client and Planning API reading order.

## Blocked by

- `06-responsive-workbench.md`

## Comments

FastAPI mounts compiled `web/dist/assets` and falls back to `web/dist/index.html` only after `/api/plans` is registered. `Dockerfile` uses Node to build the client and a Python/uv final stage to run Uvicorn. The image was built locally as `smarttrip-agent:local`, started in explicit Demo Mode on port 8010, and verified with both `/` and `POST /api/plans`; the temporary acceptance container was then stopped.
