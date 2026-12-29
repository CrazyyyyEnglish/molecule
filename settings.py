"""Shared environment configuration for local and GitHub use."""

import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env", override=False)


def require_env(name: str) -> str:
    """Return a required environment variable with a useful setup message."""
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Required environment variable {name} is missing. "
            "Copy .env.example to .env and configure the value."
        )
    return value
