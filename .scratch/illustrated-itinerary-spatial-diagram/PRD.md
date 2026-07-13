# Illustrated Itinerary Spatial Diagram PRD

Status: ready-for-agent

## Problem Statement

The current Web Planning Console uses an interactive Amap browser map to present Major Places. That map depends on a browser SDK, a separate browser key, a security proxy, and dynamically loaded map tiles. Its appearance is controlled by the Provider rather than SmartTrip, it does not match the visual language of the Visual Itinerary PDF, and it can render incompletely or unattractively when the browser prints the result.

Travelers do not need turn-by-turn navigation or a real road map from this surface. They need an attractive, quickly understandable whole-trip view of the important places and their approximate spatial relationship. Presenting endpoint connectors over a real map also risks implying verified roads or routes even though the current Map Presentation does not provide route geometry.

The exported plan should feel like an illustrated travel booklet rather than a software workbench printed onto paper. It must remain honest about what is geographic fact, what is visual layout, and what is decorative atmosphere.

## Solution

Replace the browser-rendered Amap Itinerary Map with a static, responsive SVG Itinerary Spatial Diagram shared by the Web Client and Visual Itinerary PDF. Amap remains a backend source for place identity, provider-backed coordinates, and route evidence used by the Agent, but it no longer renders the traveler-facing visualization.

The backend selects at most nine Major Places for the whole trip and returns their full names, provider-backed coordinates, global appearance order, and one controlled Place Motif. The frontend projects those coordinates into SVG space, preserves approximate compass direction, compresses distance nonlinearly when necessary, resolves label collisions deterministically, and renders a subtle Sequence Connector through globally numbered places. The connector communicates reading order only and never represents a road, transport mode, distance, verified route, or navigation path.

The diagram is titled “全程关键地点” and always states that positions are illustrative, distances are not to scale, and connectors are not real roads or navigation routes. It uses a warm illustrated-travel-booklet direction with paper color, deep ink green, SmartTrip teal, restrained orange numbering, reusable Place Motifs, and abstract terrain-like decoration. The Visual Itinerary PDF adopts the same visual language while retaining its existing cost, check, preference, and daily itinerary information structure.

## User Stories

1. As a traveler, I want to see one whole-trip spatial overview, so that I can understand the trip without reading every daily card first.
2. As a traveler, I want the overview to show only Major Places, so that food, shopping, lodging, and logistics do not clutter the visual story.
3. As a traveler, I want the important places selected by the backend, so that the browser does not guess what defines my trip.
4. As a traveler, I want a short trip to show only the places it genuinely needs, so that the diagram does not add filler to reach a quota.
5. As a long-trip traveler, I want the diagram to support up to nine Major Places, so that a ten-to-fifteen-day trip can still communicate its major spatial shape.
6. As a traveler, I want only one diagram for the entire trip, so that the result does not fragment into daily or regional mini-maps.
7. As a traveler, I want the diagram to avoid Travel Day grouping, so that it remains a simple whole-trip overview.
8. As a future Multi-Base Trip traveler, I want the overview to remain singular rather than split by Stay Segment, so that the whole journey still reads as one visual story.
9. As a traveler, I want place positions grounded in Provider-backed coordinates, so that the diagram is not an arbitrary arrangement.
10. As a traveler, I want approximate north, south, east, and west relationships preserved, so that the diagram retains useful geographic meaning.
11. As a traveler, I want distant places compressed when necessary, so that one outlying place does not make every other label unreadable.
12. As a traveler, I want the diagram to state that distances are not to scale, so that compressed spacing is not mistaken for travel distance.
13. As a traveler, I want globally numbered places, so that I can follow their appearance order in the itinerary.
14. As a traveler, I want one restrained Sequence Connector, so that my eye can follow the ordered places easily.
15. As a traveler, I want the connector to use one visual style rather than day colors, so that it does not imply daily route segments.
16. As a traveler, I want no arrows on the connector, so that it does not resemble navigation.
17. As a traveler, I want the connector described as visual guidance, so that I do not mistake it for a verified road.
18. As a traveler, I never want the diagram to claim a real road route, so that attractive presentation does not create false travel evidence.
19. As a traveler, I never want the diagram to claim a transport mode, so that a visual curve is not interpreted as driving, transit, walking, or cycling guidance.
20. As a traveler, I want real route geometry kept out of this diagram, so that Agent evidence and visual storytelling remain separate concepts.
21. As a traveler, I want each Major Place to have a broad visual character, so that the diagram feels like an illustrated travel poster rather than a scatter plot.
22. As a traveler, I want cultural places represented by a reusable cultural motif, so that their character is legible without pretending to draw the exact attraction.
23. As a traveler, I want urban landmarks represented by a reusable city motif, so that modern places are visually distinct.
24. As a traveler, I want mountain, water, and nature places to use suitable reusable motifs, so that the diagram reflects the trip's broad landscape character.
25. As a traveler, I want uncertain place categories to use a generic motif, so that the product does not invent a false classification from a name.
26. As a traveler, I do not want generated attraction-specific artwork, so that the result remains stable and does not add image-generation latency or inconsistency.
27. As a traveler, I want labels moved away from collisions when necessary, so that nearby places remain readable.
28. As a traveler, I want displaced labels connected to the correct node by a subtle leader line, so that visual cleanup does not create ambiguity.
29. As a traveler, I want leader lines visually distinct from the Sequence Connector, so that label placement is not confused with itinerary order.
30. As a traveler, I want long place names wrapped to two lines when possible, so that recognizable names remain visible.
31. As a traveler, I want very long diagram labels visually truncated only when necessary, so that one name cannot destroy the layout.
32. As a traveler, I want the full original place name preserved in the daily cards and accessible SVG text, so that visual truncation does not change place identity.
33. As a traveler, I want decorative contours and terrain-like shapes, so that the export feels like a travel booklet.
34. As a traveler, I want decorative mountain or water forms used only as atmosphere, so that they do not impersonate real terrain.
35. As a traveler, I do not want invented administrative boundaries, rivers, roads, or province labels, so that the diagram remains honest about its evidence.
36. As a traveler, I want the diagram title to be “全程关键地点,” so that it describes the content without promising a route map.
37. As a traveler, I want a permanently visible explanation of position, scale, and connector meaning, so that honesty does not depend on hover or help text.
38. As a traveler, I want all labels visible without interacting, so that the diagram works equally well on paper and on screen.
39. As a traveler, I do not want pan, zoom, or drag controls, so that the diagram behaves like a stable travel poster.
40. As a traveler, I do not want click behavior to imply navigation or booking, so that the visualization stays inside the planning boundary.
41. As a mobile traveler, I want the SVG to scale without horizontal overflow, so that I can read it on my phone.
42. As a traveler exporting a PDF, I want the same SVG printed as vectors, so that labels and motifs remain sharp when zoomed.
43. As a traveler, I want the Web Client and PDF to show the same place order and visual meaning, so that export does not reinterpret the plan.
44. As a traveler, I want a place without reliable coordinates omitted from the diagram, so that the frontend never invents a location.
45. As a traveler, I want omitted place names listed below the diagram, so that missing evidence is visible rather than silently discarded.
46. As a traveler, I want one resolved Major Place rendered without a connector, so that a small result remains useful without drawing a meaningless line.
47. As a traveler, I want zero resolved Major Places to degrade to a key-place list, so that the result remains readable without a fake spatial relationship.
48. As a traveler viewing a Risky Candidate Plan, I want the risk warning to remain more prominent than the diagram, so that attractive artwork cannot hide failed checks.
49. As a traveler, I want the Visual Itinerary PDF to use a warm illustrated-booklet palette, so that it feels designed for sharing rather than like printed application chrome.
50. As a traveler, I want the existing cost, check, preference, and daily itinerary content preserved, so that the visual redesign does not remove useful planning information.
51. As a traveler, I want daily cards to retain their current information structure, so that the diagram complements rather than replaces the executable plan.
52. As a project owner, I want one deterministic layout for identical input, so that exported plans are stable and visually testable.
53. As a project owner, I want the browser-side Amap SDK removed, so that the traveler-facing result no longer depends on dynamic map tiles.
54. As a project owner, I want the browser map key and security proxy removed, so that obsolete browser-map configuration does not remain operational burden.
55. As a project owner, I want Amap retained behind the backend boundary, so that place coordinates and route checks still use real Provider evidence.
56. As a developer, I want the backend to assign a controlled Place Motif, so that the Web Client never classifies a place by parsing its name.
57. As a developer, I want the backend to return geographic facts rather than SVG coordinates, so that API data does not depend on viewport size or typography.
58. As a developer, I want projection, collision handling, and drawing owned by the frontend, so that presentation logic stays with the renderer.
59. As a developer, I want the SVG to use accessible text and titles, so that the visual is not an opaque bitmap.
60. As a developer, I want deterministic fake Provider data in automation, so that visual tests never depend on live Amap responses.

## Implementation Decisions

- ADR-0012 is authoritative and supersedes the browser-map presentation in ADR-0010 and ADR-0011. Historical requirements for interactive Amap rendering, day filtering, real Route Overlays, and browser map configuration do not apply to this feature.
- The traveler-facing concept is Itinerary Spatial Diagram, not Itinerary Map.
- The diagram is one static responsive SVG used by both the Web Client and Visual Itinerary PDF.
- The diagram is titled “全程关键地点.” It is never titled or described as a route map, loop route, travel map, or navigation route.
- A permanently visible caption states: “地点方位为视觉示意，不按距离比例；编号表示行程中的出现顺序，连线不代表真实道路或导航路线。”
- The backend selects zero to nine Major Places. Nine is a hard capacity, not a display target.
- Major Place selection favors attractions, cultural landmarks, and natural destinations. Food, shopping, nightlife, generic family activities, lodging, and itinerary logistics remain in detailed cards and do not consume diagram capacity.
- The diagram remains one whole-trip view and does not split or group by Travel Day or Stay Segment.
- Each resolved Major Place in Map Presentation includes full place name, Provider-backed longitude/latitude, global order, and one backend-assigned Place Motif.
- The initial controlled Place Motif vocabulary is `culture`, `urban_landmark`, `mountain`, `water`, `nature`, and `generic`.
- Backend motif assignment uses structured activity meaning. Uncertain classification resolves to `generic`; neither backend nor frontend forces a category from substrings in the place name.
- Map Presentation continues to report names omitted because reliable coordinates are unavailable. It does not invent or model-impute coordinates.
- Map Presentation does not contain viewport-dependent `x/y`, label offsets, SVG paths, or other layout output.
- The Web Client owns coordinate projection, nonlinear distance compression, label placement, collision handling, long-label presentation, Place Motif drawing, abstract decoration, and responsive SVG layout.
- Projection preserves approximate compass direction. It may compress geographic distance nonlinearly to keep clustered and outlying places legible.
- Resolved nodes retain projected geographic position. Text labels and Place Motifs may move to deterministic candidate positions to avoid collisions.
- Displaced labels use thin leader lines visually distinct from the Sequence Connector.
- Place labels prefer the full name across at most two lines. If the fixed layout still cannot contain the name, the visible label may use an ellipsis while accessible SVG text and daily itinerary cards retain the full original name.
- Major Places use global numbering from `1` through the number of resolved diagram places. Numbering is not reset by day or segment.
- A single-style, no-arrow Sequence Connector guides the eye through globally numbered places in itinerary order. It does not use day-based color.
- The Sequence Connector is a visual curve calculated by the frontend. It never consumes or depicts Route Overlay geometry and never claims a road, mode, route, scale, or navigation behavior.
- One resolved place renders its node, label, and motif without a Sequence Connector.
- Zero resolved places render a designed key-place list rather than an empty or fake diagram.
- Omitted place names appear below the diagram as a non-blocking evidence note and remain present in daily itinerary cards.
- The diagram has no pan, zoom, drag, hover-dependent content, day filter, or required click interaction.
- The SVG is deterministic for identical input and scales responsively without horizontal overflow.
- Place Motifs are reusable vector symbols, not unique attraction drawings. They communicate category only and do not claim to depict the named place.
- Abstract contour lines, paper texture, mountain forms, and water forms may provide atmosphere. They do not represent actual terrain, administrative boundaries, rivers, lakeshores, or roads.
- The approved visual direction uses warm paper, deep ink green, SmartTrip teal, restrained orange numbering, and low-saturation grey-green or blue decoration. It does not use a rainbow line per Travel Day or heavy distressed texture.
- The Visual Itinerary PDF redesign covers its travel-booklet cover, Itinerary Spatial Diagram, and cohesive palette. Existing cost, check, preference, risky-candidate, and daily itinerary information structures remain.
- Daily itinerary cards do not gain unique generated destination artwork.
- The Web Planning Console workbench form and overall interactive workspace are not redesigned by this feature.
- The browser-side Amap JavaScript SDK, public browser map key configuration, SDK loading states, and browser-map security proxy are removed.
- Amap remains the backend Provider for place resolution, coordinates, travel facts, and Route Evidence used by the Planning Workflow.
- Route Overlay remains planning evidence and is not a visual primitive in the Itinerary Spatial Diagram.
- Structured itinerary cards remain authoritative. The diagram is presentation and cannot change Planning Result status.
- A Web Risk Banner remains before the diagram for every Risky Candidate Plan.

## Testing Decisions

- Tests assert observable contracts and traveler-visible behavior rather than private projection helpers, individual SVG path commands, React state, or internal class structure.
- Two existing high-level seams cover the feature: the complete Planning API response and browser end-to-end/visual behavior. New low-level seams should be avoided unless a deterministic geometry rule cannot be proven through these public boundaries.
- Planning API tests use fake travel data to assert zero-to-nine Major Place selection, global ordering, exact Provider coordinates, controlled Place Motifs, omitted names, and exclusion of raw Provider data, viewport coordinates, and route geometry from diagram presentation.
- Planning API tests cover all six Place Motif values and verify that uncertain input returns `generic` rather than name-based guessing.
- Planning API tests verify the nine-place hard limit and confirm that shorter trips are not padded to nine places.
- Planning API tests verify that food, shopping, lodging, and logistics do not become Major Places.
- Existing workflow and route-tool tests remain authoritative for real Route Evidence. Diagram tests must not weaken or repurpose those facts.
- Web component tests assert accessible full place names, visible global numbering, fixed caption text, zero-place list fallback, one-place no-connector behavior, and omitted-place guidance through rendered public output.
- Web tests verify that no Amap SDK script, browser-map loading message, pan/zoom control, day filter, road label, route claim, or navigation action appears.
- Browser end-to-end tests run in Demo Mode with deterministic coordinates and motif assignments; they never call the real Amap browser SDK.
- Browser visual regression covers a normal multi-place diagram on desktop, the same result at mobile width, A4 print media, and mobile print media.
- Browser visual regression also covers clustered labels, one distant outlier, long Chinese place names, the nine-place capacity, one resolved place, zero resolved places, omitted places, and a Risky Candidate Plan.
- Responsive acceptance requires no horizontal overflow, clipped labels, unreadable overlaps, connector/leader-line ambiguity, or content that appears only on hover.
- Print acceptance requires the SVG to remain sharp, the fixed caption to remain visible, background decoration to remain subordinate to labels, and the Web Risk Banner to remain visually prior to the diagram.
- Accessibility tests use semantic SVG text or titles for full names and do not treat a screenshot as the only assertion of meaning.
- Identical fixture input must produce identical SVG layout and stable snapshots.
- Default automation never calls real DeepSeek, Amap Web Service, or Amap JavaScript API.
- An explicit backend smoke path may continue to verify real Amap place coordinates and Route Evidence, but no browser-map smoke test remains after SDK removal.

## Out of Scope

- Real road maps, route maps, road-following geometry, or verified Route Overlays in the traveler-facing diagram.
- Turn-by-turn navigation, route editing, live traffic, live location, or transport-mode visualization.
- Distance-to-scale claims or exact geographic projection guarantees.
- Administrative boundaries, province labels, real rivers, real lakeshores, terrain datasets, or offline map tiles.
- Daily route colors, Travel Day filters, per-day diagrams, per-segment diagrams, or multiple spatial diagrams for long trips.
- More than nine Major Places in one diagram.
- Restaurant, hotel, shopping, nightlife, meal, luggage, arrival, return, or ordinary transit nodes in the diagram.
- Browser-side place search, place classification, POI resolution, route lookup, or coordinate invention.
- Unique artwork for each attraction, image generation per Planning Run, photographic destination cards, or a destination-asset library.
- Interactive pan, zoom, drag, hover-only information, selection synchronization, or navigation clicks.
- Redesigning the Web Planning Console form, workflow controls, Planning API execution model, or core Planning Workflow.
- Changing the meaning of Planning Success, Planning Failure, Risky Candidate Plan, deterministic checks, or Route Evidence.
- Changing the information architecture of cost, preference, check, adjustment, or daily itinerary cards.
- Booking, hotel inventory, ticket purchase, transport purchase, payment, or other Travel Commerce Workflow.
- Embedding the SVG in the Markdown Plan Export.

## Further Notes

- The reference image supplied during design is directional inspiration for an illustrated itinerary poster: strong title hierarchy, a dominant spatial story, numbered key places, reusable scenic motifs, warm paper, and structured itinerary cards. It is not a requirement to reproduce its exact artwork, road-like paths, province boundaries, daily rainbow routes, or destination-specific illustrations.
- “Amap provides facts; SmartTrip provides expression” is the governing integration boundary.
- The previous browser-map code and historical PRD remain useful migration context, but their accepted behavior has been superseded where it conflicts with ADR-0012 and this spec.
- The current Map Presentation already carries Provider-backed place coordinates and omitted names, but its route-overlay shape and absence of Place Motif require a deliberate contract migration rather than silent field reuse.
- The current code does not enforce the former six-place description consistently. This implementation must make the nine-place capacity an explicit, tested backend rule.
- The same SVG must be created as normal DOM content before printing; the PDF flow must not depend on taking a canvas screenshot or waiting for external map tiles.
