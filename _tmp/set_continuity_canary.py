import json
from pathlib import Path

CONFIG_PATH = Path(r"C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json")
TARGET_PERCENT = 10

raw = CONFIG_PATH.read_text(encoding="utf-8-sig")
data = json.loads(raw)

cfg = (
    data.setdefault("plugins", {})
    .setdefault("entries", {})
    .setdefault("brain-autorecall", {})
    .setdefault("config", {})
)
cfg["continuitySqliteReadCanaryEnabled"] = True
cfg["continuitySqliteReadCanaryPercent"] = TARGET_PERCENT

CONFIG_PATH.write_text(
    json.dumps(data, indent=4, ensure_ascii=False) + "\n",
    encoding="utf-8-sig",
)

print(f"updated continuitySqliteReadCanaryPercent={TARGET_PERCENT}")
