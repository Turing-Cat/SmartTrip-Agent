FROM node:22-bookworm-slim AS web-build

WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
ARG AMAP_BROWSER_ID=""
RUN VITE_AMAP_MAP_KEY=${AMAP_BROWSER_ID} npm run build

FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY smarttrip_agent/ ./smarttrip_agent/
COPY main.py ./
COPY --from=web-build /app/web/dist ./web/dist

ENV PATH="/app/.venv/bin:$PATH"
ENV SMARTTRIP_MODE=real
ENV SMARTTRIP_WEB_DIST=web/dist
EXPOSE 8000

CMD ["uvicorn", "smarttrip_agent.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
