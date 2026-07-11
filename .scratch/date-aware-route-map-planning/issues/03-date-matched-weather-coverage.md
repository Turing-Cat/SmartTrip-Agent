# Date-Matched Amap Weather Coverage

Status: resolved

## Parent

`.scratch/date-aware-route-map-planning/PRD.md`

## What to build

Collect all available Amap daily forecasts before candidate generation, match them to the Travel Date Range, and give travelers honest per-date Weather Check results and coverage gaps instead of checking a future trip against the first returned forecast.

## Acceptance criteria

- [x] Weather data represents individual forecast dates, day/night conditions, temperatures, and Provider report time needed by planning.
- [x] LangGraph collects weather after requirement normalization and before candidate generation on every real planning run.
- [x] The planning model receives date-matched forecast facts and explicit missing dates.
- [x] Weather Check evaluates only the corresponding Travel Day and never applies one forecast to the whole trip.
- [x] Dates outside Forecast Coverage remain advisory and never receive a passed weather result.
- [x] Seasonal suitability may influence generation but is clearly separate from actual forecast evidence.
- [x] Provider-wide weather failure follows the existing Real Mode service-error boundary without Demo fallback.
- [x] Planning Response, itinerary cards, checks, and Markdown explain partial coverage without dumping raw weather payloads.
- [x] Fake multi-day Provider tests cover full, partial, empty, and hazardous forecast scenarios.

## Blocked by

- `02-near-term-date-aware-requirement.md`

## Comments

Implemented date-bearing Amap `WeatherCoverage` and a pre-generation LangGraph weather node. DeepSeek receives covered date facts and explicit uncertainty language; the user-facing weather check matches every Travel Day only to its own forecast. Forecast gaps are advisory, while hazardous weather triggers the existing revision path only for affected outdoor activities. Verified with 73 Python tests plus Web component tests, Vite build, and lint.
