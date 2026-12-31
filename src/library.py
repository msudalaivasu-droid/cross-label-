"""Everything the AI search may use, as short texts, and the search that finds the right ones (BM25)."""
from __future__ import annotations

import math
import re
from collections import Counter
from itertools import combinations
from pathlib import Path

import yaml

from src.compare import NUTRIENTS, nutrition_table, read_ingredients
from src.findings import ingredient_findings, nutrition_findings
from src.policy import PRODUCTS

APP_INFO = Path(__file__).resolve().parent.parent / "data" / "app_info.yaml"
REPO = "https://github.com/msudalaivasu-droid/cross-label-"
MAX_SOURCES, MAX_DICTIONARY = 12, 4   # the AI may read this many texts

COUNTRY_WORDS = {
    "India": {"india", "indian", "fssai"}, "UAE": {"uae", "emirate", "emirati", "dubai"},
    "United Kingdom": {"uk", "britain", "british", "england", "english", "kingdom"},
    "Malaysia": {"malaysia", "malaysian"},
}
SAME_WORD = {
    "oil": "fat", "choco": "chocolate", "veg": "vegetable", "soy": "soya", "soybean": "soya", "sugary": "sugar",
    "allergy": "allergen", "allergic": "allergen", "calorie": "energy", "kcal": "energy", "fiber": "fibre", "carb": "carbohydrate",
    "carbs": "carbohydrate", "sodium": "salt", "weight": "pack", "size": "pack", "gram": "pack", "differ": "difference",
    "different": "difference", "comparison": "compare", "flavor": "flavouring", "flavour": "flavouring", "flavoring": "flavouring",
    "emulsifying": "emulsifier", "technologie": "technology", "developed": "made", "created": "made", "nutritional": "nutrition",
    "nutrient": "nutrition", "restriction": "limit", "saturate": "saturated", "website": "source", "wheat": "gluten",
}
STOP = set("a an the is are was be been can could may must should would do does did of in on for to and or with have has had how much "
           "many what which why when where who whom it its this that these those there any than from about contain show need say tell "
           "me my you your i we our please give info information detail all per 100 g value amount level put every each s t g".split())
# Words that fit almost every text. They count only where a text lists them as keywords.
WEAK = set("food label product rule country difference compare same allow allowed permitted use app data source check list verified "
           "real made work do help hello hi user mean limit".split())


def words(text: str) -> list[str]:
    found = []
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if len(word) > 4 and word.endswith("ies"):
            word = word[:-3] + "y"
        elif len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        found.append(SAME_WORD.get(word, word))
    return found


def named_countries(text: str) -> set[str]:
    asked = set(words(text))
    return {country for country, names in COUNTRY_WORDS.items() if asked & names}


def entry(kind: str, title: str, text: str, source: str, url: str, *, verified: bool = False,
          countries: tuple = (), scope: str = "any", keywords: str = "") -> dict:
    """scope: "one" country, "many" countries side by side, a "set" of exactly these countries, or "any" question."""
    return {"kind": kind, "title": title, "text": " ".join(text.split()), "source": source, "url": url, "verified": verified,
            "_countries": set(countries), "_scope": scope, "_keywords": keywords}


def rule_entries(rules: dict) -> list[dict]:
    return [entry("rule", f"{topic}: {country}",
                  rule["explain"] if rule["verified"] else f"The {topic.lower()} rule for {country} is not verified yet. {rule['open_reason']}",
                  rule["citation"], rule["url"], verified=rule["verified"], countries=(country,), scope="one")
            for topic, by_country in rules.items() for country, rule in by_country.items()]


def rule_status_entry(rules: dict) -> dict:
    lists = {True: [], False: []}
    for topic, by_country in rules.items():
        for country, rule in by_country.items():
            lists[rule["verified"]].append(f"{topic} ({country})")
    return entry("app", "Which rules are verified", f"Read on an official site: {', '.join(lists[True])}. Not verified yet: {', '.join(lists[False])}.",
                 "CrossLabel project page", REPO, verified=True, scope="app",
                 keywords="app rule verified open law regulation status which official uae rule verified")


def label_entries(labels: dict) -> list[dict]:
    found = []
    tables = {row["Nutrient"]: row for row in nutrition_table(labels)}
    for country, label in labels.items():
        def add(what: str, topic: str, text: str, keywords: str = "") -> None:
            origin = next((s for s in label["sources"] if topic in s["used_for"]), label["sources"][0])
            found.append(entry("label", f"Dairy Milk {what}: {country}", text, f"{origin['name']}, seen on {label['retrieved']}",
                               origin["url"], verified=label["verified"], countries=(country,), scope="one", keywords=keywords))
        name = f"The {label['product']} label in {country}"
        statement = f"It also says: {label['fat_statement']}." if label.get("fat_statement") else ""
        add("ingredients", "ingredients", f"{name} lists these ingredients: {label['ingredients_text']}. {statement}", "made product")
        facts = ", ".join(f"{n} {row[country]:g}" for n, row in tables.items() if row[country] is not None)
        missing = ", ".join(n for n, row in tables.items() if row[country] is None)
        doubts = " ".join(f"The {NUTRIENTS[k]} value is doubtful: {why}" for k, why in (label.get("doubtful") or {}).items())
        add("nutrition", "nutrition", f"{name} shows, per 100 g: {facts}. {f'Not found: {missing}.' if missing else ''} {doubts}")
        may = f"It may contain: {', '.join(label['may_contain'])}." if label.get("may_contain") else "We found no may contain line."
        add("allergens", "allergens", f"{name} says it contains: {', '.join(label['contains'])}. {may}")
        checked = "has been checked" if label["verified"] else "has not been checked"
        add("pack and sources", "ingredients",
            f"The {country} label is for this pack: {label['pack']}. The data was seen on {label['retrieved']} at: "
            f"{', '.join(s['name'] for s in label['sources'])}. It {checked} on a real pack. {' '.join(label.get('notes') or [])}",
            "source data product check real verified website date shop")
    return found


def nutrition_entries(labels: dict) -> list[dict]:
    """One text for each nutrient. The code works out highest and lowest, so the AI does not have to."""
    found = []
    for key, row in zip(NUTRIENTS, nutrition_table(labels)):
        name, values, doubtful = row["Nutrient"], {}, []
        for country, label in labels.items():
            if row[country] is not None and key in (label.get("doubtful") or {}):
                doubtful.append(country)
            elif row[country] is not None:
                values[country] = row[country]
        shown = "; ".join(f"{c} {row[c]:g}{' (doubtful)' if c in doubtful else ''}" if row[c] is not None else f"{c} not found" for c in labels)
        text = f"{name} per 100 g of Cadbury Dairy Milk: {shown}."
        if len(values) > 1:
            high, low = max(values.values()), min(values.values())
            text += (f" Highest: {', '.join(c for c, v in values.items() if v == high)}, {high:g}."
                     f" Lowest: {', '.join(c for c, v in values.items() if v == low)}, {low:g}.")
            if doubtful:
                text += f" Doubtful values ({', '.join(doubtful)}) are left out of highest and lowest."
        found.append(entry("compare", f"{name} in every country", text, "CrossLabel comparison of the label data", f"{REPO}/tree/main/data/labels",
                           scope="many", keywords="highest lowest most least more less high low"))
    return found


def difference_entries(labels: dict, ingredients: dict, families: dict) -> list[dict]:
    """The differences for every group of two or more countries."""
    found = []
    for size in range(2, len(labels) + 1):
        for group in combinations(labels, size):
            picked = {c: labels[c] for c in group}
            fake = {c: {"status": ""} for c in group}   # the rules have their own texts
            findings = ingredient_findings({c: ingredients[c] for c in group}, picked, fake, families)
            text = " ".join(f"{f['sentence']} {f['note'] or ''}" for f in findings) or "The labels list the same ingredients."
            large = nutrition_findings(picked)
            text += " Nutrition that differs by about 10% or more: " + (
                " ".join(f"{f['sentence']} {f['note'] or ''}" for f in large) if large else "none.")
            found.append(entry("compare", f"Dairy Milk differences: {', '.join(group)}", text,
                               "CrossLabel comparison of the label data", f"{REPO}/tree/main/data/labels", countries=group, scope="set",
                               keywords="compare difference same country product label dairy milk ingredient " * 2))
    return found


def dictionary_entries(dictionary: dict, ingredients: dict) -> list[dict]:
    found = []
    for key, item in dictionary["ingredients"].items():
        code = f" Its code is E{item['code']} or INS{item['code']} ({item['code']})." if item.get("code") else ""
        allergen = f" Allergen: {item['allergen']}." if item.get("allergen") else ""
        on = [c for c, items in ingredients.items() if any(i.key == key for i in items)]
        off = [c for c in ingredients if c not in on]
        where = (f" It is on the Dairy Milk labels of: {', '.join(on)}." + (f" It is not listed for: {', '.join(off)}." if off else "")
                 if on else " It is not on any of the Dairy Milk labels.")
        # A label with an unnamed fat could still have this fat, so "not listed" is not the whole truth.
        unnamed = [c for c in off if any(i.key in ("fractionated_fat", "unnamed_fat") for i in ingredients[c])]
        if item.get("family") == "vegetable_fat" and unnamed:
            where += f" The label of {', '.join(unnamed)} has a vegetable fat without a named source, so we cannot know this there."
        if key == "unnamed_fat":   # a question about vegetable fat in general
            where = " On the Dairy Milk labels: " + "; ".join(
                f"{c} lists {', '.join(i.text for i in items if i.family == 'vegetable_fat')}" for c, items in ingredients.items()) + "."
        found.append(entry("dictionary", f"Ingredient: {item['name']}",
                           f"{item['name']}: {item['what']} Type: {item['type']}.{code}{allergen}{where}",
                           "CrossLabel ingredient dictionary", f"{REPO}/blob/main/data/ingredients.yaml",
                           keywords=" ".join(item["spellings"]) + f" {item['type']} " + "e{0} ins{0} {0}".format(item.get("code", "")), scope="word"))
    return found


def app_entries(labels: dict) -> list[dict]:
    names = {"{countries}": ", ".join(labels), "{products}": ", ".join(PRODUCTS.values()).lower()}
    found = []
    for item in yaml.safe_load(APP_INFO.read_text(encoding="utf-8")):
        text = item["text"]
        for mark, value in names.items():
            text = text.replace(mark, value)
        found.append(entry("app", item["title"], text, "CrossLabel project page", REPO, verified=True, scope="app", keywords=item["keywords"]))
    return found


class Library:
    """BM25 search: a text scores high when it has the rare words of the question."""

    def __init__(self, rules: dict, labels: dict, dictionary: dict):
        ingredients = {c: read_ingredients(label["ingredients_text"], dictionary) for c, label in labels.items()}
        self.sources = (rule_entries(rules) + [rule_status_entry(rules)] + label_entries(labels) + nutrition_entries(labels)
                        + difference_entries(labels, ingredients, dictionary["families"])
                        + dictionary_entries(dictionary, ingredients) + app_entries(labels))
        self.everyone = set(labels)
        self.counts = [self._count(s) for s in self.sources]
        self.average = sum(c.total() for c in self.counts) / len(self.counts)
        in_how_many = Counter(word for c in self.counts for word in c)
        self.rarity = {w: math.log(1 + (len(self.counts) - n + 0.5) / (n + 0.5)) for w, n in in_how_many.items()}

    @staticmethod
    def _count(source: dict) -> Counter:
        # The app and dictionary texts are found by their title and keywords only, so they stay out of other questions.
        title, body = source["title"], "" if source["_scope"] in ("app", "word") else source["text"]
        title = title.replace("Ingredient: ", "") if source["_scope"] == "word" else f"{title} {title}"
        strong = [w for w in words(f"{title} {body}") if w not in STOP | WEAK]
        return Counter(strong + [w for w in words(source["_keywords"]) if w not in STOP or w in WEAK])

    def _fits(self, source: dict, asked: set[str]) -> bool:
        scope, countries = source["_scope"], source["_countries"]
        if scope == "one":
            return not asked or bool(countries & asked)
        if scope == "many":
            return len(asked) != 1
        if scope == "set":
            return countries == asked or (not asked and countries == self.everyone)
        return True

    def search(self, question: str) -> list[dict]:
        countries = named_countries(question)
        asked = set(words(question)) - set().union(*COUNTRY_WORDS.values()) - (STOP - WEAK)
        # "Dairy Milk" is the product name here, not a question about the ingredient milk.
        product_words = {"dairy", "milk"} if re.search(r"dairy\s*milk", question, re.I) else set()
        scored = []
        for source, count in zip(self.sources, self.counts):
            if not self._fits(source, countries):
                continue
            size = 0.25 + 0.75 * count.total() / self.average
            matching = asked - product_words if source["_scope"] == "word" else asked
            score = sum(self.rarity[w] * count[w] * 2.5 / (count[w] + 1.5 * size) for w in matching if w in count)
            if score > 0:
                scored.append((score, source))
        scored.sort(key=lambda pair: -pair[0])
        best, from_dictionary = [], 0
        for score, source in scored:
            from_dictionary += source["kind"] == "dictionary"
            if score < 0.25 * scored[0][0] or len(best) == MAX_SOURCES:
                break
            if source["kind"] != "dictionary" or from_dictionary <= MAX_DICTIONARY:
                best.append(source)
        return [{"number": n, **{k: v for k, v in s.items() if not k.startswith("_")}} for n, s in enumerate(best, 1)]
