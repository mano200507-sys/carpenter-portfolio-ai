from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    slug TEXT UNIQUE NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('custom_furniture', 'home_interiors', 'repairs')),
    title_en TEXT NOT NULL,
    title_local TEXT,
    summary_en TEXT NOT NULL,
    summary_local TEXT,
    location_area TEXT,
    completion_label TEXT,
    cover_image_url TEXT NOT NULL,
    gallery_json TEXT NOT NULL,
    featured INTEGER NOT NULL DEFAULT 0,
    published INTEGER NOT NULL DEFAULT 1,
    sort_order INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS services (
    id TEXT PRIMARY KEY CHECK (id IN ('custom_furniture', 'home_interiors', 'repairs')),
    name_en TEXT NOT NULL,
    name_local TEXT,
    description_en TEXT NOT NULL,
    description_local TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS inquiry_logs (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL,
    language TEXT NOT NULL,
    work_category TEXT,
    handoff_ready INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
"""


def connect_db(database_path: str) -> sqlite3.Connection:
    if database_path != ":memory:":
        path = Path(database_path)
        path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(database_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    if database_path != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def init_db(database_path: str) -> None:
    conn = connect_db(database_path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()
