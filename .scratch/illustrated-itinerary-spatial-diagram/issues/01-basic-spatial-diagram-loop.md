# Basic Itinerary Spatial Diagram Loop

Status: resolved

## Parent

`.scratch/illustrated-itinerary-spatial-diagram/PRD.md`

## What to build

Deliver the first complete Itinerary Spatial Diagram path from the Planning API to the Web Client and Visual Itinerary PDF. The backend selects no more than nine Major Places and returns their full names, Provider-backed coordinates, global order, and controlled Place Motifs. The traveler sees a basic static SVG titled “全程关键地点,” with numbered places and the permanent scale/route disclaimer; the same SVG prints without relying on external map tiles. Expand the contract alongside the legacy browser-map shape so the repository stays green while later tickets migrate edge cases and presentation detail.

## Acceptance criteria

- [x] Planning Response returns zero to nine backend-selected Major Places with full name, Provider-backed coordinates, global order, and a controlled Place Motif.
- [x] Nine is enforced as a capacity rather than a target; shorter results are not padded.
- [x] Food, shopping, nightlife, lodging, and itinerary logistics do not consume Major Place capacity.
- [x] Map Presentation contains geographic and presentation facts but no SVG coordinates or viewport-specific layout.
- [x] The Web Client renders a static responsive SVG titled “全程关键地点” for a normal multi-place result.
- [x] The permanent caption states that positions are illustrative, distances are not to scale, and connectors are not real roads or navigation routes.
- [x] The same SVG is visible in ordinary web output and print media without loading the Amap browser SDK.
- [x] A Risky Candidate Plan still renders its Web Risk Banner before the diagram.
- [x] Planning API and browser-level tests cover the complete new path using deterministic fake Provider data.
- [x] The current test suite remains green while legacy browser-map contract fields remain temporarily available for migration.
- [x] Relevant domain and learning documentation stays consistent with the delivered slice.

## Blocked by

None — can start immediately.
