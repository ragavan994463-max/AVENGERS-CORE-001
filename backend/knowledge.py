import sqlite3
import re
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "data" / "knowledge.db"

def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB, timeout=30)
    db.row_factory = sqlite3.Row
    return db

def initialize_knowledge():
    with connect() as db:
        db.execute("""
        CREATE TABLE IF NOT EXISTS documents(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """)

def ingest(title, content):
    if not title.strip() or not content.strip():
        raise ValueError("Title and content are required.")

    with connect() as db:
        cursor = db.execute(
            "INSERT INTO documents(title,content) VALUES (?,?)",
            (title[:300], content[:100000])
        )
        return cursor.lastrowid

def search_knowledge(query, limit=5):
    terms = set(re.findall(r"\w+", query.lower()))

    if not terms:
        return []

    with connect() as db:
        rows = db.execute(
            "SELECT id,title,content FROM documents"
        ).fetchall()

    results = []

    for row in rows:
        words = set(re.findall(r"\w+", row["content"].lower()))
        title_words = set(re.findall(r"\w+", row["title"].lower()))
        score = len(terms & words) + 2 * len(terms & title_words)

        if score:
            results.append({
                "id": row["id"],
                "title": row["title"],
                "content": row["content"][:3000],
                "score": score
            })

    return sorted(results, key=lambda x: x["score"], reverse=True)[:limit]
