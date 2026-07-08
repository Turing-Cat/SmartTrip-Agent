# Separate LLM generation from deterministic checks

The first-version agent uses a real language model for understanding free-form requirements, normalizing preferences, generating and revising travel plans, and explaining results, but uses deterministic code or external data for budget, weather, distance, opening-hours availability, retry limits, and final workflow state. This avoids letting the language model simply declare its own plan valid, while still using the model where natural-language reasoning and presentation are valuable.

**Status**: accepted

**Considered Options**

- Let the LLM both generate and judge whether a plan satisfies constraints.
- Use the LLM for generation and explanation, with deterministic checks controlling pass/fail decisions.
