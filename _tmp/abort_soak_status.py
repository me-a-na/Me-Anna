import json
import pathlib
from datetime import datetime, timezone

path = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\_state\soak\sqlite-soak-latest.json")
raw = path.read_text(encoding="utf-8-sig")
data = json.loads(raw)
now = datetime.now(timezone.utc).astimezone().isoformat(timespec="microseconds")

data["state"] = "aborted"
data["manualAbort"] = True
data["processAlive"] = False
data["finishedAt"] = now
data["now"] = now

path.write_text(json.dumps(data, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")
print({"status":"PASS","state":data.get("state"),"finishedAt":data.get("finishedAt")})
