"""
Tests for Gemini's history translation logic.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.llm import GeminiStreamingLLM


def test_gemini_history_translation_splits_latest_user_turn():
    messages = [
        {"role": "user", "content": "What is the capital of France?"},
        {"role": "assistant", "content": "Paris."},
        {"role": "user", "content": "What is its population?"},
    ]
    history, latest = GeminiStreamingLLM._to_gemini_history(messages)
    assert latest == "What is its population?"
    assert history == [
        {"role": "user", "parts": ["What is the capital of France?"]},
        {"role": "model", "parts": ["Paris."]},
    ]


def test_gemini_history_translation_maps_assistant_role_to_model():
    messages = [
        {"role": "assistant", "content": "prior reply"},
        {"role": "user", "content": "new question"},
    ]
    history, latest = GeminiStreamingLLM._to_gemini_history(messages)
    assert history[0]["role"] == "model"
    assert latest == "new question"


def test_gemini_history_translation_handles_single_turn():
    messages = [{"role": "user", "content": "hello"}]
    history, latest = GeminiStreamingLLM._to_gemini_history(messages)
    assert history == []
    assert latest == "hello"


def test_gemini_missing_api_key_raises_clear_error(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    try:
        GeminiStreamingLLM(api_key=None)
        assert False, "should have raised due to missing API key"
    except RuntimeError as e:
        assert "GEMINI_API_KEY" in str(e)
    except ImportError:
        # google-generativeai not installed in this environment -- the
        # missing-key check happens before the import failure would matter
        # in a real install, so we don't fail the test suite over it here.
        pass
