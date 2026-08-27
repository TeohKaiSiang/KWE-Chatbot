"""
API-level tests using FastAPI's TestClient (starlette test client), which
runs the app in-process -- no real server/socket needed. The backend's
Gemini client is stubbed via the test fixture for fast, isolated testing.

Run with:  pytest tests/test_api.py -v     (needs fastapi + httpx installed)
"""

import os
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

class DummyStreamingLLM:
    def __init__(self, model: str = None, api_key: str | None = None):
        self.model = model
        self.api_key = api_key

    def stream(self, messages):
        user_turns = sum(1 for m in messages if m.get("role") == "user")
        if user_turns <= 1:
            yield "hello "
            yield "world"
        else:
            yield f"turn {user_turns}"

    def generate_title(self, message: str):
        return "Hello" if message.strip() else "New Chat"


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = tmp_path / f"test_{uuid.uuid4().hex}.db"
    monkeypatch.setenv("CHAT_DB_PATH", str(db_path))
    from backend import llm as llm_module
    llm_module.GeminiStreamingLLM = DummyStreamingLLM
    from backend import main
    import importlib
    importlib.reload(main)
    return TestClient(main.app)


def test_health_check(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_session_returns_uuid(client):
    resp = client.post("/session")
    assert resp.status_code == 200
    body = resp.json()
    assert "session_id" in body and len(body["session_id"]) > 0


def test_default_session_is_idempotent(client):
    r1 = client.get("/session/default").json()["session_id"]
    r2 = client.get("/session/default").json()["session_id"]
    assert r1 == r2


def test_history_endpoint_404_for_unknown_session(client):
    resp = client.get("/session/does-not-exist/history")
    assert resp.status_code == 404


def test_chat_stream_returns_sse_and_persists_history(client):
    session_id = client.post("/session").json()["session_id"]

    resp = client.post(
        "/chat/stream",
        json={"message": "Hello, who are you?", "session_id": session_id},
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/event-stream")
    body = resp.text
    assert "data:" in body
    assert "event: done" in body

    # history should now contain both the user turn and the assembled reply
    hist = client.get(f"/session/{session_id}/history").json()["messages"]
    assert len(hist) == 2
    assert hist[0]["role"] == "user"
    assert hist[0]["content"] == "Hello, who are you?"
    assert hist[1]["role"] == "assistant"
    assert len(hist[1]["content"]) > 0


def test_chat_stream_multi_turn_context_grows(client):
    """The second call's assembled reply should reflect that this is turn 2,
    proving conversation history was fed back into the LLM call."""
    session_id = client.post("/session").json()["session_id"]
    client.post("/chat/stream", json={"message": "first question", "session_id": session_id})
    resp2 = client.post("/chat/stream", json={"message": "second question", "session_id": session_id})

    hist = client.get(f"/session/{session_id}/history").json()["messages"]
    assert len(hist) == 4  # 2 user + 2 assistant turns
    assert "turn 2" in hist[-1]["content"]


def test_chat_stream_rejects_empty_message(client):
    session_id = client.post("/session").json()["session_id"]
    resp = client.post("/chat/stream", json={"message": "   ", "session_id": session_id})
    assert resp.status_code == 400


def test_chat_stream_rejects_unknown_session(client):
    resp = client.post("/chat/stream", json={"message": "hi", "session_id": "bogus-id"})
    assert resp.status_code == 404
