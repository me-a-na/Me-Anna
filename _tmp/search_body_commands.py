import pathlib
root=pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\docs")
needles=["body_v1_tick_once.py","body check","body_v1_hardening_report.py","Body v1"]
for p in root.rglob("*.md"):
    txt=p.read_text(encoding='utf-8',errors='ignore')
    if any(n.lower() in txt.lower() for n in needles):
        print(f"\n== {p} ==")
        for i,line in enumerate(txt.splitlines(),1):
            l=line.lower()
            if 'body_v1_tick_once.py' in l or 'body check' in l or 'body_v1_hardening_report.py' in l:
                print(f"{i}: {line}")
