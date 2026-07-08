## Agent skills

### Issue tracker

Issues and PRDs are tracked as local markdown under `.scratch/`; external PRs are not a triage surface. See `docs/agents/issue-tracker.md`.

### Triage labels

This repo uses the default triage vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

This repo uses a multi-context domain-doc layout via root `CONTEXT-MAP.md`. See `docs/agents/domain.md`.

### Teaching-Oriented Collaboration Guide

Kevin (the owner) is a first-time developer in agent workflow and travel-planning product development. This project is explicitly how he learns to build a Smart Travel Planning Agent. This shapes how you work here:

- When explaining any work, teach the concept (what/why) before the mechanism; assume zero prior domain knowledge; anchor explanations to real code paths and real past failures, not abstractions.
- Maintain the three-tier learning docs as the code evolves, so they never go stale:
  - `docs/TRAVEL-PLANNING-101.md` — domain knowledge: what the Smart Travel Planning Agent is, the core subsystems, design questions + Kevin's answers
  - `docs/CODE-GUIDE.md` — code map: per-package reading order, knowledge points, design tradeoffs
  - `docs/DECISIONS.md` — decision log: design choices made, the reasoning, and lessons learned from bugs/rework
