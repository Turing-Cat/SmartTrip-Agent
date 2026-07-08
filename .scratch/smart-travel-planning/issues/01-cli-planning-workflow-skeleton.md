# CLI Planning Workflow Skeleton

Status: resolved

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Build the first runnable CLI demo path for the Smart Travel Planning Agent. The slice should accept a fixed demo scenario, run a minimal planning workflow, produce a structured travel plan, render a Chinese user-facing travel plan, show a concise check summary, and export the result as Markdown.

This slice may use built-in demo data instead of real DeepSeek or Amap calls, but it should establish provider boundaries so later slices can replace those boundaries with real integrations without changing the visible workflow.

## Acceptance criteria

- [x] Running the CLI with a Chengdu demo scenario produces a complete user-facing travel plan in Chinese.
- [x] The plan is internally represented as structured data with days, morning/afternoon/evening time blocks, main activities, optional meal suggestions, and rationale.
- [x] The CLI output includes a concise check summary rather than internal debug logs.
- [x] The workflow exposes a clear final status such as success or failure.
- [x] The final result can be exported as Markdown and includes both the travel plan and check summary.
- [x] Tests can run without network access or API keys.

## Blocked by

None - can start immediately

## Answer

Implemented the first runnable CLI planning workflow skeleton. The CLI supports the Chengdu demo scenario, produces a structured travel plan, renders a Chinese user-facing plan, shows a concise check summary with final status, and can export the result as Markdown. The implementation uses a demo planning provider boundary so later issues can replace it with DeepSeek and Amap integrations while tests continue to run without network access or API keys.
