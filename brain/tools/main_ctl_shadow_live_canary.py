#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


WORKSPACE = Path(r"C:\OpenClaw Brain FastLane\workspace")
TOOLS = WORKSPACE / "brain" / "tools"
TURN_STATE_DIR = WORKSPACE / "brain" / "_state" / "lifecycle" / "turn-state"


def load_bundle(turn_id: str) -> dict:
    path = TURN_STATE_DIR / f"{turn_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"turn bundle not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    payload = {
        "sessionKey": "agent:main:direct:main-ctl-shadow-proof",
        "agentId": "main",
        "prompt": "what is your purpose?",
    }
    proc = subprocess.run(
        [
            "python",
            str(TOOLS / "me_anna_ctl.py"),
            "--workspace",
            str(WORKSPACE),
            "turn-start",
        ],
        input=json.dumps(payload, ensure_ascii=True),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        check=False,
    )
    raw = (proc.stdout or proc.stderr or "").strip()
    if proc.returncode != 0:
        print(json.dumps({"status": "FAIL", "reason": raw or f"turn-start exited with code {proc.returncode}"}, ensure_ascii=False))
        return 1
    result = json.loads(raw) if raw else {}
    turn_id = str(result.get("turnId") or "")
    bundle = load_bundle(turn_id) if turn_id else {}
    rollout = (bundle.get("turnUnderstandingRolloutMeta") or {}) if isinstance(bundle.get("turnUnderstandingRolloutMeta"), dict) else {}
    evidence = (bundle.get("turnUnderstandingEvidence") or {}) if isinstance(bundle.get("turnUnderstandingEvidence"), dict) else {}
    shadow = (evidence.get("mainCtlShadow") or {}) if isinstance(evidence.get("mainCtlShadow"), dict) else {}
    planner = (shadow.get("plannerMeta") or {}) if isinstance(shadow.get("plannerMeta"), dict) else {}
    synth = (shadow.get("synthMeta") or {}) if isinstance(shadow.get("synthMeta"), dict) else {}
    semantic_draft = (shadow.get("semanticDraft") or {}) if isinstance(shadow.get("semanticDraft"), dict) else {}
    summary = {
        "status": "PASS",
        "turnId": turn_id,
        "bundlePath": str(TURN_STATE_DIR / f"{turn_id}.json") if turn_id else "",
        "authoritativeSource": rollout.get("authoritativeSource"),
        "plannerStatus": planner.get("status"),
        "plannerReason": planner.get("reason"),
        "synthStatus": synth.get("status"),
        "synthReason": synth.get("reason"),
        "semanticOwner": semantic_draft.get("semanticOwner"),
        "shadowSummary": shadow.get("summary"),
    }
    failures: list[str] = []
    if str(summary["authoritativeSource"] or "") != "understanding_contract":
        failures.append("authoritative source changed")
    if str(summary["plannerStatus"] or "") != "PASS":
        failures.append("planner not PASS")
    if str(summary["synthStatus"] or "") != "PASS":
        failures.append("synth not PASS")
    if str(summary["semanticOwner"] or "") != "main_ctl":
        failures.append("semanticOwner not main_ctl")
    if failures:
        summary["status"] = "FAIL"
        summary["failures"] = failures
        print(json.dumps(summary, ensure_ascii=False))
        return 1
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
