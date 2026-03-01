import json
from pathlib import Path

ws = Path(r"C:\OpenClaw Brain FastLane\workspace")
needle = "zalouser channel runtime tool wiring. Reply only ok and use no tools."
rows = []
for f in sorted((ws / "brain" / "_state" / "runs").glob("*.jsonl"), key=lambda p: p.stat().st_mtime):
    for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        if (r.get("promptPreview") or "") == needle:
            rows.append(r)

if not rows:
    print("none")
    raise SystemExit(0)

r = rows[-1]
a = r.get("actions") or {}
rec = r.get("recall") or {}
print(
    json.dumps(
        {
            "at": r.get("at"),
            "session": r.get("session"),
            "prompt": r.get("promptPreview"),
            "continuityReadCanaryPercent": a.get("continuityReadCanaryPercent"),
            "continuityReadCanarySelected": a.get("continuityReadCanarySelected"),
            "continuityReadCanaryBucket": a.get("continuityReadCanaryBucket"),
            "continuityReadMode": a.get("continuityReadMode"),
            "structuralReadCanaryPercent": rec.get("structuralReadCanaryPercent"),
            "structuralReadCanarySelected": rec.get("structuralReadCanarySelected"),
            "structuralReadCanaryBucket": rec.get("structuralReadCanaryBucket"),
        },
        ensure_ascii=True,
        indent=2,
    )
)
