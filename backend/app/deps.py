from __future__ import annotations

from collections.abc import Callable

import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core import ratelimit
from app.core.security import decode_token
from app.db import get_db
from app.models import User
from app.models.user import ROLE_SUPERADMIN


def api_error(status_code: int, error: str, **extra) -> HTTPException:
    """Errors are machine-readable codes; the frontend maps them to localized text."""
    return HTTPException(status_code=status_code, detail={"error": error, **extra})


def _token_from(request: Request) -> str | None:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


def get_optional_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    token = _token_from(request)
    if not token:
        return None
    try:
        payload = decode_token(token)
    except jwt.PyJWTError:
        return None
    user = db.get(User, int(payload.get("sub", 0)))
    if user is None or not user.is_active:
        return None
    return user


def get_current_user(user: User | None = Depends(get_optional_user)) -> User:
    if user is None:
        raise api_error(status.HTTP_401_UNAUTHORIZED, "unauthorized")
    return user


def require_roles(*roles: str) -> Callable[[User], User]:
    def dep(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles and user.role != ROLE_SUPERADMIN:  # the owner passes every role check
            raise api_error(status.HTTP_403_FORBIDDEN, "forbidden")
        return user

    return dep


def enforce_rate(key: str, limit: int, window_sec: int = 60) -> None:
    h = ratelimit.hit(key, limit, window_sec)
    if not h.allowed:
        raise HTTPException(
            status_code=429,
            detail={"error": "rate_limited", "retry_after": h.retry_after},
            headers={"Retry-After": str(h.retry_after)},
        )
