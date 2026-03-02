import json
import pathlib
import os

p = pathlib.Path(os.path.expanduser(r"~/.openclaw-fastlane/agents/main/sessions/sessions.json"))
print("exists", p.exists(), p)
if not p.exists():
    raise SystemExit(0)

data = json.loads(p.read_text(encoding="utf-8"))
print("top_type", type(data).__name__)
if isinstance(data, dict):
    print("keys", len(data))
main_key = None
if isinstance(data, dict):
    for k in data.keys():
        if k.lower() == "agent:main:main":
            main_key = k
            break
print("main_key", main_key)
if not main_key:
    raise SystemExit(0)

v = data[main_key]
print("field_count", len(v.keys()) if isinstance(v, dict) else "n/a")
if isinstance(v, dict):
    for f in [
        "lastChannel",
        "lastTo",
        "lastAccountId",
        "originatingChannel",
        "originatingTo",
        "channel",
        "to",
        "updatedAt",
        "sessionId",
        "id",
        "runCount",
    ]:
        if f in v:
            print(f, repr(v[f]))
    for f in ["routing", "lastMessageMeta", "context", "meta"]:
        if f in v:
            s = repr(v[f])
            if len(s) > 700:
                s = s[:700] + "..."
            print(f, s)
