"""Configuration shared by dependency setup and the extension."""

import logging
import os
from pathlib import Path

ROOT_PATH = Path(__file__).resolve().parents[2]
REQUIREMENTS_PATH = ROOT_PATH / "requirements.txt"
LOGGER_NAME = os.getenv("COMFYUI_TAGGER_LOGGER_NAME", "Tagger")
LOGGER_LEVEL = int(os.getenv("COMFYUI_TAGGER_LOGGER_LEVEL", str(logging.INFO)))
LOGGER_COLOR = os.getenv("COMFYUI_TAGGER_LOGGER_COLOR", "1").lower() not in {"0", "false", "none"}


def public_base_url() -> str | None:
    """The URL the Tagger is reached at behind a reverse proxy, for its OAuth callbacks."""
    return os.getenv("COMFYUI_TAGGER_PUBLIC_BASE_URL") or None


def auto_install() -> bool:
    return os.getenv("COMFYUI_TAGGER_AUTO_INSTALL", "1").lower() not in {"0", "false", "no"}
