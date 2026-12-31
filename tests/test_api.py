import json

import pytest
from fastapi.testclient import TestClient

from src.api import app

client = TestClient(app)


def test_countries():
    assert {c["country"] for c in client.get("/api/countries").json()} == {"India", "United Kingdom", "UAE", "Malaysia"}


def test_compare_two_countries():
    answer = client.get("/api/compare", params={"countries": ["India", "Malaysia"]})
    body = answer.json()
    assert answer.status_code == 200 and body["countries"] == ["India", "Malaysia"]
    assert any(f["sentence"] == "Soya lecithin is listed for Malaysia and not for India." for f in body["findings"])
    assert set(body["labels"]) == {"India", "Malaysia"}


@pytest.mark.parametrize("countries, status", [(["India"], 400), (["India", "India"], 400), (["India", "Mars"], 404), ([], 422)])
def test_wrong_choice_is_refused(countries, status):
    assert client.get("/api/compare", params={"countries": countries}).status_code == status


def test_read_label():
    body = client.post("/api/read-label", json={"text": "Sugar, Coco butter, Emulsifier (E476)"}).json()
    assert [i["known"] for i in body] == [True, False, True]
    assert body[1]["suggestion"] == "Cocoa butter"


@pytest.mark.parametrize("text, status", [("", 400), ("Sugar (white", 400), ("a" * 5001, 422)])
def test_bad_label_is_refused(text, status):
    assert client.post("/api/read-label", json={"text": text}).status_code == status


def test_front_end_is_served():
    page = client.get("/")
    assert page.status_code == 200 and "CrossLabel" in page.text
    for file in ("style.css", "app.js", "intro.js", "demo-data.js"):   # every file the page needs
        assert client.get("/" + file).status_code == 200


def test_saved_demo_answers_match_the_backend():
    """The page shows demo-data.js when the backend is off, so it must not get old."""
    text = client.get("/demo-data.js").text
    demo = json.loads(text[text.index("{"):text.rindex("}") + 1])
    assert demo["countries"] == client.get("/api/countries").json()
    for names, saved in demo["compare"].items():
        now = client.get("/api/compare", params={"countries": names.split("|")}).json()
        if "labels" not in saved:   # only the comparison of all countries holds the labels
            del now["labels"]
        assert saved == now
    assert any("labels" in saved for saved in demo["compare"].values())
    for country, saved in demo["sample"]["results"].items():
        assert saved == client.post("/api/check-label", json={**demo["sample"]["input"], "country": country}).json()


def test_every_finding_has_proof_and_a_source():
    body = client.get("/api/compare", params={"countries": ["India", "United Kingdom", "UAE", "Malaysia"]}).json()
    assert body["findings"] and "not legal findings" in body["disclaimer"] and "Not reviewed" in body["review"]
    for finding in body["findings"]:
        assert finding["evidence"]
        assert all(e["label_text"] and e["sources"] for e in finding["evidence"]), finding["sentence"]


def test_check_label():
    body = client.post("/api/check-label", json={"country": "United Kingdom", "text": "Sugar, vegetable fats (palm) (7%), Zzz"}).json()
    assert body["unknown"] == ["Zzz"] and body["rule_checks"][0]["status"] == "check_pack"


@pytest.mark.parametrize("data, status", [({"text": "Sugar", "country": "Mars"}, 404), ({"text": "", "country": "UAE"}, 400), ({"text": "Sugar"}, 422),
                                          ({"text": "Sugar", "country": "UAE", "product": "soup"}, 404),
                                          ({"text": "Sugar", "country": "UAE", "fat_g": 101}, 422)])
def test_bad_check_is_refused(data, status):
    assert client.post("/api/check-label", json=data).status_code == status


def test_check_label_reads_the_contains_line():
    label = {"country": "India", "product": "biscuit", "text": "Refined wheat flour (maida), sugar, milk solids", "contains": "Contains: Wheat, Milk."}
    checks = client.post("/api/check-label", json=label).json()["rule_checks"]
    assert [c["topic"] for c in checks] == ["Biscuit standard", "Allergens"] and checks[1]["status"] == "met"


def test_products():
    assert {p["id"] for p in client.get("/api/products").json()} == {"milk_chocolate", "ice_cream", "biscuit"}
