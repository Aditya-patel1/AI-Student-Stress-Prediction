"""
utils/logger.py
----------------
Centralized logging configuration. Logs go to both the console and a
rotating file under /logs so issues can be diagnosed after deployment.
"""

import logging
from logging.handlers import RotatingFileHandler

from config import LOGS_DIR


def setup_logging(level: int = logging.INFO) -> None:
    log_file = LOGS_DIR / "app.log"

    root_logger = logging.getLogger()
    if root_logger.handlers:
        # Already configured (e.g. Streamlit reruns the script on every
        # interaction, so guard against duplicate handlers).
        return

    root_logger.setLevel(level)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    file_handler = RotatingFileHandler(log_file, maxBytes=2_000_000, backupCount=3)
    file_handler.setFormatter(formatter)

    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
