import pathlib
import sqlite3
from datetime import datetime, timezone

db = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\_state\brain.db")
now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
with sqlite3.connect(str(db), timeout=10) as conn:
    cur = conn.cursor()
    cur.execute("UPDATE future_plans SET status='paused', updated_at=? WHERE plan_id='soak_window';", (now_iso,))
    conn.commit()
print({"status":"PASS","updatedAt":now_iso})
