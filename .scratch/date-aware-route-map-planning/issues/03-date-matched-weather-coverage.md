# Date-Matched Amap Weather Coverage

Status: ready-for-agent

## Parent

`.scratch/date-aware-route-map-planning/PRD.md`

## What to build

Collect all available Amap daily forecasts before candidate generation, match them to the Travel Date Range, and give travelers honest per-date Weather Check results and coverage gaps instead of checking a future trip against the first returned forecast.

## Acceptance criteria

- [ ] Weather data represents individual forecast dates, day/night conditions, temperatures, and Provider report time needed by planning.
- [ ] LangGraph collects weather after requirement normalization and before candidate generation on every real planning run.
- [ ] The planning model receives date-matched forecast facts and explicit missing dates.
- [ ] Weather Check evaluates only the corresponding Travel Day and never applies one forecast to the whole trip.
- [ ] Dates outside Forecast Coverage remain advisory and never receive a passed weather result.
- [ ] Seasonal suitability may influence generation but is clearly separate from actual forecast evidence.
- [ ] Provider-wide weather failure follows the existing Real Mode service-error boundary without Demo fallback.
- [ ] Planning Response, itinerary cards, checks, and Markdown explain partial coverage without dumping raw weather payloads.
- [ ] Fake multi-day Provider tests cover full, partial, empty, and hazardous forecast scenarios.

## Blocked by

- `02-near-term-date-aware-requirement.md`
