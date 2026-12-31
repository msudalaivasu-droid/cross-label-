"""Turn a comparison into findings with proof. Sentences come only from the templates here."""
from __future__ import annotations

from src.compare import NUTRIENTS, nutrition_table
from src.normalizer import Ingredient

MET, NOT_MET, CHECK_PACK, CANNOT_CHECK = "met", "not_met", "check_pack", "cannot_check"   # as in /policies
SUBSTITUTION, PERMITTED = "ingredient_substitution", "permitted_variation"
RULE_NOT_MET, NUTRITION, WORDING = "regulatory_non_compliance", "nutritional_difference", "wording_difference"

ONLY_SOME = "{name} is listed for {present} and not for {absent}."
SAME_FAMILY = "{name} is written differently: {listed}."
MAY_BE_WORDING = "The labels use different words. This alone does not show a different recipe."
IS_PERMITTED = "Vegetable fat is permitted in this market up to {limit}% ({country}: {citation})."
VALUES = "{name} differs between the labels: {listed} per 100 g."

# Our own choice of what is worth showing, not a legal limit: a gap of 10% and at least this much.
MIN_SHARE = 0.10
MIN_GAP = {"energy_kcal": 20, "salt_g": 0.05, "trans_fat_g": 0.1}
DEFAULT_GAP = 1


def sources_for(label: dict, *topics: str) -> list[dict]:
    """The sources that gave this fact. The first topic with a match wins."""
    for topic in topics:
        found = [{"name": s["name"], "url": s["url"]} for s in label["sources"] if topic in s["used_for"].lower()]
        if found:
            return found
    return []


def ingredient_findings(ingredients: dict[str, list[Ingredient]], labels: dict[str, dict],
                        checks: dict[str, dict], families: dict[str, str]) -> list[dict]:
    groups: dict[str, dict[str, list[Ingredient]]] = {}
    for country, items in ingredients.items():
        for item in items:
            group = item.family or item.key or f"unknown:{item.text.lower()}"
            groups.setdefault(group, {c: [] for c in ingredients})[country].append(item)

    findings = []
    for group, by_country in groups.items():
        kinds = {frozenset(i.key or i.text.lower() for i in items) for items in by_country.values()}
        if len(kinds) == 1:
            continue
        present = [c for c, items in by_country.items() if items]
        absent = [c for c, items in by_country.items() if not items]
        first = by_country[present[0]][0]
        name = families.get(group, first.name)
        listed = "; ".join(f"{c}: {', '.join(i.text for i in by_country[c])}" for c in present)
        sentence = (ONLY_SOME.format(name=name, present=", ".join(present), absent=", ".join(absent)) if absent
                    else SAME_FAMILY.format(name=name, listed=listed))
        finding = {
            "type": SUBSTITUTION if absent or group == "vegetable_fat" else WORDING,
            "topic": first.type, "sentence": sentence,
            "note": None if absent or group == "vegetable_fat" else MAY_BE_WORDING,
            "evidence": [{"country": c, "label_text": [i.text for i in by_country[c]],
                          "sources": sources_for(labels[c], "ingredients")} for c in present],
            "rules": [],
        }
        if group == "vegetable_fat":
            finding["rules"] = [checks[c] for c in present]
            seen = {checks[c]["status"] for c in present}
            if NOT_MET in seen:
                finding["type"] = RULE_NOT_MET
            elif seen <= {MET, CANNOT_CHECK}:   # every rule is verified and nothing speaks against it
                finding["type"] = PERMITTED
                finding["note"] = " ".join(IS_PERMITTED.format(
                    limit=f'{checks[c]["limit"]:g}', country=c, citation=checks[c]["rule"]) for c in present)
        findings.append(finding)
    return findings


def rule_findings(labels: dict[str, dict], checks: dict[str, dict]) -> list[dict]:
    """A rule that a label does not meet, or that needs a look at the real pack."""
    return [{
        "type": RULE_NOT_MET if check["status"] == NOT_MET else "check_pack",
        "topic": "Vegetable fat", "sentence": f"{country}: {c['text']}",
        "note": None if check["status"] == NOT_MET else "The label text comes from a listing. Check a real pack first.",
        "evidence": [{"country": country, "label_text": check["label_text"], "sources": sources_for(labels[country], "ingredients")}],
        "rules": [check],
    } for country, check in checks.items() for c in check["checks"] if c["status"] in (NOT_MET, CHECK_PACK)]


def nutrition_findings(labels: dict[str, dict]) -> list[dict]:
    findings = []
    for key, row in zip(NUTRIENTS, nutrition_table(labels)):
        name = row["Nutrient"]
        values = {c: row[c] for c in labels if row[c] is not None}
        if len(values) < 2:
            continue
        low, high = min(values.values()), max(values.values())
        gap = round(high - low, 2)
        if gap < MIN_GAP.get(key, DEFAULT_GAP) or gap < MIN_SHARE * low:
            continue
        doubts = {c: labels[c]["doubtful"][key] for c in values if key in (labels[c].get("doubtful") or {})}
        topic = name.split(" (")[0].lower()
        findings.append({
            "type": NUTRITION, "topic": name,
            "sentence": VALUES.format(name=name, listed="; ".join(f"{c}: {v:g}" for c, v in values.items())),
            "note": " ".join(f"The {c} value is doubtful. {reason}" for c, reason in doubts.items()) or None,
            "evidence": [{"country": c, "label_text": [f"{v:g}"],
                          "sources": sources_for(labels[c], topic, "nutrition")} for c, v in values.items()],
            "rules": [],
        })
    return findings
