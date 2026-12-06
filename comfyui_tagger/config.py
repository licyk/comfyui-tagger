"""Where the extension keeps its data and its Omokage model library."""

import os
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
MODEL_DIR = Path(os.getenv("COMFYUI_TAGGER_MODEL_DIR", DATA_DIR / "models")).expanduser()
