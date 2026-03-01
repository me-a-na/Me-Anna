import sqlite3

db = r"C:\OpenClaw Brain FastLane\workspace\brain\_state\brain.db"
con = sqlite3.connect(db)
cur = con.cursor()
print(cur.execute("pragma table_info(body_state)").fetchall())
print(cur.execute("select key, updated_at from body_state order by updated_at desc limit 5").fetchall())
con.close()
