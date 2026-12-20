import time
from typing import Optional, Dict
from fastapi import Depends, HTTPException, status, Request
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import verify_session_token, verify_csrf_token
from app.models.user import User


# In-memory sliding window rate limiter
class InMemoryRateLimiter:
    def __init__(self):
        # key -> list of timestamps
        self.records: Dict[str, list] = {}

    def is_allowed(self, key: str, max_requests: int, window_seconds: int = 60) -> bool:
        now = time.time()
        window_start = now - window_seconds
        timestamps = self.records.get(key, [])
        # Filter older timestamps
        timestamps = [t for t in timestamps if t > window_start]
        if len(timestamps) >= max_requests:
            self.records[key] = timestamps
            return False
        timestamps.append(now)
        self.records[key] = timestamps
        return True


rate_limiter = InMemoryRateLimiter()


def rate_limit(max_requests: int, window_seconds: int = 60):
    def dependency(request: Request):
        client_ip = request.client.host if request.client else "unknown"
        path = request.url.path
        key = f"{client_ip}:{path}"
        if not rate_limiter.is_allowed(key, max_requests, window_seconds):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please slow down.",
            )
        return True
    return dependency


def get_token_from_request(request: Request) -> Optional[str]:
    # 1. Check HTTP-only cookie
    token = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if token:
        return token

    # 2. Check Authorization header
    auth = request.headers.get("Authorization")
    if auth and auth.startswith("Bearer "):
        return auth[7:].strip()

    return None


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = get_token_from_request(request)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = verify_session_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account inactive or not found",
        )

    return user


def get_optional_current_user(request: Request, db: Session = Depends(get_db)) -> Optional[User]:
    token = get_token_from_request(request)
    if not token:
        return None
    payload = verify_session_token(token)
    if not payload:
        return None
    user_id = payload.get("sub")
    return db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator authorization required for this resource",
        )
    return current_user


def csrf_protect(request: Request):
    """
    Validates CSRF token for state-changing requests when authenticated via cookie.
    If using Bearer header in API clients/tests, CSRF is exempt.
    """
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return

    # If auth comes from Authorization header, exempt
    auth = request.headers.get("Authorization")
    if auth and auth.startswith("Bearer "):
        return

    # Cookie auth requires matching CSRF header
    cookie_token = request.cookies.get(settings.CSRF_COOKIE_NAME)
    header_token = request.headers.get("X-CSRF-Token")

    if not cookie_token or not header_token or cookie_token != header_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid or missing CSRF token",
        )

    if not verify_csrf_token(header_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF token expired or tampered",
        )
