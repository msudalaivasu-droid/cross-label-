"""Backend API for the front-end. Run from the project folder: uvicorn src.api:app --reload"""
from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.compare import NUTRIENTS, ingredient_findings, ingredient_table, nutrition_table, read_ingredients
from src.loader import load_dictionary, load_labels
from src.parser import ParseError

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
LABELS, DICTIONARY = load_labels(), load_dictionary()   # a broken data file stops the start-up, with its reason

app = FastAPI(title="CrossLabel API")


class PastedLabel(BaseModel):
    text: str = Field(max_length=5000)


@app.get("/api/countries")
def countries() -> list[dict]:
    return [{"country": c, "pack": label["pack"], "verified": label["verified"]} for c, label in LABELS.items()]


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
    return {
        "countries": chosen,
        "ingredients": ingredient_table(ingredients),
        "differences": ingredient_findings(ingredients),
        "nutrition": nutrition_table(picked),
        "doubtful": [{"country": c, "nutrient": NUTRIENTS[key], "reason": reason}
                     for c, label in picked.items() for key, reason in (label.get("doubtful") or {}).items()],
        "labels": picked,
    }


@app.post("/api/read-label")
def read_label(label: PastedLabel) -> list[dict]:
    try:
        found = read_ingredients(label.text, DICTIONARY)
    except ParseError as error:
        raise HTTPException(400, str(error)) from error
    return [{"position": i.position, "text": i.text, "known": i.key is not None, "name": i.name,
             "type": i.type, "declared": i.declared, "suggestion": i.suggestion} for i in found]


# Last, so that the /api addresses above are found first.
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
