# DeepSeek Generation Integration

Status: ready-for-agent

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Replace the fake generation path with a real DeepSeek-backed generation step using its OpenAI-compatible API format. The workflow should use the language model for requirement interpretation, preference normalization, initial structured travel plan generation, plan revision text, and user-facing explanation while keeping deterministic checks responsible for pass/fail decisions.

The implementation should keep a fake language-model provider available for automated tests and local runs without credentials.

## Acceptance criteria

- [ ] The workflow can call DeepSeek through an OpenAI-compatible client when credentials and configuration are provided.
- [ ] The generation step returns structured travel plan data that downstream checks can inspect reliably.
- [ ] Free-text preferences can be normalized into the first-version preference tags.
- [ ] The user-facing plan remains Chinese natural-language output, not raw model JSON.
- [ ] Missing or invalid DeepSeek configuration fails with a clear setup message rather than a traceback.
- [ ] Automated tests can exercise the same workflow through a fake language-model provider.

## Blocked by

- `.scratch/smart-travel-planning/issues/01-cli-planning-workflow-skeleton.md`
