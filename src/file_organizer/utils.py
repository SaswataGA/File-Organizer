"""
Shared utility functions: logging setup and file content hashing.
"""

import hashlib
import logging
from pathlib import Path


def setup_logging(log_file: str, log_level: str = "INFO") -> logging.Logger:
    """Configure application-wide logging to both file and console."""
    logger = logging.getLogger("file_organizer")
    logger.setLevel(getattr(logging, log_level.upper(), logging.INFO))

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(message)s"
    )

    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.DEBUG)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.WARNING)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def compute_file_hash(filepath: Path, chunk_size: int = 8192) -> str:
    """
    Compute the SHA-256 hash of a file's contents.

    Reading in chunks (rather than loading the whole file into memory)
    means this works correctly even on very large files (videos, ISOs, etc).
    """
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(chunk_size):
            hasher.update(chunk)
    return hasher.hexdigest()


def human_readable_size(num_bytes: int) -> str:
    """Convert a byte count into a human-readable string, e.g. '3.2 MB'."""
    size = float(num_bytes)
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} PB"
