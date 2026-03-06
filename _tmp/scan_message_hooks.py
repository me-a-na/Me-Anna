import pathlib
import re

root = pathlib.Path(r"C:/Users/Ceausexu/AppData/Roaming/npm/node_modules/openclaw/dist")
for p in root.glob("*.js"):
    try:
        s = p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        continue
    if "message_sending" not in s and "message_sent" not in s:
        continue

    for token in ("message_sending", "message_sent"):
        for m in re.finditer(token, s):
            i = m.start()
            snippet = s[max(0, i - 160): i + 220]
            if f'runModifyingHook("{token}"' in snippet:
                continue
            if f'runVoidHook("{token}"' in snippet:
                continue
            print(f"FILE {p.name} token={token} pos={i}")
            print(snippet.replace("\n", " "))
            print("---")
