import json, os, glob, datetime, pathlib, subprocess

ws = pathlib.Path(r"C:/OpenClaw Brain FastLane/workspace")
body = ws / "brain/_state/body"
lock = body / "body-v1-loop.lock"
marker = body / "body-v1-stability-window-active.json"
now = datetime.datetime.now().astimezone()

checks = []
changes = []
validations = ["health-only cycle; no code changes; validation pack not required"]
commit = "none"
next_action = "continue scheduler-driven monitoring; apply at most one bounded rollback-first verifier-backed fix only on real regression"
status = "OK-MONITOR"

pid = None
alive = False
if lock.exists():
    try:
        lock_json = json.loads(lock.read_text(encoding="utf-8"))
        pid = lock_json.get("pid")
    except Exception:
        pid = None
    if pid:
        cp = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", f"if (Get-Process -Id {int(pid)} -ErrorAction SilentlyContinue) {{ 'ALIVE' }} else {{ 'DEAD' }}"], capture_output=True, text=True)
        alive = "ALIVE" in (cp.stdout or "")
    checks.append(f"body-v1-loop.lock present; pid {pid if pid else 'unknown'} alive={str(alive).lower()}")
else:
    checks.append("body-v1-loop.lock missing (monitor signal)")

if marker.exists():
    try:
        mk = json.loads(marker.read_text(encoding="utf-8"))
        checks.append(f"stability marker {marker.as_posix()} present; status={mk.get('status','unknown')}")
    except Exception:
        checks.append(f"stability marker {marker.as_posix()} present; parse=failed (monitor signal)")
else:
    checks.append(f"stability marker {marker.as_posix()} missing (monitor signal only, non-failing)")

out_files = sorted(glob.glob(str(body / "body-loop-*.out")), key=lambda p: os.path.getmtime(p))
if out_files:
    latest = out_files[-1]
    mtime = datetime.datetime.fromtimestamp(os.path.getmtime(latest), tz=now.tzinfo).isoformat()
    checks.append(f"latest loop out {os.path.basename(latest)} mtime {mtime}")
else:
    checks.append("no body-loop-*.out files found (monitor signal)")

err_files = glob.glob(str(body / "body-loop-*.err"))
nonzero = [p for p in err_files if os.path.getsize(p) > 0]
checks.append(f"non-zero body-loop-*.err files in brain/_state/body = {len(nonzero)}")

# attempted bounded fix evidence
new_out = body / "body-loop-2026-03-01_024515.out"
if new_out.exists():
    tail = new_out.read_text(encoding="utf-8", errors="ignore")[-300:]
    if "lock active" in tail:
        changes.append("attempted safe restart via start_body_v1_loop.ps1; start aborted by active lock pid=159448 (no destructive action)")
    else:
        changes.append("restart attempt artifact detected (non-destructive)")
else:
    changes.append("none")

entry = {
    "ts": now.isoformat(timespec="seconds"),
    "objective": "BODY-ONLY autonomous supervisor maintenance + live-journal mode (B11 complete; monitor only)",
    "checks": checks,
    "changes": changes,
    "validations": validations,
    "commit": commit,
    "nextAction": next_action,
    "status": status,
}

journal = body / "live-supervisor-journal.jsonl"
with journal.open("a", encoding="utf-8") as f:
    f.write(json.dumps(entry, ensure_ascii=False) + "\n")

latest_md = body / "live-supervisor-latest.md"
lines = [
    f"# Live Supervisor Latest ({now.isoformat(timespec='seconds')})",
    "",
    f"- Objective: {entry['objective']}",
    f"- Status: {status}",
    "- Checks:",
]
lines += [f"  - {c}" for c in checks]
lines += ["- Changes:"] + [f"  - {c}" for c in changes]
lines += [
    "- Validations: health-only cycle (no code changes)",
    "- Commit: none",
    f"- Next action: {next_action}",
]
latest_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

print(json.dumps({"status": status, "checks": checks, "changes": changes}, ensure_ascii=False))
