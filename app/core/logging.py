import logging
import sys
from app.core.config import settings


def get_logger(name: str) -> logging.Logger:
    """
    Create and return a configured logger.
    - Console output
    - Level controlled by LOG_LEVEL env
    """

    logger = logging.getLogger(name)

    # กันไม่ให้ add handler ซ้ำ
    if logger.handlers:
        return logger

    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    logger.setLevel(level)

    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(
        "[%(levelname)s] %(asctime)s | %(name)s | %(message)s"
    )
    handler.setFormatter(formatter)

    logger.addHandler(handler)
    logger.propagate = False

    return logger
