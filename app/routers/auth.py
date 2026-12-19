"""Auth router — register, login, logout, me, avatar, public stats."""
import re
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app import config
from app.database import db
from app.schemas import RegisterIn, LoginIn, UpdateMe
from app.security import create_session, destroy_session, hash_password, uid_from_token, verify_password

router = APIRouter(prefix="/api", tags=["auth"])

USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{3,30}$")


@router.post("/register")
def register(p: RegisterIn):
    if not USERNAME_RE.match(p.username):
        raise HTTPException(400, "Username: 3–30 chars, letters/numbers/._- only. No real names, ever.")
    kind = p.kind if p.kind in ("member", "elder", "institution", "researcher") else "member"
    with db() as con:
        if con.execute("SELECT 1 FROM users WHERE username = ?", (p.username,)).fetchone():
            raise HTTPException(409, "That username is already taken.")
        salt, digest = hash_password(p.password)
        cur = con.execute(
            "INSERT INTO users (username, password_hash, salt, display_name, bio, kind) "
            "VALUES (?,?,?,?,?,?)",
            (p.username, digest, salt, (p.display_name or "").strip() or None,
             (p.bio or "").strip(), kind),
        )
    token = create_session(cur.lastrowid)
    return {"access_token": token, "token_type": "bearer", "user_id": cur.lastrowid}


@router.post("/login")
def login(p: LoginIn):
    with db() as con:
        row = con.execute("SELECT * FROM users WHERE username = ?", (p.username,)).fetchone()
        if not row or not verify_password(p.password, row["salt"], row["password_hash"]):
            raise HTTPException(401, "Wrong username or password.")
    return {"access_token": create_session(row["id"]), "token_type": "bearer",
            "user_id": row["id"]}


@router.post("/logout")
def logout(authorization: str | None = None):
    if authorization and authorization.lower().startswith("bearer "):
        destroy_session(authorization[7:])
    return {"ok": True}


@router.get("/me")
def get_me(uid: int = Depends(lambda: None)):
    if not uid:
        return {"id": 0, "username": "", "display_name": "", "bio": "",
                "kind": "", "supporter": "", "avatar": None, "words_count": 0,
                "followers": 0, "following": 0, "is_following": False}
    with db() as con:
        row = con.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
        if not row:
            raise HTTPException(404, "User not found.")
        from app.serializers import public_user
        return public_user(con, row["id"], uid)


@router.get("/public/stats")
def public_stats():
    """The numbers grant officers and donors actually ask for."""
    with db() as con:
        words = con.execute("SELECT COUNT(*) c FROM words WHERE removed = 0").fetchone()["c"]
        langs = con.execute(
            "SELECT COUNT(DISTINCT language) c FROM words WHERE removed = 0 AND language <> ''"
        ).fetchone()["c"]
        regions = con.execute(
            "SELECT COUNT(DISTINCT region) c FROM words WHERE removed = 0 AND region <> ''"
        ).fetchone()["c"]
        elders = con.execute(
            "SELECT COUNT(*) c FROM users WHERE kind IN ('elder','institution','researcher')"
        ).fetchone()["c"]
        memories = con.execute("SELECT COUNT(*) c FROM memories").fetchone()["c"]
    return {"words": words, "languages": langs, "regions": regions,
            "contributors": elders, "memories": memories}


@router.patch("/me")
def update_me(payload: UpdateMe, uid: int = Depends(lambda: None)):
    if not uid:
        raise HTTPException(401, "Not logged in")
    with db() as con:
        con.execute(
            "UPDATE users SET display_name=?, bio=?, script=?, supporter=? WHERE id=?",
            (payload.display_name, payload.bio,
             payload.script if payload.script in config.SCRIPTS else None,
             payload.supporter if payload.supporter in config.SUPPORTER_LEVELS else None,
             uid),
        )
    return {"ok": True}


@router.post("/me/avatar")
async def avatar(file: UploadFile = File(...), uid: int = Depends(lambda: None)):
    if not uid:
        raise HTTPException(401, "Not logged in")
    ext = Path(file.filename or "").suffix.lower()
    if ext not in config.AVATAR_EXTENSIONS:
        raise HTTPException(400, "Allowed: png, jpg, jpeg, webp, gif")
    data = await file.read()
    if len(data) > config.MAX_AVATAR_BYTES:
        raise HTTPException(413, "Image is larger than 5 MB.")
    name = f"{uid}_{uuid.uuid4().hex[:8]}{ext}"
    (config.AVATARS_DIR / name).write_bytes(data)
    with db() as con:
        con.execute("UPDATE users SET avatar = ? WHERE id = ?", (name, uid))
    return {"ok": True, "avatar": f"/avatars/{name}"}