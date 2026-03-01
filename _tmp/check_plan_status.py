import sqlite3
import pathlib

db = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\_state\brain.db")
plan_ids = (
    "post_soak_digest",
    "soak_window",
    "internal_voice_tick",
    "heartbeat_check",
    "gate_snapshot",
    "integrity_check",
)
with sqlite3.connect(str(db)) as conn:
    cur = conn.cursor()
    cur.execute(
        """
        SELECT plan_id, status, due_at, recurrence, priority
        FROM future_plans
        WHERE plan_id IN (?, ?, ?, ?, ?, ?)
        ORDER BY priority DESC;
        """,
        plan_ids,
    )
    rows = cur.fetchall()
print(rows)
