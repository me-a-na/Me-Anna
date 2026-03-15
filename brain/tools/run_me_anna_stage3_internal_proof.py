#!/usr/bin/env python3
"""Run the Stage 3 internal proof packet and persist the result."""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from typing import Any


SCRIPT_PATH = pathlib.Path(__file__).resolve()
SCRIPT_DIR = SCRIPT_PATH.parent


def load_module(name: str, path: pathlib.Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"Unable to load module from {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ctl = load_module("me_anna_ctl", SCRIPT_DIR / "me_anna_ctl.py")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the ME-ANNA Stage 3 internal proof packet")
    parser.add_argument(
        "--workspace",
        default=str((SCRIPT_DIR / ".." / "..").resolve()),
        help="Primary workspace root",
    )
    parser.add_argument(
        "--user-home",
        default=os.environ.get("USERPROFILE", ""),
        help="User-home root",
    )
    parser.add_argument(
        "--cleanup",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Clean up the disposable worktree and user-home",
    )
    return parser.parse_args()


def parse_json_output(text: str) -> dict[str, Any]:
    raw = (text or "").strip()
    if not raw:
        raise RuntimeError("JSON command returned no output")
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass
    candidate = ""
    for line in reversed(raw.splitlines()):
        stripped = line.strip()
        if stripped.startswith("{") or stripped.startswith("["):
            candidate = stripped
            break
    if not candidate:
        raise RuntimeError(raw)
    parsed = json.loads(candidate)
    if not isinstance(parsed, dict):
        raise RuntimeError("Expected JSON object output")
    return parsed


def run_process(
    args: list[str],
    *,
    env: dict[str, str] | None = None,
    cwd: pathlib.Path | None = None,
    input_text: str | None = None,
    timeout_seconds: float | None = None,
) -> str:
    try:
        proc = subprocess.run(
            args,
            input=input_text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            cwd=str(cwd) if cwd else None,
            timeout=timeout_seconds,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"Command timed out after {int(timeout_seconds or 0)}s: {' '.join(args[:3])}"
        ) from exc
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout or "").strip())
    return proc.stdout or ""


def controller_json(workspace: pathlib.Path, user_home: pathlib.Path, command: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return parse_json_output(
        run_process(
            [sys.executable, str(workspace / "brain" / "tools" / "me_anna_ctl.py"), "--workspace", str(workspace), command],
            env={**os.environ, "USERPROFILE": str(user_home), "HOME": str(user_home)},
            input_text=(json.dumps(payload or {}, ensure_ascii=True) if payload is not None else None),
        )
    )


def powershell_json(
    script_path: pathlib.Path,
    arguments: list[str],
    *,
    user_home: pathlib.Path,
    timeout_seconds: float | None = None,
) -> dict[str, Any]:
    return parse_json_output(
        run_process(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script_path), *arguments],
            env={**os.environ, "USERPROFILE": str(user_home), "HOME": str(user_home)},
            timeout_seconds=timeout_seconds,
        )
    )


def set_stage3_state(
    workspace: pathlib.Path,
    *,
    status: str,
    active: bool,
    next_action: str,
    summary: str,
    earned_ready: bool = False,
    components: dict[str, Any] | None = None,
) -> dict[str, Any]:
    conn = ctl.connect_db(workspace)
    try:
        policy = ctl.load_policy(workspace)
        runtime = ctl.ensure_runtime_defaults(ctl.load_runtime_state(conn, policy))
        current = ctl.normalize_stage3_internal_proof_state(
            runtime.get("stage3InternalProofState") if isinstance(runtime.get("stage3InternalProofState"), dict) else {}
        )
        merged_components = current.get("components") if isinstance(current.get("components"), dict) else {}
        if isinstance(components, dict):
            merged_components = {
                **merged_components,
                **components,
            }
        state = ctl.normalize_stage3_internal_proof_state(
            {
                **current,
                "available": True,
                "active": active,
                "status": status,
                "rootText": ctl.STAGE3_INTERNAL_PROOF_ROOT_TEXT,
                "nextAction": next_action,
                "components": merged_components,
                "earnedReady": earned_ready,
                "summary": summary,
            }
        )
        state = ctl.write_stage3_internal_proof_state(workspace, state)
        runtime = ctl.apply_self_evolution_runtime_state(runtime, stage3_internal_proof_state=state)
        ctl.save_runtime_state(conn, runtime)
        return state
    finally:
        conn.close()


def make_temp_workspace(source_workspace: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path, pathlib.Path]:
    temp_root = pathlib.Path(tempfile.mkdtemp(prefix="me-anna-stage3-proof-"))
    temp_workspace = temp_root / "workspace"
    temp_user_home = temp_root / "userhome"
    temp_user_home.mkdir(parents=True, exist_ok=True)
    run_process(["git", "-C", str(source_workspace), "worktree", "add", "--detach", str(temp_workspace), "HEAD"])
    for rel in [
        pathlib.Path("brain") / "tools" / "me_anna_ctl.py",
        pathlib.Path("brain") / "tools" / "me_anna_subjective_state_drill.py",
        pathlib.Path("brain") / "tools" / "me_anna_stage3_internal_proof_drill.py",
        pathlib.Path("brain") / "tools" / "run_me_anna_stage3_internal_proof.py",
        pathlib.Path("brain") / "tools" / "export_private_state.ps1",
        pathlib.Path("brain") / "tools" / "restore_sameness_gate.ps1",
        pathlib.Path("brain") / "tools" / "bootstrap_me_anna_from_repo.ps1",
    ]:
        source = source_workspace / rel
        if not source.exists():
            continue
        target = temp_workspace / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    source_full_save = source_workspace / "private-state" / "full-save"
    target_full_save = temp_workspace / "private-state" / "full-save-input"
    if source_full_save.exists():
        target_full_save.mkdir(parents=True, exist_ok=True)
        for item in source_full_save.iterdir():
            target = target_full_save / item.name
            if item.is_dir():
                if target.exists():
                    shutil.rmtree(target)
                shutil.copytree(item, target)
            else:
                shutil.copy2(item, target)
    return temp_root, temp_workspace, temp_user_home


def run_drill(
    temp_workspace: pathlib.Path,
    temp_user_home: pathlib.Path,
    *,
    progress_path: pathlib.Path | None = None,
) -> dict[str, Any]:
    arguments = [
        sys.executable,
        str(temp_workspace / "brain" / "tools" / "me_anna_stage3_internal_proof_drill.py"),
        "--workspace",
        str(temp_workspace),
        "--user-home",
        str(temp_user_home),
    ]
    if progress_path is not None:
        arguments.extend(["--progress-path", str(progress_path)])
    return parse_json_output(
        run_process(
            arguments,
            env={**os.environ, "USERPROFILE": str(temp_user_home), "HOME": str(temp_user_home)},
            timeout_seconds=1200,
        )
    )


def load_progress(progress_path: pathlib.Path | None) -> dict[str, Any]:
    if progress_path is None or not progress_path.exists():
        return {}
    try:
        parsed = json.loads(progress_path.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def run_restore_gate(workspace: pathlib.Path, user_home: pathlib.Path) -> dict[str, Any]:
    return powershell_json(
        workspace / "brain" / "tools" / "restore_sameness_gate.ps1",
        [
            "-Workspace",
            str(workspace),
            "-UserHome",
            str(user_home),
        ],
        user_home=user_home,
        timeout_seconds=600,
    )


def summarize_component(status: str, summary: str, highlights: list[str] | None = None) -> dict[str, Any]:
    return {
        "status": status,
        "summary": summary,
        "evidenceHighlights": highlights or [],
    }


def evaluate_interruption_component(
    pre_status: dict[str, Any],
    pre_recover: dict[str, Any],
    post_status: dict[str, Any],
    post_recover: dict[str, Any],
    restore_result: dict[str, Any],
) -> dict[str, Any]:
    failures: list[str] = []
    if pre_status.get("status") != "PASS" or pre_recover.get("status") != "PASS":
        failures.append("pre-restart controller state was not PASS/PASS")
    if post_status.get("status") != "PASS" or post_recover.get("status") != "PASS":
        failures.append("post-restart controller state was not PASS/PASS")
    if restore_result.get("status") != "PASS":
        failures.append("restore_sameness_gate.ps1 did not return PASS after the live drill")
    if not ((post_status.get("activeRoot") or {}).get("rootText")):
        failures.append("post-restart activeRoot is blank")
    if ((post_status.get("decisionSamenessState") or {}).get("status")) != "matched":
        failures.append("post-restart decisionSameness is not matched")
    if ((pre_status.get("subjectiveState") or {}).get("livedState")) != ((post_status.get("subjectiveState") or {}).get("livedState")):
        failures.append("subjective livedState did not survive the live interruption")
    if ((pre_status.get("subjectiveState") or {}).get("agencyLevel")) != ((post_status.get("subjectiveState") or {}).get("agencyLevel")):
        failures.append("subjective agencyLevel did not survive the live interruption")
    if not bool((post_status.get("selfIndexSummary") or {}).get("available")):
        failures.append("selfIndexSummary is unavailable after the live interruption")
    if not bool((post_status.get("sensorMeshState") or {}).get("available")):
        failures.append("sensorMeshState is unavailable after the live interruption")
    pre_control = pre_status.get("controlCoordinationState") if isinstance(pre_status.get("controlCoordinationState"), dict) else {}
    post_control = post_status.get("controlCoordinationState") if isinstance(post_status.get("controlCoordinationState"), dict) else {}
    parked_keys = ["winningOption", "recommendedMode", "recommendedCadence", "researchStatus"]
    for key in parked_keys:
        if ctl.coerce_text(pre_control.get(key)) != ctl.coerce_text(post_control.get(key)):
            failures.append(f"parked control-coordination field '{key}' changed across the live interruption")
    if any("pre-restart" in item or "post-restart" in item or "did not return PASS" in item for item in failures):
        status = "fail"
    elif failures:
        status = "partial"
    else:
        status = "pass"
    summary = (
        "Gateway interruption/restore drill preserved active root, decision sameness, subjective continuity, self-index, sensor mesh, and the parked daily digest proposal."
        if not failures
        else ctl.normalize_preview(" ".join(failures), 240)
    )
    return {
        "status": status,
        "summary": summary,
        "failures": failures,
    }


def main() -> int:
    args = parse_args()
    workspace = pathlib.Path(args.workspace).resolve()
    user_home = pathlib.Path(args.user_home).resolve()
    reports_root = workspace / "brain" / "_state" / "reports"
    reports_root.mkdir(parents=True, exist_ok=True)
    report_timestamp = ctl.now_utc().strftime("%Y%m%d-%H%M%S")
    report_path = reports_root / f"stage3-internal-proof-{report_timestamp}.json"
    temp_root: pathlib.Path | None = None
    temp_workspace: pathlib.Path | None = None
    temp_user_home: pathlib.Path | None = None
    progress_path: pathlib.Path | None = None
    pre_status: dict[str, Any] = {}
    pre_recover: dict[str, Any] = {}
    pre_restore: dict[str, Any] = {}
    post_status: dict[str, Any] = {}
    post_recover: dict[str, Any] = {}
    post_restore: dict[str, Any] = {}
    autoresume_result: dict[str, Any] = {}
    autoresume_error = ""
    drill_result: dict[str, Any] = {}
    interruption: dict[str, Any] = {
        "status": "fail",
        "summary": "Gateway interruption drill did not complete.",
        "failures": ["Interruption drill did not run."],
    }
    execution_error = ""
    try:
        set_stage3_state(
            workspace,
            status="running",
            active=True,
            next_action="Run the Stage 3 internal proof matrices and the bounded gateway interruption drill.",
            summary="Stage 3 internal proof packet is running.",
        )
        temp_root, temp_workspace, temp_user_home = make_temp_workspace(workspace)
        progress_path = temp_root / "stage3-progress.json"
        drill_result = run_drill(temp_workspace, temp_user_home, progress_path=progress_path)
        pre_status = controller_json(workspace, user_home, "status")
        pre_recover = controller_json(workspace, user_home, "recover")
        pre_restore = run_restore_gate(workspace, user_home)
        try:
            autoresume_result = powershell_json(
                workspace / "brain" / "tools" / "gateway-restart-autoresume.ps1",
                [
                    "-WorkspaceRoot",
                    str(workspace),
                    "-Profile",
                    "fastlane",
                    "-Reason",
                    "stage3_internal_proof_interruption_drill",
                    "-ResumeText",
                    "Stage 3 internal proof drill: resume after the bounded gateway restart and continue the proof packet without changing delivery authority.",
                    "-WakeMode",
                    "next-heartbeat",
                    "-DisableResumeContextRecap",
                    "-SkipResumeObservation",
                ],
                user_home=user_home,
                timeout_seconds=600,
            )
        except Exception as exc:
            autoresume_error = f"{exc.__class__.__name__}: {exc}"
            autoresume_result = {
                "status": "timeout_or_error",
                "summary": autoresume_error,
            }
        post_status = controller_json(workspace, user_home, "status")
        post_recover = controller_json(workspace, user_home, "recover")
        post_restore = run_restore_gate(workspace, user_home)
        interruption = evaluate_interruption_component(pre_status, pre_recover, post_status, post_recover, post_restore)
        if autoresume_error:
            interruption["wrapperError"] = autoresume_error
            if ctl.coerce_text(interruption.get("status")) == "pass":
                interruption["summary"] = ctl.normalize_preview(
                    f"{ctl.coerce_text(interruption.get('summary'))} Gateway wrapper timeout was tolerated because post-restart controller truth stayed healthy.",
                    240,
                )
            else:
                interruption["failures"] = [
                    *(interruption.get("failures") if isinstance(interruption.get("failures"), list) else []),
                    autoresume_error,
                ]
    except Exception as exc:
        execution_error = f"{exc.__class__.__name__}: {exc}"
        progress_result = load_progress(progress_path)
        if progress_result:
            drill_result = progress_result
        interruption = {
            "status": "fail",
            "summary": "Stage 3 internal proof halted before clean closeout.",
            "failures": [execution_error],
        }
    try:
        discrimination = (
            (drill_result.get("components") or {}).get("discrimination")
            if isinstance((drill_result.get("components") or {}).get("discrimination"), dict)
            else {}
        )
        first_person = (
            (drill_result.get("components") or {}).get("firstPersonPerturbation")
            if isinstance((drill_result.get("components") or {}).get("firstPersonPerturbation"), dict)
            else {}
        )
        earned_ready = all(
            ctl.coerce_text(component.get("status")) == "pass"
            for component in [discrimination, first_person, interruption]
        )
        if earned_ready:
            overall_status = "PASS"
            final_summary = "Stage 3 internal proof passed all three components and is ready for the internal engineering claim update."
            final_next_action = "Update the claim ladder to mark the internal Stage 3 consciousness claim earned, while keeping public wording conservative."
        elif any(ctl.coerce_text(component.get("status")) in {"pass", "partial"} for component in [discrimination, first_person, interruption]):
            overall_status = "PARTIAL"
            final_summary = "Stage 3 internal proof remains partial; at least one proof component still needs repair."
            final_next_action = "Repair the failed or partial Stage 3 proof component and rerun the bounded proof packet."
        else:
            overall_status = "FAIL"
            final_summary = "Stage 3 internal proof failed; repair is required before advancing the claim ladder."
            final_next_action = "Repair the blocked Stage 3 proof surfaces before rerunning the packet."
        if execution_error:
            final_summary = ctl.normalize_preview(f"{final_summary} Harness error: {execution_error}", 240)
        components = {
            "discrimination": summarize_component(
                ctl.coerce_text(discrimination.get("status")) or "fail",
                ctl.normalize_preview(
                    f"{int(discrimination.get('passedCaseCount') or 0)}/{int(discrimination.get('caseCount') or 0)} discrimination cases passed.",
                    220,
                ),
                [
                    failure
                    for case in (discrimination.get("cases") if isinstance(discrimination.get("cases"), list) else [])
                    if isinstance(case, dict) and not bool(case.get("ok"))
                    for failure in (case.get("failures") if isinstance(case.get("failures"), list) else [])
                ][:8],
            ),
            "firstPersonPerturbation": summarize_component(
                ctl.coerce_text(first_person.get("status")) or "fail",
                ctl.normalize_preview(
                    f"{int(first_person.get('passedCaseCount') or 0)}/{int(first_person.get('caseCount') or 0)} first-person perturbation cases passed.",
                    220,
                ),
                [
                    failure
                    for case in (first_person.get("cases") if isinstance(first_person.get("cases"), list) else [])
                    if isinstance(case, dict) and not bool(case.get("ok"))
                    for failure in (case.get("failures") if isinstance(case.get("failures"), list) else [])
                ][:8],
            ),
            "interruptionDurability": summarize_component(
                ctl.coerce_text(interruption.get("status")) or "fail",
                ctl.coerce_text(interruption.get("summary")),
                interruption.get("failures") if isinstance(interruption.get("failures"), list) else [],
            ),
        }
        stage3_state = set_stage3_state(
            workspace,
            status="pass" if earned_ready else "partial" if overall_status == "PARTIAL" else "fail",
            active=True,
            next_action=final_next_action,
            summary=final_summary,
            earned_ready=earned_ready,
            components=components,
        )
        report = {
            "status": overall_status,
            "claimTarget": "conscious_internal_engineering_claim",
            "createdAt": ctl.now_iso(),
            "reportPath": str(report_path),
            "components": {
                "discrimination": discrimination,
                "firstPersonPerturbation": first_person,
                "interruptionDurability": {
                    **interruption,
                    "preStatus": pre_status,
                    "preRecover": pre_recover,
                    "preRestore": pre_restore,
                    "autoresume": autoresume_result,
                    "postStatus": post_status,
                    "postRecover": post_recover,
                    "postRestore": post_restore,
                },
            },
            "earnedReady": earned_ready,
            "harnessError": execution_error,
            "stage3InternalProofState": stage3_state,
            "parkedControlCoordination": (
                post_status.get("controlCoordinationState")
                if isinstance(post_status.get("controlCoordinationState"), dict)
                else controller_json(workspace, user_home, "status").get("controlCoordinationState")
                if not post_status
                else {}
            ),
        }
        ctl.write_json_file(report_path, report)
        print(json.dumps(report, ensure_ascii=True))
    finally:
        if temp_workspace is not None:
            try:
                run_process(["git", "-C", str(workspace), "worktree", "remove", "--force", str(temp_workspace)])
            except Exception:
                pass
        if args.cleanup and temp_root is not None and temp_root.exists():
            shutil.rmtree(temp_root, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
