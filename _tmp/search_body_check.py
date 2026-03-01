import pathlib
needle = "body check"
root = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
for p in root.rglob("*.md"):
    try:
        txt = p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        continue
    low = txt.lower()
    if needle in low:
        for i,line in enumerate(txt.splitlines(),1):
            if needle in line.lower():
                print(f"{p}:{i}:{line}")
