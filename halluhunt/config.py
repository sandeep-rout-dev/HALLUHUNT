"""Local settings, read from the uncommitted .env file in the project root."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def wikipedia_contact() -> str:
    """Contact for the User-Agent, which Wikimedia's robot policy requires. Empty string if not set."""
    if not os.environ.get("HALLUHUNT_CONTACT"):
        try:
            from dotenv import load_dotenv

            load_dotenv(ROOT / ".env")
        except ImportError:
            pass
    return os.environ.get("HALLUHUNT_CONTACT", "").strip()
