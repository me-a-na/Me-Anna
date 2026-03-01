import pathlib
root=pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
needles=["Lock: pid=","Recent Runs (latest 8):","Active Plans:","Mutation Queue: total="]
for p in root.rglob('*'):
    if not p.is_file():
        continue
    if p.suffix.lower() not in {'.py','.ps1','.md','.txt','.json','.jsonl','.ts','.js','.cmd','.bat'}:
        continue
    try:
        txt=p.read_text(encoding='utf-8',errors='ignore')
    except Exception:
        continue
    if all(n in txt for n in needles):
        print(p)
