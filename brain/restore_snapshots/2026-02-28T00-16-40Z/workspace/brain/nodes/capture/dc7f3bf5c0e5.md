---
id: capture/dc7f3bf5c0e5
title: "Fact: [Fri 2026-02-27 00:21 GMT+2] \"21:54:23 [tools] exec failed: Traceba..."
kind: Fact
status: active
scope: general
tags: [capture, fact, openclaw, brain]
created_at: 2026-02-26T22:30:49.699Z
updated_at: 2026-02-26T22:30:49.724Z
confidence: 0.6
sources: [auto]
---

# Fact: [Fri 2026-02-27 00:21 GMT+2] "21:54:23 [tools] exec failed: Traceba...

[Fri 2026-02-27 00:21 GMT+2] "21:54:23 [tools] exec failed: Traceback (most recent call last): File "<string>", line 1, in <module> import sqlite3, json; db=r'C:\\OpenClaw Brain FastLane\\workspace\\brain\\_state\\brain.db'; conn=sqlite3.connect(db); conn.row_factory=sqlite3.Row; cur=conn.cursor(); cur.execute('select run_id, plan_id, status, started_at, finished_at, summary from plan_runs order by started_at desc limit 12'); runs=[dict(r) for r in cur.fetchall()]; cur.execute('select plan_id, kind, status, due_at, priority, cooldown_until, latest_start_at, last_run_at, last_status from future_plans order by due_at asc'); plans=[dict(r) for r in cur.fetchall()]; print(json.dumps({'runs':runs,'plans':plans}, indent=2)); conn.close() ~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
