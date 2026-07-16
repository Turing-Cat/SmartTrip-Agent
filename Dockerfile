FROM node:22-bookworm-slim AS web-build

WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM nginx:1.29-alpine AS frontend

COPY deploy/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=web-build /app/web/dist /usr/share/nginx/html

EXPOSE 80

FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS backend

WORKDIR /app
COPY pyproject.toml uv.lock ./
ENV UV_HTTP_TIMEOUT=30 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project --group rag
COPY backend/ ./backend/
COPY scripts/ ./scripts/
COPY data/knowledge/ ./data/knowledge/
RUN mkdir -p /app/data/runtime

ENV PATH="/app/.venv/bin:$PATH"
ENV SMARTTRIP_MODE=real
EXPOSE 8000

CMD ["uvicorn", "backend.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]

# Keep `docker build .` backward compatible with the original single-image deployment.
FROM backend AS application

COPY --from=web-build /app/web/dist ./web/dist
ENV SMARTTRIP_WEB_DIST=web/dist
