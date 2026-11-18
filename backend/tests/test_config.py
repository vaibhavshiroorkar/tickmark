from pathlib import Path

import pytest

from tickmark import config


def test_get_settings_reads_env(monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "some-model")
    monkeypatch.setenv("TICKMARK_DATA_DIR", str(tmp_path))

    s = config.get_settings(env_file=None)

    assert s.gemini_api_key == "test-key"
    assert s.gemini_model == "some-model"
    assert s.data_dir == tmp_path
    assert s.chroma_dir == tmp_path / "chroma"
    assert s.embed_model == "sentence-transformers/all-MiniLM-L6-v2"


def test_fallback_models_parse_from_comma_list(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setenv("GEMINI_FALLBACK_MODELS", " a , b,, ")
    assert config.get_settings(env_file=None).gemini_fallback_models == ("a", "b")


def test_missing_key_raises(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY is not set"):
        config.get_settings(env_file=None)


def test_default_data_dir_is_repo_data(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.delenv("TICKMARK_DATA_DIR", raising=False)
    s = config.get_settings(env_file=None)
    assert s.data_dir == Path(config.REPO_ROOT) / "data"


@pytest.mark.parametrize(("raw", "expected"), [("", False), ("false", False), ("0", False),
                                               ("true", True), ("1", True), ("TRUE", True)])
def test_demo_flag(monkeypatch, raw, expected):
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setenv("TICKMARK_DEMO", raw)
    assert config.get_settings(env_file=None).demo is expected


def test_demo_flag_rejects_other_values(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setenv("TICKMARK_DEMO", "yes please")
    with pytest.raises(RuntimeError, match="TICKMARK_DEMO"):
        config.get_settings(env_file=None)


def test_static_dir_unset_means_no_ui(monkeypatch):
    monkeypatch.delenv("TICKMARK_STATIC_DIR", raising=False)
    assert config.static_dir() is None


def test_static_dir_needs_an_index_html(monkeypatch, tmp_path):
    monkeypatch.setenv("TICKMARK_STATIC_DIR", str(tmp_path))
    with pytest.raises(RuntimeError, match="index.html"):
        config.static_dir()
    (tmp_path / "index.html").write_text("<!doctype html>", encoding="utf-8")
    assert config.static_dir() == tmp_path
