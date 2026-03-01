import sqlite3, json
p = r"C:\OpenClaw Brain FastLane\workspace\brain\_state\brain.db"
con = sqlite3.connect(p)
cur = con.cursor()
cur.execute("SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name")
rows = cur.fetchall()
out = []
for name, sql in rows:
    cur.execute(f"PRAGMA table_info({name})")
    cols = [r[1] for r in cur.fetchall()]
    out.append({"table": name, "columns": cols, "sql": sql})
print(json.dumps(out, indent=2))
con.close()
