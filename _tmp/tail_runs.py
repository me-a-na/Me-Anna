import json
from pathlib import Path

ws = Path(r"C:\OpenClaw Brain FastLane\workspace")
rows = []
for f in sorted((ws / "brain" / "_state" / "runs").glob("*.jsonl"), key=lambda p: p.stat().st_mtime):
    for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        rows.append(r)

for r in rows[-30:]:
    print(r.get("at"), "|", (r.get("promptPreview") or "")[:120], "|", r.get("session"))
