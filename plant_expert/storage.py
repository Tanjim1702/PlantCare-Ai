"""Small SQLite store for completed consultation summaries."""
from __future__ import annotations
import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).resolve().parent.parent / "plantcare_history.db"

def connect():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS consultations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            mode TEXT NOT NULL,
            outcome TEXT NOT NULL,
            summary TEXT NOT NULL,
            answers_json TEXT NOT NULL,
            report_json TEXT NOT NULL
        )""")
        conn.commit()

def save_consultation(report, domain, answers, plant_name=""):
    findings = [{"key": f.key, "name": f.name, "status": f.status,
                 "evidence_for": f.evidence_for, "evidence_against": f.evidence_against,
                 "still_needed": f.still_needed, "answered_unknown": f.answered_unknown,
                 "recommendation": f.recommendation, "distinguish": f.distinguish}
                for f in report.findings]
    payload = {
        "mode": report.mode, "outcome": report.outcome, "message": report.message,
        "findings": findings,
        "fired": [{"rule_id": r.rule_id, "conclusion": r.conclusion, "step": r.step, "new_fact": r.new_fact} for r in report.fired],
        "facts": [{"name": r.name, "value": r.value, "origin": r.origin, "rule_id": r.rule_id, "order": r.order} for r in report.memory.records()],
        "questions": [{"fact": q.fact, "answer": q.answer, "rule_id": q.why.rule.id if q.why.rule else None, "goal": q.why.goal} for q in report.questions],
        "rules_considered": report.rules_considered, "user_facts_given": report.user_facts_given,
        "disclaimer": domain.disclaimer, "plant_name": plant_name
    }
    summary = report.message
    with connect() as conn:
        cur = conn.execute("INSERT INTO consultations(created_at,mode,outcome,summary,answers_json,report_json) VALUES(?,?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(timespec="seconds"), report.mode, report.outcome, summary,
             json.dumps(answers), json.dumps(payload)))
        conn.commit()
        return cur.lastrowid

def list_consultations(limit=100):
    with connect() as conn:
        return conn.execute("SELECT id,created_at,mode,outcome,summary FROM consultations ORDER BY id DESC LIMIT ?", (limit,)).fetchall()

def get_consultation(record_id):
    with connect() as conn:
        row = conn.execute("SELECT * FROM consultations WHERE id=?", (record_id,)).fetchone()
        if not row:
            return None
        return dict(row)

def delete_consultation(record_id):
    with connect() as conn:
        conn.execute("DELETE FROM consultations WHERE id=?", (record_id,))
        conn.commit()

def clear_history():
    with connect() as conn:
        conn.execute("DELETE FROM consultations")
        conn.commit()
