"""MongoDB Atlas — SECONDARY store for assistant chat history.

Design rules:
- Primary application data stays in SQLAlchemy (SQLite/PostgreSQL). This
  module only persists chat transcripts, so a MongoDB outage can never take
  the app down: every call degrades to an honest no-op / empty result.
- No fabrication: when MONGODB_URI is unset or the cluster is unreachable,
  history is simply unavailable — we never invent messages.
- Connection is lazy and cached; timeouts are short so a request that uses
  this store never hangs on the network.
"""
from __future__ import annotations

import logging
import threading
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.config import settings

logger = logging.getLogger(__name__)

# Short timeouts: chat history must never stall a reply.
_CONNECT_TIMEOUT_MS = 5000
_SERVER_SELECTION_TIMEOUT_MS = 5000

_client = None
_client_lock = threading.Lock()
_client_searched = False

# Collection names
CHAT_COLLECTION = "chat_sessions"


def mongo_enabled() -> bool:
    """True when a MongoDB URI is configured."""
    return bool(settings.MONGODB_URI.strip())


def get_client():
    """Return the cached MongoClient, or None when disabled/unreachable."""
    global _client, _client_searched
    if not mongo_enabled():
        return None
    with _client_lock:
        if _client is not None:
            return _client
        if _client_searched:
            return None
        _client_searched = True
        try:
            from pymongo import MongoClient

            _client = MongoClient(
                settings.MONGODB_URI,
                connectTimeoutMS=_CONNECT_TIMEOUT_MS,
                serverSelectionTimeoutMS=_SERVER_SELECTION_TIMEOUT_MS,
            )
            # Force a round trip now so failures surface here, not mid-request.
            _client.admin.command("ping")
            logger.info("MongoDB secondary store connected (chat history)")
            return _client
        except Exception as exc:  # noqa: BLE001 — any driver/network error
            logger.warning("MongoDB unavailable, chat history disabled: %s", exc)
            _client = None
            return None


def reset_client() -> None:
    """Drop the cached connection (tests / after config change)."""
    global _client, _client_searched
    with _client_lock:
        if _client is not None:
            try:
                _client.close()
            except Exception:  # noqa: BLE001
                pass
        _client = None
        _client_searched = False


def _collection():
    client = get_client()
    if client is None:
        return None
    try:
        return client[settings.MONGODB_DB][CHAT_COLLECTION]
    except Exception as exc:  # noqa: BLE001
        logger.warning("MongoDB collection unavailable: %s", exc)
        return None


def save_chat_turn(
    session_id: str,
    user_message: str,
    assistant_reply: str,
    language: str = "en",
    intent: Optional[str] = None,
) -> bool:
    """Append one user/assistant turn to the session history.

    Returns True when persisted, False when history is unavailable.
    Never raises — chat must work without the secondary store.
    """
    if not session_id or not mongo_enabled():
        return False
    coll = _collection()
    if coll is None:
        return False
    try:
        now = datetime.now(timezone.utc)
        coll.update_one(
            {"session_id": session_id},
            {
                "$set": {"updated_at": now},
                "$setOnInsert": {"created_at": now, "language": language},
                "$push": {
                    "messages": {
                        "$each": [
                            {
                                "role": "user",
                                "content": user_message,
                                "at": now,
                            },
                            {
                                "role": "assistant",
                                "content": assistant_reply,
                                "at": now,
                                "intent": intent,
                            },
                        ]
                    }
                },
            },
            upsert=True,
        )
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning("MongoDB chat save failed (history skipped): %s", exc)
        return False


def get_chat_history(session_id: str, limit: int = 50) -> List[Dict[str, Any]]:
    """Return the stored messages for a session (newest last).

    Returns [] when history is unavailable — honest empty, never fabricated.
    """
    if not session_id or not mongo_enabled():
        return []
    coll = _collection()
    if coll is None:
        return []
    try:
        doc = coll.find_one({"session_id": session_id})
        if not doc:
            return []
        messages = doc.get("messages", [])
        return messages[-limit:]
    except Exception as exc:  # noqa: BLE001
        logger.warning("MongoDB chat read failed: %s", exc)
        return []


def chat_history_status() -> Dict[str, Any]:
    """Honest status for health/diagnostics endpoints."""
    if not mongo_enabled():
        return {"configured": False, "connected": False, "reason": "MONGODB_URI not set"}
    client = get_client()
    if client is None:
        return {"configured": True, "connected": False, "reason": "unreachable"}
    return {"configured": True, "connected": True, "database": settings.MONGODB_DB}
