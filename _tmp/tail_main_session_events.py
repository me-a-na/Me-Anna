import json, pathlib, os

def safe(s):
    if s is None:
        return ""
    s = str(s)
    return s.encode("ascii", "backslashreplace").decode("ascii")

p = pathlib.Path(os.path.expanduser(r"~/.openclaw-fastlane/agents/main/sessions/f41a15ac-b83c-4f45-9302-3a77b04167e5.jsonl"))
print("exists", p.exists(), p)
if not p.exists():
    raise SystemExit

lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
rows = []
for ln in lines[-1200:]:
    try:
        o = json.loads(ln)
    except Exception:
        continue
    t = o.get("type")
    ts = o.get("timestamp")
    role = ""
    text = ""
    if t == "message":
        m = o.get("message") or {}
        role = m.get("role") or ""
        for part in (m.get("content") or []):
            if isinstance(part, dict) and part.get("type") == "text" and part.get("text"):
                text = part.get("text")
                break
    rows.append((ts, t, role, text))

for ts, t, role, text in rows[-220:]:
    preview = text.replace("\n", "\\n")[:220]
    print(f"{safe(ts)} | {safe(t)} | {safe(role)} | {safe(preview)}")
