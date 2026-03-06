import json
from pathlib import Path

p = Path(r"C:\OpenClaw Brain FastLane\workspace\brain\_state\session-continuity.json")
j = json.loads(p.read_text(encoding="utf-8"))
e = j.get("sessions", {}).get("agent:main:main")
if e is None:
    print("NO_ENTRY")
else:
    print(f"updatedAt={e.get('updatedAt')}")
    print(f"lastSeenAt={e.get('lastSeenAt')}")
    print(f"runCount={e.get('runCount')}")
    print("recentPromptPreviews:")
    for x in (e.get("recentPromptPreviews") or [])[:8]:
        print(f" - {x}")
    print("promptStats:")
    for s in (e.get("promptStats") or [])[:20]:
        print(f" - {s.get('lastSeenAt')} | {s.get('count')} | {s.get('value')}")
