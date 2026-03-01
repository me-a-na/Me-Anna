import sqlite3
from pathlib import Path

DB = Path(r"C:\OpenClaw Brain FastLane\workspace\brain\_state\brain.db")
conn = sqlite3.connect(DB)
conn.row_factory = sqlite3.Row
cur = conn.cursor()


def cols(table):
    return [r[1] for r in cur.execute(f"PRAGMA table_info({table})").fetchall()]


def first_existing(candidates, available):
    for c in candidates:
        if c in available:
            return c
    return None


def print_table_rows(title, table, preferred_cols, order_candidates, limit=12, desc=False):
    available = cols(table)
    if not available:
        print(f"\n{title}: (table missing)")
        return

    selected = [c for c in preferred_cols if c in available]
    if not selected:
        selected = available[: min(8, len(available))]

    order_col = first_existing(order_candidates, available)
    order_sql = ""
    if order_col:
        order_sql = f" ORDER BY {order_col} {'DESC' if desc else 'ASC'}"

    sql = f"SELECT {', '.join(selected)} FROM {table}{order_sql} LIMIT {limit}"
    rows = cur.execute(sql).fetchall()

    print(f"\n{title} ({table})")
    print("Columns:", ", ".join(selected))
    if not rows:
        print("(no rows)")
        return

    for r in rows:
        parts = []
        for c in selected:
            v = r[c]
            s = "" if v is None else str(v)
            if len(s) > 80:
                s = s[:77] + "..."
            parts.append(f"{c}={s}")
        print(" - " + " | ".join(parts))


print(f"DB: {DB}")
print_table_rows(
    "Active/Scheduled plans",
    "future_plans",
    preferred_cols=[
        "plan_id",
        "kind",
        "plan_kind",
        "status",
        "priority",
        "due_at",
        "not_before_at",
        "updated_at",
        "last_run_at",
    ],
    order_candidates=["due_at", "not_before_at", "updated_at"],
    limit=20,
    desc=False,
)

print_table_rows(
    "Recent plan runs",
    "plan_runs",
    preferred_cols=[
        "id",
        "plan_id",
        "kind",
        "plan_kind",
        "status",
        "result_code",
        "exit_code",
        "error",
        "run_started_at",
        "started_at",
        "created_at",
    ],
    order_candidates=["run_started_at", "started_at", "created_at", "id"],
    limit=20,
    desc=True,
)

print_table_rows(
    "Recent body_state keys",
    "body_state",
    preferred_cols=["key", "value", "updated_at"],
    order_candidates=["updated_at", "key"],
    limit=20,
    desc=True,
)

conn.close()
