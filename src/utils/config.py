"""Configuration loading and path resolution helpers."""

from pathlib import Path
from typing import Any, Dict, Union
import yaml


def get_project_root() -> Path:
    """Return the root directory of the repository."""
    return Path(__file__).resolve().parents[2]


def load_config(config_path: Union[str, Path, None] = None) -> Dict[str, Any]:
    """Load YAML configuration and resolve relative paths against project root."""
    root = get_project_root()
    path = Path(config_path) if config_path else root / "configs" / "config.yaml"
    if not path.is_absolute():
        path = root / path
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    # Resolve path entries relative to project root
    if "paths" in cfg:
        resolved = {}
        for key, val in cfg["paths"].items():
            p = Path(val)
            resolved[key] = str(p if p.is_absolute() else (root / p))
        cfg["paths"] = resolved
    cfg["project_root"] = str(root)
    return cfg
