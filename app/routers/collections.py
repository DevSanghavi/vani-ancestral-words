"""Collections router — group words the way your family grouped them."""
from fastapi import APIRouter, Depends, HTTPException

from app.database import db
from app.security import require_user

router = APIRouter(prefix="/api/collections", tags=["collections"])


@router.get("")
def list_collections(uid: int = Depends(require_user)):
    with db() as con:
        rows = con.execute("SELECT * FROM collections WHERE user_id=? ORDER BY created_at DESC",
                           (uid,)).fetchall()
        out = []
        for c in rows:
            words = con.execute("""
                SELECT w.id, w.native_word, w.vitality FROM collection_words cw
                JOIN words w ON w.id = cw.word_id
                WHERE cw.collection_id=? ORDER BY w.created_at DESC""", (c["id"],)).fetchall()
            out.append({**dict(c), "words": [dict(w) for w in words]})
        return out


@router.post("")
def create_collection(payload: dict, uid: int = Depends(require_user)):
    name = (payload.get("name") or "").strip()
    if not name or len(name) > 60:
        raise HTTPException(400, "Collection name must be 1–60 characters.")
    with db() as con:
        cur = con.execute(
            "INSERT INTO collections (user_id, name, description) VALUES (?,?,?)",
            (uid, name, (payload.get("description") or "").strip()),
        )
    return {"id": cur.lastrowid}


@router.get("/{collection_id}")
def get_collection(collection_id: int, uid: int = Depends(require_user)):
    with db() as con:
        row = con.execute("SELECT * FROM collections WHERE id=? AND user_id=?",
                          (collection_id, uid)).fetchone()
        if not row:
            raise HTTPException(404, "Collection not found.")
        words = con.execute("""
            SELECT w.* FROM collection_words cw JOIN words w ON w.id = cw.word_id
            WHERE cw.collection_id=? ORDER BY w.created_at DESC""", (collection_id,)).fetchall()
        return {**dict(row), "words": [dict(w) for w in words]}


@router.post("/{collection_id}/words")
def add_word(collection_id: int, payload: dict, uid: int = Depends(require_user)):
    with db() as con:
        if not con.execute("SELECT 1 FROM collections WHERE id=? AND user_id=?",
                           (collection_id, uid)).fetchone():
            raise HTTPException(404, "Collection not found.")
        word = con.execute("SELECT id FROM words WHERE id=? AND removed=0",
                           (payload.get("word_id"),)).fetchone()
        if not word:
            raise HTTPException(404, "Word not found.")
        con.execute("INSERT OR IGNORE INTO collection_words (collection_id, word_id) VALUES (?,?)",
                    (collection_id, word["id"]))
    return {"ok": True}


@router.delete("/{collection_id}/words/{word_id}")
def remove_word(collection_id: int, word_id: int, uid: int = Depends(require_user)):
    with db() as con:
        con.execute("""
            DELETE FROM collection_words
            WHERE collection_id=? AND word_id=? AND ? IN
            (SELECT collection_id FROM collections WHERE user_id=?)
        """, (collection_id, word_id, uid, uid))
    return {"ok": True}


@router.delete("/{collection_id}")
def delete_collection(collection_id: int, uid: int = Depends(require_user)):
    with db() as con:
        con.execute("DELETE FROM collections WHERE id=? AND user_id=?", (collection_id, uid))
    return {"ok": True}