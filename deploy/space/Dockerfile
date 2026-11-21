# Hugging Face Space: one container, the API serving the React build on 7860.
# Assembled and uploaded by scripts/deploy_space.ps1; paths are relative to
# that staging folder, not to this repo.

FROM node:24-alpine AS ui
WORKDIR /ui
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.10.11 /uv /usr/local/bin/uv

# Spaces run the container as uid 1000.
RUN useradd --create-home --uid 1000 user

WORKDIR /app
# /app/data, not /data: Spaces mount paid persistent storage at /data, which
# would hide the demo report baked in below.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PATH="/app/.venv/bin:$PATH" \
    HF_HOME=/app/models \
    TICKMARK_DATA_DIR=/app/data \
    TICKMARK_STATIC_DIR=/app/ui \
    TICKMARK_DEMO=true

COPY backend/pyproject.toml backend/uv.lock backend/.python-version ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/tickmark ./tickmark
RUN uv sync --frozen --no-dev

# Bake the embedding model into the image: no download at startup.
RUN python -c "from sentence_transformers import SentenceTransformer; \
SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"

COPY --from=ui /ui/dist ./ui

# Ingest the demo report now, so the Space starts with it searchable. Its
# snapshot is the one recorded locally: building the image needs no Gemini key.
COPY seed.py ./
COPY demo ./demo
RUN python seed.py demo/infosys-ar-25.pdf demo/metrics.json /app/data \
    && rm -rf demo seed.py \
    && chown -R user /app/data

USER user
EXPOSE 7860
CMD ["uvicorn", "tickmark.api.app:app", "--host", "0.0.0.0", "--port", "7860"]
