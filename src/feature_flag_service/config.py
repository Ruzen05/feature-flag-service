"""Configuration settings for feature-flag-service."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Flag storage database path and API endpoint."""

    db_path: Path
    api_url: str


def load_settings(db_path: str | Path | None = None) -> Settings:
    """Load database and SDK API defaults."""
    load_dotenv()
    return Settings(
        db_path=Path(db_path or os.getenv("FLAGS_DB_PATH", "data/flags.db")),
        api_url=os.getenv("FLAGS_API_URL", "http://127.0.0.1:8000").rstrip("/"),
    )
