import json
import pathlib
import os

idx = pathlib.Path(os.path.expanduser(r"~/.openclaw-fastlane/agents/main/sessions/sessions.json"))
store = json.loads(idx.read_text(encoding="utf-8"))
entry = store.get("agent:main:main")
print("has_entry", entry is not None)
if not entry:
    raise SystemExit(0)
sid = entry.get("sessionId")
print("sessionId", sid)
path = idx.parent / f"{sid}.jsonl"
print("path", path)
print("exists", path.exists())
if not path.exists():
    raise SystemExit(0)
with path.open("r", encoding="utf-8") as f:
    for i, line in enumerate(f, start=1):
        if i <= 5:
            print(f"line{i}", line[:250].rstrip())
        else:
            break
