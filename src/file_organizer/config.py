"""
Configuration loading for the File Organizer.

Rules are stored in a JSON file mapping category names to lists of file
extensions (without the dot). Keeping this in JSON (rather than hardcoded
in Python) lets the user add new file types or categories without
touching any code.
"""

import json
from pathlib import Path
from typing import Dict, List

from file_organizer.exceptions import ConfigError

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_RULES_PATH = BASE_DIR / "config" / "rules.json"

# Fallback used only if the rules file is missing/corrupted, so the tool
# never becomes fully unusable.
FALLBACK_RULES = {
    "Images": ["jpg", "jpeg", "png", "gif"],
    "Documents": ["pdf", "doc", "docx", "txt"],
    "Videos": ["mp4", "mov", "avi"],
    "Audio": ["mp3", "wav"],
    "Archives": ["zip", "rar", "7z"],
}


def load_rules(rules_path: Path = DEFAULT_RULES_PATH) -> Dict[str, List[str]]:
    """
    Load extension-to-category mapping rules from a JSON file.

    Returns a dict like: {"Images": ["jpg", "png", ...], ...}
    Raises ConfigError if the file exists but is malformed JSON.
    """
    path = Path(rules_path)

    if not path.exists():
        return FALLBACK_RULES

    try:
        with open(path, "r", encoding="utf-8") as f:
            rules = json.load(f)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Malformed rules file at {path}: {exc}") from exc

    if not isinstance(rules, dict):
        raise ConfigError(f"Rules file at {path} must contain a JSON object.")

    return rules


def build_extension_lookup(rules: Dict[str, List[str]]) -> Dict[str, str]:
    """
    Flip the category->extensions mapping into extension->category for
    fast O(1) lookups when organizing files, e.g. {"jpg": "Images", ...}
    """
    lookup = {}
    for category, extensions in rules.items():
        for ext in extensions:
            lookup[ext.lower().lstrip(".")] = category
    return lookup
