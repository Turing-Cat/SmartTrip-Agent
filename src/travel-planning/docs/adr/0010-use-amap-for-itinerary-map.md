# Use Amap for the Itinerary Map

Status: superseded by ADR-0011

The Web Client will use Amap JavaScript API to render an optional interactive Itinerary Map with numbered Resolved Places, day filtering, and provider-backed Route Overlays. The Planning API supplies a dedicated Map Presentation derived from Agent-reviewed evidence, and the browser does not repeat place or route lookup. Structured itinerary cards remain authoritative, the map is not navigation, and a dedicated browser-side map key is configured separately from the server Web Service key. Missing map configuration or SDK failure degrades only the visualization and never changes the Planning Result.
