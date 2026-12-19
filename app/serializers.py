"""Convert SQLite rows to JSON-friendly dicts for the VANI API."""
import datetime


def _row_to_dict(row) -> dict:
    d = dict(row)
    for k, v in d.items():
        if isinstance(v, datetime.datetime):
            d[k] = v.strftime("%Y-%m-%d %H:%M:%S")
    return d


def public_user(con, uid, viewer_id=None):
    """Return a public-facing user dict (no password/salt ever)."""
    row = con.execute(
        """SELECT u.id, u.username, u.display_name, u.bio, u.kind, u.supporter,
                  u.avatar, u.script, u.created_at,
                  (SELECT COUNT(*) FROM words w WHERE w.user_id=u.id AND w.removed=0) AS words_count,
                  (SELECT COUNT(*) FROM follows f WHERE f.followee_id=u.id) AS followers,
                  (SELECT COUNT(*) FROM follows f WHERE f.follower_id=u.id) AS following,
                  (SELECT 1 FROM follows f WHERE f.followee_id=u.id AND f.follower_id=?) AS is_following
           FROM users u WHERE u.id=?""",
        (viewer_id or 0, uid),
    ).fetchone()
    if not row:
        return None
    d = _row_to_dict(row)
    d["is_following"] = bool(d.pop("is_following"))
    return d


def word_payload(con, r, uid):
    """Return a word dict with owner, votes, likes, memories — everything the UI needs."""
    row = dict(r)
    row["heat"] = row.pop("heat", None) or con.execute(
        "SELECT COALESCE(SUM(value),0) h FROM votes v WHERE v.word_id=?",
        (row["id"],)
    ).fetchone()["h"]

    owner_row = con.execute(
        "SELECT id, username, display_name, kind, supporter, avatar FROM users WHERE id=?",
        (row["user_id"],)
    ).fetchone()
    owner_dict = dict(owner_row) if owner_row else {
        "id": 0, "username": "unknown", "display_name": "",
        "kind": None, "supporter": None, "avatar": None,
    }

    memories_count = con.execute(
        "SELECT COUNT(*) c FROM memories WHERE word_id=?", (row["id"],)
    ).fetchone()["c"]

    like_row = (
        con.execute("SELECT 1 FROM likes WHERE word_id=? AND user_id=?",
                     (row["id"], uid)).fetchone()
        if uid else None
    )
    vote_row = (
        con.execute("SELECT value FROM votes WHERE word_id=? AND user_id=?",
                     (row["id"], uid)).fetchone()
        if uid else None
    )

    return {
        "id": row["id"],
        "native_word": row["native_word"],
        "script_code": row["script"],
        "transliteration": row["transliteration"],
        "meaning_native": row["meaning_native"],
        "meaning_english": row["meaning_english"],
        "origin_note": row["origin_note"],
        "usage_context": row.get("usage_context", ""),
        "language": row.get("language", ""),
        "region": row.get("region", ""),
        "tags": row.get("tags", ""),
        "vitality": row.get("vitality", 0),
        "my_vote": vote_row["value"] if vote_row else 0,
        "liked": bool(like_row),
        "likes": con.execute(
            "SELECT COUNT(*) c FROM likes WHERE word_id=?", (row["id"],)
        ).fetchone()["c"],
        "memories": memories_count,
        "featured": bool(row.get("featured", 0)),
        "created_at": row["created_at"],
        "owner": owner_dict,
    }