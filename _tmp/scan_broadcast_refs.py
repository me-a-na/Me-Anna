import pathlib
import re

root = pathlib.Path(r"C:/Users/Ceausexu/AppData/Roaming/npm/node_modules/openclaw/dist")
for p in root.glob("*.js"):
    s = p.read_text(encoding="utf-8", errors="ignore")
    if "broadcast" not in s:
        continue
    hits = 0
    for m in re.finditer(r"broadcast", s, flags=re.IGNORECASE):
        i = m.start()
        snippet = s[max(0, i - 120): i + 180]
        if "extension-relay" in snippet.lower() or "canvas" in snippet.lower():
            continue
        if any(k in snippet for k in ["message-action", "CHANNEL_MESSAGE_ACTION", "broadcastToCdpClients"]):
            continue
        if "broadcast" in snippet.lower():
            print(f"FILE {p.name} @ {i}")
            print(snippet.replace("\n", " "))
            print("---")
            hits += 1
            if hits >= 20:
                break
