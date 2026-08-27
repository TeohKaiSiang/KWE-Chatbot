"""
Session management tests. These run against a real (temp file) SQLite DB --
no FastAPI or network dependency -- so they're fast, deterministic, and
verify the actual persistence layer, not a mock of it.
"""

import os
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

from backend.db import ChatStore


@pytest.fixture
def store(tmp_path):
    db_path = tmp_path / f"test_{uuid.uuid4().hex}.db"
    return ChatStore(str(db_path))


def test_create_session_returns_unique_ids(store):
    s1 = store.create_session()
    s2 = store.create_session()
    assert s1 != s2
    assert store.session_exists(s1)
    assert store.session_exists(s2)


def test_default_session_is_reused_not_recreated(store):
    s1 = store.get_or_create_default_session()
    s2 = store.get_or_create_default_session()
    assert s1 == s2


def test_add_and_retrieve_message_history_in_order(store):
    sid = store.create_session()
    store.add_message(sid, "user", "first")
    store.add_message(sid, "assistant", "second")
    store.add_message(sid, "user", "third")

    history = store.get_history(sid)
    assert [m.content for m in history] == ["first", "second", "third"]
    assert [m.role for m in history] == ["user", "assistant", "user"]


def test_history_is_scoped_per_session(store):
    s1 = store.create_session()
    s2 = store.create_session()
    store.add_message(s1, "user", "session one message")
    store.add_message(s2, "user", "session two message")

    assert [m.content for m in store.get_history(s1)] == ["session one message"]
    assert [m.content for m in store.get_history(s2)] == ["session two message"]


def test_invalid_role_is_rejected(store):
    sid = store.create_session()
    with pytest.raises(ValueError):
        store.add_message(sid, "system", "not allowed")


def test_to_llm_messages_preserves_conversation_for_context(store):
    """This is the crux of 'the LLM should know what question the user
    asked previously' -- history must round-trip into an OpenAI-style
    messages list in the correct order."""
    sid = store.create_session()
    store.add_message(sid, "user", "What is the capital of France?")
    store.add_message(sid, "assistant", "Paris.")
    store.add_message(sid, "user", "What is its population?")

    llm_messages = store.to_llm_messages(sid)
    assert llm_messages == [
        {"role": "user", "content": "What is the capital of France?"},
        {"role": "assistant", "content": "Paris."},
        {"role": "user", "content": "What is its population?"},
    ]


def test_to_llm_messages_respects_limit(store):
    sid = store.create_session()
    for i in range(10):
        store.add_message(sid, "user", f"msg {i}")
    limited = store.to_llm_messages(sid, limit=4)
    assert len(limited) == 4
    assert limited[-1]["content"] == "msg 9"  # most recent preserved


def test_clear_session_removes_messages_but_keeps_session(store):
    sid = store.create_session()
    store.add_message(sid, "user", "hello")
    store.clear_session(sid)
    assert store.get_history(sid) == []
    assert store.session_exists(sid)
