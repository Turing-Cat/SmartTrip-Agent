# Amap Travel Data Integration

Status: resolved

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Replace fake travel data with Amap-backed external travel data for the first-version domestic China single-city trip workflow. The workflow should fetch or derive weather, POI, location, distance, lodging-area, and hotel-candidate information needed by later checks and output.

Opening-hours data must remain best-effort. If reliable opening-hours data is unavailable, the workflow should record a data availability gap or advisory finding rather than pretending the plan definitely passes or fails.

## Acceptance criteria

- [x] The workflow can use Amap configuration to fetch weather data for a domestic China city.
- [x] The workflow can use Amap POI/location data for attractions, restaurants, lodging areas, and hotel candidates as reference recommendations.
- [x] The workflow can obtain or compute distance information needed for intra-city distance checks.
- [x] Missing opening-hours data is represented as advisory information, not a hard pass or hard failure.
- [x] Missing or invalid Amap configuration fails with a clear setup message rather than a traceback.
- [x] Automated tests can exercise the same workflow through fake Amap responses.

## Blocked by

- `.scratch/smart-travel-planning/issues/01-cli-planning-workflow-skeleton.md`

## Answer

Implemented an Amap-backed external travel data provider behind a `TravelDataProvider` workflow boundary. The CLI now supports `--travel-data amap`, reads `AMAP_KEY` and `AMAP_BASE_URL`, and fails with a clear configuration message when the key is missing.

The provider uses Amap Web Service endpoints for city geocoding, weather, POI search, and distance estimates. It collects structured weather snapshots, activity POIs, restaurant POIs from meal suggestions, lodging-area hotel candidates, and point-to-point distance estimates. Because Amap POI search does not reliably provide opening-hours data for hard pass/fail decisions, the workflow records a 营业时间 advisory instead of pretending the plan passed or failed that check.

Tests cover fake Amap responses, missing Amap configuration, CLI failure without credentials, and workflow check-summary behavior with external travel data.
