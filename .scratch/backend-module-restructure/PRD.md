# Backend Module Restructure

Status: ready-for-human

## Outcome

Move all Python application code under one top-level `backend` package. The Agent becomes an
explicit backend module, alongside the HTTP, CLI, domain, integration, and runtime modules.
Remove the old `smarttrip_agent` package without a compatibility shim.

The refactor changes code ownership and import paths, but preserves the current Planning Workflow,
LangGraph nodes, Planning Request/Response behavior, CLI behavior, provider behavior, and user-facing
results.

## Target layout

```text
backend/
├── agent/
│   ├── workflow.py
│   ├── demo.py
│   └── rendering.py
├── api/
│   ├── app.py
│   ├── presenters.py
│   └── schemas.py
├── cli/
│   ├── __main__.py
│   ├── smoke.py
│   └── route_smoke.py
├── domain/
│   ├── models.py
│   ├── requirements.py
│   ├── preferences.py
│   └── activity_filters.py
├── integrations/
│   ├── planning.py
│   ├── travel_data.py
│   └── route_tool.py
└── runtime/
    ├── config.py
    ├── logging.py
    └── planning_run.py

tests/
├── agent/
├── api/
├── cli/
├── domain/
├── integrations/
└── runtime/
```

`backend`, `web`, `tests`, `data`, and `docs` remain peers at the repository root.

## Module responsibilities

- `backend.agent`: LangGraph Planning Workflow, state transitions, plan checks, revisions, demo
  scenarios, and Agent result rendering.
- `backend.api`: FastAPI transport, Planning Request/Response schemas, HTTP error mapping, and Web
  presentation mapping.
- `backend.cli`: command-line input/output and explicit smoke-test entry points.
- `backend.domain`: travel-planning vocabulary and data types shared across backend modules.
- `backend.integrations`: DeepSeek and Amap adapters plus Demo adapters that satisfy the same seams.
- `backend.runtime`: Backend Runtime Configuration, adapter assembly, and execution of one Planning
  Run.

## Planning Run refactor

Create one runtime module that owns:

1. selecting Real API Mode or Demo Mode;
2. constructing the matching planning and travel-data adapters;
3. invoking the existing Planning Workflow with those adapters;
4. translating integration/configuration/timeout failures into a small runtime failure taxonomy.

FastAPI must only translate HTTP data and runtime outcomes. CLI must only collect/render terminal
data and runtime outcomes. Neither caller should construct DeepSeek or Amap adapters directly.

The Planning Workflow remains independent of HTTP and CLI concerns. Its LangGraph node sequence,
state shape, retry limit, checks, and final `WorkflowResult` semantics do not change in this refactor.

## Import and entry-point migration

- Replace every `smarttrip_agent.*` import with the matching `backend.*` import.
- Delete the old `smarttrip_agent/` tree after all consumers move.
- Move root `main.py` to `backend/cli/__main__.py`.
- Change CLI invocation to `uv run python -m backend.cli`.
- Change the server target to `backend.api.app:create_app`.
- Update Docker, Playwright, scripts, documentation, and tests to use the new paths.
- Do not retain import aliases, forwarding modules, or a compatibility package.

## Test migration

Move tests by the interface they exercise:

- workflow, checks, revision, state, and failure behavior → `tests/agent/`
- Planning Request/Response and Map Presentation → `tests/api/`
- CLI behavior and Docker run scripts → `tests/cli/`
- requirement/date/stay-segment contracts → `tests/domain/`
- DeepSeek/Amap/travel-data/route adapters → `tests/integrations/`
- runtime-mode and adapter-assembly behavior → `tests/runtime/`

Tests should continue exercising public interfaces. Existing behavioral assertions must remain unless
their only purpose was verifying the old package path or old adapter assembly location.

## Documentation updates

Update the required teaching documents as part of the migration:

- `docs/TRAVEL-PLANNING-101.md`: explain that Agent is a backend module while Planning API and CLI
  are interaction modules.
- `docs/CODE-GUIDE.md`: replace the reading order and paths with the new backend layout.
- `docs/DECISIONS.md`: record the physical package migration and the decision to centralize Planning
  Run assembly without merging HTTP concerns into the Planning Workflow.
- `docs/AGENT-WORKFLOW.md`: update its source path reference.

The domain glossary does not need a new product term: Planning API, Planning Workflow, Backend
Runtime Configuration, and Planning Run already exist in `src/travel-planning/CONTEXT.md`.

## Non-goals

- No LangGraph node additions, removals, or reorderings.
- No change to plan generation prompts, checks, retry rules, RAG, or Provider behavior.
- No redesign of the External Travel Data or Planning Generation interfaces in this change.
- No frontend feature or visual change.
- No deletion of unrelated legacy files such as root `state.py`.
- No cleanup of pre-existing uncommitted user changes.

## Acceptance criteria

1. No Python source, test, Docker, Playwright, or maintained documentation references
   `smarttrip_agent`.
2. The `smarttrip_agent/` directory and root `main.py` no longer exist.
3. `backend/agent`, `api`, `cli`, `domain`, `integrations`, and `runtime` are importable packages.
4. FastAPI and CLI both execute a Planning Run through the runtime module.
5. Demo and Real adapter construction is covered at the runtime interface.
6. Existing focused tests and the complete Python suite pass after relocation.
7. Frontend typecheck/tests/build and relevant Playwright configuration checks pass.
8. Docker uses the new backend package and server target.
9. The three teaching documents and Agent workflow diagram reference the new code paths.

## Verification commands

```bash
UV_CACHE_DIR=/tmp/uv-cache uv run python -m unittest discover -s tests
UV_CACHE_DIR=/tmp/uv-cache uv run python -m backend.cli --help
UV_CACHE_DIR=/tmp/uv-cache uv run python -c "from backend.api.app import create_app; create_app(runtime_mode='demo')"
npm --prefix web test -- --run
npm --prefix web run build
rg -n "smarttrip_agent|python main.py|smarttrip_agent.api.app" \
  backend tests Dockerfile web scripts docs README.md pyproject.toml
```

The final `rg` command should return no maintained references; historical scratch artifacts may be
reported separately and left unchanged.

## Implementation result

Completed on 2026-07-15.

- Python: 101 tests passed.
- Web unit tests: 10 tests passed.
- Web lint and TypeScript/Vite build: passed.
- Playwright: 12 applicable scenarios passed; 12 project-configured scenarios skipped.
- Docker: final backend package image built successfully.
- CLI and FastAPI entry-point smoke imports: passed.
- Standards review: no remaining findings.
- Spec review: no remaining PRD deviations.
