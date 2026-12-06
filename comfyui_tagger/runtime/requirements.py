"""Check and install dependencies using the interpreter running ComfyUI."""

import importlib
import sys

from .cmd import run_cmd
from .config import LOGGER_COLOR, LOGGER_LEVEL, LOGGER_NAME, REQUIREMENTS_PATH, auto_install
from .logger import get_logger
from .package_analyzer import validate_requirements

logger = get_logger(LOGGER_NAME, LOGGER_LEVEL, LOGGER_COLOR)


def setup_omokage() -> None:
    """Install only missing or incompatible requirements, unless explicitly disabled."""
    if not auto_install():
        logger.info("Automatic dependency installation is disabled")
        return
    logger.info("Checking Omokage requirements")
    if not validate_requirements(REQUIREMENTS_PATH):
        run_cmd([sys.executable, "-m", "pip", "install", "-r", str(REQUIREMENTS_PATH)], shell=False)
        importlib.invalidate_caches()
        if not validate_requirements(REQUIREMENTS_PATH):
            raise RuntimeError("Omokage requirements are still incomplete; check the pip output above")
    logger.info("Checking Omokage requirements done")
