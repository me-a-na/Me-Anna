import json
import pathlib
import sqlite3

db = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\_state\brain.db")
conn = sqlite3.connect(str(db))
conn.row_factory = sqlite3.Row
cur = conn.cursor()
cur.execute("select plan_id, status, payload_json from future_plans where plan_id = ? limit 1;", ("soak_window",))
row = cur.fetchone()
conn.close()

print(dict(row) if row else None)
if row:
    payload = json.loads(row["payload_json"] or "{}")
    print(payload)
