# Serve the built Web Client from FastAPI

During development, Vite and FastAPI run as separate processes so the Web Client keeps fast frontend tooling and proxies `/api` requests to the Planning API. For a built portfolio deployment, FastAPI serves both the Planning API and the compiled React assets from `web/dist`, giving the project one origin and one deployable service. The first acceptance target is complete local execution plus a single Docker image; anonymous public access and its required abuse controls are deferred. This trades independent frontend scaling for simpler configuration, secret isolation, and deployment, which matches the current demonstrable-agent scope.

**Status**: superseded by `0013-deploy-the-local-runtime-with-compose.md`

**Considered Options**

- Deploy the Web Client and Planning API as independent services.
- Use separate development processes but serve the built Web Client from FastAPI in production.
