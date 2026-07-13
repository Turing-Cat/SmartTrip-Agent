# Retire the Browser Amap Map

Status: ready-for-agent

## Parent

`.scratch/illustrated-itinerary-spatial-diagram/PRD.md`

## What to build

Contract the completed migration by removing the obsolete browser-map surface and its operational configuration while preserving Amap behind the backend boundary. Travelers keep the finished Itinerary Spatial Diagram and Agent-reviewed travel facts without browser SDK loading, map keys, security proxy behavior, route-looking overlays, or legacy map failure states.

## Acceptance criteria

- [ ] Legacy Route Overlay fields are removed from the traveler-facing diagram contract after every Web Client caller has migrated.
- [ ] The Amap JavaScript SDK loader, browser map instance, map markers, map polylines, and map loading/error states are removed.
- [ ] Browser map key configuration and the browser-map security proxy are removed from runtime configuration, deployment guidance, and tests.
- [ ] The Web Client performs no browser-side POI search, route lookup, place classification, or coordinate invention.
- [ ] Backend Amap place resolution, coordinates, travel facts, and Route Evidence remain available to the Planning Workflow.
- [ ] Route Overlay remains backend planning evidence and is not repurposed as a Sequence Connector.
- [ ] No user-facing wording calls the result a route map, loop route, travel map, or navigation route.
- [ ] Default automation makes no Amap JavaScript API call and no obsolete browser-map smoke path remains.
- [ ] Planning API, web component, responsive visual, print visual, workflow, and route-evidence regression suites pass together.
- [ ] Travel Planning 101, Code Guide, Decisions, domain glossary, runtime guidance, and accepted ADR status describe the final “Amap provides facts; SmartTrip provides expression” boundary.

## Blocked by

- `02-honest-spatial-evidence-fallbacks.md`
- `03-illustrated-deterministic-spatial-layout.md`
- `04-visual-itinerary-travel-booklet.md`
