import sqlite3
import json
import uuid
from pathlib import Path
from datetime import datetime, timezone

DB = Path(__file__).resolve().parent.parent / "data" / "workflows.db"

def connect():
    DB.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB, timeout=30)
    db.row_factory = sqlite3.Row
    return db

def initialize_workflows():
    with connect() as db:
        db.execute("""
        CREATE TABLE IF NOT EXISTS workflows(
            id TEXT PRIMARY KEY,
            goal TEXT NOT NULL,
            state TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """)

def create_workflow(goal, plan):
    workflow_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    with connect() as db:
        db.execute(
            "INSERT INTO workflows VALUES (?,?,?,?,?)",
            (workflow_id, goal, json.dumps(plan), now, now)
        )

    return workflow_id

def get_workflow(workflow_id):
    with connect() as db:
        row = db.execute(
            "SELECT * FROM workflows WHERE id=?",
            (workflow_id,)
        ).fetchone()

    if not row:
        return None

    result = dict(row)
    result["state"] = json.loads(result["state"])
    return result

def list_workflows():
    with connect() as db:
        rows = db.execute(
            "SELECT id,goal,created_at,updated_at FROM workflows ORDER BY created_at DESC"
        ).fetchall()

    return [dict(row) for row in rows]
