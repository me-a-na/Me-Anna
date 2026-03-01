import sqlite3

db = r"C:\OpenClaw Brain FastLane\workspace\brain\_state\brain.db"
con = sqlite3.connect(db)
cur = con.cursor()
print(cur.execute("pragma table_info(plan_runs)").fetchall())
print(cur.execute("select * from plan_runs limit 1").fetchone())
con.close()
