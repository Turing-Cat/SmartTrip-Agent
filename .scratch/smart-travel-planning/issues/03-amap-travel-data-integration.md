# Amap Travel Data Integration

Status: ready-for-agent

## Parent

`.scratch/smart-travel-planning/PRD.md`

## What to build

Replace fake travel data with Amap-backed external travel data for the first-version domestic China single-city trip workflow. The workflow should fetch or derive weather, POI, location, distance, lodging-area, and hotel-candidate information needed by later checks and output.

Opening-hours data must remain best-effort. If reliable opening-hours data is unavailable, the workflow should record a data availability gap or advisory finding rather than pretending the plan definitely passes or fails.

## Acceptance criteria

- [ ] The workflow can use Amap configuration to fetch weather data for a domestic China city.
- [ ] The workflow can use Amap POI/location data for attractions, restaurants, lodging areas, and hotel candidates as reference recommendations.
- [ ] The workflow can obtain or compute distance information needed for intra-city distance checks.
- [ ] Missing opening-hours data is represented as advisory information, not a hard pass or hard failure.
- [ ] Missing or invalid Amap configuration fails with a clear setup message rather than a traceback.
- [ ] Automated tests can exercise the same workflow through fake Amap responses.

## Blocked by

- `.scratch/smart-travel-planning/issues/01-cli-planning-workflow-skeleton.md`
