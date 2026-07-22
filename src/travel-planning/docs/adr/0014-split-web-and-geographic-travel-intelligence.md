# Split Web Research From Geographic Travel Intelligence

Use Tavily as the primary Provider for source-linked Destination Research and exact-date Weather Coverage, while keeping Amap authoritative for place resolution, hotel and restaurant POI evidence, coordinates, route facts, and internal route geometry. Cost Estimation is a separate pure domain computation over requirements, plans, and optional Amap Pricing Evidence; neither DeepSeek nor a Provider may certify its own budget result. This supersedes ADR-0001 because web discovery and weather search have different evidence and failure semantics from geographic identity, while preserving Amap-only coordinates and the Itinerary Spatial Diagram's non-navigation meaning.

**Status**: accepted

**Consequences**

- Real API Mode requires `TAVILY_API_KEY`, `DEEPSEEK_API_KEY`, and `AMAP_KEY`; Demo Mode requires none.
- A successful search with partial coverage produces visible evidence gaps, while authentication, quota, timeout, and malformed-response failures remain service errors.
- Tavily context is reused within one Planning Run; every revision recollects plan-dependent Amap evidence and recomputes costs.
