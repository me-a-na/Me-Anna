import os
import re
import json
import glob
import shutil
import sqlite3
import zipfile
import subprocess
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(r"C:\OpenClaw Brain FastLane\workspace")
DIST = Path(r"C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw\dist")
OUT = ROOT / "_tmp" / "me_anna_behavior_contract_export_2026-03-01"

if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir(parents=True, exist_ok=True)

A_DIR = OUT / "bundle_A"
B_DIR = OUT / "bundle_B"
A_FILES = A_DIR / "files"
B_FILES = B_DIR / "files"
for p in (A_DIR, B_DIR, A_FILES, B_FILES):
    p.mkdir(parents=True, exist_ok=True)

def run(cmd):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return (r.stdout or "").strip(), (r.stderr or "").strip(), r.returncode

def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")

def write_text(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")

def copy_rel(rel: str, target_root: Path):
    src = ROOT / rel
    if not src.exists():
        return None
    dst = target_root / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return dst

def list_children(path: Path, max_items=400):
    if not path.exists():
        return ["<missing>"]
    items = sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    lines = []
    for i, item in enumerate(items[:max_items]):
        suffix = "/" if item.is_dir() else ""
        lines.append(f"- {item.name}{suffix}")
    if len(items) > max_items:
        lines.append(f"- ... ({len(items) - max_items} more)")
    return lines

def extract_block(lines, start_pattern, end_pattern=None, include_end=False):
    start = None
    for i, ln in enumerate(lines):
        if re.search(start_pattern, ln):
            start = i
            break
    if start is None:
        return []
    if end_pattern is None:
        return lines[start:]
    end = None
    for j in range(start + 1, len(lines)):
        if re.search(end_pattern, lines[j]):
            end = j
            break
    if end is None:
        return lines[start:]
    return lines[start:(end + 1 if include_end else end)]

# Repo map
sha, _, _ = run(["git", "rev-parse", "HEAD"])
status, _, _ = run(["git", "status", "--porcelain=v1", "-uno"])

repo_map = []
repo_map.append("# Repo Map")
repo_map.append("")
repo_map.append(f"GeneratedAtUTC: {datetime.now(timezone.utc).isoformat()}")
repo_map.append(f"Workspace: {ROOT}")
repo_map.append("")
repo_map.append("## git rev-parse HEAD")
repo_map.append(sha or "<no output>")
repo_map.append("")
repo_map.append("## git status --porcelain=v1 -uno")
repo_map.append(status or "<clean>")
repo_map.append("")
repo_map.append("## tree: brain/tools/")
repo_map.extend(list_children(ROOT / "brain" / "tools"))
repo_map.append("")
repo_map.append("## tree: brain/prompts/")
repo_map.extend(list_children(ROOT / "brain" / "prompts"))
repo_map.append("")
repo_map.append("## tree: agents/")
repo_map.extend(list_children(ROOT / "agents"))
repo_map.append("")
repo_map.append("## tree: .codex/")
repo_map.extend(list_children(ROOT / ".codex"))
repo_map.append("")
repo_map.append("## tree: vendor/openclaw-src/src/agents/")
repo_map.extend(list_children(ROOT / "vendor" / "openclaw-src" / "src" / "agents"))
repo_map_text = "\n".join(repo_map) + "\n"
write_text(A_DIR / "repo_map.txt", repo_map_text)

# Heartbeat snippets from dist
health_path = DIST / "health-format-BFOiImc1.js"
loader_path = DIST / "loader-n6BPnYom.js"

health_lines = read_text(health_path).splitlines() if health_path.exists() else []
loader_lines = read_text(loader_path).splitlines() if loader_path.exists() else []

hb_once = extract_block(health_lines, r"async function runHeartbeatOnce\(", r"function startHeartbeatRunner\(")
hb_runner = extract_block(health_lines, r"function startHeartbeatRunner\(", r"//#endregion")
write_text(A_DIR / "heartbeat-runner-snippet.js", "\n".join(hb_once + [""] + hb_runner) + "\n")

cmd_lane = extract_block(loader_lines, r"let CommandLane", r"\);", include_end=True)
wake = extract_block(loader_lines, r"function setHeartbeatWakeHandler", r"function sanitizeToolName")
write_text(A_DIR / "heartbeat-lane-wake-snippet.js", "\n".join(cmd_lane + [""] + wake) + "\n")

# Bundle A files (full content where requested)
bundle_a_rel = [
    "HEARTBEAT.md",
    "vendor/openclaw-src/src/auto-reply/heartbeat.ts",
    "brain/tools/body_v1_tick_once.py",
    "brain/tools/start_body_v1_loop.ps1",
    "brain/tools/start_sqlite_soak.ps1",
    "brain/tools/start_sqlite_soak_4h.ps1",
    "brain/tools/run_sqlite_soak.py",
    "brain/tools/continuity_stage_gate_report.py",
    "brain/tools/phase9_promotion_readiness.py",
    "brain/tools/body_v1_hardening_report.py",
    "SOUL.md",
    "AGENTS.md",
    "USER.md",
]

copied_a = []
for rel in bundle_a_rel:
    dst = copy_rel(rel, A_FILES)
    if dst:
        copied_a.append((rel, dst))

# include snippet files and repo map into files/
for extra in ["repo_map.txt", "heartbeat-runner-snippet.js", "heartbeat-lane-wake-snippet.js"]:
    src = A_DIR / extra
    dst = A_FILES / "snippets" / extra
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)

# aggregate text with headers
agg_a = []
agg_a.append("TASK: export code surfaces needed to enforce ME-ANNA behavior contracts")
agg_a.append("")
agg_a.append("===== repo_map.txt =====")
agg_a.append(repo_map_text)
for rel, _ in copied_a:
    agg_a.append(f"===== {rel} =====")
    agg_a.append(read_text(ROOT / rel))
    agg_a.append("")
for extra in ["heartbeat-runner-snippet.js", "heartbeat-lane-wake-snippet.js"]:
    agg_a.append(f"===== snippets/{extra} =====")
    agg_a.append(read_text(A_DIR / extra))
    agg_a.append("")
write_text(A_DIR / "bundle_A_fulltext.txt", "\n".join(agg_a))

# Bundle B optional
bundle_b_rel = [
    "vendor/openclaw-src/src/agents/tools/cron-tool.ts",
    "vendor/openclaw-src/src/agents/system-prompt.ts",
    "vendor/openclaw-src/src/agents/pi-tools.ts",
    "vendor/openclaw-src/src/agents/pi-tools.policy.ts",
]
copied_b = []
for rel in bundle_b_rel:
    dst = copy_rel(rel, B_FILES)
    if dst:
        copied_b.append((rel, dst))

# schema dump from brain/_state/brain.db
schemas = {}
brain_db = ROOT / "brain" / "_state" / "brain.db"
if brain_db.exists():
    conn = sqlite3.connect(str(brain_db))
    cur = conn.cursor()
    for t in ["future_plans", "plan_runs", "evidence_refs", "body_state"]:
        row = cur.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone()
        schemas[t] = row[0] if row and row[0] else "<table not found>"
    conn.close()
else:
    for t in ["future_plans", "plan_runs", "evidence_refs", "body_state"]:
        schemas[t] = "<brain/_state/brain.db missing>"
schema_text = ["# SQLite schema dump", f"DB: {brain_db}", ""]
for t in ["future_plans", "plan_runs", "evidence_refs", "body_state"]:
    schema_text.append(f"## .schema {t}")
    schema_text.append(schemas[t])
    schema_text.append("")
write_text(B_DIR / "sqlite_schema_dump.txt", "\n".join(schema_text))

# sample JSON outputs
reports_dir = ROOT / "brain" / "_state" / "reports"
def newest(pattern):
    hits = sorted(reports_dir.glob(pattern))
    return hits[-1] if hits else None

phase9 = newest("phase9*promotion*readiness*.json")
continuity = newest("continuity*.json")
hardening = newest("body-v1-hardening-report-*.json")

samples_lines = ["# Sample outputs", ""]
for label, path in [
    ("phase9_promotion_readiness", phase9),
    ("continuity_stage_gate_report", continuity),
    ("body_v1_hardening_report", hardening),
]:
    samples_lines.append(f"## {label}")
    if path and path.exists():
        samples_lines.append(f"source: {path}")
        text = read_text(path)
        lines = text.splitlines()
        samples_lines.extend(lines[:60])
    else:
        samples_lines.append("<sample not found>")
    samples_lines.append("")

samples_lines.append("## heartbeat_ok_example")
samples_lines.append("HEARTBEAT_OK")
samples_lines.append("")
samples_lines.append("## heartbeat_alert_example (sanitized format)")
samples_lines.append("ALERT: path=brain/_state/body/context-drift-state.json; symptom=context pressure drift 97%; next action=run continuity_stage_gate_report and reduce prompt/context footprint.")
samples_lines.append("")
write_text(B_DIR / "sample_outputs.txt", "\n".join(samples_lines))

# Notes for cron/systemEvent lane config
notes = []
notes.append("# Cron/systemEvent/session lane references")
notes.append("")
notes.append("- Included source files for cron tool contract and agent/system prompt lane constraints.")
notes.append("- No static cron job manifest found in workspace root; jobs are runtime-managed via gateway cron APIs.")
notes.append("")
write_text(B_DIR / "notes.txt", "\n".join(notes))

# aggregate B
agg_b = []
agg_b.append("TASK: optional bundle B artifacts")
agg_b.append("")
for rel, _ in copied_b:
    agg_b.append(f"===== {rel} =====")
    agg_b.append(read_text(ROOT / rel))
    agg_b.append("")
for extra in ["sqlite_schema_dump.txt", "sample_outputs.txt", "notes.txt"]:
    agg_b.append(f"===== {extra} =====")
    agg_b.append(read_text(B_DIR / extra))
    agg_b.append("")
write_text(B_DIR / "bundle_B_fulltext.txt", "\n".join(agg_b))

# zip bundles
for name in ["bundle_A", "bundle_B"]:
    src = OUT / name
    zip_path = OUT / f"{name}.zip"
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for file in src.rglob("*"):
            if file.is_file():
                z.write(file, file.relative_to(src))

summary = {
    "out": str(OUT),
    "bundleA": str(OUT / "bundle_A.zip"),
    "bundleB": str(OUT / "bundle_B.zip"),
    "repoMap": str(A_DIR / "repo_map.txt"),
    "bundleAFulltext": str(A_DIR / "bundle_A_fulltext.txt"),
    "bundleBFulltext": str(B_DIR / "bundle_B_fulltext.txt"),
}
write_text(OUT / "SUMMARY.json", json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
