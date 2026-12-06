"""Omokage's settings as this deployment pins them."""

from .config import DATA_DIR, MODEL_DIR


def overrides(origins: list[str]) -> dict:
    """Where Omokage keeps its models and stores its images, and the origins a browser arrives from."""
    return {"storage_roots": [str(DATA_DIR)], "allowed_origins": origins, "model_dir": str(MODEL_DIR)}
