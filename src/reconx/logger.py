import atexit
import logging
import os
from logging.handlers import RotatingFileHandler


def close_logging_handlers():
    """Flush and close all handlers attached to the reconx logger."""
    logger = logging.getLogger("reconx")
    for handler in list(logger.handlers):
        try:
            handler.flush()
            handler.close()
        except Exception:
            pass  # nosec B110
        logger.removeHandler(handler)


atexit.register(close_logging_handlers)


def setup_logging():
    os.makedirs("logs", exist_ok=True)

    logger = logging.getLogger("reconx")
    logger.setLevel(logging.DEBUG)

    # Avoid duplicate logs or unattached dangling file handles
    if logger.handlers:
        return logger

    # Formatter
    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")

    # Info Log
    info_handler = RotatingFileHandler("logs/reconx.log", maxBytes=10 * 1024 * 1024, backupCount=5)
    info_handler.setLevel(logging.INFO)
    info_handler.setFormatter(formatter)

    # Error Log
    error_handler = RotatingFileHandler("logs/errors.log", maxBytes=10 * 1024 * 1024, backupCount=5)
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(formatter)

    # Stream (Console)
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(info_handler)
    logger.addHandler(error_handler)
    logger.addHandler(console_handler)

    return logger
