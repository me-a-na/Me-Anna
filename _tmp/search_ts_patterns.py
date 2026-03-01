import pathlib
import re

root = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\tools")
patterns = {
    "replace+00->Z": r"replace\(\s*['\"]\+00:00['\"]\s*,\s*['\"]Z['\"]\s*\)",
    "timezone.utc": r"timezone\.utc",
    "datetime.utcnow": r"datetime\.utcnow",
    "isoformat": r"isoformat\(",
}

for p in sorted(root.rglob("*.py")):
    txt = p.read_text(encoding="utf-8", errors="ignore")
    matched = [name for name, pat in patterns.items() if re.search(pat, txt)]
    if matched:
        print(f"{p}\t{','.join(matched)}")
