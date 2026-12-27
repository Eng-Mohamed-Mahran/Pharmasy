"""JWT auth, password hashing and role dependencies."""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from . import core

bearer = HTTPBearer(auto_error=False)
ITERATIONS = 120_000


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, iters, salt, digest = stored.split("$")
    except ValueError:
        return False
    if algo != "pbkdf2_sha256":
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iters))
    return hmac.compare_digest(dk.hex(), digest)


def create_token(user: core.User) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "role": user.role,
        "pharmacy_id": user.pharmacy_id,
        "warehouse_id": user.warehouse_id,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=core.JWT_TTL_HOURS)).timestamp()),
    }
    return jwt.encode(payload, core.JWT_SECRET, algorithm=core.JWT_ALG)


def decode_token(token: str) -> dict:
    return jwt.decode(token, core.JWT_SECRET, algorithms=[core.JWT_ALG])


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer),
                 db: Session = Depends(core.get_db)) -> core.User:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing bearer token")
    try:
        payload = decode_token(creds.credentials)
    except jwt.PyJWTError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, f"invalid token: {exc}")
    user = db.get(core.User, int(payload["sub"]))
    if not user or not user.active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "user not found or inactive")
    return user


def require(*roles: str):
    def dep(user: core.User = Depends(current_user)) -> core.User:
        if roles and user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "forbidden for role %s" % user.role)
        return user
    return dep


def user_from_ws_token(token: str, db: Session) -> core.User | None:
    try:
        payload = decode_token(token)
    except jwt.PyJWTError:
        return None
    return db.get(core.User, int(payload["sub"]))
