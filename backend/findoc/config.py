"""Settings, read from environment variables and the repo-root .env file."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV_FILE = REPO_ROOT / ".env"

# Chosen in checkpoint 1 from the models this key can call. Override with GEMINI_MODEL.
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash"
DEFAULT_EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    gemini_model: str
    data_dir: Path
    embed_model: str

    @property
    def chroma_dir(self) -> Path:
        return self.data_dir / "chroma"

    @property
    def docs_dir(self) -> Path:
        return self.data_dir / "docs"


def get_settings(env_file: Path | None = DEFAULT_ENV_FILE) -> Settings:
    """Build settings. Real environment variables win over the .env file."""
    if env_file is not None and env_file.exists():
        load_dotenv(env_file, override=False, encoding="utf-8")

    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY is not set (put it in the repo-root .env file)")

    data_dir = Path(os.environ.get("FINDOC_DATA_DIR") or REPO_ROOT / "data")
    return Settings(
        gemini_api_key=key,
        gemini_model=os.environ.get("GEMINI_MODEL", DEFAULT_GEMINI_MODEL),
        data_dir=data_dir,
        embed_model=os.environ.get("FINDOC_EMBED_MODEL", DEFAULT_EMBED_MODEL),
    )
