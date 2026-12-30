import pytest

from src.compare import read_ingredients
from src.findings import ingredient_findings, nutrition_findings, rule_findings
from src.loader import DataError, check_rule, load_dictionary, load_labels, load_rules
from src.rules import check_vegetable_fat

LABELS, DICTIONARY, RULES = load_labels(), load_dictionary(), load_rules()
STATEMENT = "Contains vegetable fats in addition to cocoa butter"


def check(text, country="United Kingdom", statement=STATEMENT, verified=True):
    return check_vegetable_fat(read_ingredients(text, DICTIONARY), statement, RULES[country], verified)


def compare(*countries):
    labels = {c: LABELS[c] for c in countries}
    items = {c: read_ingredients(l["ingredients_text"], DICTIONARY) for c, l in labels.items()}
    checks = {c: check_vegetable_fat(items[c], l["fat_statement"], RULES[c], l["verified"]) for c, l in labels.items()}
    return {f["topic"]: f for f in ingredient_findings(items, labels, checks, RULES, DICTIONARY["families"])}


def test_every_label_country_has_a_rule_file():
    assert set(RULES) == set(LABELS)
    assert {c for c, r in RULES.items() if r["verified"]} == {"India", "United Kingdom"}


@pytest.mark.parametrize("country, status", [("India", "cannot_check"), ("United Kingdom", "cannot_check"),
                                             ("UAE", "rule_not_verified"), ("Malaysia", "rule_not_verified")])
def test_real_labels(country, status):
    label = LABELS[country]
    assert check(label["ingredients_text"], country, label["fat_statement"], False)["status"] == status


def test_real_labels_carry_the_statement():
    for country in ("India", "United Kingdom"):
        result = check(LABELS[country]["ingredients_text"], country, LABELS[country]["fat_statement"])
        assert {c["check"]: c["status"] for c in result["checks"]}["statement"] == "met"


@pytest.mark.parametrize("text, status", [
    ("Sugar, vegetable fats (palm, shea) (5%)", "met"),            # exactly at the limit
    ("Sugar, vegetable fats (palm, shea) (5.1%)", "not_met"),
    ("Sugar, vegetable fats (palm, shea)", "cannot_check"),
    ("Sugar, fractionated fat (2%)", "cannot_check"),
    ("Sugar, vegetable fat (2%)", "cannot_check"),
    ("Sugar, vegetable fat", "cannot_check"),
    ("Sugar, cocoa butter", "not_needed"),
])
def test_uk_rule(text, status):
    assert check(text)["status"] == status


def test_missing_statement_and_unchecked_pack():
    text = "Sugar, vegetable fats (palm) (3%)"
    assert check(text, statement=None)["status"] == "not_met"
    assert check(text, statement=None, verified=False)["status"] == "check_pack"   # a listing never gives "not met"


def test_a_fat_outside_the_uk_list_is_reported():
    rule = {**RULES["United Kingdom"], "vegetable_fat": {**RULES["United Kingdom"]["vegetable_fat"], "permitted_fats": ["shea_fat"]}}
    result = check_vegetable_fat(read_ingredients("vegetable fats (palm) (3%)", DICTIONARY), STATEMENT, rule, True)
    assert result["status"] == "not_met" and "Palm fat" in result["summary"]


def test_an_unknown_vegetable_fat_is_not_skipped():
    result = check("Sugar, vegetable fats (coconut) (3%)")
    assert result["status"] == "check_pack" and "coconut" in result["summary"]


def test_an_unknown_ingredient_is_never_read_as_no_fat():
    result = check("Sugar, coconut oil")
    assert result["status"] == "cannot_check" and "coconut oil" in result["summary"]


def test_permitted_only_where_both_rules_are_verified():
    both = compare("India", "United Kingdom")["Vegetable fat"]
    assert both["type"] == "permitted_variation" and "permitted in this market" in both["note"] and "2.7.4" in both["note"]
    assert compare("India", "UAE")["Vegetable fat"]["type"] == "ingredient_substitution"


def test_other_words_for_milk_are_not_called_a_substitution():
    found = compare("India", "UAE")
    assert found["Dairy"]["type"] == found["Cocoa"]["type"] == "wording_difference"
    assert found["Dairy"]["note"]


def test_same_label_has_no_findings():
    items = read_ingredients(LABELS["India"]["ingredients_text"], DICTIONARY)
    pair = {"A": LABELS["India"], "B": LABELS["India"]}
    assert ingredient_findings({"A": items, "B": items}, pair, {}, {}, DICTIONARY["families"]) == []
    assert nutrition_findings(pair) == []


def test_nutrition_shows_large_gaps_and_doubts_only():
    found = {f["topic"]: f for f in nutrition_findings({c: LABELS[c] for c in ("India", "UAE")})}
    assert "Energy (kcal)" not in found and "Protein (g)" not in found   # small gaps
    assert "Trans fat (g)" not in found                                  # printed on one label only
    assert "doubtful" in found["Total sugars (g)"]["note"]
    assert [s["name"] for s in found["Saturated fat (g)"]["evidence"][1]["sources"]] == ["noon"]


def test_problem_becomes_a_finding():
    result = check("Sugar, vegetable fats (palm) (9%)")
    found = rule_findings({"United Kingdom": LABELS["United Kingdom"]}, {"United Kingdom": result})
    assert [f["type"] for f in found] == ["regulatory_non_compliance"]


@pytest.mark.parametrize("change", [{"citation": ""}, {"verified": "yes"}, {"url": "http://x"}, {"vegetable_fat": None}])
def test_incomplete_rule_is_refused(change):
    with pytest.raises(DataError):
        check_rule({**RULES["India"], **change})
