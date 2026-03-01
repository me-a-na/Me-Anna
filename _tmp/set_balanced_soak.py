import json
import pathlib
import sqlite3
from datetime import datetime, timezone

workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
db_path = workspace / "brain" / "_state" / "brain.db"
now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

with sqlite3.connect(str(db_path), timeout=10) as conn:
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT payload_json FROM future_plans WHERE plan_id = ? LIMIT 1;", ("soak_window",))
    row = cur.fetchone()
    if not row:
        raise SystemExit("missing future_plans.soak_window")

    payload = json.loads(str(row["payload_json"] or "{}"))
    payload["durationHours"] = 1.5
    payload["cadenceSeconds"] = 60
    payload.setdefault("processTimeoutSeconds", 45)
    payload.setdefault("profile", "fastlane")
    payload.setdefault("openclawCmd", "openclaw.cmd")

    cur.execute(
        """
        UPDATE future_plans
        SET payload_json = ?, status = 'active', due_at = ?, cooldown_until = NULL, updated_at = ?
        WHERE plan_id = 'soak_window';
        """,
        (json.dumps(payload, ensure_ascii=True), now_iso, now_iso),
    )
    conn.commit()

print({"status": "PASS", "dueAt": now_iso, "payload": payload})
