# Use a structured plan before user-facing output

Represent the generated travel plan internally as structured data before rendering a Chinese natural-language version for the CLI demo. Budget, weather, distance, opening-hours, preference, and pace checks need stable fields to inspect; relying only on natural-language itinerary text would make the self-check and revision workflow brittle.

**Status**: accepted

**Considered Options**

- Generate only natural-language itinerary text and parse it later if checks are needed.
- Generate structured plan data first, then render a user-facing explanation after checks pass or fail.
