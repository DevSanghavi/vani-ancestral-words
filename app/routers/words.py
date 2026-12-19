"""Words CRUD + voting endpoint."""
from fastapi import APIRouter, Depends, HTTPException, Query

from app.config import SCRIPTS
from app.database import db
from app.schemas import WordCreate, VoteIn
from app.security import current_uid, require_user
from app.serializers import word_payload

router = APIRouter(prefix="/api/words", tags=["words"])


@router.get("", response_model=list[dict])
def list_words(
    uid: int | None = Depends(current_uid),
    q: str = Query("", max_length=60),
    language: str = Query("", max_length=60),
    region: str = Query("", max_length=80),
    script: str = Query("", max_length=30),
    sort: str = Query("new", pattern="^(new|old|top|az)$"),
    limit: int = Query(30, ge=1, le=60),
    offset: int = Query(0, ge=0),
):
    conds, params = [], []
    if q:
        conds.append("(w.native_word LIKE ? OR w.transliteration LIKE ? OR w.meaning_english LIKE ? "
                     "OR w.meaning_native LIKE ? OR w.tags LIKE ?)")
        params += [f"%{q}%"] * 5
    if language:
        conds.append("w.language = ?"); params.append(language)
    if region:
        conds.append("w.region = ?"); params.append(region)
    if script and script in SCRIPTS:
        conds.append("w.script = ?"); params.append(script)

    sql = "SELECT w.*, (SELECT COALESCE(SUM(value),0) FROM votes v WHERE v.word_id=w.id) AS heat FROM words w"
    if conds:
        sql += " WHERE w.removed = 0 AND " + " AND ".join(conds)
    else:
        sql += " WHERE w.removed = 0"

    order = {"top": "ORDER BY heat DESC, w.created_at DESC",
             "old": "ORDER BY w.created_at ASC",
             "az":  "ORDER BY w.native_word COLLATE NOCASE ASC",
             "new": "ORDER BY w.created_at DESC"}[sort]
    sql += f" {order} LIMIT ? OFFSET ?"
    params += [limit, offset]

    with db() as con:
        rows = con.execute(sql, params).fetchall()
        return [word_payload(con, r, uid) for r in rows]


@router.get("/{word_id}", response_model=dict)
def get_word(word_id: int, uid: int | None = Depends(current_uid)):
    with db() as con:
        row = con.execute(
            "SELECT w.*, (SELECT COALESCE(SUM(value),0) FROM votes v WHERE v.word_id=w.id) AS heat "
            "FROM words w WHERE w.id=? AND w.removed=0", (word_id,)
        ).fetchone()
        if not row:
            raise HTTPException(404, "Word not found.")
        return word_payload(con, row, uid)


@router.post("", response_model=dict)
def create_word(payload: WordCreate, uid: int = Depends(require_user)):
    script = payload.script if payload.script in SCRIPTS else "latin"
    with db() as con:
        cur = con.execute(
            "INSERT INTO words (user_id, native_word, script, transliteration, meaning_native,"
            " meaning_english, origin_note, usage_context, language, region, tags)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (uid, payload.native_word.strip(), script, payload.transliteration.strip(),
             payload.meaning_native.strip(), payload.meaning_english.strip(),
             payload.origin_note.strip(), payload.usage_context.strip(),
             payload.language.strip(), payload.region.strip(), payload.tags.strip()),
        )
        wid = cur.lastrowid
    return {"id": wid}


@router.delete("/{word_id}")
def delete_word(word_id: int, uid: int = Depends(require_user)):
    with db() as con:
        row = con.execute("SELECT user_id FROM words WHERE id = ?", (word_id,)).fetchone()
        if not row or row["user_id"] != uid:
            raise HTTPException(403, "You can only remove your own words.")
        con.execute("UPDATE words SET removed = 1 WHERE id = ?", (word_id,))
    return {"ok": True}


@router.post("/{word_id}/vote")
def vote(word_id: int, payload: VoteIn, uid: int = Depends(require_user)):
    with db() as con:
        if not con.execute("SELECT 1 FROM words WHERE id=? AND removed=0", (word_id,)).fetchone():
            raise HTTPException(404, "Word not found.")
        existing = con.execute("SELECT value FROM votes WHERE word_id=? AND user_id=?",
                               (word_id, uid)).fetchone()
        if existing and existing["value"] == payload.value:
            con.execute("DELETE FROM votes WHERE word_id=? AND user_id=?", (word_id, uid))
        else:
            con.execute(
                "INSERT INTO votes (word_id, user_id, value) VALUES (?,?,?) "
                "ON CONFLICT(word_id, user_id) DO UPDATE SET value = excluded.value",
                (word_id, uid, payload.value),
            )
        heat = con.execute(
            "SELECT COALESCE(SUM(value),0) h FROM votes WHERE word_id=?", (word_id,)
        ).fetchone()["h"]
        con.execute("UPDATE words SET vitality = ? WHERE id = ?", (heat, word_id))
    return {"vitality": heat, "my_vote": payload.value}