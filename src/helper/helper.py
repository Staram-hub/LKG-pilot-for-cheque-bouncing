"""
This module contains helper functions for reusability of code
"""

import logging
from contextlib import contextmanager
import io
from typing import Generator


def get_logger(name: str, **kwargs) -> logging.Logger:
    """
    This function returns a logger object with a custom formatter.
    """
    import colorlog

    logger = logging.getLogger(name)

    # Remove propagation of messages to the parent loggers
    logger.propagate = False

    message_format = kwargs.get(
        "message_format",
        "%(log_color)s%(asctime)s - %(levelname)s - %(name)s - Line %(lineno)d - %(message)s",
    )
    datefmt = kwargs.get("datefmt", "%Y-%m-%d %H:%M:%S")
    log_colors = kwargs.get(
        "log_colors",
        {
            "DEBUG": "cyan",
            "INFO": "green",
            "WARNING": "yellow",
            "ERROR": "red",
            "CRITICAL": "red,bg_white",
        },
    )

    # Create a color formatter
    formatter = colorlog.ColoredFormatter(
        message_format,
        datefmt=datefmt,
        log_colors=log_colors,
    )

    # Create a console handler and set the formatter
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    # Add the console handler to the logger
    logger.addHandler(console_handler)

    # Set the logging level based on kwargs or default to INFO
    logger.setLevel(kwargs.get("level", logging.INFO))

    return logger


@contextmanager
def suppress_logging() -> Generator[io.StringIO, None, None]:
    """
    A context manager that temporarily suppresses logging output.

    This function temporarily raises the logging level above CRITICAL to suppress all log messages.
    It also captures any logging output in a StringIO buffer, which can be accessed if needed.

    Usage:
        with suppress_logging() as log_output:
            # Code that generates log messages
        # log_output now contains any suppressed log messages as a string

    Yields:
        io.StringIO: A StringIO object containing any suppressed log messages.

    Note:
        The original logging level is restored after exiting the context manager.
    """
    logger = logging.getLogger()
    original_level = logger.level
    logger.setLevel(logging.CRITICAL + 1)

    string_io = io.StringIO()
    string_handler = logging.StreamHandler(string_io)
    logger.addHandler(string_handler)

    try:
        yield string_io
    finally:
        logger.setLevel(original_level)
        logger.removeHandler(string_handler)
        string_io.close()


import hashlib


def calculate_file_hash(file_bytes: bytes) -> str:
    """
    This function calculates the SHA-256 hash of the given file bytes.
    """
    hash_algorithm = hashlib.sha256()
    hash_algorithm.update(file_bytes)
    return hash_algorithm.hexdigest()
