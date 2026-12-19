"""Social router — follow/unfollow, user profile, user words, like, memories."""
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import db
from app.serializers import public_user, word_payload
from app.security import current_uid, require_user

router = APIRouter(prefix="/api", tags=["social"])


# ------------------------------------------------------------------ follow
@router.post("/users/{username}/follow")
def follow(username: str, uid: int = Depends(require_user)):
    with db() as con:
        target = con.execute("SELECT id FROM users WHERE username = ?",
                             (username,)).fetchone()
        if not target:
            raise HTTPException(404, "User not found.")
        if target["id"] == uid:
            raise HTTPException(400, "You cannot follow yourself.")
        con.execute(
            "INSERT OR IGNORE INTO follows (follower_id, followee_id) VALUES (?,?)",
            (uid, target["id"]),
        )
    return {"ok": True, "following": True}


@router.post("/users/{username}/unfollow")
def unfollow(username: str, uid: int = Depends(require_user)):
    with db() as con:
        target = con.execute("SELECT id FROM users WHERE username = ?",
                             (username,)).fetchone()
        if not target:
            raise HTTPException(404, "User not found.")
        con.execute(
            "DELETE FROM follows WHERE follower_id=? AND followee_id=?",
            (uid, target["id"]),
        )
    return {"ok": True, "following": False}


# ------------------------------------------------------------------ profile
@router.get("/users/{username}")
def get_user(username: str, uid: int = Depends(current_uid)):
    with db() as con:
        row = con.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if not row:
            raise HTTPException(404, "User not found.")
        return public_user(con, row["id"], uid)


@router.get("/users/{username}/words")
def user_words(username: str, uid: int = Depends(current_uid),
               limit: int = Query(30, ge=1, le=60),
               offset: int = Query(0, ge=0)):
    with db() as con:
        u = con.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if not u:
            raise HTTPException(404, "User not found.")
        rows = con.execute(
            """SELECT w.*,
                      (SELECT COALESCE(SUM(value),0) FROM votes v WHERE v.word_id=w.id) AS heat
               FROM words w
               WHERE w.user_id=? AND w.removed=0
               ORDER BY w.created_at DESC LIMIT ? OFFSET ?""",
            (u["id"], limit, offset),
        ).fetchall()
        return [word_payload(con, r, uid) for r in rows]


# ------------------------------------------------------------------- like
@router.post("/words/{word_id}/like")
def like(word_id: int, uid: int = Depends(require_user)):
    with db() as con:
        if not con.execute("SELECT 1 FROM words WHERE id=? AND removed=0", (word_id,)).fetchone():
            raise HTTPException(404, "Word not found.")
        existing = con.execute("SELECT 1 FROM likes WHERE word_id=? AND user_id=?",
                               (word_id, uid)).fetchone()
        if existing:
            con.execute("DELETE FROM likes WHERE word_id=? AND user_id=?", (word_id, uid))
            liked = False
        else:
            con.execute("INSERT OR IGNORE INTO likes (word_id, user_id) VALUES (?,?)",
                        (word_id, uid))
            liked = True
        count = con.execute("SELECT COUNT(*) c FROM likes WHERE word_id=?",
                            (word_id,)).fetchone()["c"]
    return {"likes": count, "liked": liked}


# ---------------------------------------------------------------- memories
@router.post("/memories")
def add_memory(payload: dict, uid: int = Depends(require_user)):
    text = (payload.get("text") or "").strip()
    if not text or len(text) > 600:
        raise HTTPException(400, "Memory must be 1–600 characters.")
    with db() as con:
        if not con.execute("SELECT 1 FROM words WHERE id=? AND removed=0",
                           (payload.get("word_id"),)).fetchone():
            raise HTTPException(404, "Word not found.")
        con.execute("INSERT INTO memories (word_id, user_id, text) VALUES (?,?,?)",
                    (payload["word_id"], uid, text))
    return {"ok": True}


@router.get("/words/{word_id}/memories")
def memories(word_id: int):
    with db() as con:
        rows = con.execute(
            """SELECT m.id, m.text, m.created_at, u.username
               FROM memories m JOIN users u ON u.id = m.user_id
               WHERE m.word_id = ? ORDER BY m.created_at DESC""",
            (word_id,),
        ).fetchall()
        return [{"id": r["id"], "text": r["text"], "username": r["username"],
                 "created_at": r["created_at"]} for r in rows]


@router.delete("/memories/{memory_id}")
def delete_memory(memory_id: int, uid: int = Depends(require_user)):
    with db() as con:
        row = con.execute("SELECT user_id FROM memories WHERE id=?", (memory_id,)).fetchone()
        if not row or row["user_id"] != uid:
            raise HTTPException(403, "Only the person who wrote this memory can remove it.")
        con.execute("DELETE FROM memories WHERE id=?", (memory_id,))
    return {"ok": True}