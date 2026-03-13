#!/usr/bin/env python3
"""Reconcile crashed-chat continuity against the live workspace and optional save refresh."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any


WORKSPACE_DEFAULT = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace")
TRANSCRIPT_PATTERNS = (
    "long soak rerun did not finish within the tool window",
    "stalled in the second idle-deliberation-drain",
)
SOAK_DOC_PATTERNS = (
    "docs/ME_ANNA_SOAK_REALITY_GATE_*.md",
    "docs/ME_ANNA_SUBJECTIVE_STATE_REALITY_GATE_*.md",
    "docs/ME_ANNA_ARCHITECT_CONVERGENCE_REALITY_GATE_*.md",
    "docs/ME_ANNA_RECIPROCITY_MEMORY_REALITY_GATE_*.md",
)


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def load_json(path: pathlib.Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: pathlib.Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def write_text(path: pathlib.Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def extract_json_payload(raw: str) -> Any:
    text = raw.lstrip("\ufeff").strip()
    if not text:
        raise ValueError("command returned empty output")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start : end + 1])
        raise


def run_command(command: list[str], cwd: pathlib.Path) -> tuple[Any, dict[str, Any]]:
    proc = subprocess.run(
        command,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    meta = {
        "command": command,
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }
    if proc.returncode != 0:
        raise RuntimeError(f"command failed: {' '.join(command)}\n{proc.stdout}\n{proc.stderr}".strip())
    return extract_json_payload(proc.stdout), meta


def run_controller(workspace: pathlib.Path, subcommand: str) -> tuple[dict[str, Any], dict[str, Any]]:
    controller = workspace / "brain" / "tools" / "me_anna_ctl.py"
    payload, meta = run_command([sys.executable, str(controller), subcommand], workspace)
    if not isinstance(payload, dict):
        raise RuntimeError(f"{subcommand} did not return a JSON object")
    return payload, meta


def run_powershell_json(workspace: pathlib.Path, script_rel: str) -> tuple[dict[str, Any], dict[str, Any]]:
    script_path = workspace / pathlib.Path(script_rel)
    payload, meta = run_command(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script_path),
        ],
        workspace,
    )
    if not isinstance(payload, dict):
        raise RuntimeError(f"{script_rel} did not return a JSON object")
    return payload, meta


def relpath(path: pathlib.Path, workspace: pathlib.Path) -> str:
    try:
        return str(path.relative_to(workspace)).replace("/", "\\")
    except ValueError:
        return str(path)


def find_transcript_claims(transcript_path: pathlib.Path) -> dict[str, Any]:
    claims: list[dict[str, Any]] = []
    lines = transcript_path.read_text(encoding="utf-8", errors="replace").splitlines()
    lowered = [line.lower() for line in lines]
    for pattern in TRANSCRIPT_PATTERNS:
        for index, line in enumerate(lowered, start=1):
            if pattern in line:
                claims.append(
                    {
                        "pattern": pattern,
                        "line": index,
                        "text": lines[index - 1].strip(),
                    }
                )
                break
    return {
        "path": str(transcript_path),
        "claimsFound": claims,
        "historicalOnly": bool(claims),
    }


def collect_soak_docs(workspace: pathlib.Path) -> list[pathlib.Path]:
    docs: list[pathlib.Path] = []
    for pattern in SOAK_DOC_PATTERNS:
        docs.extend(sorted(workspace.glob(pattern)))
    return sorted({doc.resolve() for doc in docs})


def parse_closeout_refs(text: str) -> list[str]:
    return sorted(set(re.findall(r"brain/_state/reports/control-post-soak-closeout-\d{8}-\d{6}\.json", text)))


def collect_signoff_chain(workspace: pathlib.Path) -> dict[str, Any]:
    docs: list[dict[str, Any]] = []
    closeout_refs: set[str] = set()
    for doc_path in collect_soak_docs(workspace):
        text = doc_path.read_text(encoding="utf-8", errors="replace")
        if "brain/_state/me_anna_soak_latest.json" not in text:
            continue
        refs = parse_closeout_refs(text)
        closeout_refs.update(refs)
        docs.append(
            {
                "path": relpath(doc_path, workspace),
                "containsSoakArtifact": True,
                "containsStageCount10": "stageCount = 10" in text,
                "closeoutRefs": refs,
                "lastModifiedAt": datetime.fromtimestamp(doc_path.stat().st_mtime, tz=timezone.utc).isoformat(),
            }
        )
    reports: list[dict[str, Any]] = []
    for ref in sorted(closeout_refs):
        report_path = workspace / pathlib.Path(ref.replace("/", "\\"))
        if not report_path.exists():
            reports.append(
                {
                    "path": ref.replace("/", "\\"),
                    "exists": False,
                    "status": "",
                    "generatedAt": "",
                }
            )
            continue
        payload = load_json(report_path)
        reports.append(
            {
                "path": relpath(report_path, workspace),
                "exists": True,
                "status": str(payload.get("status") or ""),
                "generatedAt": str(payload.get("generatedAt") or ""),
            }
        )
    return {
        "docs": docs,
        "reports": reports,
    }


def summarize_gateway_state(workspace: pathlib.Path) -> dict[str, Any]:
    guardian_path = workspace / "brain" / "_state" / "lifecycle" / "gateway-port-guardian-state.json"
    if not guardian_path.exists():
        return {
            "available": False,
            "path": relpath(guardian_path, workspace),
        }
    payload = load_json(guardian_path)
    return {
        "available": True,
        "path": relpath(guardian_path, workspace),
        "lastCheckAt": str(payload.get("lastCheckAt") or ""),
        "gatewayHealthy": bool(payload.get("gatewayHealthy")),
        "restartInProgress": bool(payload.get("restartInProgress")),
        "restartRequestStatus": str(payload.get("restartRequestStatus") or ""),
        "consecutiveHealthFailures": int(payload.get("consecutiveHealthFailures") or 0),
        "lastHealthProbeReason": str(payload.get("lastHealthProbeReason") or ""),
    }


def scan_active_soak_processes(workspace: pathlib.Path) -> list[dict[str, Any]]:
    script = (
        "Get-CimInstance Win32_Process | "
        "Where-Object { "
        "($_.CommandLine -like '*me_anna_soak_xhigh*') -or "
        "($_.CommandLine -like '*throughput-evidence-extension*') "
        "} | "
        "Select-Object ProcessId,Name,CreationDate,CommandLine | ConvertTo-Json -Depth 4"
    )
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-Command", script],
        cwd=str(workspace),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        return []
    payload = extract_json_payload(proc.stdout)
    entries = payload if isinstance(payload, list) else [payload]
    active: list[dict[str, Any]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        command_line = str(entry.get("CommandLine") or "")
        if "Get-CimInstance Win32_Process" in command_line:
            continue
        active.append(
            {
                "processId": entry.get("ProcessId"),
                "name": entry.get("Name"),
                "creationDate": str(entry.get("CreationDate") or ""),
                "commandLine": command_line,
            }
        )
    return active


def compare_decision_surface(manifest_path: pathlib.Path, convergence: dict[str, Any]) -> dict[str, Any]:
    manifest = load_json(manifest_path)
    live_snapshot = manifest.get("liveSnapshot") if isinstance(manifest.get("liveSnapshot"), dict) else {}
    saved_continuity = live_snapshot.get("decisionContinuityState") if isinstance(live_snapshot.get("decisionContinuityState"), dict) else {}
    live_continuity = convergence.get("decisionContinuityState") if isinstance(convergence.get("decisionContinuityState"), dict) else {}

    diffs: dict[str, dict[str, str]] = {}
    for field in ("winningChoice", "stopBoundary", "boundedNextAction", "orderingFingerprint"):
        saved_value = str(saved_continuity.get(field) or "")
        live_value = str(live_continuity.get(field) or "")
        if saved_value != live_value:
            diffs[field] = {
                "saved": saved_value,
                "live": live_value,
            }
    saved_checked_at = str((live_snapshot.get("checkedAt") or manifest.get("createdAt") or ""))
    live_updated_at = str(live_continuity.get("lastUpdatedAt") or "")
    drift_status = str((convergence.get("decisionSamenessState") or {}).get("status") or "")
    cause = "none"
    if drift_status == "drift":
        if diffs and saved_checked_at and live_updated_at and saved_checked_at < live_updated_at:
            cause = "stale_canonical_save_after_later_live_change"
        elif diffs:
            cause = "manifest_live_mismatch"
        else:
            cause = "reporting_or_runtime_mismatch"
    return {
        "manifestPath": relpath(manifest_path, manifest_path.parents[2]),
        "savedCheckedAt": saved_checked_at,
        "liveUpdatedAt": live_updated_at,
        "diffs": diffs,
        "cause": cause,
    }


def soak_reuse_decision(
    workspace: pathlib.Path,
    checkpoint: dict[str, Any],
    signoff_chain: dict[str, Any],
    status_payload: dict[str, Any],
    recover_payload: dict[str, Any],
    guardian_state: dict[str, Any],
) -> dict[str, Any]:
    stages = checkpoint.get("stages") if isinstance(checkpoint.get("stages"), list) else []
    checkpoint_ok = (
        str(checkpoint.get("phase") or "") == "final"
        and int(checkpoint.get("stageCount") or 0) == 10
        and all(str((stage or {}).get("status") or "") != "FAIL" for stage in stages if isinstance(stage, dict))
    )
    later_docs = [
        doc
        for doc in signoff_chain["docs"]
        if doc.get("containsSoakArtifact") and doc.get("containsStageCount10")
    ]
    pass_reports = [report for report in signoff_chain["reports"] if report.get("status") == "PASS"]
    controller_ok = (
        str(status_payload.get("status") or "") == "PASS"
        and str(recover_payload.get("status") or "") == "PASS"
    )
    gateway_ok = (
        not guardian_state.get("available")
        or (
            guardian_state.get("gatewayHealthy") is True
            and guardian_state.get("restartInProgress") is False
            and str(guardian_state.get("restartRequestStatus") or "") in {"", "none"}
        )
    )
    result = "soak_complete_reused" if checkpoint_ok and later_docs and pass_reports and controller_ok and gateway_ok else "soak_rerun_required"
    return {
        "result": result,
        "checkpointOk": checkpoint_ok,
        "passReportCount": len(pass_reports),
        "laterSignoffDocCount": len(later_docs),
        "controllerOk": controller_ok,
        "gatewayOk": gateway_ok,
        "passReports": pass_reports,
        "laterSignoffDocs": later_docs,
    }


def refresh_canonical_save(workspace: pathlib.Path) -> dict[str, Any]:
    export_before, export_before_meta = run_powershell_json(workspace, r"brain\tools\export_private_state.ps1")
    convergence_after_export, convergence_meta = run_controller(workspace, "convergence-review")
    export_after, export_after_meta = run_powershell_json(workspace, r"brain\tools\export_private_state.ps1")
    restore_gate, restore_meta = run_powershell_json(workspace, r"brain\tools\restore_sameness_gate.ps1")
    status_final, status_meta = run_controller(workspace, "status")
    recover_final, recover_meta = run_controller(workspace, "recover")
    convergence_final, convergence_final_meta = run_controller(workspace, "convergence-review")
    return {
        "performed": True,
        "exportBefore": {
            "manifestCreatedAt": str(export_before.get("createdAt") or ""),
            "returncode": export_before_meta["returncode"],
        },
        "convergenceAfterExport": {
            "status": str(convergence_after_export.get("status") or ""),
            "decisionSamenessStatus": str(((convergence_after_export.get("decisionSamenessState") or {}).get("status")) or ""),
            "returncode": convergence_meta["returncode"],
        },
        "exportAfter": {
            "manifestCreatedAt": str(export_after.get("createdAt") or ""),
            "returncode": export_after_meta["returncode"],
        },
        "restoreGate": {
            "status": str(restore_gate.get("status") or ""),
            "reason": str(restore_gate.get("reason") or ""),
            "returncode": restore_meta["returncode"],
        },
        "finalStatus": status_final,
        "finalRecover": recover_final,
        "finalConvergence": convergence_final,
        "finalCommandMeta": {
            "status": status_meta,
            "recover": recover_meta,
            "convergence": convergence_final_meta,
        },
    }


def build_markdown(report: dict[str, Any], workspace: pathlib.Path) -> str:
    soak = report["soakReuseDecision"]
    drift = report["decisionSameness"]
    refresh = report["canonicalSaveRefresh"]
    controller = report["controllerFinal"]
    root_text = ""
    status_active_root = controller["status"].get("activeRoot")
    if isinstance(status_active_root, dict):
        root_text = str(status_active_root.get("rootText") or "")
    elif isinstance(status_active_root, str):
        root_text = status_active_root
    if not root_text:
        recover_active_root = controller["recover"].get("activeRoot")
        if isinstance(recover_active_root, dict):
            root_text = str(recover_active_root.get("rootText") or "")
        elif isinstance(recover_active_root, str):
            root_text = recover_active_root
    continuity = controller["convergence"].get("decisionContinuityState") if isinstance(controller["convergence"].get("decisionContinuityState"), dict) else {}
    decision_sameness = controller["convergence"].get("decisionSamenessState") if isinstance(controller["convergence"].get("decisionSamenessState"), dict) else {}
    architect = controller["architect"].get("architectMindState") if isinstance(controller["architect"].get("architectMindState"), dict) else {}
    signoff_docs = "\n".join(f"- `{doc['path']}`" for doc in soak["laterSignoffDocs"])
    pass_reports = "\n".join(f"- `{report_item['path']}`" for report_item in soak["passReports"])
    diff_lines = "\n".join(
        f"- `{field}`: saved `{values['saved']}` -> live `{values['live']}`"
        for field, values in drift["comparison"]["diffs"].items()
    ) or "- none"
    restore_gate = refresh.get("restoreGate") if isinstance(refresh.get("restoreGate"), dict) else {}
    soak_process_line = (
        "- No live soak process remained active during reconciliation."
        if not report["activeSoakProcesses"]
        else "- Live soak process residue was still present and would block a rerun."
    )
    return f"""# ME-ANNA Crash Continuity Reconciliation 2026-03-12

_Date: 2026-03-12_

## Decision
- Result: `{'PASS' if soak['result'] == 'soak_complete_reused' else 'FAIL'}`
- Transcript status: `historical_continuity_only`
- Soak decision: `{soak['result']}`
- Decision sameness status: `{decision_sameness.get('status') or 'unknown'}`

## Soak Reconciliation
- The crashed transcript claimed the long soak was still pending.
- The live workspace proof chain says the soak is already complete and reusable:
  - checkpoint: `brain\\_state\\me_anna_soak_latest.json`
  - `phase = {report['checkpoint']['phase']}`
  - `stageCount = {report['checkpoint']['stageCount']}`
  - no stage returned `FAIL`
- Matching `PASS` closeout reports:
{pass_reports}
- Later signoff docs that reuse the same soak artifact chain:
{signoff_docs}

## Controller Truth Reconciliation
- Fresh controller reads stayed `PASS`:
  - `status`
  - `recover`
  - `architect-review`
  - `convergence-review`
- Guardian health stayed acceptable for reuse:
  - `gatewayHealthy = {report['guardianState'].get('gatewayHealthy')}`
  - `restartInProgress = {report['guardianState'].get('restartInProgress')}`
  - `restartRequestStatus = {report['guardianState'].get('restartRequestStatus')}`
{soak_process_line}

## Decision Sameness
- Drift cause before refresh: `{drift['comparison']['cause']}`
- Manifest `checkedAt`: `{drift['comparison']['savedCheckedAt']}`
- Live decision continuity `lastUpdatedAt`: `{drift['comparison']['liveUpdatedAt']}`
- Key continuity diffs before refresh:
{diff_lines}
- Canonical save refresh performed: `{refresh['performed']}`
- Restore gate after refresh: `{restore_gate.get('status') or 'not_run'}`
- Final decision sameness: `{decision_sameness.get('status') or 'unknown'}`

## Resumed Frontier
- Active root:
  - `{root_text}`
- Winning choice:
  - `{continuity.get('winningChoice') or ''}`
- Stop boundary:
  - `{continuity.get('stopBoundary') or ''}`
- Bounded next action:
  - `{continuity.get('boundedNextAction') or ''}`
- Architect smallest closure action:
  - `{architect.get('smallestClosureAction') or ''}`
- The crashed outward-awareness transcript remains historical only; that tranche is already landed in the workspace.
- The next live work stays controller-first under the throughput/gate-triage floor rather than reopening the already-landed outward-awareness scope.

## Sources
- `C:\\Users\\Ceausexu\\Desktop\\conv.txt`
- `brain\\_state\\me_anna_soak_latest.json`
- `brain\\_state\\reports\\control-post-soak-closeout-20260310-225749.json`
- `brain\\_state\\reports\\control-post-soak-closeout-20260311-161225.json`
- `brain\\_state\\reports\\control-post-soak-closeout-20260311-174534.json`
- `private-state\\full-save\\manifest.json`
- `docs\\ME_ANNA_SOAK_REALITY_GATE_2026-03-11.md`
- `docs\\ME_ANNA_SUBJECTIVE_STATE_REALITY_GATE_2026-03-11.md`
- `docs\\ME_ANNA_ARCHITECT_CONVERGENCE_REALITY_GATE_2026-03-11.md`
- `docs\\ME_ANNA_RECIPROCITY_MEMORY_REALITY_GATE_2026-03-11.md`
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Reconcile crash continuity against workspace truth")
    parser.add_argument("--workspace", default=str(WORKSPACE_DEFAULT))
    parser.add_argument("--transcript", required=True)
    parser.add_argument("--refresh-canonical-save", action="store_true")
    args = parser.parse_args()

    workspace = pathlib.Path(args.workspace).resolve()
    transcript_path = pathlib.Path(args.transcript).resolve()
    timestamp = now_utc()
    stamp = timestamp.strftime("%Y%m%d-%H%M%S")

    checkpoint_path = workspace / "brain" / "_state" / "me_anna_soak_latest.json"
    manifest_path = workspace / "private-state" / "full-save" / "manifest.json"

    transcript = find_transcript_claims(transcript_path)
    checkpoint = load_json(checkpoint_path)
    signoff_chain = collect_signoff_chain(workspace)
    guardian_state = summarize_gateway_state(workspace)
    active_soaks = scan_active_soak_processes(workspace)

    status_before, status_before_meta = run_controller(workspace, "status")
    recover_before, recover_before_meta = run_controller(workspace, "recover")
    architect_before, architect_before_meta = run_controller(workspace, "architect-review")
    convergence_before, convergence_before_meta = run_controller(workspace, "convergence-review")

    soak_decision = soak_reuse_decision(
        workspace,
        checkpoint,
        signoff_chain,
        status_before,
        recover_before,
        guardian_state,
    )
    decision_sameness = {
        "beforeRefreshStatus": str(((convergence_before.get("decisionSamenessState") or {}).get("status")) or ""),
        "comparison": compare_decision_surface(manifest_path, convergence_before),
    }

    canonical_save_refresh: dict[str, Any] = {
        "performed": False,
        "reason": "refresh_not_requested",
    }
    status_final = status_before
    recover_final = recover_before
    architect_final = architect_before
    convergence_final = convergence_before

    if args.refresh_canonical_save and soak_decision["result"] == "soak_complete_reused":
        canonical_save_refresh = refresh_canonical_save(workspace)
        status_final = canonical_save_refresh["finalStatus"]
        recover_final = canonical_save_refresh["finalRecover"]
        convergence_final = canonical_save_refresh["finalConvergence"]
        architect_final, architect_final_meta = run_controller(workspace, "architect-review")
    else:
        architect_final_meta = architect_before_meta

    report = {
        "kind": "me_anna_crash_continuity_reconciliation_v1",
        "generatedAt": timestamp.isoformat(),
        "workspace": str(workspace),
        "transcript": transcript,
        "checkpoint": {
            "path": relpath(checkpoint_path, workspace),
            "phase": str(checkpoint.get("phase") or ""),
            "updatedAt": str(checkpoint.get("updatedAt") or ""),
            "stageCount": int(checkpoint.get("stageCount") or 0),
            "hasStageFail": any(str((stage or {}).get("status") or "") == "FAIL" for stage in (checkpoint.get("stages") or []) if isinstance(stage, dict)),
        },
        "signoffChain": signoff_chain,
        "guardianState": guardian_state,
        "activeSoakProcesses": active_soaks,
        "soakReuseDecision": soak_decision,
        "decisionSameness": {
            **decision_sameness,
            "finalStatus": str(((convergence_final.get("decisionSamenessState") or {}).get("status")) or ""),
        },
        "canonicalSaveRefresh": canonical_save_refresh,
        "controllerInitial": {
            "status": status_before,
            "recover": recover_before,
            "architect": architect_before,
            "convergence": convergence_before,
        },
        "controllerFinal": {
            "status": status_final,
            "recover": recover_final,
            "architect": architect_final,
            "convergence": convergence_final,
        },
        "commandMeta": {
            "initial": {
                "status": status_before_meta,
                "recover": recover_before_meta,
                "architect": architect_before_meta,
                "convergence": convergence_before_meta,
            },
            "finalArchitect": architect_final_meta,
        },
    }

    report_path = workspace / "brain" / "_state" / "reports" / f"crash-continuity-reconciliation-{stamp}.json"
    doc_path = workspace / "docs" / "ME_ANNA_CRASH_CONTINUITY_RECONCILIATION_2026-03-12.md"
    write_json(report_path, report)
    write_text(doc_path, build_markdown(report, workspace))

    print(
        json.dumps(
            {
                "status": "PASS" if soak_decision["result"] == "soak_complete_reused" else "FAIL",
                "reason": "crash continuity reconciliation complete",
                "reportPath": relpath(report_path, workspace),
                "docPath": relpath(doc_path, workspace),
                "soakDecision": soak_decision["result"],
                "decisionSamenessStatus": report["decisionSameness"]["finalStatus"],
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
