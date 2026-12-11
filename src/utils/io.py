"""I/O, hashing, and logging helpers."""

import hashlib
import json
import logging
from pathlib import Path
from typing import Any, Union


def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
    """Return a consistently formatted logger."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger


def compute_sha256(file_path: Union[str, Path]) -> str:
    """Compute SHA-256 hex digest of a file for dataset/artifact versioning."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def save_json(data: Any, path: Union[str, Path]) -> Path:
    """Write JSON data safely with parent directory creation."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)
    return out_path


def load_json(path: Union[str, Path]) -> Any:
    """Read JSON data from disk."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
