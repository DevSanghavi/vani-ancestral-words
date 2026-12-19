"""Admin/moderator panel — stats, word management, export."""
from fastapi import APIRouter, Depends, HTTPException, Query

from app.config import MODERATOR_KINDS, VERIFIED_KINDS
from app.database import db
from app.security import current_uid, require_user

router = APIRouter(prefix="/api/admin", tags=["admin"])


def _is_mod(con, uid: int) -> bool:
    row = con.execute("SELECT kind FROM users WHERE id=?", (uid,)).fetchone()
    return bool(row and row["kind"] in MODERATOR_KINDS)


def _moderator(uid: int) -> None:
    with db() as con:
        if not _is_mod(con, uid):
            raise HTTPException(403, "This panel is for moderators and institutions only.")


@router.get("/stats")
def stats(uid: int = Depends(require_user)):
    with db() as con:
        _moderator(uid)
        return {
            "users": con.execute("SELECT COUNT(*) c FROM users").fetchone()["c"],
            "words": con.execute("SELECT COUNT(*) c FROM words WHERE removed=0").fetchone()["c"],
            "languages": con.execute(
                "SELECT COUNT(DISTINCT language) c FROM words WHERE removed=0 AND language<>''"
            ).fetchone()["c"],
            "regions": con.execute(
                "SELECT COUNT(DISTINCT region) c FROM words WHERE removed=0 AND region<>''"
            ).fetchone()["c"],
            "elders": con.execute(
                "SELECT COUNT(*) c FROM users WHERE kind IN ('elder','institution','researcher')"
            ).fetchone()["c"],
            "memories": con.execute("SELECT COUNT(*) c FROM memories").fetchone()["c"],
            "vitality": con.execute(
                "SELECT COALESCE(SUM(vitality),0) s FROM words WHERE removed=0").fetchone()["s"],
        }


@router.get("/words")
def moderate_words(q: str = "", uid: int = Depends(require_user),
                   limit: int = Query(40, ge=1, le=100)):
    with db() as con:
        _moderator(uid)
        params = [limit]
        sql = "SELECT * FROM words WHERE removed = 0"
        if q:
            sql += " AND (native_word LIKE ? OR meaning_english LIKE ?)"
            params = [f"%{q}%", f"%{q}%", limit]
        rows = con.execute(sql + " ORDER BY created_at DESC LIMIT ?", params).fetchall()
        return [dict(r) for r in rows]


@router.post("/words/{word_id}/feature")
def feature_word(word_id: int, featured: bool, uid: int = Depends(require_user)):
    with db() as con:
        _moderator(uid)
        if not con.execute("SELECT 1 FROM words WHERE id=?", (word_id,)).fetchone():
            raise HTTPException(404, "Word not found.")
        con.execute("UPDATE words SET featured = ? WHERE id = ?", (int(featured), word_id))
    return {"ok": True}


@router.post("/word-of-the-day")
def pin_word_of_the_day(word_id: int, uid: int = Depends(require_user)):
    import datetime
    with db() as con:
        _moderator(uid)
        if not con.execute("SELECT 1 FROM words WHERE id=? AND removed=0", (word_id,)).fetchone():
            raise HTTPException(404, "Word not found.")
        con.execute("INSERT OR REPLACE INTO word_of_the_day (day, word_id) VALUES (?,?)",
                    (datetime.date.today().isoformat(), word_id))
    return {"ok": True}


@router.post("/users/{username}/verify")
def verify_user(username: str, kind: str, note: str = "", uid: int = Depends(require_user)):
    if kind not in VERIFIED_KINDS:
        raise HTTPException(400, "kind must be one of: elder, institution, researcher")
    with db() as con:
        _moderator(uid)
        row = con.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if not row:
            raise HTTPException(404, "User not found.")
        con.execute("UPDATE users SET kind = ? WHERE id = ?", (kind, row["id"]))
    return {"ok": True}


@router.get("/export")
def export(uid: int = Depends(require_user)):
    """Everything a researcher needs — this endpoint is how VANI gets cited."""
    import json
    with db() as con:
        _moderator(uid)
        words = [dict(r) for r in con.execute(
            "SELECT * FROM words WHERE removed = 0 ORDER BY id").fetchall()]
        users = [dict(r) for r in con.execute(
            "SELECT id, username, display_name, bio, kind, supporter, created_at FROM users").fetchall()]
    return {"generated": "now", "words": words, "users": users}