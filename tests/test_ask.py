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


@pytest.mark.parametrize("question, first", [
    (QUESTION, "Ice cream: India"),
    ("palm oil in Malaysian ice cream", "Ice cream: Malaysia"),
    ("How much vegetable fat can UK milk chocolate have?", "Vegetable fat in milk chocolate: United Kingdom"),
    ("Which allergens must a label in Malaysia show?", "Allergens: Malaysia"),
    ("What are the biscuit limits in India?", "Biscuit: India"),
    ("How much sugar is in Dairy Milk in the UAE?", "Dairy Milk nutrition: UAE"),
])
def test_search_finds_the_right_source(question, first):
    assert api.LIBRARY.search(question)[0]["title"] == first


def test_search_keeps_to_the_country_that_was_asked():
    assert {s["country"] for s in api.LIBRARY.search("vegetable fat in India")} == {"India"}


@pytest.mark.parametrize("question", ["What is the capital of France?", "Who won the cricket match?", "???", "India"])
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
