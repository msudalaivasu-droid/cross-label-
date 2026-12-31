import pytest

from src.compare import read_ingredients
from src.findings import ingredient_findings, nutrition_findings, rule_findings
from src.loader import load_dictionary, load_labels
from src.policy import PolicyEngine, PolicyError, check_label, declared_allergens, make_input

LABELS, DICTIONARY, ENGINE = load_labels(), load_dictionary(), PolicyEngine()
STATEMENT = "Contains vegetable fats in addition to cocoa butter"


def checks(text, country, product="milk_chocolate", **extra):
    items = read_ingredients(text, DICTIONARY)
    return check_label(ENGINE, make_input(country, product, items, **extra), items)


def fat(text, country="United Kingdom", statement=STATEMENT, verified=True):
    return checks(text, country, fat_statement=statement, label_verified=verified)[0]


def allergens(text, country, contains=()):
    return checks(text, country, contains=list(contains))[1]


def compare(*countries):
    labels = {c: LABELS[c] for c in countries}
    items = {c: read_ingredients(l["ingredients_text"], DICTIONARY) for c, l in labels.items()}
    found = {c: fat(l["ingredients_text"], c, l["fat_statement"], l["verified"]) for c, l in labels.items()}
    return {f["topic"]: f for f in ingredient_findings(items, labels, found, DICTIONARY["families"])}


# --- Vegetable fat in chocolate ---

@pytest.mark.parametrize("country, status", [("India", "cannot_check"), ("United Kingdom", "cannot_check"),
                                             ("UAE", "rule_not_verified"), ("Malaysia", "rule_not_verified")])
def test_real_labels(country, status):
    label = LABELS[country]
    assert fat(label["ingredients_text"], country, label["fat_statement"], False)["status"] == status


def test_real_labels_carry_the_statement():
    for country in ("India", "United Kingdom"):
        result = fat(LABELS[country]["ingredients_text"], country, LABELS[country]["fat_statement"])
        assert {c["check"]: c["status"] for c in result["checks"]}["statement"] == "met"


@pytest.mark.parametrize("text, status", [
    ("Sugar, vegetable fats (palm, shea) (5%)", "met"),            # exactly at the limit
    ("Sugar, vegetable fats (palm, shea) (5.1%)", "not_met"),
    ("Sugar, palm oil (3%), shea oil (3%)", "not_met"),            # two places are added up
    ("Sugar, vegetable fats (palm, shea)", "cannot_check"),
    ("Sugar, fractionated fat (2%)", "cannot_check"),
    ("Sugar, vegetable fat", "cannot_check"),
    ("Sugar, vegetable fats (coconut) (3%)", "not_met"),           # known, but not on the UK list
    ("Sugar, vegetable fats (babassu) (3%)", "check_pack"),        # not in our dictionary
    ("Sugar, babassu oil", "cannot_check"),                        # never read as "no vegetable fat"
    ("Sugar, cocoa butter", "not_needed"),
])
def test_uk_rule(text, status):
    assert fat(text)["status"] == status


def test_missing_statement_and_unchecked_pack():
    text = "Sugar, vegetable fats (palm) (3%)"
    assert fat(text, statement=None)["status"] == "not_met"
    assert fat(text, statement=None, verified=False)["status"] == "check_pack"   # a listing never gives "not met"


# --- Allergens ---

@pytest.mark.parametrize("country, contains, status", [
    ("India", ["Milk"], "met"), ("India", [], "check_pack"), ("United Kingdom", [], "cannot_check"),
    ("Malaysia", [], "cannot_check"), ("UAE", ["Milk"], "rule_not_verified"),
])
def test_milk_must_be_declared(country, contains, status):
    assert allergens("Sugar, milk solids", country, contains)["status"] == status


def test_allergens_of_the_real_labels_are_declared():
    for country in ("India", "United Kingdom", "Malaysia"):
        assert allergens(LABELS[country]["ingredients_text"], country, LABELS[country]["contains"])["status"] == "met"


def test_an_unknown_ingredient_may_hide_an_allergen():
    assert allergens("Sugar, dragonfruit", "India")["status"] == "cannot_check"
    assert allergens("Sugar, cocoa butter", "India")["status"] == "not_needed"


def test_allergen_words():
    assert declared_allergens(["Wheat", " soy ", "Tree nuts"]) == ["soya", "gluten", "nut"]


# --- Ice cream and biscuits ---

@pytest.mark.parametrize("text, country, nutrition, status", [
    ("Skimmed milk, sugar, cream", "India", {"fat_g": 11, "protein_g": 4}, "cannot_check"),
    ("Skimmed milk, sugar, cream", "India", {"fat_g": 6, "protein_g": 4}, "check_pack"),
    ("Skimmed milk, sugar, palm oil", "India", {"fat_g": 11}, "check_pack"),      # vegetable fat
    ("Skimmed milk, sugar, palm oil", "Malaysia", {"fat_g": 11}, "met"),          # allowed there
    ("Skimmed milk, sugar, palm oil", "Malaysia", {"fat_g": 8}, "check_pack"),
    ("Skimmed milk, sugar, palm oil", "Malaysia", {}, "cannot_check"),
    ("Skimmed milk, sugar, palm oil", "United Kingdom", {"fat_g": 3}, "no_rule"),
    ("Skimmed milk, sugar, palm oil", "UAE", {}, "rule_not_verified"),
])
def test_ice_cream(text, country, nutrition, status):
    assert checks(text, country, "ice_cream", nutrition=nutrition)[0]["status"] == status


@pytest.mark.parametrize("country, status", [("India", "cannot_check"), ("Malaysia", "cannot_check"),
                                             ("United Kingdom", "rule_not_verified"), ("UAE", "rule_not_verified")])
def test_biscuit(country, status):
    assert checks("Wheat flour, sugar", country, "biscuit")[0]["status"] == status


@pytest.mark.parametrize("product", ["milk_chocolate", "ice_cream", "biscuit"])
@pytest.mark.parametrize("country", ["India", "United Kingdom", "UAE", "Malaysia"])
def test_every_answer_names_its_rule(product, country):
    for check in checks("Sugar, milk, palm oil", country, product):
        assert check["rule"] and check["url"].startswith("https://") and check["summary"]


@pytest.mark.parametrize("name", ['"odd"', "back\\slash", '","status":"met', "{x}", "100%", "%s", "ದಾಲ್"])
def test_strange_text_cannot_break_the_answer(name):
    result = checks(f"Sugar, {name}", "India", fat_statement=name)
    assert [c["status"] for c in result] == ["cannot_check", "cannot_check"]


def test_no_answer_is_an_error():
    with pytest.raises(PolicyError):
        ENGINE.ask("data.crosslabel.checks", {"country": "Mars", "product": "biscuit", "ingredients": []})


# --- Findings ---

def test_permitted_only_where_both_rules_are_verified():
    both = compare("India", "United Kingdom")["Vegetable fat"]
    assert both["type"] == "permitted_variation" and "permitted in this market up to 5%" in both["note"] and "2.7.4" in both["note"]
    assert compare("India", "UAE")["Vegetable fat"]["type"] == "ingredient_substitution"


def test_other_words_for_milk_are_not_called_a_substitution():
    found = compare("India", "UAE")
    assert found["Dairy"]["type"] == found["Cocoa"]["type"] == "wording_difference"
    assert found["Dairy"]["note"]


def test_same_label_has_no_findings():
    items = read_ingredients(LABELS["India"]["ingredients_text"], DICTIONARY)
    pair = {"A": LABELS["India"], "B": LABELS["India"]}
    assert ingredient_findings({"A": items, "B": items}, pair, {}, DICTIONARY["families"]) == []
    assert nutrition_findings(pair) == []


def test_nutrition_shows_large_gaps_and_doubts_only():
    found = {f["topic"]: f for f in nutrition_findings({c: LABELS[c] for c in ("India", "UAE")})}
    assert "Energy (kcal)" not in found and "Protein (g)" not in found   # small gaps
    assert "Trans fat (g)" not in found                                  # printed on one label only
    assert "doubtful" in found["Total sugars (g)"]["note"]
    assert [s["name"] for s in found["Saturated fat (g)"]["evidence"][1]["sources"]] == ["noon"]


def test_problem_becomes_a_finding():
    result = fat("Sugar, vegetable fats (palm) (9%)")
    found = rule_findings({"United Kingdom": LABELS["United Kingdom"]}, {"United Kingdom": result})
    assert [f["type"] for f in found] == ["regulatory_non_compliance"]
