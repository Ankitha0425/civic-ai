"""Password hashing, JWT issue/verify, role guards, and a small in-memory rate limiter."""
import hashlib
import hmac
import os
import secrets
import time
from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from . import models
from .config import Settings, get_settings
from .db import get_db

_bearer = HTTPBearer(auto_error=False)
_dev_secret = secrets.token_urlsafe(48)
_SCRYPT = {"n": 2**14, "r": 8, "p": 1, "dklen": 32}


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **_SCRYPT)
    return f"scrypt${salt.hex()}${digest.hex()}"


_FAKE_HASH = hash_password("not-a-real-password")

def create_password_reset_token() -> tuple[str, str]:
    """Return the raw reset token and its SHA-256 hash."""
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    return token, token_hash


def hash_reset_token(token: str) -> str:
    """Hash a reset token before looking it up in the database."""
    return hashlib.sha256(token.encode()).hexdigest()



def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, salt_hex, digest_hex = stored.split("$")
        if scheme != "scrypt":
            return False
        digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt_hex), **_SCRYPT)
        return hmac.compare_digest(digest, bytes.fromhex(digest_hex))
    except (ValueError, TypeError):
        return False


def _secret(settings: Settings) -> str:
    return settings.jwt_secret or _dev_secret


def create_token(user: models.User, settings: Settings) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "iat": now,
        "exp": now + timedelta(hours=settings.jwt_hours),
    }
    return jwt.encode(payload, _secret(settings), algorithm="HS256")


def current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> models.User:
    if creds is None:
        raise HTTPException(401, "login required", headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(creds.credentials, _secret(settings), algorithms=["HS256"])
        uid = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(401, "invalid or expired session", headers={"WWW-Authenticate": "Bearer"}) from None
    user = db.get(models.User, uid)
    # Role and active flag come from the DB every request, never from the token alone.
    if user is None or not user.is_active:
        raise HTTPException(401, "account not available")
    return user


def require_citizen(user: models.User = Depends(current_user)) -> models.User:
    if user.role != "citizen":
        raise HTTPException(403, "citizen account required")
    return user


def require_officer(user: models.User = Depends(current_user)) -> models.User:
    if user.role not in ("officer", "commissioner"):
        raise HTTPException(403, "officer account required")
    return user


def require_commissioner(user: models.User = Depends(current_user)) -> models.User:
    if user.role != "commissioner":
        raise HTTPException(403, "commissioner account required")
    return user


_hits: dict[str, deque] = defaultdict(deque)


def client_ip(request: Request, trust_proxy: bool) -> str:
    """Real client address. Behind a proxy the TCP peer is the proxy, so every user would share one rate-limit bucket.
    Only trust X-Forwarded-For when the app is deployed behind a proxy you control (TRUST_PROXY=true): a client can forge it
    otherwise. We take the LAST hop the proxy appended, which a client cannot control."""
    if trust_proxy:
        fwd = request.headers.get("x-forwarded-for", "")
        parts = [x.strip() for x in fwd.split(",") if x.strip()]
        if parts:
            return parts[-1]
    return request.client.host if request.client else "unknown"


def rate_limit(request: Request, settings: Settings = Depends(get_settings)) -> None:
    """Per-IP sliding window. In-memory: per process only. Use Redis when running several replicas."""
    ip = client_ip(request, settings.trust_proxy)
    now = time.monotonic()
    q = _hits[ip]
    while q and now - q[0] > 60:
        q.popleft()
    if len(q) >= settings.rate_limit_per_min:
        raise HTTPException(429, "too many attempts, try again in a minute")
    q.append(now)
