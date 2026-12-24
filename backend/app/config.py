from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings read from LIZO_ environment variables, then from the .env file."""

    model_config = SettingsConfigDict(
        env_prefix="LIZO_", env_file=".env", env_file_encoding="utf-8"
    )

    # No default: the address contains a password, so it must never be in the code.
    database_url: SecretStr
    storage_dir: Path = Path("data")
    ollama_url: str = "http://127.0.0.1:11434"
    model_name: str = "qwen3.5:4b"
    model_enabled: bool = True
