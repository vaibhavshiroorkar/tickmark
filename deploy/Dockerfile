# The public demo: one container where the API serves the React build.
# Build context is the repo root (render.yaml sets it). Locally:
#   docker build -f deploy/Dockerfile -t tickmark-demo .
#   docker run --rm -p 8080:10000 --env-file .env tickmark-demo

FROM node:24-alpine AS ui
WORKDIR /ui
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.10.11 /uv /usr/local/bin/uv

RUN useradd --create-home --uid 1000 app
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PATH="/app/.venv/bin:$PATH" \
    FASTEMBED_CACHE_PATH=/app/models \
    TICKMARK_DATA_DIR=/app/data \
    TICKMARK_STATIC_DIR=/app/ui \
    TICKMARK_DEMO=true

COPY backend/pyproject.toml backend/uv.lock backend/.python-version ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/tickmark ./tickmark
RUN uv sync --frozen --no-dev

# Bake the embedding model into the image: no download at startup.
RUN python -c "from fastembed import TextEmbedding; \
TextEmbedding('sentence-transformers/all-MiniLM-L6-v2')"

COPY --from=ui /ui/dist ./ui

# Ingest the demo report at build time, so the service starts with it
# searchable. Its snapshot is the one recorded locally: the build needs no
# Gemini key. seed.py checks both downloads against their SHA-256.
COPY deploy/seed.py ./
RUN python seed.py /app/data && rm seed.py && chown -R app /app/data

USER app
# Render sets PORT (10000 by default).
CMD ["sh", "-c", "exec uvicorn tickmark.api.app:app --host 0.0.0.0 --port ${PORT:-10000}"]
