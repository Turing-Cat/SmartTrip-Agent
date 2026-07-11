# Stay Segment Contract Foundation

Status: resolved

## Parent

`.scratch/date-aware-route-map-planning/PRD.md`

## What to build

Reshape a Structured Travel Plan around an ordered Stay Segment list so the current single-anchor experience keeps working end to end while the contract no longer assumes that one global lodging base must exist forever. This is a bounded structural migration, not Multi-Base behavior.

## Acceptance criteria

- [x] Planning Providers produce a plan containing exactly one Stay Segment with one Travel Anchor, one Lodging Base, and all current Travel Days.
- [x] Workflow validation rejects zero or multiple segments in the current phase.
- [x] CLI rendering, Markdown export, Planning Response, and Web Client preserve current successful and risky-candidate behavior through the new shape.
- [x] City trips and all existing Demo scenarios remain readable and behaviorally equivalent.
- [x] Multi-Base generation, Transfer Days, and hidden lodging-base changes are not introduced.
- [x] Automated Python and Web tests cover the migrated public behavior and exactly-one-segment invariant.
- [x] Learning docs and the code guide describe the new reading order and current one-segment boundary.

## Blocked by

None — can start immediately.

## Comments

This is the one intentional wide contract migration. Land it green across all existing consumers before adding date or route behavior.

Implemented the one-segment contract across Demo and DeepSeek Providers, LangGraph workflow, Amap collection, CLI and Markdown rendering, Planning API, and React result cards. DeepSeek still accepts its previous single-city JSON shape at the Provider boundary and converts it to one Stay Segment. Verified with 61 Python tests, 4 Web component tests, Vite type/build, lint, and Playwright desktop/mobile flows.
