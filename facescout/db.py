"""SQLite storage: sources, assets (provenance), duplicates, faces (+ analyst decisions)."""
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS sources(
  id INTEGER PRIMARY KEY, case_id TEXT, url TEXT, depth INTEGER,
  status TEXT, detail TEXT, fetched_at TEXT);
CREATE TABLE IF NOT EXISTS assets(
  id INTEGER PRIMARY KEY, case_id TEXT, sha256 TEXT UNIQUE, source_url TEXT,
  page_url TEXT, filename TEXT, path TEXT, bytes INTEGER, collected_at TEXT);
CREATE TABLE IF NOT EXISTS duplicates(
  id INTEGER PRIMARY KEY, sha256 TEXT, source_url TEXT, page_url TEXT, collected_at TEXT);
CREATE TABLE IF NOT EXISTS faces(
  id INTEGER PRIMARY KEY, asset_id INTEGER, idx INTEGER,
  x1 INTEGER, y1 INTEGER, x2 INTEGER, y2 INTEGER,
  det_score REAL, embedding BLOB, similarity REAL,
  decision TEXT DEFAULT 'unresolved', note TEXT DEFAULT '',
  UNIQUE(asset_id, idx));
"""

DECISIONS = ("review", "rejected", "unresolved")


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def set_decision(db, face_id, decision, note=""):
    if decision not in DECISIONS:
        raise ValueError(f"decision must be one of {DECISIONS}")
    cur = db.execute("UPDATE faces SET decision=?, note=? WHERE id=?", (decision, note, face_id))
    db.commit()
    if cur.rowcount == 0:
        raise KeyError(f"no face with id {face_id}")
