"""Backend API for the front-end. Run from the project folder: uvicorn src.api:app --reload"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.ask import AskError, ask_llm, load_settings, only_cited
from src.compare import NUTRIENTS, ingredient_table, nutrition_table, read_ingredients
from src.findings import ingredient_findings, nutrition_findings, rule_findings
from src.library import Library
from src.limit import AskLimit
from src.loader import DataError, load_dictionary, load_labels
from src.normalizer import Ingredient
from src.parser import ParseError
from src.policy import PRODUCTS, PolicyEngine, check_label, make_input

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
DISCLAIMER = ("Based on product labels as listed on the dates shown. Findings describe what labels state and which "
              "market rules apply; they are not legal findings or health advice. Recipes may have changed since.")
REVIEW = "Not reviewed by a food technologist yet."

# A broken data file stops the start-up, with its reason.
LABELS, DICTIONARY, ENGINE = load_labels(), load_dictionary(), PolicyEngine()
LIBRARY, SETTINGS = Library(ENGINE.ask("data.crosslabel.all_rules", {}), LABELS, DICTIONARY), load_settings()
RULE_VERIFIED = ENGINE.ask("data.crosslabel.chocolate_rules", {})
if set(LABELS) - set(RULE_VERIFIED):
    raise DataError(f"No rule for: {', '.join(sorted(set(LABELS) - set(RULE_VERIFIED)))}")

LIMIT = AskLimit()

app = FastAPI(title="CrossLabel API")


class PastedLabel(BaseModel):
    text: str = Field(max_length=5000)


class LabelToCheck(PastedLabel):
    country: str
    product: str = "milk_chocolate"
    fat_statement: str = Field(default="", max_length=500)
    contains: str = Field(default="", max_length=300)
    fat_g: float | None = Field(default=None, ge=0, le=100)
    protein_g: float | None = Field(default=None, ge=0, le=100)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=300)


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
             "rule_verified": RULE_VERIFIED[c]} for c, label in LABELS.items()]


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
    all_checks = {}
    for c, label in picked.items():
        question = make_input(c, "milk_chocolate", ingredients[c], fat_statement=label.get("fat_statement"),
                              contains=label.get("contains"), label_verified=label["verified"])
        all_checks[c] = check_label(ENGINE, question, ingredients[c])
    checks = {c: found[0] for c, found in all_checks.items()}   # the vegetable fat rule
    return {
        "countries": chosen,
        "ingredients": ingredient_table(ingredients),
        "findings": (rule_findings(picked, checks)
                     + ingredient_findings(ingredients, picked, checks, DICTIONARY["families"])
                     + nutrition_findings(picked)),
        "rule_checks": [check for found in all_checks.values() for check in found],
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


@app.get("/api/products")
def products() -> list[dict]:
    return [{"id": key, "name": name} for key, name in PRODUCTS.items()]


@app.post("/api/check-label")
def check_pasted_label(label: LabelToCheck) -> dict:
    """Read a pasted label and run one country's rules on it."""
    if label.country not in RULE_VERIFIED:
        raise HTTPException(404, f"No rule for: {label.country}")
    if label.product not in PRODUCTS:
        raise HTTPException(404, f"No rules for the product: {label.product}")
    items = read_or_refuse(label.text)
    question = make_input(label.country, label.product, items, fat_statement=label.fat_statement,
                          contains=re.split(r",|;| and |&", re.sub(r"^\s*contains\s*:?", "", label.contains, flags=re.I).rstrip(". ")),
                          nutrition={"fat_g": label.fat_g, "protein_g": label.protein_g})
    return {
        "ingredients": as_json(items),
        "unknown": [i.text for i in items if i.key is None],
        "rule_checks": check_label(ENGINE, question, items),
        "review": REVIEW,
        "disclaimer": DISCLAIMER,
    }


@app.post("/api/ask")
def ask(question: Question, request: Request) -> dict:
    """Search our own data, then let the AI explain only what was found."""
    sources = LIBRARY.search(question.question)
    reply = {"status": "no_source", "answer": None, "message": "I have no verified source for this.", "sources": []}
    if not sources:
        return reply
    reply["sources"] = sources[:4]   # the best ones, for when there is no AI answer
    if SETTINGS["key"]:
        # A hosting service passes the visitor's own address in this header.
        visitor = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else "")
        if problem := LIMIT.problem(visitor):
            return {**reply, "status": "sources_only", "message": f"{problem} These are the sources we found."}
    try:
        answer = ask_llm(question.question, sources, SETTINGS)
    except AskError as error:
        return {**reply, "status": "sources_only", "message": str(error)}
    if answer is None:
        return {**reply, "sources": []}
    answer, cited = only_cited(answer, sources)
    return {**reply, "status": "answered", "answer": answer, "sources": cited, "message": "Written by AI from the sources below. Check the sources if it matters."}


# Last, so that the /api addresses above are found first.
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
