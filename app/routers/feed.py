"""Feed, explore, search, trending, word-of-the-day, language/region listings."""
from fastapi import APIRouter, Depends, Query

from app.database import db
from app.security import current_uid, require_user
from app.serializers import public_user, word_payload

router = APIRouter(prefix="/api", tags=["feed"])


@router.get("/feed")
def feed(uid: int = Depends(current_uid),
         sort: str = Query("following", pattern="^(following|new|top|old)$"),
         region: str = Query("", max_length=80),
         limit: int = Query(25, ge=1, le=50),
         offset: int = Query(0, ge=0)):
    order = {"new": "ORDER BY w.created_at DESC",
             "old": "ORDER BY w.created_at ASC",
             "top": "ORDER BY heat DESC, w.created_at DESC",
             "following": "ORDER BY followed DESC, heat DESC, w.created_at DESC"}[sort]

    sql = f"""
        SELECT w.*,
               (SELECT COALESCE(SUM(v.value),0) FROM votes v WHERE v.word_id = w.id) AS heat,
               (SELECT 1 FROM follows f WHERE f.followee_id = w.user_id AND f.follower_id = {int(uid or 0)}) AS followed
        FROM words w
        WHERE w.removed = 0
    """
    params = []
    if region:
        sql += " AND w.region = ?"
        params.append(region)
    sql += f" {order} LIMIT ? OFFSET ?"
    params += [limit, offset]

    with db() as con:
        rows = con.execute(sql, params).fetchall()
        return [word_payload(con, r, uid) for r in rows]


@router.get("/explore")
def explore(uid: int = Depends(current_uid), q: str = Query("", max_length=60),
            language: str = Query("", max_length=60)):
    conds, params = ["w.removed = 0"], []
    if q:
        conds.append("(w.native_word LIKE ? OR w.transliteration LIKE ? OR w.meaning_english LIKE ? "
                     "OR w.tags LIKE ?)")
        params += [f"%{q}%"] * 4
    if language:
        conds.append("w.language = ?"); params.append(language)
    with db() as con:
        sql = ("SELECT * FROM words w WHERE " + " AND ".join(conds) +
               " ORDER BY w.vitality DESC, w.created_at DESC LIMIT 60")
        rows = con.execute(sql, params).fetchall()
        return [word_payload(con, r, uid) for r in rows]


@router.get("/languages")
def languages():
    with db() as con:
        rows = con.execute("""
            SELECT language, COUNT(*) c FROM words
            WHERE removed = 0 AND language <> ''
            GROUP BY language ORDER BY c DESC LIMIT 40""").fetchall()
        regions = con.execute("""
            SELECT region, COUNT(*) c FROM words
            WHERE removed = 0 AND region <> ''
            GROUP BY region ORDER BY c DESC LIMIT 40""").fetchall()
    return {"languages": [dict(r) for r in rows], "regions": [dict(r) for r in regions]}


@router.get("/suggestions")
def suggestions(uid: int = Depends(require_user), limit: int = Query(8, ge=1, le=20)):
    with db() as con:
        rows = con.execute("""
            SELECT u.* FROM users u
            WHERE u.id <> ? ORDER BY u.kind <> 'member', u.created_at DESC LIMIT ?""",
                            (uid, limit)).fetchall()
        return [public_user(con, r["id"], uid) for r in rows]


@router.get("/word-of-the-day")
def word_of_the_day(uid: int = Depends(current_uid)):
    import datetime
    today = datetime.date.today().isoformat()
    with db() as con:
        row = con.execute("SELECT word_id FROM word_of_the_day WHERE day = ?", (today,)).fetchone()
        wid = row["word_id"] if row else None
        if not wid or not con.execute("SELECT 1 FROM words WHERE id=? AND removed=0",
                                      (wid,)).fetchone():
            row = con.execute(
                "SELECT id FROM words WHERE removed=0 ORDER BY featured DESC, vitality DESC LIMIT 1"
            ).fetchone()
            wid = row["id"] if row else None
            if wid:
                con.execute("INSERT OR REPLACE INTO word_of_the_day (day, word_id) VALUES (?,?)",
                            (today, wid))
        if not wid:
            return {"ok": False}
        word = con.execute("SELECT * FROM words WHERE id=?", (wid,)).fetchone()
        return word_payload(con, word, uid)


@router.get("/trending")
def trending(limit: int = Query(15, ge=1, le=30)):
    with db() as con:
        rows = con.execute("""
            SELECT w.*, (SELECT COALESCE(SUM(value),0) FROM votes v WHERE v.word_id=w.id) AS heat
            FROM words w WHERE w.removed = 0
            ORDER BY w.vitality DESC, w.created_at DESC LIMIT ?""", (limit,)).fetchall()
        return [word_payload(con, r, None) for r in rows]