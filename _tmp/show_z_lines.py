import pathlib

paths = [
    pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py"),
    pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_hardening_report.py"),
]
needles = ["def to_iso", "timezone.utc", "replace(\"+00:00\", \"Z\")", "print(json.dumps(payload", "startedAt", "finishedAt"]

for p in paths:
    print(f"\n== {p} ==")
    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
    for i, line in enumerate(lines, 1):
        if any(n in line for n in needles):
            print(f"{i}: {line}")
