# Use LangGraph for the agent workflow

Use LangGraph to model the first-version travel planning agent as an explicit stateful workflow rather than wiring the flow together with plain Python function calls. The project needs to demonstrate a repeatable loop of requirement collection, plan generation, external data lookup, plan checks, revision attempts, and success or failure states; LangGraph makes those nodes, state transitions, and retry boundaries visible for learning and resume review.

**Status**: accepted

**Considered Options**

- Use LangGraph for an explicit graph of agent states and conditional transitions.
- Use ordinary Python functions and loops for a smaller but less demonstrable workflow.
