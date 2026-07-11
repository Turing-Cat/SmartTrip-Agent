# Tool-Informed LangGraph Route Review

Status: resolved

## Parent

`.scratch/date-aware-route-map-planning/PRD.md`

## What to build

Let the planning model identify Route-Critical Legs, call the Route Intelligence Tool selectively, and revise or explain candidate routes while deterministic workflow rules protect Stay Segment boundaries and prevent missing evidence from becoming a passed result.

## Acceptance criteria

- [x] LangGraph has an explicit Tool-Informed Route Review loop after candidate places exist and before final acceptance.
- [x] The model queries only Route-Critical Legs and skips meals, hotel rest, luggage actions, and ordinary same-attraction movement.
- [x] City route review tries a time-oriented driving estimate first and may inspect public transport when needed.
- [x] Remote scenic route review checks public transport availability first and may use a driving estimate as a fallback assumption.
- [x] Driving evidence never claims that taxi, charter supply, or fare is verified.
- [x] Transfer Legs and Experience Movement are interpreted differently in review and user-facing explanation.
- [x] Long but feasible movement produces a concise Route Burden Advisory rather than a fixed-distance failure.
- [x] Implausible or unresolved critical routes feed the existing revision loop and may finish as a Risky Candidate Plan.
- [x] Non-critical Route Evidence Gaps remain advisory; Provider-wide Tool failures remain service errors.
- [x] The fixed 15-kilometer Distance Check is removed only after replacement behavior is covered.
- [x] Planning Response, Markdown, and Web cards expose only material route guidance, not Tool calls or raw evidence.
- [x] Workflow tests cover meaningful scenic routes, accidental distant jumps, revision, call-budget exhaustion, and final failure.

## Blocked by

- `03-date-matched-weather-coverage.md`
- `04-amap-route-intelligence-tool.md`
