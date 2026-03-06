import sqlite3
from datetime import datetime, timezone

DB = r"C:\OpenClaw Brain FastLane\workspace\brain\_state\brain.db"
SESSION_KEY = "agent:main:main"
VALUE = "Gateway restart complete. Continue continuity+mirror activation and validation."
AT = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

conn = sqlite3.connect(DB)
cur = conn.cursor()
cur.execute(
    """
    INSERT INTO continuity_stats (canonical_session_key, bucket, value, stat_count, last_seen_at)
    VALUES (?, ?, ?, ?, ?)
    ON CONFLICT(canonical_session_key, bucket, value)
    DO UPDATE SET
      stat_count = continuity_stats.stat_count + 1,
      last_seen_at = excluded.last_seen_at
    """,
    (SESSION_KEY, "prompt", VALUE, 1, AT),
)
conn.commit()
rows = cur.execute(
    """
    SELECT value, stat_count, last_seen_at
    FROM continuity_stats
    WHERE canonical_session_key = ? AND bucket = ?
    ORDER BY last_seen_at DESC, stat_count DESC
    LIMIT 6
    """,
    (SESSION_KEY, "prompt"),
).fetchall()
conn.close()
for row in rows:
    value, count, seen = row
    safe = value.encode("ascii", "backslashreplace").decode("ascii")
    print(f"{seen} | {count} | {safe}")
