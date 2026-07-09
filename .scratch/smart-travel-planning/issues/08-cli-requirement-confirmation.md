# CLI Requirement Confirmation

Status: resolved

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Add a CLI confirmation step after collecting user travel requirements and before initializing real providers or running generation. This protects real API calls from accidental input mistakes, especially when terminal rendering makes Chinese backspace behavior confusing.

## Acceptance criteria

- [x] `--demo none` shows a readable requirement summary before generation.
- [x] Confirming with `y` or `yes` continues to the existing workflow.
- [x] Declining with `n` or `no` cancels cleanly without calling provider setup or generation.
- [x] The summary shows destination, days, travelers, budget, normalized preferences, and normalized pace.
- [x] Built-in demos continue to run without a confirmation prompt.
- [x] Tests cover yes, no, and EOF cancellation paths.

## Blocked by

- `.scratch/smart-travel-planning/issues/06-clarification-turns-and-preference-pace-behavior.md`

## Answer

Implemented a confirmation step for `--demo none`. After collecting requirements, the CLI prints a summary with destination, trip length, traveler count, budget, normalized preferences, and pace. Users can continue with `y`/`yes`/`是`/`确认`, or cancel with `n`/`no`/`否` before provider setup and generation.

The confirmation happens before DeepSeek or Amap configuration is loaded, so cancelling does not require API keys and does not spend real API calls. Built-in demos still run without confirmation to keep deterministic demos fast.

Tests cover confirmation with `y` and `yes`, cancellation before provider setup, and EOF during confirmation without a traceback.
