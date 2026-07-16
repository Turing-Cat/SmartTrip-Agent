# Deploy the local runtime with Docker Compose

The canonical local deployment uses separate Nginx frontend, FastAPI backend, and Qdrant services in one Docker Compose network. Nginx serves the built React client and proxies `/api` to FastAPI. Qdrant persists in a named volume. The document index manifest remains an embedded SQLite file mounted from `data/runtime`; it is not modeled as a network service. Knowledge indexing is an opt-in Compose tools profile so ordinary application startup does not call the remote embedding provider.

**Status**: accepted

**Considered Options**

- Keep the frontend and backend in one application container.
- Run SQLite behind a separate service wrapper.
- Re-index knowledge automatically whenever the stack starts.
