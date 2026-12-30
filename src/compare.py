"""Put labels side by side. The findings are made in src/findings.py."""
from __future__ import annotations

from src.normalizer import Ingredient, Normalizer
from src.parser import parse_ingredients

NUTRIENTS = {
    "energy_kcal": "Energy (kcal)", "fat_g": "Total fat (g)", "saturated_fat_g": "Saturated fat (g)",
    "trans_fat_g": "Trans fat (g)", "carbohydrate_g": "Carbohydrate (g)", "sugars_g": "Total sugars (g)",
    "added_sugars_g": "Added sugars (g)", "fibre_g": "Fibre (g)", "protein_g": "Protein (g)",
    "salt_g": "Salt (g)",
}


def read_ingredients(text: str, dictionary: dict) -> list[Ingredient]:
    normalizer = Normalizer(dictionary)
    return [normalizer.normalize(item) for item in parse_ingredients(text, dictionary["groups"])]


def ingredient_table(ingredients: dict[str, list[Ingredient]]) -> list[dict]:
    """One row per standard ingredient, with its label position in each country."""
    rows: dict[str, dict] = {}
    for country, items in ingredients.items():
        for item in items:
            row = rows.setdefault(item.key or f"unknown:{item.text.lower()}", {
                "Ingredient": item.name, "Type": item.type, **{c: None for c in ingredients}})
            row[country] = item.position
    return list(rows.values())


def nutrition_table(labels: dict[str, dict]) -> list[dict]:
    """One row per nutrient. Salt is worked out from sodium where the label gives only sodium."""
    values = {}
    for country, label in labels.items():
        per_100g = dict(label["nutrition_per_100g"])
        if "salt_g" not in per_100g and "sodium_mg" in per_100g:
            per_100g["salt_g"] = int(per_100g["sodium_mg"] * 0.25 + 0.5) / 100  # sodium x 2.5, half up
        values[country] = per_100g
    return [{"Nutrient": name, **{c: values[c].get(key) for c in labels}} for key, name in NUTRIENTS.items()]


def energy_gap(label: dict) -> float | None:
    """Printed kcal minus the kcal its own nutrients add up to. A big gap means a data error."""
    n = label["nutrition_per_100g"]
    if any(key not in n for key in ("energy_kcal", "fat_g", "carbohydrate_g", "protein_g")):
        return None
    return round(n["energy_kcal"] - (9 * n["fat_g"] + 4 * n["carbohydrate_g"] + 4 * n["protein_g"] + 2 * n.get("fibre_g", 0)), 1)
