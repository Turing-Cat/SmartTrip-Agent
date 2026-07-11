# Structure Plans as Stay Segments Before Supporting Multi-Base Trips

Status: accepted

A Structured Travel Plan will own an ordered list of Stay Segments, each containing one Travel Anchor, one Lodging Base, and consecutive Travel Days. The current workflow will require exactly one segment and will not generate Transfer Days; this small contract change avoids hard-coding one global base across the Provider, workflow, API, renderer, and Web Client before the already planned Multi-Base phase.
