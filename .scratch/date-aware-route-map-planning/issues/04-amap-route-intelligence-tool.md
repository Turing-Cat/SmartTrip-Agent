# Amap Route Intelligence Tool

Status: ready-for-agent

## Parent

`.scratch/date-aware-route-map-planning/PRD.md`

## What to build

Provide an Agent-callable Amap Route Intelligence Tool that safely resolves contextual place names and returns structured route evidence for selected critical legs, with shared request policy, caching, bounded usage, and honest failure states.

## Acceptance criteria

- [ ] Shared Amap request behavior owns server authentication, pacing, retries, error conversion, and safe logs across existing and new capabilities.
- [ ] Tool input accepts origin and destination Place References with Travel Anchor or regional context and a requested route mode.
- [ ] Place resolution returns Provider-backed identity, address, coordinates, and administrative context without accepting model-invented coordinates.
- [ ] Ambiguous or missing place matches return structured Route Evidence Gaps and never silently select the first result.
- [ ] Route output includes resolved endpoints, mode, distance, estimated travel time, data availability, and safe optional overlay geometry.
- [ ] Driving and public-transport paths support the agreed cross-attraction use cases; walking and cycling are not required for internal scenic-area routing in this slice.
- [ ] Identical route queries are cached within a Planning Run.
- [ ] A configurable call budget prevents unbounded Provider use and reports exhaustion explicitly.
- [ ] Provider configuration, rate-limit, timeout, malformed-response, and no-route cases map to the agreed error or data-gap boundary.
- [ ] Deterministic fake-HTTP tests cover resolution, routing, caching, fallback-ready results, and failure behavior.
- [ ] An explicit real-service smoke path can verify Tool wiring without joining the default suite.

## Blocked by

- `01-stay-segment-contract.md`
