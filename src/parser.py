"""Split the ingredient text of a label into single ingredients."""
from __future__ import annotations

import re
from dataclasses import dataclass

OPEN, CLOSE = "([", ")]"
PERCENT = re.compile(r"\d+(?:\.\d+)?\s*%")


class ParseError(ValueError):
    """The ingredient text cannot be split safely."""


@dataclass(frozen=True)
class ParsedItem:
    position: int          # place on the label; items of one group share it
    text: str              # the ingredient as printed
    group: str | None      # "emulsifier" or "vegetable_fat", if it was in a group
    declared: str | None   # a printed amount, such as "23%" or "5% max"


def split_outside_brackets(text: str, separators: str = ",") -> list[str]:
    """Split at a separator, but never inside brackets."""
    parts, current, depth = [], "", 0
    for char in text:
        if char in OPEN:
            depth += 1
        elif char in CLOSE:
            depth -= 1
            if depth < 0:
                raise ParseError("A closing bracket has no opening bracket")
        if char in separators and depth == 0:
            parts.append(current)
            current = ""
        else:
            current += char
    if depth:
        raise ParseError("An opening bracket is never closed")
    parts.append(current)
    return [part.strip() for part in parts if part.strip()]


def take_brackets(text: str) -> tuple[str, list[str]]:
    """'Fat (palm, shea) (5% max)' -> ('Fat', ['palm, shea', '5% max'])"""
    name, brackets, current, depth = "", [], "", 0
    for char in text:
        if char in OPEN:
            depth += 1
            if depth == 1:
                continue
        elif char in CLOSE:
            depth -= 1
            if depth == 0:
                brackets.append(current.strip())
                current = ""
                continue
        if depth:
            current += char
        else:
            name += char
    return " ".join(name.split()), brackets


def parse_ingredients(text: str, groups: dict[str, list[str]]) -> list[ParsedItem]:
    text = " ".join((text or "").split()).rstrip(". ")
    text = re.sub(r"^ingredients\s*:\s*", "", text, flags=re.IGNORECASE)
    if not text:
        raise ParseError("The ingredient text is empty")
    group_of = {word: group for group, words in groups.items() for word in words}

    items: list[ParsedItem] = []
    for position, part in enumerate(split_outside_brackets(text), start=1):
        name, brackets = take_brackets(part)
        declared = next((b for b in brackets if PERCENT.search(b)), None)
        contents = [b for b in brackets if b != declared]
        group = group_of.get(name.lower())
        if group and contents:
            for member in split_outside_brackets(contents[0], ",&"):
                if member.lower().startswith("from "):   # "from vegetable source"
                    continue
                items.append(ParsedItem(position, member, group, declared))
        else:
            items.append(ParsedItem(position, part if not declared else name, group, declared))
    return items
