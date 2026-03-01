import pathlib
needle = "Body Watch"
root = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
for p in root.rglob("*.md"):
    txt = p.read_text(encoding="utf-8", errors="ignore")
    if needle.lower() in txt.lower():
        for i,line in enumerate(txt.splitlines(),1):
            if needle.lower() in line.lower():
                print(f"{p}:{i}:{line}")
