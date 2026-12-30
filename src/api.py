"""Backend API for the front-end. Run from the project folder: uvicorn src.api:app --reload"""
from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.compare import NUTRIENTS, ingredient_table, nutrition_table, read_ingredients
from src.findings import ingredient_findings, nutrition_findings, rule_findings
from src.loader import DataError, load_dictionary, load_labels, load_rules
from src.normalizer import Ingredient
from src.parser import ParseError
from src.rules import check_vegetable_fat

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
DISCLAIMER = ("Based on product labels as listed on the dates shown. Findings describe what labels state and which "
              "market rules apply; they are not legal findings or health advice. Recipes may have changed since.")
REVIEW = "Not reviewed by a food technologist yet."

# A broken data file stops the start-up, with its reason.
LABELS, DICTIONARY, RULES = load_labels(), load_dictionary(), load_rules()
if set(LABELS) - set(RULES):
    raise DataError(f"No rule file for: {', '.join(sorted(set(LABELS) - set(RULES)))}")

app = FastAPI(title="CrossLabel API")


class PastedLabel(BaseModel):
    text: str = Field(max_length=5000)


class LabelToCheck(PastedLabel):
    country: str
    fat_statement: str = Field(default="", max_length=500)


def read_or_refuse(text: str) -> list[Ingredient]:
    try:
        return read_ingredients(text, DICTIONARY)
    except ParseError as error:
        raise HTTPException(400, str(error)) from error


def as_json(items: list[Ingredient]) -> list[dict]:
    return [{"position": i.position, "text": i.text, "known": i.key is not None, "name": i.name,
             "type": i.type, "declared": i.declared, "suggestion": i.suggestion} for i in items]


@app.get("/api/countries")
def countries() -> list[dict]:
    return [{"country": c, "pack": label["pack"], "verified": label["verified"],
             "rule_verified": RULES[c]["verified"]} for c, label in LABELS.items()]


@app.get("/api/compare")
def compare(countries: Annotated[list[str], Query()]) -> dict:
    chosen = list(dict.fromkeys(countries))   # drop repeats, keep the order
    unknown = [c for c in chosen if c not in LABELS]
    if unknown:
        raise HTTPException(404, f"No label for: {', '.join(unknown)}")
    if len(chosen) < 2:
        raise HTTPException(400, "Choose at least two countries")
    picked = {c: LABELS[c] for c in chosen}
    ingredients = {c: read_ingredients(label["ingredients_text"], DICTIONARY) for c, label in picked.items()}
    checks = {c: check_vegetable_fat(ingredients[c], label.get("fat_statement"), RULES[c], label["verified"])
              for c, label in picked.items()}
    return {
        "countries": chosen,
        "ingredients": ingredient_table(ingredients),
        "findings": (rule_findings(picked, checks)
                     + ingredient_findings(ingredients, picked, checks, RULES, DICTIONARY["families"])
                     + nutrition_findings(picked)),
        "rule_checks": list(checks.values()),
        "nutrition": nutrition_table(picked),
        "doubtful": [{"country": c, "nutrient": NUTRIENTS[key], "reason": reason}
                     for c, label in picked.items() for key, reason in (label.get("doubtful") or {}).items()],
        "labels": picked,
        "review": REVIEW,
        "disclaimer": DISCLAIMER,
    }


@app.post("/api/read-label")
def read_label(label: PastedLabel) -> list[dict]:
    return as_json(read_or_refuse(label.text))


@app.post("/api/check-label")
def check_label(label: LabelToCheck) -> dict:
    """Read a pasted milk chocolate label and run one country's rule on it."""
    if label.country not in RULES:
        raise HTTPException(404, f"No rule for: {label.country}")
    items = read_or_refuse(label.text)
    return {
        "ingredients": as_json(items),
        "unknown": [i.text for i in items if i.key is None],
        "rule_check": check_vegetable_fat(items, label.fat_statement, RULES[label.country], label_verified=False),
        "review": REVIEW,
        "disclaimer": DISCLAIMER,
    }


# Last, so that the /api addresses above are found first.
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
