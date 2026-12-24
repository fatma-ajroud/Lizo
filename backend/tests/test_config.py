from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import Settings

DATABASE_URL = "postgresql+psycopg://lizo:s3cret@127.0.0.1:5432/lizo"


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Run each test in an empty folder, so your own .env file cannot change the result."""
    monkeypatch.chdir(tmp_path)
    for name in Settings.model_fields:
        monkeypatch.delenv(f"LIZO_{name.upper()}", raising=False)


def test_defaults_are_ready_for_local_use(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LIZO_DATABASE_URL", DATABASE_URL)

    settings = Settings()

    assert settings.storage_dir == Path("data")
    assert settings.ollama_url == "http://127.0.0.1:11434"
    assert settings.model_name == "qwen3.5:4b"
    assert settings.model_enabled is True


def test_environment_variable_replaces_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LIZO_DATABASE_URL", DATABASE_URL)
    monkeypatch.setenv("LIZO_MODEL_ENABLED", "false")

    assert Settings().model_enabled is False


def test_env_file_is_read(tmp_path: Path) -> None:
    (tmp_path / ".env").write_text(f"LIZO_DATABASE_URL={DATABASE_URL}\n", encoding="utf-8")

    assert Settings().database_url.get_secret_value() == DATABASE_URL


def test_missing_database_url_is_an_error() -> None:
    with pytest.raises(ValidationError, match="database_url"):
        Settings()


def test_password_is_hidden_when_printed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LIZO_DATABASE_URL", DATABASE_URL)

    assert "s3cret" not in repr(Settings())
