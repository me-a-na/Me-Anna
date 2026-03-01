import sqlite3, json

db = r"C:\OpenClaw Brain FastLane\workspace\brain\_state\brain.db"
con = sqlite3.connect(db)
con.row_factory = sqlite3.Row
c = con.cursor()
soak = c.execute("select json_extract(state_value_json, '$.endedAt') as ended_at from body_state where state_key='sqlite_soak_status'").fetchone()
end = soak['ended_at'] if soak else None
row = c.execute("select run_id, plan_id, status, started_at, finished_at from plan_runs where plan_id='post_soak_digest' order by started_at desc limit 1").fetchone()
print(json.dumps({'soakEndedAt': end, 'postSoakDigest': dict(row) if row else None}, indent=2))
con.close()
