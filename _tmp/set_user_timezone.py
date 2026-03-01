import json
import pathlib
from datetime import datetime, timezone

config_path = pathlib.Path(r"C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json")
raw = config_path.read_text(encoding="utf-8")
backup = config_path.with_name(f"openclaw.json.backup-tz-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}")
backup.write_text(raw, encoding="utf-8")

data = json.loads(raw)
agents = data.setdefault("agents", {})
defaults = agents.setdefault("defaults", {})

defaults["userTimezone"] = "Europe/Bucharest"
defaults["envelopeTimezone"] = "Europe/Bucharest"
defaults["timeFormat"] = "24"
defaults["envelopeTimestamp"] = "on"
defaults["envelopeElapsed"] = "on"

config_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print({
    "status": "PASS",
    "configPath": str(config_path),
    "backupPath": str(backup),
    "userTimezone": defaults.get("userTimezone"),
    "envelopeTimezone": defaults.get("envelopeTimezone"),
    "timeFormat": defaults.get("timeFormat"),
    "envelopeTimestamp": defaults.get("envelopeTimestamp"),
    "envelopeElapsed": defaults.get("envelopeElapsed"),
})
