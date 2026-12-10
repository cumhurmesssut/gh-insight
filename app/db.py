"""SQLite şeması ve bağlantı yardımcıları.

Şema bilgisi aynı zamanda LLM'e prompt içinde verilir (schema-aware text-to-SQL).
"""
import os
import sqlite3

from .config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS repos (
    id INTEGER PRIMARY KEY,
    full_name TEXT UNIQUE NOT NULL,
    description TEXT,
    language TEXT,
    stars INTEGER DEFAULT 0,
    forks INTEGER DEFAULT 0,
    open_issues INTEGER DEFAULT 0,
    created_at TEXT,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS issues (
    id INTEGER PRIMARY KEY,
    repo_id INTEGER NOT NULL REFERENCES repos(id),
    number INTEGER NOT NULL,
    title TEXT,
    state TEXT,           -- 'open' | 'closed'
    author TEXT,
    comments INTEGER DEFAULT 0,
    is_pull_request INTEGER DEFAULT 0,
    created_at TEXT,
    closed_at TEXT
);

CREATE TABLE IF NOT EXISTS commits (
    sha TEXT PRIMARY KEY,
    repo_id INTEGER NOT NULL REFERENCES repos(id),
    author TEXT,
    message TEXT,
    committed_at TEXT
);
"""


def get_conn() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(settings.db_path) or ".", exist_ok=True)
    conn = sqlite3.connect(settings.db_path)
    conn.row_factory = sqlite3.Row
    return conn


def get_readonly_conn() -> sqlite3.Connection:
    """Sorgu çalıştırma için salt-okunur bağlantı (ikinci savunma hattı)."""
    conn = sqlite3.connect(f"file:{settings.db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(SCHEMA)
