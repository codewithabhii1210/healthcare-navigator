"""MongoDB secondary-store tests (assistant chat history).

Rules under test:
* Without MONGODB_URI the chat still works and history is honestly empty.
* With a store present, turns are persisted with the session id and the
  history endpoint returns them.
* Nothing here may fabricate history: unavailable == [] with store='unavailable'.
* The real Atlas round trip runs only under `pytest -m live`.
"""
from __future__ import annotations

import pytest

from app.core.config import settings
from app.services import mongo_store


def _clear_uri(monkeypatch):
    """Simulate a deployment with no MongoDB configured."""
    monkeypatch.setattr(settings, "MONGODB_URI", "")
    mongo_store.reset_client()


def _fake_history(monkeypatch, messages):
    monkeypatch.setattr(mongo_store, "get_chat_history", lambda sid, limit=50: messages)
    monkeypatch.setattr(
        mongo_store,
        "chat_history_status",
        lambda: {"configured": True, "connected": True, "database": "test"},
    )


# ---------------------------------------------------------------------------
# Path 1: no URI configured (honest degradation)
# ---------------------------------------------------------------------------
def test_disabled_store_reports_honest_status(monkeypatch):
    _clear_uri(monkeypatch)
    status = mongo_store.chat_history_status()
    assert status["configured"] is False
    assert status["connected"] is False
    assert "not set" in status["reason"]


def test_disabled_store_returns_empty_history(monkeypatch):
    _clear_uri(monkeypatch)
    assert mongo_store.get_chat_history("any-session") == []
    assert mongo_store.save_chat_turn("s", "hi", "hello") is False


def test_chat_works_without_store_and_history_is_honest(client, monkeypatch):
    _clear_uri(monkeypatch)
    # 1. chat still answers
    resp = client.post(
        "/api/v1/assistant/chat",
        json={"message": "घुटने में दर्द है", "language": "hi", "session_id": "s1"},
    )
    assert resp.status_code == 200
    assert resp.json()["reply"]
    # 2. history is honestly empty, not invented
    h = client.get("/api/v1/assistant/history/s1")
    assert h.status_code == 200
    body = h.json()
    assert body["messages"] == []
    assert body["store"] == "unavailable"


def test_chat_without_session_id_never_touches_store(client, monkeypatch):
    _clear_uri(monkeypatch)
    calls = []
    monkeypatch.setattr(
        mongo_store, "save_chat_turn", lambda **kw: calls.append(kw) or True
    )
    resp = client.post(
        "/api/v1/assistant/chat", json={"message": "hello", "language": "en"}
    )
    assert resp.status_code == 200
    assert calls == [], "no session id -> no store write"


# ---------------------------------------------------------------------------
# Path 2: store present (mocked round trip)
# ---------------------------------------------------------------------------
def test_chat_persists_turn_with_session_id(client, monkeypatch):
    _clear_uri(monkeypatch)  # keep the network out of it
    saved = []

    def fake_save(**kw):
        saved.append(kw)
        return True

    monkeypatch.setattr(mongo_store, "save_chat_turn", fake_save)
    resp = client.post(
        "/api/v1/assistant/chat",
        json={"message": "knee pain", "language": "en", "session_id": "abc-123"},
    )
    assert resp.status_code == 200
    assert len(saved) == 1
    turn = saved[0]
    assert turn["session_id"] == "abc-123"
    assert turn["user_message"] == "knee pain"
    assert turn["assistant_reply"] == resp.json()["reply"]
    assert turn["language"] == "en"


def test_history_endpoint_returns_stored_messages(client, monkeypatch):
    _clear_uri(monkeypatch)
    _fake_history(
        monkeypatch,
        [
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "namaste"},
        ],
    )
    resp = client.get("/api/v1/assistant/history/abc-123")
    assert resp.status_code == 200
    body = resp.json()
    assert body["session_id"] == "abc-123"
    assert body["store"] == "mongodb"
    assert [m["role"] for m in body["messages"]] == ["user", "assistant"]
    assert body["messages"][1]["content"] == "namaste"


def test_history_rejects_oversized_session_id(client, monkeypatch):
    _clear_uri(monkeypatch)
    resp = client.get("/api/v1/assistant/history/" + "x" * 65)
    assert resp.status_code == 422


def test_chat_rejects_oversized_session_id(client, monkeypatch):
    _clear_uri(monkeypatch)
    resp = client.post(
        "/api/v1/assistant/chat",
        json={"message": "hi", "language": "en", "session_id": "x" * 65},
    )
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Path 3: real Atlas — opt-in only (`pytest -m live`)
# ---------------------------------------------------------------------------
@pytest.mark.live
def test_live_atlas_round_trip():
    """Write one turn to the real Atlas cluster and read it back."""
    import uuid

    if not mongo_store.mongo_enabled():
        import pytest as _pytest

        _pytest.skip("MONGODB_URI not configured")
    sid = f"live-test-{uuid.uuid4()}"
    ok = mongo_store.save_chat_turn(
        session_id=sid,
        user_message="live-test-user-message",
        assistant_reply="live-test-assistant-reply",
        language="en",
        intent="test",
    )
    assert ok is True, "Atlas write failed"
    msgs = mongo_store.get_chat_history(sid)
    assert len(msgs) == 2
    assert msgs[0]["content"] == "live-test-user-message"
    assert msgs[1]["content"] == "live-test-assistant-reply"
    status = mongo_store.chat_history_status()
    assert status["connected"] is True

    # cleanup: remove the probe document
    coll = mongo_store._collection()
    coll.delete_one({"session_id": sid})
    assert mongo_store.get_chat_history(sid) == []
