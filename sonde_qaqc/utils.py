"""Small shared helpers: config loading and logging setup."""

from __future__ import annotations

import logging
from pathlib import Path

import yaml


def load_config(path: str | Path) -> dict:
    """Load and lightly validate the YAML config."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    with open(path, "r", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    for key in ("station", "input", "qc", "output"):
        if key not in cfg:
            raise ValueError(f"Config is missing required section: '{key}'")
    return cfg


def get_logger(name: str = "sonde_qaqc") -> logging.Logger:
    """Return a console logger that is safe to call repeatedly."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s  %(levelname)-7s  %(message)s", "%H:%M:%S")
        )
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger


def ensure_dir(path: str | Path) -> Path:
    """Create a directory (and parents) if needed; return it as a Path."""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path
