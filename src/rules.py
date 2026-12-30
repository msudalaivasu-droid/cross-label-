"""Check the vegetable fat of one label against its country's rule. Facts only, no legal verdicts."""
from __future__ import annotations

import re

from src.normalizer import Ingredient

MET, NOT_MET, CHECK_PACK = "met", "not_met", "check_pack"
CANNOT_CHECK, NOT_VERIFIED, NOT_NEEDED = "cannot_check", "rule_not_verified", "not_needed"

UNNAMED = {"fractionated_fat", "unnamed_fat"}   # the label does not say which plant the fat comes from

LIMIT = "The rule permits vegetable fat up to {limit}%. "
TEXT = {
    "none": "The label lists no vegetable fat, so this rule is not needed.",
    "none_known": "We found no vegetable fat, but our dictionary does not know: {names}. A person needs to check these.",
    "open": "The rule for {country} is not verified yet. {reason}",
    "amount_missing": LIMIT + "The label text does not print the amount.",
    "amount_ok": LIMIT + "The label prints {amount}%.",
    "amount_high": LIMIT + "The label prints {amount}%, which is above the limit.",
    "fats_free": "The rule names no list of fats. It describes the kind of fat, which a label cannot show.",
    "fats_ok": "Every vegetable fat named on the label is on the rule's list.",
    "fats_unnamed": "The label does not name the source of its vegetable fat, so it cannot be matched to the rule's list.",
    "fats_unknown": "Our dictionary does not know: {names}. A person needs to check it.",
    "fats_other": "Not on the rule's list: {names}.",
    "statement_ok": "The label carries the required statement.",
    "statement_missing": "The required statement was not found: \"{statement}\".",
}


def vegetable_fats(items: list[Ingredient]) -> list[Ingredient]:
    return [i for i in items if i.family == "vegetable_fat"]


def printed_percent(fats: list[Ingredient]) -> float | None:
    """Add up the printed amounts. Fats of one group share one amount, so it counts once."""
    by_position = {}
    for fat in fats:
        number = re.search(r"\d+(?:\.\d+)?", fat.declared or "")
        if not number:
            return None
        by_position[fat.position] = float(number.group())
    return sum(by_position.values()) if by_position else None


def check_vegetable_fat(items: list[Ingredient], fat_statement: str | None, rule: dict, label_verified: bool) -> dict:
    """Return the result for one label, with one line for each thing that was checked."""
    fats = vegetable_fats(items)
    result = {"country": rule["country"], "rule": rule["citation"], "url": rule["url"],
              "rule_verified": rule["verified"], "checked_on": rule["checked_on"], "notes": rule.get("notes", []),
              "label_text": [f.text for f in fats]}
    not_known = [i.text for i in items if i.key is None]
    if not fats and not_known:   # one of these could be a vegetable fat, such as coconut oil
        summary = TEXT["none_known"].format(names=", ".join(not_known))
        return {**result, "status": CANNOT_CHECK, "summary": summary, "checks": []}
    if not fats:
        return {**result, "status": NOT_NEEDED, "summary": TEXT["none"], "checks": []}
    if not rule["verified"]:
        summary = TEXT["open"].format(country=rule["country"], reason=rule["open_reason"])
        return {**result, "status": NOT_VERIFIED, "summary": summary, "checks": []}

    # A problem seen in a shop listing may be missing or old text, so only a checked pack can give "not met".
    problem = NOT_MET if label_verified else CHECK_PACK
    wanted, checks = rule["vegetable_fat"], []

    def add(what: str, status: str, text: str, **values) -> None:
        checks.append({"check": what, "status": status, "text": TEXT[text].format(**values)})

    limit, amount = wanted["max_percent"], printed_percent(fats)
    if amount is None:
        add("amount", CANNOT_CHECK, "amount_missing", limit=limit)
    elif amount <= limit:
        add("amount", MET, "amount_ok", limit=limit, amount=f"{amount:g}")
    else:
        add("amount", problem, "amount_high", limit=limit, amount=f"{amount:g}")

    listed = wanted.get("permitted_fats")
    other = [f.name for f in fats if f.key and f.key not in UNNAMED and f.key not in (listed or [])]
    unknown = [f.text for f in fats if f.key is None]
    if not listed:
        add("kind of fat", CANNOT_CHECK, "fats_free")
    elif other:
        add("kind of fat", problem, "fats_other", names=", ".join(other))
    elif unknown:
        add("kind of fat", CHECK_PACK, "fats_unknown", names=", ".join(unknown))
    elif any(f.key in UNNAMED for f in fats):
        add("kind of fat", CANNOT_CHECK, "fats_unnamed")
    else:
        add("kind of fat", MET, "fats_ok")

    said = " ".join((fat_statement or "").lower().split())
    if all(any(phrase in said for phrase in choices) for choices in wanted["statement_must_have"]):
        add("statement", MET, "statement_ok")
    else:
        add("statement", problem, "statement_missing", statement=wanted["statement"])

    seen = {c["status"] for c in checks}
    status = next(s for s in (NOT_MET, CHECK_PACK, CANNOT_CHECK, MET) if s in seen)
    return {**result, "status": status, "summary": " ".join(c["text"] for c in checks), "checks": checks}
