"""Password hashing (PBKDF2) and database-backed session tokens.

No third-party JWT dependency: the token is just a random key in the sessions
table, which means logout and expiry are trivial and bug-free.
"""
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta

from fastapi import Depends, HTTPException, Request, status

from app import config
from app.database import db


# --------------------------------------------------------------- passwords
def hash_password(password: str, salt: str | None = None) -> tuple[str, str]:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 250_000
    )
    return salt, digest.hex()


def verify_password(password: str, salt: str, expected: str) -> bool:
    _, digest = hash_password(password, salt)
    return hmac.compare_digest(digest, expected)


# ------------------------------------------------------------------ sessions
def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    expires = datetime.now() + timedelta(days=config.SESSION_TTL_DAYS)
    with db() as con:
        con.execute(
            "INSERT INTO sessions (token, user_id, expires_at) VALUES (?,?,?)",
            (token, user_id, _iso(expires)),
        )
    return token


def destroy_session(token: str) -> None:
    with db() as con:
        con.execute("DELETE FROM sessions WHERE token = ?", (token,))


def uid_from_token(token: str | None) -> int | None:
    if not token:
        return None
    with db() as con:
        row = con.execute(
            """SELECT s.expires_at, u.id FROM sessions s
               JOIN users u ON u.id = s.user_id WHERE s.token = ?""",
            (token,),
        ).fetchone()
        if not row:
            return None
        if row["expires_at"] < _iso(datetime.now()):
            con.execute("DELETE FROM sessions WHERE token = ?", (token,))
            return None
        return int(row["id"])


async def get_current_user(request: Request) -> int:
    """Resolve the caller's user id from the Bearer token in the Authorization header."""
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not logged in")
    uid = uid_from_token(header[7:])
    if uid is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired — log in again")
    return uid


def require_user(uid: int = Depends(get_current_user)) -> int:
    """Dependency alias — returns the authenticated user id."""
    return uid


def current_uid(uid: int = Depends(get_current_user)) -> int:
    """Dependency alias — returns the authenticated user id."""
    return uid