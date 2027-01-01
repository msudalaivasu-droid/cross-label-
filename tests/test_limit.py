import src.api as api
from fastapi.testclient import TestClient

from src.limit import DAY, MINUTE, AskLimit


def test_one_visitor_has_to_wait_but_others_do_not():
    now = [0.0]
    limit = AskLimit(per_minute=2, per_day=100, clock=lambda: now[0])
    assert [limit.problem("a") is None for _ in range(3)] == [True, True, False]
    assert limit.problem("b") is None
    now[0] = MINUTE
    assert limit.problem("a") is None


def test_daily_limit_is_for_everybody():
    now = [0.0]
    limit = AskLimit(per_minute=100, per_day=2, clock=lambda: now[0])
    assert [limit.problem(v) is None for v in "abc"] == [True, True, False]
    now[0] = DAY
    assert limit.problem("c") is None


def test_sources_are_still_shown_over_the_limit(monkeypatch):
    monkeypatch.setattr(api, "SETTINGS", {**api.SETTINGS, "key": "test"})
    monkeypatch.setattr(api, "LIMIT", AskLimit(per_minute=0))
    monkeypatch.setattr(api, "ask_llm", lambda *_: (_ for _ in ()).throw(AssertionError("the AI was called")))
    answer = TestClient(api.app).post("/api/ask", json={"question": "Is vegetable fat allowed in India?"}).json()
    assert answer["status"] == "sources_only" and answer["sources"] and "minute" in answer["message"]
