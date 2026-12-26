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
    assert any(d["sentence"] == "Soya lecithin is listed for Malaysia and not for India." for d in body["differences"])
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
