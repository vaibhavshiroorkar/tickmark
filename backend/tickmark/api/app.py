"""The FastAPI app. In a single-container deploy it also serves the React build.

Run: uv run uvicorn tickmark.api.app:app --reload
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from tickmark import __version__
from tickmark.api.deps import get_registry, get_store
from tickmark.api.errors import add_error_handlers
from tickmark.api.routes import router
from tickmark.config import static_dir

log = logging.getLogger(__name__)


@asynccontextmanager
async def _lifespan(_: FastAPI):
    # Load the embedding model and build each document's BM25 index at startup.
    # Measured: the first question otherwise took 33 s instead of about 4 s.
    store, registry = get_store(), get_registry()
    for record in registry.list():
        store.hybrid_search(record.doc_id, "warm up", k=1)
    log.info("Warmed up %d document(s)", len(registry.list()))
    yield


app = FastAPI(title="Tickmark", version=__version__, lifespan=_lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],  # Vite dev server
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
add_error_handlers(app)
app.include_router(router)

# Mounted last so /api routes win. Unset in development, where Vite serves the UI.
if (ui := static_dir()) is not None:
    app.mount("/", StaticFiles(directory=ui, html=True), name="ui")
