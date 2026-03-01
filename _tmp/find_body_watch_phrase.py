import pathlib
needles=["Recent Runs (latest 8):","Mutation Queue: total=","Body Watch"]
root=pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
for p in root.rglob('*'):
    if not p.is_file():
        continue
    if p.suffix.lower() not in {'.py','.ps1','.md','.txt','.json','.jsonl','.ts','.js','.yaml','.yml'}:
        continue
    try:
        txt=p.read_text(encoding='utf-8',errors='ignore')
    except Exception:
        continue
    hits=[n for n in needles if n in txt]
    if hits:
        print(f"{p}\t{','.join(hits)}")
