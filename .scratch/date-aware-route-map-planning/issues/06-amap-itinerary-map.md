# Amap Itinerary Map

Status: resolved

## Parent

`.scratch/date-aware-route-map-planning/PRD.md`

## What to build

Show the checked plan on an optional interactive Amap Itinerary Map that reuses Agent-reviewed place and route evidence, synchronizes with daily itinerary cards, and degrades cleanly when client map configuration or rendering is unavailable.

## Acceptance criteria

- [x] Planning Response includes a dedicated Map Presentation with day-ordered display places and safe route overlays derived from Agent-reviewed evidence.
- [x] Raw Amap payloads, internal route alternatives, and server Web Service credentials are excluded from the browser contract.
- [x] A separate operator-configured browser map key loads Amap JavaScript API without asking travelers for credentials.
- [x] The map appears as a stable full-width band below the result heading and any risk warning.
- [x] Default view fits the current Stay Segment and provides all-days plus per-day controls.
- [x] Numbered markers preserve daily activity order and synchronize selection with itinerary day cards.
- [x] Provider-backed route geometry is visually distinct from endpoint-only position relationships.
- [x] Unresolved activities are omitted from the map with a clear non-blocking data-gap indication.
- [x] Missing key, SDK failure, or map rendering error leaves structured cards, checks, actions, and Markdown fully usable.
- [x] The map does not claim turn-by-turn navigation and is not embedded in Markdown in this slice.
- [ ] Desktop and mobile layouts use stable responsive dimensions, accessible controls, keyboard focus, and reduced-motion behavior.
- [ ] Component and Playwright tests cover day synchronization, risky-candidate ordering, map-unavailable fallback, and mobile readability with a controlled map adapter.
- [ ] Real browser map configuration has a separate explicit smoke checklist and is excluded from default automation.
- [ ] Learning docs and the code guide explain the browser/server Amap key boundary and Map Presentation flow.

## Blocked by

- `05-tool-informed-route-review.md`
