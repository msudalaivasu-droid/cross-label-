"""Give every parsed ingredient one standard name, using the dictionary only."""
from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import get_close_matches

from src.parser import ParsedItem, take_brackets

CODE = re.compile(r"^(?:e|ins)?\s*(\d{3,4})$", re.IGNORECASE)


@dataclass(frozen=True)
class Ingredient:
    key: str | None          # None means the dictionary does not know it
    name: str
    type: str
    position: int
    text: str
    declared: str | None
    suggestion: str | None = None   # for a person to approve, never used by itself
    family: str | None = None       # ingredients that labels may describe in different words
    allergen: str | None = None


class Normalizer:
    def __init__(self, dictionary: dict):
        self.entries = dictionary["ingredients"]
        self.by_spelling, self.by_code = {}, {}
        for key, entry in self.entries.items():
            for spelling in entry["spellings"]:
                if spelling in self.by_spelling:
                    raise ValueError(f"'{spelling}' is in the dictionary twice")
                self.by_spelling[spelling] = key
            if entry.get("code"):
                self.by_code[entry["code"]] = key

    def _find(self, text: str) -> str | None:
        name, brackets = take_brackets(text)
        for candidate in (name, *brackets):
            candidate = candidate.lower().strip()
            code = CODE.match(candidate)
            if code and code.group(1) in self.by_code:
                return self.by_code[code.group(1)]
            if candidate in self.by_spelling:
                return self.by_spelling[candidate]
        return None

    def normalize(self, item: ParsedItem) -> Ingredient:
        key = self._find(item.text)
        if key:
            entry = self.entries[key]
            return Ingredient(key, entry["name"], entry["type"], item.position, item.text, item.declared,
                              family=entry.get("family"), allergen=entry.get("allergen"))
        name = take_brackets(item.text)[0].lower()
        close = get_close_matches(name, self.by_spelling, n=1, cutoff=0.8)
        suggestion = self.entries[self.by_spelling[close[0]]]["name"] if close else None
        # The dictionary does not know it, but the label itself may say that it is a vegetable fat.
        is_fat = item.group == "vegetable_fat"
        return Ingredient(None, item.text, "Vegetable fat" if is_fat else "Unknown", item.position, item.text,
                          item.declared, suggestion, "vegetable_fat" if is_fat else None)
