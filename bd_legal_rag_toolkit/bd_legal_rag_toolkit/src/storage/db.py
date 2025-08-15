import sqlite3
from pathlib import Path

DDL = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS documents(
  id TEXT PRIMARY KEY,
  type TEXT NOT NULL,           -- statute|gazette|judgment
  title TEXT,
  date TEXT,
  jurisdiction TEXT,
  language TEXT,
  source_url TEXT,
  sha256 TEXT
);
CREATE TABLE IF NOT EXISTS spans(
  doc_id TEXT,
  span_id TEXT,
  level TEXT,
  heading TEXT,
  text TEXT,
  page INTEGER,
  section_path TEXT,
  PRIMARY KEY (doc_id, span_id)
);
CREATE TABLE IF NOT EXISTS citations(
  from_doc_id TEXT,
  to_doc_id TEXT,
  kind TEXT,
  locator TEXT
);
CREATE TABLE IF NOT EXISTS enrichments(
  doc_id TEXT,
  key TEXT,
  value_json TEXT,
  PRIMARY KEY (doc_id, key)
);
"""

def init_db(db_path: str):
  Path(db_path).parent.mkdir(parents=True, exist_ok=True)
  con = sqlite3.connect(db_path)
  cur = con.cursor()
  cur.executescript(DDL)
  con.commit()
  return con
