import logging
import sys
from typing import Optional


def get_logger(name: Optional[str] = None, level: str = "INFO") -> logging.Logger:
    """Get a simple configured logger instance."""
    logger_name = name or "album_cleaner"
    logger = logging.getLogger(logger_name)

    # Only configure if not already configured
    if not logger.handlers:
        # Set log level
        log_level = getattr(logging, level.upper(), logging.INFO)
        logger.setLevel(log_level)

        # Create console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(log_level)

        # Use simple formatter
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        console_handler.setFormatter(formatter)

        # Add handler to logger
        logger.addHandler(console_handler)

        # Prevent duplicate logs
        logger.propagate = False

    return logger


# Create the main logger instance
logger = get_logger()
