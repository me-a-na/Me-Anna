import json
import pathlib
import sqlite3

db = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\_state\brain.db")
with sqlite3.connect(str(db), timeout=10) as conn:
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT state_value_json FROM body_state WHERE state_key = ? LIMIT 1;", ("body/soak_state",))
    row = cur.fetchone()

if not row:
    print({"state":"missing"})
else:
    value = json.loads(str(row["state_value_json"] or "{}"))
    print(value)
