"""Ask the Rego policies in /policies which rules a label meets. The rules live there, not in Python."""
from __future__ import annotations

import json
import re
from pathlib import Path
from threading import Lock

from regopy import Interpreter

from src.normalizer import Ingredient

POLICY_DIR = Path(__file__).resolve().parent.parent / "policies"
PRODUCTS = {"milk_chocolate": "Milk chocolate", "ice_cream": "Ice cream", "biscuit": "Biscuit"}

# Words that people write for each allergen, for example in "Contains: milk, soy".
ALLERGEN_WORDS = {
    "milk": ["milk", "lactose"], "soya": ["soya", "soy", "soybean", "soybeans"],
    "gluten": ["gluten", "wheat", "barley", "rye", "oats", "oat"], "egg": ["egg", "eggs"],
    "peanut": ["peanut", "peanuts", "nut", "nuts"],
    "nut": ["nut", "nuts", "tree nuts", "almond", "almonds", "cashew", "cashews", "hazelnut", "hazelnuts"],
    "fish": ["fish"], "sesame": ["sesame"], "sulphite": ["sulphite", "sulphites", "sulfites"],
}


class PolicyError(RuntimeError):
    """The policies could not give an answer."""


class PolicyEngine:
    def __init__(self, folder: Path = POLICY_DIR):
        self._rego, self._lock = Interpreter(), Lock()   # one engine is shared, so one request at a time
        files = [p for p in sorted(folder.glob("*.rego")) if not p.name.endswith("_test.rego")]
        if not files:
            raise PolicyError(f"No policy files found in {folder}")
        for path in files:
            self._rego.add_module(path.name, path.read_text(encoding="utf-8"))

    def ask(self, question: str, data: dict):
        with self._lock:
            self._rego.set_input(data)
            text = str(self._rego.query(question))
        answer = {} if text == "undefined" else json.loads(text)
        if not answer.get("expressions"):
            raise PolicyError(f"The policies gave no answer to {question}: {text[:300]}")
        return answer["expressions"][0]


def percent(declared: str | None) -> float | None:
    number = re.search(r"\d+(?:\.\d+)?", declared or "")
    return float(number.group()) if number else None


def declared_allergens(words: list[str]) -> list[str]:
    said = {w.strip().lower() for w in words}
    return [allergen for allergen, names in ALLERGEN_WORDS.items() if said & set(names)]


def clean(text: str) -> str:
    """The Rego package cannot carry double quotes, backslashes or control characters safely, so they are replaced."""
    return re.sub(r'[\x00-\x1f"\\]', "'", text)


def make_input(country: str, product: str, items: list[Ingredient], *, fat_statement: str | None = None,
               contains: list[str] | None = None, nutrition: dict | None = None, label_verified: bool = False) -> dict:
    """Everything that a policy may look at, in one place."""
    return {
        "country": country, "product": product, "label_verified": label_verified,
        "fat_statement": clean(" ".join((fat_statement or "").split())),
        "contains": declared_allergens(contains or []),
        "nutrition": {k: v for k, v in (nutrition or {}).items() if v is not None},
        "ingredients": [{
            "key": i.key or "", "known": i.key is not None, "name": clean(i.name), "text": clean(i.text), "position": i.position,
            "family": i.family or "", "allergen": i.allergen or "", "percent": percent(i.declared),
        } for i in items],
    }


def check_label(engine: PolicyEngine, data: dict, items: list[Ingredient]) -> list[dict]:
    """The product's own rule first, then the allergen rule."""
    checks = engine.ask("data.crosslabel.checks", data)
    fats = [i.text for i in items if i.family == "vegetable_fat"]
    return [{**check, "label_text": fats if check["topic"] == "Vegetable fat" else []} for check in checks]
