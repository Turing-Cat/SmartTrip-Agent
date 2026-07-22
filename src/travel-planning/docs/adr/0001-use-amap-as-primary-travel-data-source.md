# Use Amap as the primary travel data source

For the first version of the demonstrable smart travel planning agent, use Amap as the primary real external data source for domestic China travel data, including weather, POI discovery, location, and distance or route information. Opening-hours checks are best-effort: when reliable opening-hours data is unavailable, the agent reports an advisory finding instead of treating the plan as definitely valid or invalid. This keeps the demo grounded in real data while avoiding a multi-provider integration just to compensate for one incomplete data dimension.

**Status**: superseded by ADR-0014

**Considered Options**

- Use one primary domestic provider first, accepting advisory handling for missing opening-hours data.
- Combine multiple providers in the first version to chase more complete opening-hours coverage.
