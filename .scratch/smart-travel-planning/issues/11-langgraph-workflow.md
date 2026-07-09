# LangGraph Workflow

Status: resolved

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Model the planning workflow with LangGraph so the major workflow states are explicit: requirement normalization, plan generation, deterministic checks, travel-data collection, revision attempts, and finalization.

## Acceptance criteria

- [x] The project depends on LangGraph.
- [x] `run_planning_workflow` still exposes the same public API and returns the same `WorkflowResult` behavior.
- [x] The workflow graph has explicit nodes for normalization, generation, checks, travel data, revision, and finalization.
- [x] Existing CLI and workflow tests continue to pass.
- [x] Tests verify the LangGraph node structure at a public seam.

## Blocked by

- `.scratch/smart-travel-planning/issues/07-planning-failure-and-risky-candidate-plan.md`
- `.scratch/smart-travel-planning/issues/10-preference-match-check.md`

## Answer

Installed LangGraph and migrated the internal planning workflow orchestration to a compiled `StateGraph`. `run_planning_workflow` keeps the same public API, but now invokes explicit graph nodes for requirement normalization, plan generation, budget checks, travel-data collection, travel-data checks, revision, and finalization.

The graph keeps the existing provider boundaries: `PlanningProvider` and `TravelDataProvider` are still passed through state, so tests can continue using fake providers and production runs can use DeepSeek/Amap. The compiled graph is cached because the graph structure is static and per-run state still carries the requirement and provider instances.

Tests verify the public graph node structure and confirm that the Shanghai workflow still returns a normal `WorkflowResult`. The full suite continues to pass.
