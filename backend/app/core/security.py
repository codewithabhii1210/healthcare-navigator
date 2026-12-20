import hmac
import hashlib
import json
import base64
import time
from typing import Optional, Dict, Any
from passlib.context import CryptContext
from app.core.config import settings

# Argon2 password hashing
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hashes a password with Argon2."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain password against the stored hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_session_token(user_id: int, role: str, expires_in: int = None) -> str:
    """Creates a signed, tamper-proof session token."""
    if expires_in is None:
        expires_in = settings.SESSION_MAX_AGE_SECONDS

    payload = {
        "sub": user_id,
        "role": role,
        "exp": int(time.time()) + expires_in,
        "iat": int(time.time()),
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    encoded_payload = base64.urlsafe_b64encode(raw).decode("utf-8").rstrip("=")

    signature = hmac.new(
        settings.SESSION_SECRET.encode("utf-8"),
        encoded_payload.encode("utf-8"),
        hashlib.sha256,
    ).digest()
    encoded_sig = base64.urlsafe_b64encode(signature).decode("utf-8").rstrip("=")

    return f"{encoded_payload}.{encoded_sig}"


def verify_session_token(token: str) -> Optional[Dict[str, Any]]:
    """Verifies session signature and expiration. Returns payload if valid, None otherwise."""
    if not token or "." not in token:
        return None

    try:
        encoded_payload, encoded_sig = token.rsplit(".", 1)

        # Verify HMAC
        expected_sig = hmac.new(
            settings.SESSION_SECRET.encode("utf-8"),
            encoded_payload.encode("utf-8"),
            hashlib.sha256,
        ).digest()

        # Re-pad base64
        padded_sig = encoded_sig + "=" * (-len(encoded_sig) % 4)
        actual_sig = base64.urlsafe_b64decode(padded_sig.encode("utf-8"))

        if not hmac.compare_digest(expected_sig, actual_sig):
            return None

        padded_payload = encoded_payload + "=" * (-len(encoded_payload) % 4)
        payload_bytes = base64.urlsafe_b64decode(padded_payload.encode("utf-8"))
        payload = json.loads(payload_bytes.decode("utf-8"))

        # Check expiration
        if payload.get("exp", 0) < time.time():
            return None

        return payload
    except Exception:
        return None


def generate_csrf_token() -> str:
    """Generates a random token with HMAC signature for double-submit protection."""
    random_bytes = base64.urlsafe_b64encode(hashlib.sha256(str(time.time()).encode() + settings.CSRF_SECRET.encode()).digest()).decode().rstrip("=")
    timestamp = str(int(time.time()))
    data = f"{random_bytes}:{timestamp}"
    sig = hmac.new(settings.CSRF_SECRET.encode("utf-8"), data.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{data}:{sig}"


def verify_csrf_token(token: str, max_age_seconds: int = 43200) -> bool:
    """Verifies that a CSRF token has not expired and has a valid HMAC."""
    if not token or token.count(":") != 2:
        return False
    try:
        random_part, timestamp_str, sig = token.split(":")
        timestamp = int(timestamp_str)
        if time.time() - timestamp > max_age_seconds:
            return False
        data = f"{random_part}:{timestamp_str}"
        expected_sig = hmac.new(settings.CSRF_SECRET.encode("utf-8"), data.encode("utf-8"), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected_sig, sig)
    except Exception:
        return False
