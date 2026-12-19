"""SQLite database setup and connection helpers.

VANI uses a single SQLite file so it runs with zero external dependencies —
no PostgreSQL, no MySQL, nocloud hosting required.
"""
import sqlite3
import threading
from contextlib import contextmanager

from app import config

_local = threading.local()


def get_connection() -> sqlite3.Connection:
    """Return a thread-local SQLite connection (row-access by column name)."""
    if not hasattr(_local, "con"):
        _local.con = sqlite3.connect(str(config.DB_PATH))
        _local.con.row_factory = sqlite3.Row
        _local.con.execute("PRAGMA journal_mode=WAL")
        _local.con.execute("PRAGMA foreign_keys=ON")
    return _local.con


@contextmanager
def db():
    """Yield a connection and auto-commit / rollback."""
    con = get_connection()
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    username    TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    salt        TEXT NOT NULL,
    display_name TEXT,
    bio         TEXT DEFAULT '',
    kind        TEXT DEFAULT 'member',     -- member | elder | institution | researcher | moderator
    supporter   TEXT DEFAULT '',           -- friend | sustainer | patron
    script      TEXT DEFAULT 'latin',
    avatar      TEXT,                      -- filename inside data/avatars/
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS words (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL references users(id),
    native_word     TEXT NOT NULL,
    script          TEXT DEFAULT 'latin',   -- writing system code from config.SCRIPTS
    transliteration TEXT NOT NULL,
    meaning_native  TEXT DEFAULT '',
    meaning_english TEXT NOT NULL,
    origin_note     TEXT DEFAULT '',
    usage_context   TEXT DEFAULT '',
    native_script   TEXT DEFAULT '',        -- word written in its own script
    language        TEXT DEFAULT '',
    region          TEXT DEFAULT '',
    tags            TEXT DEFAULT '',
    vitality        INTEGER DEFAULT 0,
    featured        INTEGER DEFAULT 0,
    removed         INTEGER DEFAULT 0,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS votes (
    word_id   INTEGER NOT NULL references words(id),
    user_id   INTEGER NOT NULL references users(id),
    value     INTEGER NOT NULL,             -- -1 | 1
    PRIMARY KEY (word_id, user_id)
);

CREATE TABLE IF NOT EXISTS likes (
    word_id   INTEGER NOT NULL references words(id),
    user_id   INTEGER NOT NULL references users(id),
    PRIMARY KEY (word_id, user_id)
);

CREATE TABLE IF NOT EXISTS follows (
    follower_id INTEGER NOT NULL references users(id),
    followee_id INTEGER NOT NULL references users(id),
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (follower_id, followee_id)
);

CREATE TABLE IF NOT EXISTS memories (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    word_id    INTEGER NOT NULL references words(id),
    user_id    INTEGER NOT NULL references users(id),
    text       TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS collections (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL references users(id),
    name        TEXT NOT NULL,
    description TEXT DEFAULT '',
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS collection_words (
    collection_id INTEGER NOT NULL references collections(id),
    word_id       INTEGER NOT NULL references words(id),
    PRIMARY KEY (collection_id, word_id)
);

CREATE TABLE IF NOT EXISTS sessions (
    token      TEXT PRIMARY KEY,
    user_id    INTEGER NOT NULL references users(id),
    expires_at DATETIME NOT NULL
);

CREATE TABLE IF NOT EXISTS word_of_the_day (
    day     TEXT PRIMARY KEY,
    word_id INTEGER NOT NULL references words(id)
);

CREATE INDEX IF NOT EXISTS idx_words_user ON words(user_id);
CREATE INDEX IF NOT EXISTS idx_words_lang ON words(language);
CREATE INDEX IF NOT EXISTS idx_words_region ON words(region);
CREATE INDEX IF NOT EXISTS idx_words_created ON words(created_at);
CREATE INDEX IF NOT EXISTS idx_follows_followee ON follows(followee_id);
CREATE INDEX IF NOT EXISTS idx_follows_follower ON follows(follower_id);
CREATE INDEX IF NOT EXISTS idx_votes_word ON votes(word_id);
CREATE INDEX IF NOT EXISTS idx_likes_word ON likes(word_id);
CREATE INDEX IF NOT EXISTS idx_memories_word ON memories(word_id);
"""


def init_db():
    """Create tables and indexes if they don't exist."""
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    config.AVATARS_DIR.mkdir(parents=True, exist_ok=True)
    with db() as con:
        con.executescript(SCHEMA)