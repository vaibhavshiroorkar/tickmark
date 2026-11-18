"""Settings, read from environment variables and the repo-root .env file."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV_FILE = REPO_ROOT / ".env"

# Tried in order; see DECISIONS.md. Flash-Lite first: it matched Flash on the
# snapshot, and Flash's free tier is only 20 requests a day (verified 2026-12-10).
# Override with GEMINI_MODEL and GEMINI_FALLBACK_MODELS (comma-separated).
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_FALLBACK_MODELS = ("gemini-3.5-flash", "gemini-3.8-flash")
DEFAULT_EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    gemini_model: str
    data_dir: Path
    embed_model: str
    gemini_fallback_models: tuple[str, ...] = DEFAULT_FALLBACK_MODELS
    demo: bool = False  # public demo: no uploads, no re-extraction

    @property
    def chroma_dir(self) -> Path:
        return self.data_dir / "chroma"

    @property
    def docs_dir(self) -> Path:
        return self.data_dir / "docs"


def _flag(name: str) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    if raw in ("", "0", "false"):
        return False
    if raw in ("1", "true"):
        return True
    raise RuntimeError(f"{name} must be true or false, not {raw!r}")


def static_dir() -> Path | None:
    """The built React app to serve, if TICKMARK_STATIC_DIR is set (single-container deploy)."""
    raw = os.environ.get("TICKMARK_STATIC_DIR")
    if not raw:
        return None
    path = Path(raw)
    if not (path / "index.html").exists():
        raise RuntimeError(f"TICKMARK_STATIC_DIR={raw} has no index.html")
    return path


def get_settings(env_file: Path | None = DEFAULT_ENV_FILE) -> Settings:
    """Build settings. Real environment variables win over the .env file."""
    if env_file is not None and env_file.exists():
        load_dotenv(env_file, override=False, encoding="utf-8")

    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not set (put it in the repo-root .env file)")

    data_dir = Path(os.environ.get("TICKMARK_DATA_DIR") or REPO_ROOT / "data")
    fallbacks = os.environ.get("GEMINI_FALLBACK_MODELS")
    return Settings(
        gemini_api_key=key,
        gemini_model=os.environ.get("GEMINI_MODEL", DEFAULT_GEMINI_MODEL),
        data_dir=data_dir,
        embed_model=os.environ.get("TICKMARK_EMBED_MODEL", DEFAULT_EMBED_MODEL),
        gemini_fallback_models=(tuple(m.strip() for m in fallbacks.split(",") if m.strip())
                                if fallbacks is not None else DEFAULT_FALLBACK_MODELS),
        demo=_flag("TICKMARK_DEMO"),
    )
