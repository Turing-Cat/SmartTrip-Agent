# Tool-Informed LangGraph Route Review

Status: ready-for-agent

## Parent

`.scratch/date-aware-route-map-planning/PRD.md`

## What to build

Let the planning model identify Route-Critical Legs, call the Route Intelligence Tool selectively, and revise or explain candidate routes while deterministic workflow rules protect Stay Segment boundaries and prevent missing evidence from becoming a passed result.

## Acceptance criteria

- [ ] LangGraph has an explicit Tool-Informed Route Review loop after candidate places exist and before final acceptance.
- [ ] The model queries only Route-Critical Legs and skips meals, hotel rest, luggage actions, and ordinary same-attraction movement.
- [ ] City route review tries a time-oriented driving estimate first and may inspect public transport when needed.
- [ ] Remote scenic route review checks public transport availability first and may use a driving estimate as a fallback assumption.
- [ ] Driving evidence never claims that taxi, charter supply, or fare is verified.
- [ ] Transfer Legs and Experience Movement are interpreted differently in review and user-facing explanation.
- [ ] Long but feasible movement produces a concise Route Burden Advisory rather than a fixed-distance failure.
- [ ] Implausible or unresolved critical routes feed the existing revision loop and may finish as a Risky Candidate Plan.
- [ ] Non-critical Route Evidence Gaps remain advisory; Provider-wide Tool failures remain service errors.
- [ ] The fixed 15-kilometer Distance Check is removed only after replacement behavior is covered.
- [ ] Planning Response, Markdown, and Web cards expose only material route guidance, not Tool calls or raw evidence.
- [ ] Workflow tests cover meaningful scenic routes, accidental distant jumps, revision, call-budget exhaustion, and final failure.

## Blocked by

- `03-date-matched-weather-coverage.md`
- `04-amap-route-intelligence-tool.md`
