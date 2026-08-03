FROM oven/bun:1.3.14-alpine AS web-build

WORKDIR /app
COPY package.json bun.lock ./
COPY apps/web/package.json ./apps/web/package.json
RUN bun install --frozen-lockfile

COPY apps/web ./apps/web
ARG VITE_API_BASE_URL=""
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
RUN bun --cwd apps/web build

FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

# Configuration lives in a YAML file on the mounted data volume; TALA_CONFIG
# locates it. static_dir and every other setting are defined there, not in env.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH" \
    TALA_CONFIG=/var/lib/tala/config.yaml

# Honest version reporting: the calendar release tag is stamped in at build time.
# It defaults to "dev" for local, unstamped builds.
ARG TALA_VERSION="dev"
ENV TALA_APP_VERSION=$TALA_VERSION

WORKDIR /app

COPY apps/api/pyproject.toml apps/api/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY apps/api/alembic.ini ./alembic.ini
COPY apps/api/alembic ./alembic
COPY apps/api/src ./src
RUN uv sync --frozen --no-dev

COPY --from=web-build /app/apps/web/dist /app/static

# Create data directory with world-writable permissions for arbitrary-UID compatibility
# Allows any UID + GID combination to read, write, and execute
RUN mkdir -p /var/lib/tala && chmod 777 /var/lib/tala

EXPOSE 8000

# Default to a non-root user (arbitrary-UID safe: gid 0 allows any uid to access)
USER 1000:0

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)" || exit 1

# No --proxy-headers / --forwarded-allow-ips: Tala authenticates by the true
# socket peer address, so uvicorn must not rewrite request.client from
# X-Forwarded-For. See docs/deployment.md (trusted-proxy contract).
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn tala_api.main:app --host 0.0.0.0 --port 8000"]
