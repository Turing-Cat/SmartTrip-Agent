# DeepSeek Generation Integration

Status: resolved

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Replace the fake generation path with a real DeepSeek-backed generation step using its OpenAI-compatible API format. The workflow should use the language model for requirement interpretation, preference normalization, initial structured travel plan generation, plan revision text, and user-facing explanation while keeping deterministic checks responsible for pass/fail decisions.

The implementation should keep a fake language-model provider available for automated tests and local runs without credentials.

## Acceptance criteria

- [x] The workflow can call DeepSeek through an OpenAI-compatible client when credentials and configuration are provided.
- [x] The generation step returns structured travel plan data that downstream checks can inspect reliably.
- [x] Free-text preferences can be normalized into the first-version preference tags.
- [x] The user-facing plan remains Chinese natural-language output, not raw model JSON.
- [x] Missing or invalid DeepSeek configuration fails with a clear setup message rather than a traceback.
- [x] Automated tests can exercise the same workflow through a fake language-model provider.

## Blocked by

- `.scratch/smart-travel-planning/issues/01-cli-planning-workflow-skeleton.md`

## Answer

Implemented the DeepSeek generation integration behind the existing planning-provider boundary. The CLI now supports `--provider demo` and `--provider deepseek`; the DeepSeek provider reads configuration from `DEEPSEEK_API_KEY`, `DEEPSEEK_BASE_URL`, and `DEEPSEEK_MODEL`, sends an OpenAI-compatible chat completions request, asks for JSON output, and parses the response into `StructuredTravelPlan` dataclasses.

The workflow now normalizes free-text preferences before generation and checks, while rendering still produces Chinese natural-language CLI and Markdown output rather than exposing raw model JSON. Missing DeepSeek configuration exits with a clear setup message and no traceback. Tests cover the OpenAI-compatible request shape, configuration failure behavior, CLI failure behavior without credentials, structured response parsing, and fake-provider workflow behavior.
