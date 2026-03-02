import json
from pathlib import Path

path = Path(r"C:\OpenClaw Brain FastLane\workspace\brain\_state\error-events.jsonl")
if not path.exists():
    print("missing")
    raise SystemExit(0)

rows = []
for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
    if not line.strip():
        continue
    try:
        obj = json.loads(line)
    except Exception:
        continue
    sig = str(obj.get("signature") or "")
    if "continuity" not in sig and obj.get("type") != "continuity":
        continue
    rows.append(obj)

print(f"continuity_event_rows={len(rows)}")
for obj in rows[-30:]:
    print(json.dumps(obj, ensure_ascii=True))
