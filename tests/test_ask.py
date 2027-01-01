import json

import httpx
import pytest
from fastapi.testclient import TestClient

from src import api
from src.ask import AskError, ask_llm, load_settings

SETTINGS = {"key": "test-key", "url": "https://ai.test/v1", "models": ["first", "second"]}
QUESTION = "Can ice cream in India contain palm oil?"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(api, "SETTINGS", {**SETTINGS, "key": ""})   # tests never call a real AI
    return TestClient(api.app)


def reply(content, status=200):
    return httpx.MockTransport(lambda request: httpx.Response(status, json={"choices": [{"message": {"content": content}}]}))


def answer(content, status=200, question=QUESTION):
    return ask_llm(question, api.LIBRARY.search(question), SETTINGS, reply(content, status), wait=0)


@pytest.mark.parametrize("question, wanted", [
    # rules
    (QUESTION, "Ice cream: India"),
    ("palm oil in Malaysian ice cream", "Ice cream: Malaysia"),
    ("How much vegetable fat can UK milk chocolate have?", "Vegetable fat in milk chocolate: United Kingdom"),
    ("Which allergens must a label in Malaysia show?", "Allergens: Malaysia"),
    ("What are the biscuit limits in India?", "Biscuit: India"),
    ("Is the UAE chocolate rule verified?", "Vegetable fat in milk chocolate: UAE"),
    # product data
    ("How much sugar is in Dairy Milk in the UAE?", "Dairy Milk nutrition: UAE"),
    ("What are the ingredients of Dairy Milk in India?", "Dairy Milk ingredients: India"),
    ("Does Dairy Milk in Malaysia contain soya?", "Dairy Milk allergens: Malaysia"),
    ("What allergens are in Dairy Milk UK?", "Dairy Milk allergens: United Kingdom"),
    ("What is the pack size in Malaysia?", "Dairy Milk pack and sources: Malaysia"),
    ("Where does the India label data come from?", "Dairy Milk pack and sources: India"),
    ("How many calories in Dairy Milk India?", "Dairy Milk nutrition: India"),
    # comparisons
    ("Which country has the most sugar in Dairy Milk?", "Total sugars (g) in every country"),
    ("Which country has the lowest salt?", "Salt (g) in every country"),
    ("Compare protein in India and UK", "Protein (g) in every country"),
    ("highest saturated fat", "Saturated fat (g) in every country"),
    ("What is different between India and the UK?", "Dairy Milk differences: India, United Kingdom"),
    ("Is Dairy Milk the same in every country?", "Dairy Milk differences: India, Malaysia, UAE, United Kingdom"),
    # dictionary
    ("What is E442?", "Ingredient: Ammonium phosphatides"),
    ("what is INS 476", "Ingredient: Polyglycerol polyricinoleate (PGPR)"),
    ("Which countries use shea?", "Ingredient: Shea fat"),
    ("Which label has soya lecithin?", "Ingredient: Soya lecithin"),
    ("What is vegetable fat?", "Ingredient: Vegetable fat (source not named)"),
    ("what is cocoa mass", "Ingredient: Cocoa mass"),
    ("what are milk solids", "Ingredient: Milk solids"),
    ("what is an emulsifier", "Ingredient: Lecithin (source not named)"),
    # the app
    ("What is CrossLabel?", "What CrossLabel is"),
    ("What can this app do?", "What you can do in the app"),
    ("How do I use the app?", "How to use the app"),
    ("Which countries are in the app?", "Countries and products in the app"),
    ("Which products can I check?", "Countries and products in the app"),
    ("What technology is used?", "Technology of the app"),
    ("Who made this app?", "Who made the app"),
    ("Who are the team members?", "Who made the app"),
    ("Does the app use AI?", "How the app uses AI"),
    ("What are the limitations?", "Limits of the app"),
    ("Where does the data come from?", "Where the data comes from"),
    ("Which rules are not verified?", "Which rules are verified"),
    ("Tell me about the product", "The product in the app"),
    ("What does permitted variation mean?", "What the results in the app mean"),
])
def test_search_finds_the_right_source(question, wanted):
    titles = [s["title"] for s in api.LIBRARY.search(question)]
    assert wanted in titles[:4], titles   # the first four are shown when there is no AI


@pytest.mark.parametrize("question, wanted", [
    ("how much fat is in dairy milk", "Total fat (g) in every country"),
    ("fat in india vs uk", "Total fat (g) in every country"),
    ("what emulsifier is used in malaysia", "Dairy Milk ingredients: Malaysia"),
    ("may contain nuts in India?", "Dairy Milk allergens: India"),
    ("Does India label have palm oil?", "Ingredient: Palm fat"),
    ("Tell me about Dairy Milk", "The product in the app"),
    ("Does the UK label say it contains vegetable fat", "Dairy Milk ingredients: United Kingdom"),
])
def test_the_ai_gets_the_right_source(question, wanted):
    assert wanted in [s["title"] for s in api.LIBRARY.search(question)]


def test_search_keeps_to_the_country_that_was_asked():
    titles = [s["title"] for s in api.LIBRARY.search("vegetable fat rule in India")]
    assert titles and not any(c in t for t in titles for c in ("UAE", "Malaysia", "United Kingdom"))


def source(title):
    return next(s["text"] for s in api.LIBRARY.sources if s["title"] == title)


def test_the_texts_agree_with_the_data():
    sugar = source("Total sugars (g) in every country")
    assert "Highest: Malaysia, 58.3. Lowest: United Kingdom, 56." in sugar and "UAE 46 (doubtful)" in sugar
    assert "Malaysia not found" in source("Saturated fat (g) in every country")
    assert "labels of: Malaysia." in source("Ingredient: Soya lecithin")
    assert "cannot know" in source("Ingredient: Shea fat") and "India" in source("Ingredient: Shea fat")
    for country, label in api.LABELS.items():
        assert " ".join(label["ingredients_text"].split()) in source(f"Dairy Milk ingredients: {country}")
        assert country in source("Countries and products in the app")


def test_every_ingredient_is_explained():
    assert all(len(item.get("what", "").split()) >= 3 for item in api.DICTIONARY["ingredients"].values())
    fat = source("Ingredient: Vegetable fat (source not named)")
    assert "comes from plants" in fat and "India lists Fractionated Fat" in fat and "United Kingdom lists palm, shea" in fat


def test_no_text_has_an_open_mark():
    assert not any("{" in s["text"] for s in api.LIBRARY.sources)


@pytest.mark.parametrize("question", ["What is the capital of France?", "Who won the cricket match?", "???", "India", "best pizza in Paris"])
def test_no_source_means_no_answer(client, question):
    body = client.post("/api/ask", json={"question": question}).json()
    assert body["status"] == "no_source" and body["answer"] is None and body["sources"] == []


def test_without_a_key_the_sources_are_still_shown(client):
    body = client.post("/api/ask", json={"question": QUESTION}).json()
    assert body["status"] == "sources_only" and "no API key" in body["message"] and body["sources"]
    assert all(s["url"].startswith("https://") and s["text"] for s in body["sources"])


def test_a_good_answer_is_shown():
    assert "frozen dessert" in answer("No. It is then called frozen dessert [1].")


@pytest.mark.parametrize("bad", ["No, it cannot.", "No, it cannot [9].", "Only up to 7% [1]."])
def test_an_answer_that_cannot_be_checked_is_thrown_away(bad):
    with pytest.raises(AskError):
        answer(bad)


def test_the_ai_can_say_that_it_does_not_know():
    assert answer("NO_SOURCE") is None


@pytest.mark.parametrize("status, text", [(400, "model name"), (401, "not correct"), (404, "not found"), (429, "limit"), (503, "busy")])
def test_ai_errors_have_a_clear_message(status, text):
    with pytest.raises(AskError, match=text) as error:
        answer("x", status)
    assert "test-key" not in str(error.value)


def test_only_the_used_sources_are_shown(client, monkeypatch):
    found = api.LIBRARY.search("fibre")
    monkeypatch.setattr(api, "ask_llm", lambda *a: f"First [{found[2]['number']}]. Second [{found[0]['number']}].")
    body = client.post("/api/ask", json={"question": "fibre"}).json()
    assert body["answer"] == "First [1]. Second [2]."
    assert [s["title"] for s in body["sources"]] == [found[2]["title"], found[0]["title"]]


def test_a_number_must_be_in_the_source_that_is_named():
    question = "sugar in Dairy Milk in India and UK"
    by_title = {s["title"]: s["number"] for s in api.LIBRARY.search(question)}
    good, wrong = by_title["Total sugars (g) in every country"], by_title["Dairy Milk ingredients: India"]
    assert answer(f"India 57 g, UK 56 g [{good}, {wrong}].", question=question)
    with pytest.raises(AskError):
        answer(f"India has 57 g [{wrong}].", question=question)


def test_a_failed_check_is_tried_again():
    answers = ["Up to 7% [1].", "It is called frozen dessert [1]."]
    ai = httpx.MockTransport(lambda r: httpx.Response(200, json={"choices": [{"message": {"content": answers.pop(0)}}]}))
    assert "frozen" in ask_llm(QUESTION, api.LIBRARY.search(QUESTION), SETTINGS, ai, wait=0)


def busy_then(content, *problems):
    """An AI service that has these problems first, and then answers."""
    asked, problems = [], list(problems)
    def ai(request):
        asked.append(json.loads(request.content)["model"])
        problem = problems.pop(0) if problems else None
        if isinstance(problem, Exception):
            raise problem
        return httpx.Response(problem or 200, json={"choices": [{"message": {"content": content}}]})
    return httpx.MockTransport(ai), asked


@pytest.mark.parametrize("problems, models", [
    ([503], ["first", "second"]), ([429], ["first", "second"]), ([404], ["first", "second"]),
    ([httpx.ReadTimeout("slow")], ["first", "second"]), ([503, httpx.ReadTimeout("slow")], ["first", "second", "first"]),
])
def test_a_busy_ai_is_tried_again_with_the_second_model(problems, models):
    ai, asked = busy_then("No [1].", *problems)
    assert ask_llm(QUESTION, api.LIBRARY.search(QUESTION), SETTINGS, ai, wait=0) == "No [1]."
    assert asked == models


def test_a_wrong_key_is_not_tried_again():
    ai, asked = busy_then("x", 401, 401, 401)
    with pytest.raises(AskError, match="not correct"):
        ask_llm(QUESTION, api.LIBRARY.search(QUESTION), SETTINGS, ai, wait=0)
    assert asked == ["first"]


def test_an_empty_answer_is_a_problem_and_not_no_source():
    with pytest.raises(AskError, match="did not answer"):
        answer("")


def test_the_request_holds_the_sources_and_the_key():
    seen = {}
    def ai(request):
        seen.update(json.loads(request.content), auth=request.headers["authorization"], url=str(request.url))
        return httpx.Response(200, json={"choices": [{"message": {"content": "No [1]."}}]})
    ask_llm(QUESTION, api.LIBRARY.search(QUESTION), SETTINGS, httpx.MockTransport(ai))
    assert seen["url"] == "https://ai.test/v1/chat/completions" and seen["auth"] == "Bearer test-key"
    assert "frozen dessert" in seen["messages"][1]["content"]


def test_settings_file(tmp_path, monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    path = tmp_path / ".env"
    path.write_text('# note\nLLM_API_KEY = "abc"\n', encoding="utf-8-sig")
    assert load_settings(path)["key"] == "abc" and load_settings(tmp_path / "none")["key"] == ""
    path.write_text("LLM_MODEL=gemini-3.5-flash-lite", encoding="utf-8")
    assert load_settings(path)["models"] == ["gemini-3.5-flash-lite", "gemini-3.8-flash"]


def test_every_rule_sentence_agrees_with_its_numbers():
    rules = api.ENGINE.ask("data.crosslabel.all_rules", {})
    for by_country in rules.values():
        for country, rule in by_country.items():
            assert rule.get("explain") if rule["verified"] else rule["open_reason"], country
            for number in (rule.get("max_percent"), rule.get("min_fat"), rule.get("min_protein")):
                assert number is None or f"{number:g}%" in rule["explain"]


@pytest.mark.parametrize("data", [{}, {"question": "a"}, {"question": "a" * 301}])
def test_bad_question_is_refused(client, data):
    assert client.post("/api/ask", json=data).status_code == 422


@pytest.mark.parametrize("pasted", ["abc-123", " abc-123 ", "abc-123\n", '"abc-123"', "LLM_API_KEY=abc-123", 'LLM_API_KEY="abc-123"\r\n', "abc-123\u200b"])
def test_a_badly_pasted_key_is_repaired(monkeypatch, tmp_path, pasted):
    monkeypatch.setenv("LLM_API_KEY", pasted)
    assert load_settings(tmp_path / ".env")["key"] == "abc-123"


def test_the_key_is_never_in_the_log(caplog):
    def fail(request):
        raise httpx.LocalProtocolError("Illegal header value b'Bearer secret-key'")
    settings = {"key": "secret-key", "url": "https://example.com", "models": ["a", "b"]}
    with pytest.raises(AskError, match="did not answer"):
        ask_llm("x", [{"number": 1, "title": "t", "text": "x", "source": "s"}], settings, httpx.MockTransport(fail), wait=0)
    assert "LocalProtocolError" in caplog.text and "secret-key" not in caplog.text
