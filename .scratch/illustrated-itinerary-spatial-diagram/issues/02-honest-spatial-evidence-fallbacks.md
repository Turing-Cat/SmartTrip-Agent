# Honest Spatial Evidence Fallbacks

Status: ready-for-agent

## Parent

`.scratch/illustrated-itinerary-spatial-diagram/PRD.md`

## What to build

Make the Itinerary Spatial Diagram useful and honest when Provider-backed location evidence is incomplete. Travelers see only places with reliable coordinates, receive a clear note for omitted place names, and get deliberate single-place or key-place-list presentations instead of empty space, invented coordinates, or misleading connectors. Risky Candidate Plan status remains visually prior to every fallback.

## Acceptance criteria

- [ ] A Major Place without reliable coordinates never receives invented or model-imputed coordinates.
- [ ] Omitted place names are returned by Map Presentation and shown below the traveler-facing diagram.
- [ ] Omitted places remain present in their daily itinerary cards.
- [ ] One resolved place renders its number, label, and Place Motif without a Sequence Connector.
- [ ] Zero resolved places render a designed key-place list rather than an empty SVG or fake spatial relationship.
- [ ] Omitted-name, one-place, and zero-place states remain readable in the Web Client, mobile print, and A4 print.
- [ ] Risky Candidate Plan warnings remain before the diagram or fallback content.
- [ ] Tests assert the public API response and rendered traveler-visible behavior rather than private fallback helpers.
- [ ] Default automation uses deterministic fake data and makes no real Provider calls.
- [ ] Relevant domain and learning documentation stays consistent with the delivered slice.

## Blocked by

- `01-basic-spatial-diagram-loop.md`
