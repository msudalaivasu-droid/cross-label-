"""Read the data files and stop early if a label is incomplete."""
from __future__ import annotations

from pathlib import Path

import yaml

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
REQUIRED = ("id", "product", "country", "pack", "verified", "retrieved",
            "ingredients_text", "nutrition_per_100g", "sources")


class DataError(ValueError):
    """A data file is missing something or holds a wrong value."""


def check_label(label: dict, file_name: str = "label") -> dict:
    if not isinstance(label, dict):
        raise DataError(f"{file_name}: the file is empty or is not a label")
    missing = [key for key in REQUIRED if label.get(key) in (None, "", [], {})]
    if missing:
        raise DataError(f"{file_name}: missing {', '.join(missing)}")
    if not isinstance(label["verified"], bool):
        raise DataError(f"{file_name}: verified must be true or false")
    for nutrient, value in label["nutrition_per_100g"].items():
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
            raise DataError(f"{file_name}: {nutrient} must be a number of 0 or more")
    for source in label["sources"]:
        if not str(source.get("url", "")).startswith("https://"):
            raise DataError(f"{file_name}: every source needs an https link")
    return label


def load_labels(folder: Path = DATA_DIR / "labels") -> dict[str, dict]:
    """Return every label, keyed by country."""
    labels: dict[str, dict] = {}
    for path in sorted(Path(folder).glob("*.yaml")):
        label = check_label(yaml.safe_load(path.read_text(encoding="utf-8")), path.name)
        if label["country"] in labels:
            raise DataError(f"{path.name}: {label['country']} is already loaded")
        labels[label["country"]] = label
    if not labels:
        raise DataError(f"No label files found in {folder}")
    return labels


def load_dictionary(path: Path = DATA_DIR / "ingredients.yaml") -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))
