import pytest

from src.compare import energy_gap, ingredient_findings, ingredient_table, nutrition_table, read_ingredients
from src.loader import DataError, check_label, load_dictionary, load_labels
from src.parser import ParseError, parse_ingredients

LABELS, DICTIONARY = load_labels(), load_dictionary()

# Worked out by hand from the label text: (place on the label, standard ingredient)
EXPECTED = {
    "India": [(1, "sugar"), (2, "milk_solids"), (3, "cocoa_butter"), (4, "cocoa_solids"), (5, "fractionated_fat"),
              (6, "ammonium_phosphatides"), (6, "pgpr"), (7, "flavouring")],
    "United Kingdom": [(1, "liquid_milk"), (2, "sugar"), (3, "cocoa_butter"), (4, "cocoa_mass"), (5, "palm_fat"),
                       (5, "shea_fat"), (6, "ammonium_phosphatides"), (6, "pgpr"), (7, "flavouring")],
    "UAE": [(1, "sugar"), (2, "whole_milk_powder"), (3, "cocoa_mass"), (4, "cocoa_butter"), (5, "palm_fat"),
            (5, "shea_fat"), (6, "ammonium_phosphatides"), (6, "pgpr"), (7, "flavouring")],
    "Malaysia": [(1, "milk_solids"), (2, "sugar"), (3, "cocoa_mass"), (4, "cocoa_butter"), (5, "palm_fat"),
                 (5, "shea_fat"), (5, "illipe_fat"), (6, "soya_lecithin"), (6, "pgpr"), (7, "flavouring")],
}


def read(text):
    return read_ingredients(text, DICTIONARY)


def test_all_four_countries_load():
    assert set(LABELS) == set(EXPECTED)


@pytest.mark.parametrize("country", EXPECTED)
def test_label_is_read_correctly(country):
    found = read(LABELS[country]["ingredients_text"])
    assert [(i.position, i.key) for i in found] == EXPECTED[country]


def test_declared_amounts_are_kept():
    assert {i.key: i.declared for i in read(LABELS["India"]["ingredients_text"])}["milk_solids"] == "23%"
    assert {i.key: i.declared for i in read(LABELS["UAE"]["ingredients_text"])}["palm_fat"] == "5% max"


@pytest.mark.parametrize("text", ["E442", "INS442", "442", "INS 442", "ammonium phosphatides"])
def test_spellings_of_one_emulsifier_match(text):
    assert read(f"Emulsifier ({text})")[0].key == "ammonium_phosphatides"


def test_unknown_ingredient_is_not_guessed():
    item = read("Sugar, Coco butter, Dragonfruit")
    assert (item[1].key, item[1].suggestion) == (None, "Cocoa butter")
    assert (item[2].key, item[2].suggestion) == (None, None)


@pytest.mark.parametrize("text", ["", "   ", None, "Sugar (white", "Sugar) milk"])
def test_bad_text_gives_a_clear_error(text):
    with pytest.raises(ParseError):
        parse_ingredients(text, DICTIONARY["groups"])


def test_heading_and_full_stop_are_ignored():
    assert [i.key for i in read("Ingredients: Sugar, Cocoa mass.")] == ["sugar", "cocoa_mass"]


def test_findings_name_countries_and_show_label_text():
    ingredients = {c: read(label["ingredients_text"]) for c, label in LABELS.items()}
    soya = next(f for f in ingredient_findings(ingredients) if "Soya lecithin" in f["sentence"])
    assert soya["sentence"].startswith("Soya lecithin is listed for Malaysia and not for ")
    assert soya["evidence"] == {"Malaysia": "Soya Lecithin (INS322)"}


def test_same_label_has_no_findings():
    items = read(LABELS["India"]["ingredients_text"])
    assert ingredient_findings({"A": items, "B": items}) == []


def test_unknown_ingredients_stay_separate():
    table = ingredient_table({"A": read("Dragonfruit"), "B": read("Rambutan")})
    assert len(table) == 2


def test_salt_from_sodium_and_missing_values():
    table = {row["Nutrient"]: row for row in nutrition_table(LABELS)}
    assert table["Salt (g)"]["India"] == 0.32
    assert table["Salt (g)"]["UAE"] == 0.36
    assert table["Salt (g)"]["United Kingdom"] == 0.24
    assert table["Saturated fat (g)"]["Malaysia"] is None


@pytest.mark.parametrize("country", EXPECTED)
def test_energy_agrees_with_the_nutrients(country):
    assert abs(energy_gap(LABELS[country])) <= 10


@pytest.mark.parametrize("change", [
    {"ingredients_text": ""}, {"sources": []}, {"verified": "yes"}, {"nutrition_per_100g": {"fat_g": -1}},
    {"sources": [{"name": "x", "url": "javascript:alert(1)"}]},
])
def test_incomplete_label_is_refused(change):
    with pytest.raises(DataError):
        check_label({**LABELS["India"], **change})
