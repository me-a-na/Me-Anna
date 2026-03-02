import json
from pathlib import Path

run_dir = Path(r"C:\OpenClaw Brain FastLane\workspace\brain\_state\runs")
target_keys = {
    "agent:main:cron:eb17d2bf-290d-4ddb-8e31-a5a39726e419",
    "agent:main:cron:326ea4c2-c2b1-4439-8e8f-c2976b2ed2eb",
}
rows = []
for p in sorted(run_dir.glob("*.jsonl"), key=lambda x: x.stat().st_mtime):
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except Exception:
            continue
        if str(r.get("sessionKey") or "") not in target_keys:
            continue
        actions = r.get("actions") if isinstance(r.get("actions"), dict) else {}
        mode = str(actions.get("continuityReadMode") or "")
        if mode != "json_fallback":
            continue
        rows.append({"at": r.get("at"), "sessionKey": r.get("sessionKey"), "promptPreview": r.get("promptPreview"), "actions": actions})

print(f"rows={len(rows)}")
for row in rows[-8:]:
    a = row["actions"]
    out = {
        "at": row["at"],
        "sessionKey": row["sessionKey"],
        "promptPreview": row["promptPreview"],
        "fallbackReason": a.get("continuityReadFallbackReason"),
        "overlap": a.get("continuitySqliteShadowOverlap"),
        "runCountDrift": a.get("continuitySqliteShadowRunCountDrift"),
        "missingCriticalCount": a.get("continuitySqliteShadowMissingCriticalCount"),
        "missingCritical": a.get("continuitySqliteShadowMissingCritical"),
        "jsonLineCount": a.get("continuitySqliteShadowJsonLineCount"),
        "sqliteLineCount": a.get("continuitySqliteShadowSqliteLineCount"),
        "mirrorJsonWrites": a.get("sqliteStateMirrorJsonWrites"),
    }
    print(json.dumps(out, ensure_ascii=True))
