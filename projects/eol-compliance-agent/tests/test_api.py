import pytest
from fastapi.testclient import TestClient

import api

KEY = "test-secret-key"


class FakeAgent:
    """Replaces the real agent so no Anthropic call is made."""

    def __init__(self):
        self.questions = []

    def __call__(self, question):
        self.questions.append(question)
        return {
            "answer": "8 teams affected.", "status": "end_turn", "steps": 2,
            "tool_calls": [{"name": "query_inventory", "input": {"os_name": "Windows 10"}, "ms": 1.0, "error": False}],
            "input_tokens": 1000, "output_tokens": 200, "cost_usd": 0.0002,
            "notices": ["Blue-Heron-Windows-10-22H2-20261214-120000.md"],
            "question": question, "model": "fake", "error": None, "time": "now",  # extra fields are dropped
        }


@pytest.fixture
def fake():
    return FakeAgent()


@pytest.fixture
def client(fake, monkeypatch):
    monkeypatch.setenv("EOL_AGENT_API_KEY", KEY)
    api.app.dependency_overrides[api.get_agent_runner] = lambda: fake
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()


def test_health_works_without_a_key(client):
    response = client.get("/health")
    assert response.status_code == 200 and response.json() == {"ok": True}


def test_ask_without_key_returns_401(client, fake):
    response = client.post("/ask", json={"question": "hi"})
    assert response.status_code == 401
    assert fake.questions == []  # the agent was never called


def test_ask_with_wrong_key_returns_401(client, fake):
    response = client.post("/ask", json={"question": "hi"}, headers={"X-API-Key": "nope"})
    assert response.status_code == 401
    assert fake.questions == []


def test_non_ascii_key_returns_401_not_500(client):
    response = client.post("/ask", json={"question": "hi"}, headers={"X-API-Key": b"k\xc3\xa9y"})
    assert response.status_code == 401


def test_too_long_question_returns_422(client, fake):
    response = client.post("/ask", json={"question": "x" * 501}, headers={"X-API-Key": KEY})
    assert response.status_code == 422
    assert fake.questions == []


def test_500_character_question_is_allowed(client, fake):
    response = client.post("/ask", json={"question": "x" * 500}, headers={"X-API-Key": KEY})
    assert response.status_code == 200


def test_bad_key_is_rejected_before_validating_the_body(client):
    response = client.post("/ask", json={"question": "x" * 501}, headers={"X-API-Key": "nope"})
    assert response.status_code == 401


def test_valid_request_returns_the_agent_result(client, fake):
    response = client.post("/ask", json={"question": "Which teams?"}, headers={"X-API-Key": KEY})
    assert response.status_code == 200
    body = response.json()
    assert fake.questions == ["Which teams?"]
    assert body["answer"] == "8 teams affected." and body["status"] == "end_turn"
    assert body["input_tokens"] == 1000 and body["output_tokens"] == 200 and body["cost_usd"] == 0.0002
    assert body["tool_calls"][0]["name"] == "query_inventory"
    assert body["notices"] == ["Blue-Heron-Windows-10-22H2-20261214-120000.md"]
    assert set(body) == {"answer", "status", "tool_calls", "steps", "input_tokens", "output_tokens", "cost_usd", "notices"}


def test_server_without_configured_key_rejects_everything(fake, monkeypatch):
    monkeypatch.delenv("EOL_AGENT_API_KEY", raising=False)
    api.app.dependency_overrides[api.get_agent_runner] = lambda: fake
    try:
        response = TestClient(api.app).post("/ask", json={"question": "hi"}, headers={"X-API-Key": ""})
        assert response.status_code == 503
        assert fake.questions == []
    finally:
        api.app.dependency_overrides.clear()
