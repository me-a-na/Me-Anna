import json, os, glob, datetime, pathlib, re

ws = pathlib.Path(r"C:/OpenClaw Brain FastLane/workspace")
body = ws / "brain/_state/body"
loops = body / "loops"
lock = body / "body-v1-loop.lock"
marker = body / "body-v1-stability-window-active.json"
now = datetime.datetime.now().astimezone()

checks = []
status = "OK-MONITOR"
changes = ["none"]
validations = ["health-only cycle; no code changes; validation pack not required"]
commit = "none"
next_action = "continue scheduler-driven monitoring; apply at most one bounded rollback-first verifier-backed fix only on real regression"

pid = None
alive = False
if lock.exists():
    t = lock.read_text(encoding="utf-8", errors="ignore")
    m = re.search(r"pid\D+(\d+)", t, re.I)
    if m:
        pid = int(m.group(1))
    elif t.strip().isdigit():
        pid = int(t.strip())
    if pid:
        try:
            os.kill(pid, 0)
            alive = True
        except Exception:
            alive = False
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

out_files = sorted(glob.glob(str(loops / "*.out")), key=lambda p: os.path.getmtime(p)) if loops.exists() else []
if out_files:
    latest = out_files[-1]
    mtime = datetime.datetime.fromtimestamp(os.path.getmtime(latest), tz=now.tzinfo).isoformat()
    checks.append(f"latest loop out {os.path.basename(latest)} mtime {mtime}")
else:
    checks.append("no loop .out files found (monitor signal)")

err_files = glob.glob(str(loops / "*.err")) if loops.exists() else []
nonzero = [p for p in err_files if os.path.getsize(p) > 0]
checks.append(f"non-zero *.err files in brain/_state/body/loops = {len(nonzero)}")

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
journal.parent.mkdir(parents=True, exist_ok=True)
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
lines += [
    "- Changes: none",
    "- Validations: health-only cycle (no code changes)",
    "- Commit: none",
    f"- Next action: {next_action}",
]
latest_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

print(json.dumps({
    "status": status,
    "journal": str(journal),
    "latest": str(latest_md),
    "checks": checks,
}, ensure_ascii=False))
