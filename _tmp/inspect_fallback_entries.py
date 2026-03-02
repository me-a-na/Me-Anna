import json
from pathlib import Path

path = Path(r"C:\OpenClaw Brain FastLane\workspace\brain\_state\error-events.jsonl")
if not path.exists():
    print("missing")
    raise SystemExit(0)

target_keys = {
    "agent:main:cron:eb17d2bf-290d-4ddb-8e31-a5a39726e419",
    "agent:main:cron:326ea4c2-c2b1-4439-8e8f-c2976b2ed2eb",
}
rows = []
for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
    if not line.strip():
        continue
    try:
        obj = json.loads(line)
    except Exception:
        continue
    if not isinstance(obj, dict):
        continue
    if obj.get("type") != "continuity":
        continue
    data = obj.get("data") if isinstance(obj.get("data"), dict) else {}
    key = str(data.get("sessionKey") or "")
    reason = str(data.get("reason") or "")
    if key not in target_keys:
        continue
    if "missing_critical_lines" not in reason:
        continue
    rows.append({
        "at": obj.get("at"),
        "sessionKey": key,
        "reason": reason,
        "overlap": data.get("overlap"),
        "runCountDrift": data.get("runCountDrift"),
        "missingCriticalCount": len(list(data.get("missingCritical") or [])),
        "missingCritical": list(data.get("missingCritical") or [])[:3],
        "jsonLineCount": data.get("jsonLineCount"),
        "sqliteLineCount": data.get("sqliteLineCount"),
    })

for item in rows[-12:]:
    print(json.dumps(item, ensure_ascii=True))

print(f"count={len(rows)}")
