# Illustrated Deterministic Spatial Layout

Status: ready-for-agent

## Parent

`.scratch/illustrated-itinerary-spatial-diagram/PRD.md`

## What to build

Turn the basic SVG into the approved illustrated whole-trip overview. Provider-backed coordinates preserve approximate compass direction while the frontend compresses distance for legibility, resolves label collisions deterministically, renders all six Place Motifs, and guides the reader through globally numbered places with one subtle Sequence Connector that cannot be mistaken for a road or navigation route.

## Acceptance criteria

- [ ] Coordinate projection preserves approximate north/south/east/west relationships between Major Places.
- [ ] Nonlinear distance compression keeps clustered places readable when another place is a distant outlier.
- [ ] Global numbering runs from 1 through the resolved Major Place count and never resets by Travel Day or Stay Segment.
- [ ] One no-arrow, single-color Sequence Connector guides reading order without using Route Overlay geometry or day colors.
- [ ] The six controlled Place Motifs are rendered as reusable SVG symbols: culture, urban landmark, mountain, water, nature, and generic.
- [ ] Motifs communicate broad category and do not claim to depict the named attraction.
- [ ] Label collisions use deterministic candidate positions and visually distinct leader lines while place nodes retain projected position.
- [ ] Place names prefer two visible lines; necessary visual truncation preserves the full name in accessible SVG text and daily cards.
- [ ] Abstract contours, mountain forms, and water forms remain decorative and do not resemble real boundaries, roads, rivers, or terrain claims.
- [ ] The diagram has no pan, zoom, drag, day filter, hover dependency, navigation click, or booking interaction.
- [ ] Identical input produces identical SVG layout.
- [ ] Desktop and mobile visual regression covers clustered labels, a distant outlier, long Chinese names, and the nine-place capacity without horizontal overflow.
- [ ] Relevant domain and learning documentation stays consistent with the delivered slice.

## Blocked by

- `01-basic-spatial-diagram-loop.md`
