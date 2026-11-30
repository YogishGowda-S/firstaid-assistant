"""SQLite schema, initialisation and sample-data loading."""
import os
import sqlite3

import seed_data

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS sources (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    key           TEXT UNIQUE NOT NULL,
    title         TEXT NOT NULL,
    organization  TEXT NOT NULL,
    url           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    slug             TEXT UNIQUE NOT NULL,
    name             TEXT NOT NULL,
    icon             TEXT,
    severity         TEXT NOT NULL CHECK (severity IN ('minor','moderate','emergency')),
    summary          TEXT NOT NULL,
    immediate_action TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS category_keywords (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
    keyword     TEXT NOT NULL,
    weight      REAL NOT NULL DEFAULT 1.0
);

CREATE TABLE IF NOT EXISTS instructions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
    section     TEXT NOT NULL CHECK (section IN ('step','avoid','see_doctor','emergency')),
    variant     TEXT NOT NULL DEFAULT 'general' CHECK (variant IN ('general','infant')),
    position    INTEGER NOT NULL,
    text        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS category_sources (
    category_id INTEGER NOT NULL REFERENCES categories(id) ON DELETE CASCADE,
    source_id   INTEGER NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
    PRIMARY KEY (category_id, source_id)
);

CREATE TABLE IF NOT EXISTS emergency_rules (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    category_slug TEXT,            -- NULL = generic emergency without a guide
    pattern       TEXT NOT NULL,   -- regular expression
    reason        TEXT NOT NULL,
    level         TEXT NOT NULL DEFAULT 'emergency'
);

CREATE TABLE IF NOT EXISTS out_of_scope_rules (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    intent  TEXT NOT NULL,
    pattern TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS emergency_numbers (
    region_code TEXT PRIMARY KEY,
    region_name TEXT NOT NULL,
    general     TEXT NOT NULL,
    ambulance   TEXT NOT NULL,
    note        TEXT
);

CREATE TABLE IF NOT EXISTS faqs (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    question  TEXT NOT NULL,
    answer    TEXT NOT NULL,
    source_id INTEGER REFERENCES sources(id)
);

CREATE TABLE IF NOT EXISTS query_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    query      TEXT NOT NULL,
    status     TEXT NOT NULL,
    category   TEXT,
    emergency  INTEGER NOT NULL DEFAULT 0,
    mode       TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_instr_cat ON instructions(category_id, section, variant, position);
"""


def get_conn(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path, reset=False):
    """Create the database and load the sample knowledge base."""
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)
    if reset and os.path.exists(path):
        os.remove(path)
    conn = get_conn(path)
    conn.executescript(SCHEMA)
    if conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
        _seed(conn)
    conn.commit()
    conn.close()


def _seed(conn):
    src_ids = {}
    for key, (title, org, url) in seed_data.SOURCES.items():
        cur = conn.execute("INSERT INTO sources(key,title,organization,url) VALUES (?,?,?,?)", (key, title, org, url))
        src_ids[key] = cur.lastrowid

    cat_ids = {}
    for slug, name, icon, sev, summary, immediate, keywords, src_keys in seed_data.CATEGORIES:
        cur = conn.execute(
            "INSERT INTO categories(slug,name,icon,severity,summary,immediate_action) VALUES (?,?,?,?,?,?)",
            (slug, name, icon, sev, summary, immediate))
        cid = cat_ids[slug] = cur.lastrowid
        for kw in keywords:
            phrase, _, w = kw.partition(":")
            conn.execute("INSERT INTO category_keywords(category_id,keyword,weight) VALUES (?,?,?)",
                         (cid, phrase.strip(), float(w) if w else 1.0))
        for sk in src_keys:
            conn.execute("INSERT INTO category_sources VALUES (?,?)", (cid, src_ids[sk]))

    positions = {}
    for slug, section, variant, text in seed_data.I:
        k = (slug, section, variant)
        positions[k] = positions.get(k, 0) + 1
        conn.execute("INSERT INTO instructions(category_id,section,variant,position,text) VALUES (?,?,?,?,?)",
                     (cat_ids[slug], section, variant, positions[k], text))

    for slug, pattern, reason, level in seed_data.EMERGENCY_RULES:
        conn.execute("INSERT INTO emergency_rules(category_slug,pattern,reason,level) VALUES (?,?,?,?)",
                     (slug, pattern, reason, level))
    for intent, pattern in seed_data.OUT_OF_SCOPE_RULES:
        conn.execute("INSERT INTO out_of_scope_rules(intent,pattern) VALUES (?,?)", (intent, pattern))
    for row in seed_data.EMERGENCY_NUMBERS:
        conn.execute("INSERT INTO emergency_numbers VALUES (?,?,?,?,?)", row)
    for q, a, sk in seed_data.FAQS:
        conn.execute("INSERT INTO faqs(question,answer,source_id) VALUES (?,?,?)", (q, a, src_ids[sk]))
