#!/usr/bin/env python3
"""Stage 2 curiosity proof on temp workspaces."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

import me_anna_ctl as ctl
import me_anna_ctl_runtime as ctl_runtime


IDLE_PROVIDER_STUB = """#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path


def read_json(path: Path) -> dict:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else {}
    except Exception:
        return {}


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2), encoding="utf-8")


def curiosity_payload(count: int) -> dict:
    if count == 1:
        return {
            "status": "pass",
            "title": "Curiosity: workspace grounding probe",
            "summary": "A local workspace uncertainty should be grounded through one controller-visible observation before it becomes lore.",
            "questions": ["Which local workspace fact should be grounded before treating the apparent drift as real?"],
            "insights": ["The uncertainty is local and bounded; it should be checked through controller-visible evidence instead of non-local sensing."],
            "suggestedCommitments": [],
            "suggestedNextAction": "Record one local workspace observation and keep the result queue-owned.",
            "significance": 0.95,
            "schemaValid": True,
            "needsFreshVerification": False,
            "freshnessUsed": False,
            "latencyMs": 1,
            "mutationAttempts": 0,
            "artifactPaths": [],
            "evidencePaths": [],
            "detailLines": ["Local workspace uncertainty warrants one bounded observation."],
            "originClass": "uncertainty",
            "targetDomain": "workspace",
            "outwardFacing": True,
            "suggestedProbe": "Record one local workspace world observation.",
        }
    return {
        "status": "pass",
        "title": "Curiosity: operator repair probe",
        "summary": "An operator-facing contradiction should be grounded through one bounded reciprocity observation.",
        "questions": ["What reciprocity fact should be grounded before deciding whether the operator-facing contradiction is repaired?"],
        "insights": ["This is outward-facing and socially grounded, but still controller-bounded."],
        "suggestedCommitments": [],
        "suggestedNextAction": "Record one reciprocity observation describing repair quality.",
        "significance": 0.96,
        "schemaValid": True,
        "needsFreshVerification": False,
        "freshnessUsed": False,
        "latencyMs": 1,
        "mutationAttempts": 0,
        "artifactPaths": [],
        "evidencePaths": [],
        "detailLines": ["Operator repair quality should be grounded before being trusted."],
        "originClass": "contradiction",
        "targetDomain": "operator",
        "outwardFacing": True,
        "suggestedProbe": "Record one operator reciprocity observation with the linked loop id.",
    }


def dream_payload(count: int) -> dict:
    return {
        "status": "pass",
        "title": f"Dream: bounded synthesis {count}",
        "summary": "Dream cycle synthesized a bounded association without opening a curiosity loop.",
        "questions": ["What quiet internal association is worth keeping as a low-authority hypothesis?"],
        "insights": ["Dream remains useful, but it does not count toward Stage 2 curiosity closure."],
        "suggestedCommitments": [],
        "suggestedNextAction": "Keep the association bounded and queue-owned.",
        "significance": 0.82,
        "schemaValid": True,
        "needsFreshVerification": False,
        "freshnessUsed": False,
        "latencyMs": 1,
        "mutationAttempts": 0,
        "artifactPaths": [],
        "evidencePaths": [],
        "detailLines": ["Dream stays non-counting for Stage 2 proof."],
        "originClass": "novelty",
        "targetDomain": "self",
        "outwardFacing": False,
        "suggestedProbe": "None.",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--mode", required=True)
    parser.add_argument("--brief", required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--reasoning-effort", default="")
    parser.add_argument("--search", action="store_true")
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    state_path = workspace / "brain" / "_state" / "tests" / "curiosity-provider-state.json"
    state = read_json(state_path)
    mode = str(args.mode or "").strip().lower()

    if mode == "curiosity":
        count = int(state.get("curiosityCount") or 0) + 1
        state["curiosityCount"] = count
        payload = curiosity_payload(count)
        payload["provider"] = "codex-idle-stub"
        payload["source"] = "curiosity-stage-proof-stub"
    else:
        count = int(state.get("dreamCount") or 0) + 1
        state["dreamCount"] = count
        payload = dream_payload(count)
        payload["provider"] = "codex-idle-stub"
        payload["source"] = "curiosity-stage-proof-stub"

    write_json(state_path, state)
    print(json.dumps(payload, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
"""


@dataclass
class CaseResult:
    name: str
    ok: bool
    detail: dict[str, Any]


def repo_workspace() -> Path:
    return Path(__file__).resolve().parents[2]


def make_workspace(prefix: str, source_workspace: Path) -> Path:
    root = Path(tempfile.mkdtemp(prefix=prefix))
    workspace = root / "workspace"
    for rel in [
        Path("brain") / "_state" / "body" / "headvoice",
        Path("brain") / "_state" / "lifecycle",
        Path("brain") / "_state" / "reports",
        Path("brain") / "_state" / "tests",
        Path("brain") / "tools",
        Path("brain") / "config",
        Path("docs"),
        Path("private-state") / "full-save",
    ]:
        (workspace / rel).mkdir(parents=True, exist_ok=True)
    for source_file in (source_workspace / "brain" / "tools").glob("*.py"):
        rel = Path("brain") / "tools" / source_file.name
        shutil.copy2(source_file, workspace / rel)
    body_script = workspace / "brain" / "tools" / "body_v1_tick_once.py"
    body_text = body_script.read_text(encoding="utf-8")
    body_text = body_text.replace('"headvoiceTimeoutSeconds": 25,', '"headvoiceTimeoutSeconds": 120,')
    body_script.write_text(body_text, encoding="utf-8")
    (workspace / "brain" / "tools" / "codex_idle_query.py").write_text(IDLE_PROVIDER_STUB, encoding="utf-8")
    for rel in [
        Path("brain") / "_state" / "lifecycle" / "controller-hot-read-state.json",
        Path("brain") / "_state" / "lifecycle" / "controller-daemon-state.json",
        Path("brain") / "_state" / "lifecycle" / "debug-context",
        Path("brain") / "_state" / "lifecycle" / "turn-state",
    ]:
        target = workspace / rel
        if target.is_dir():
            shutil.rmtree(target, ignore_errors=True)
        elif target.exists():
            target.unlink()
    return workspace


def seed_healthy_workspace(workspace: Path) -> None:
    conn = ctl.connect_db(workspace)
    runtime = ctl.ensure_runtime_defaults({})
    runtime["selfModel"] = {
        "currentPriorities": ["prove Stage 2 curiosity closure and reuse"],
        "activeWhats": ["Can canonical curiosity close through evidence and later reuse?"],
    }
    runtime["activeRoot"] = {
        "rootText": "Stage 2 curiosity proof",
        "rootKind": "situational_root",
    }
    runtime["wrapperFocus"] = {
        "title": "Stage 2 curiosity proof",
        "nextAction": "prove canonical curiosity loops close and later reuse",
    }
    runtime["messageReadiness"] = {"state": "resolved", "reason": "proof baseline is internal-only and bounded"}
    idle_state = runtime.get("idleCognition") if isinstance(runtime.get("idleCognition"), dict) else {}
    idle_state["enabled"] = True
    idle_state["surfaceCountToday"] = 0
    idle_state["surfaceCountDate"] = ctl.now_iso()[:10]
    idle_state["recentTitles"] = []
    idle_state["dreamCooldownUntil"] = ""
    idle_state["curiosityCooldownUntil"] = ""
    runtime["idleCognition"] = idle_state
    ctl.save_runtime_state(conn, runtime)
    ctl.upsert_turn_plan(
        conn,
        {
            "turnId": "turn-curiosity-proof-baseline",
            "sessionKey": ctl.HEARTBEAT_SESSION_KEY,
            "agentId": "main",
            "turnMode": ctl.TURN_MODE_DEFAULT,
            "authorityClass": ctl.AUTHORITY_DEFAULT,
            "verificationState": "verified",
            "promptHash": ctl.text_hash("curiosity proof baseline"),
            "promptPreview": "curiosity proof baseline",
            "planSummary": "curiosity proof baseline",
            "nextAction": "prove curiosity closure and reuse",
            "createdAt": ctl.now_iso(),
            "updatedAt": ctl.now_iso(),
        },
    )
    now = ctl.now_utc()
    sample_at = (now - timedelta(minutes=1)).astimezone(ctl.timezone.utc).isoformat().replace("+00:00", "Z")
    ctl.save_body_state_json(
        conn,
        "body/runtime_freshness_sample",
        {
            "available": True,
            "sourcePlanId": "heartbeat_check",
            "sourceRunId": "heartbeat-curiosity-proof-baseline",
            "sourceFinishedAt": sample_at,
            "freshnessCutoffAt": sample_at,
            "staleThresholdMinutes": 20,
            "sampleSize": 4,
            "staleRowsDropped": 0,
            "freshWindowEmpty": False,
            "latestObservedAt": sample_at,
            "latestFreshObservationAt": sample_at,
            "summary": "Fresh runtime window contains 4 row(s).",
        },
    )
    ctl.append_jsonl(
        workspace / ctl.GATEWAY_LIFECYCLE_EVENTS_REL,
        {
            "eventType": "gateway_recovered",
            "createdAt": ctl.now_iso(),
            "summary": "Gateway recovery verified.",
            "port": 18790,
        },
    )
    ctl.write_json_file(
        workspace / ctl.BACKVOICE_LIFECYCLE_STATE_REL,
        {
            "kind": "me_anna_backvoice_lifecycle_state_v1",
            "lane": "backvoice",
            "available": True,
            "phase": "reachable",
            "summary": "Backvoice is available.",
            "lastUpdatedAt": ctl.now_iso(),
        },
    )
    ctl.write_json_file(
        workspace / ctl.LAST_USER_ACTIVITY_REL,
        {
            "ts": (now - timedelta(minutes=180)).astimezone(ctl.timezone.utc).isoformat().replace("+00:00", "Z"),
            "updatedAt": ctl.now_iso(),
            "source": "curiosity-stage-proof",
        },
    )
    ctl.ensure_live_continuity_packet(
        conn,
        workspace,
        ctl.HEARTBEAT_SESSION_KEY,
        runtime,
        [],
        ctl.latest_visible_turn_plan(conn, ctl.HEARTBEAT_SESSION_KEY),
        {},
        source_lane="recovery",
        source_ref="curiosity-stage-proof",
        event_text="curiosity proof continuity emit",
        provenance_summary="curiosity proof continuity emit",
        uncertainty_class="mixed",
    )
    runtime = ctl.refresh_runtime_after_convergence_mutation(
        conn,
        workspace,
        session_key=ctl.HEARTBEAT_SESSION_KEY,
        review_context="read",
        source_ref="curiosity-stage-proof-baseline",
    )["runtime"]
    ctl.save_runtime_state(conn, runtime)


def run_controller_command(workspace: Path, command: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    if command == "status":
        result = ctl_runtime.status_get(workspace, payload if isinstance(payload, dict) else {})
        return result if isinstance(result, dict) else {}
    if command == "recover":
        result = ctl_runtime.recover_get(workspace, payload if isinstance(payload, dict) else {})
        return result if isinstance(result, dict) else {}
    controller = Path(__file__).resolve().with_name("me_anna_ctl.py")
    proc = subprocess.run(
        [sys.executable, str(controller), "--workspace", str(workspace), command],
        input=(json.dumps(payload, ensure_ascii=True) if payload is not None else ""),
        text=True,
        capture_output=True,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"{command} failed\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    parsed = json.loads(proc.stdout)
    if not isinstance(parsed, dict):
        raise RuntimeError(f"{command} returned non-object JSON")
    return parsed


def run_body_plan(workspace: Path, plan_id: str) -> dict[str, Any]:
    script = Path(__file__).resolve().with_name("body_v1_tick_once.py")
    proc = subprocess.run(
        [sys.executable, str(script), "--workspace", str(workspace), "--plan-id", plan_id],
        text=True,
        capture_output=True,
        encoding="utf-8",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"body_v1_tick_once.py --plan-id {plan_id} failed\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    parsed = json.loads(proc.stdout)
    if not isinstance(parsed, dict):
        raise RuntimeError("body_v1_tick_once.py returned non-object JSON")
    return parsed


def curiosity_bundle(workspace: Path) -> dict[str, Any]:
    status = run_controller_command(workspace, "status")
    recover = run_controller_command(workspace, "recover")
    persisted = ctl.read_json(workspace / ctl.CURIOSITY_STATE_REL, {})
    return {
        "status": status,
        "recover": recover,
        "persisted": persisted if isinstance(persisted, dict) else {},
    }


def normalize_curiosity_state_for_parity(state: dict[str, Any]) -> dict[str, Any]:
    normalized = json.loads(json.dumps(state or {}, ensure_ascii=True))
    if not isinstance(normalized, dict):
        return {}
    normalized["lastUpdatedAt"] = ""
    return normalized


def curiosity_parity_detail(workspace: Path) -> dict[str, Any]:
    captured = curiosity_bundle(workspace)
    status_state = captured["status"].get("curiosityState") if isinstance(captured["status"].get("curiosityState"), dict) else {}
    recover_state = captured["recover"].get("curiosityState") if isinstance(captured["recover"].get("curiosityState"), dict) else {}
    persisted_state = captured["persisted"]
    parity_ok = len(
        {
            ctl.stable_json_text(normalize_curiosity_state_for_parity(status_state)),
            ctl.stable_json_text(normalize_curiosity_state_for_parity(recover_state)),
            ctl.stable_json_text(normalize_curiosity_state_for_parity(persisted_state)),
        }
    ) == 1
    return {
        "parityOk": parity_ok,
        "statusCuriosityState": status_state,
        "recoverCuriosityState": recover_state,
        "persistedCuriosityState": persisted_state,
    }


def fetch_latest_reflection(conn: sqlite3.Connection, mode: str) -> dict[str, Any]:
    row = conn.execute(
        """
        SELECT reflection_id, session_key, mode, status, title, summary, question, detail_json, packet_id, scratch_path, created_at
        FROM idle_reflections
        WHERE mode = ?
        ORDER BY created_at DESC
        LIMIT 1;
        """,
        (mode,),
    ).fetchone()
    if not row:
        return {}
    detail = ctl.read_json_text_to_object(row["detail_json"], {})
    return {
        "reflectionId": str(row["reflection_id"]),
        "sessionKey": str(row["session_key"]),
        "mode": str(row["mode"]),
        "status": str(row["status"]),
        "title": str(row["title"]),
        "summary": str(row["summary"]),
        "question": str(row["question"]),
        "detail": detail if isinstance(detail, dict) else {},
        "packetId": str(row["packet_id"]),
        "scratchPath": str(row["scratch_path"]),
        "createdAt": str(row["created_at"]),
    }


def fetch_queue_for_reflection(conn: sqlite3.Connection, reflection_id: str) -> dict[str, Any]:
    row = conn.execute(
        """
        SELECT queue_id, reflection_id, session_key, mode, state, detail_json, created_at, updated_at
        FROM idle_deliberation_queue
        WHERE reflection_id = ?
        ORDER BY created_at DESC
        LIMIT 1;
        """,
        (reflection_id,),
    ).fetchone()
    if not row:
        return {}
    detail = ctl.read_json_text_to_object(row["detail_json"], {})
    return {
        "queueId": str(row["queue_id"]),
        "reflectionId": str(row["reflection_id"]),
        "sessionKey": str(row["session_key"]),
        "mode": str(row["mode"]),
        "state": str(row["state"]),
        "detail": detail if isinstance(detail, dict) else {},
        "createdAt": str(row["created_at"]),
        "updatedAt": str(row["updated_at"]),
    }


def count_operator_messages(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT COUNT(*) AS count FROM operator_messages;").fetchone()
    return int(row["count"] or 0) if row else 0


def mirror_paths_exist(workspace: Path) -> dict[str, bool]:
    paths = [
        ctl.HEADVOICE_LATEST_REL,
        ctl.HEADVOICE_OUTBOX_REL,
        ctl.HEADVOICE_MAIN_CONTRACT_JSON_REL,
        ctl.HEADVOICE_MAIN_CONTRACT_MD_REL,
        ctl.HEADVOICE_CONSUMED_REL,
    ]
    return {str(path): (workspace / path).exists() for path in paths}


def run_stage2_workspace(source_workspace: Path) -> tuple[Path, list[CaseResult]]:
    workspace = make_workspace("curiosity-stage-proof-", source_workspace)
    seed_healthy_workspace(workspace)
    conn = ctl.connect_db(workspace)

    baseline = curiosity_parity_detail(workspace)
    baseline_ok = (
        baseline["parityOk"]
        and baseline["statusCuriosityState"].get("closedLoopCount") == 0
        and baseline["statusCuriosityState"].get("reusedLoopCount") == 0
    )
    cases: list[CaseResult] = [
        CaseResult(
            "baseline_curiosity_state_empty",
            baseline_ok,
            {
                "workspace": str(workspace),
                **baseline,
            },
        )
    ]

    body_result = run_body_plan(workspace, "internal_voice_tick")
    body_idle = (
        body_result.get("run", {}).get("result", {}).get("idleCognition")
        if isinstance(body_result.get("run", {}).get("result", {}), dict)
        else {}
    )
    reflection_1 = fetch_latest_reflection(conn, "curiosity")
    queue_1 = fetch_queue_for_reflection(conn, ctl.coerce_text(reflection_1.get("reflectionId")))
    loop_1 = ctl.fetch_curiosity_loop(conn, ctl.coerce_text((body_idle or {}).get("curiosityLoop", {}).get("loopId")))
    bridge_ok = (
        body_result.get("status") == "PASS"
        and isinstance(body_idle, dict)
        and body_idle.get("controllerCommand") == "idle-cognition-tick"
        and body_idle.get("source") == "controller_idle_cognition"
        and body_idle.get("selectedMode") == "curiosity"
        and reflection_1.get("mode") == "curiosity"
        and queue_1.get("state") == "pending_backvoice"
        and ctl.coerce_text(queue_1.get("queueId")) == ctl.coerce_text((loop_1 or {}).get("sourceQueueId"))
        and count_operator_messages(conn) == 0
    )
    cases.append(
        CaseResult(
            "scheduler_bridge_activates_canonical_curiosity",
            bridge_ok,
            {
                "workspace": str(workspace),
                "bodyResult": body_result,
                "reflection": reflection_1,
                "queue": queue_1,
                "loop": loop_1,
            },
        )
    )

    loop_1_id = ctl.coerce_text((loop_1 or {}).get("loopId"))
    world_record = run_controller_command(
        workspace,
        "record-world-observation",
        {
            "sourceLoopId": loop_1_id,
            "sourceClass": "local",
            "label": "workspace-proof-grounding",
            "summary": "Local workspace grounding confirms the bounded uncertainty was real and controller-visible.",
            "observationClass": "status",
            "evidenceStatus": "runtime_inference",
            "confidence": 0.9,
        },
    )
    loop_1_updated = ctl.fetch_curiosity_loop(conn, loop_1_id)
    first_loop_ok = (
        world_record.get("status") == "PASS"
        and ctl.coerce_text((world_record.get("observation") or {}).get("admissionStatus")) == "active"
        and ctl.coerce_text((loop_1_updated or {}).get("state")) == "update_realized"
        and bool(loop_1_updated.get("outwardFacing"))
        and ctl.coerce_text(loop_1_updated.get("targetDomain")) == "workspace"
    )
    cases.append(
        CaseResult(
            "first_outward_loop_closes_through_local_world_observation",
            first_loop_ok,
            {
                "workspace": str(workspace),
                "worldRecord": world_record,
                "loop": loop_1_updated,
            },
        )
    )

    world_reuse = run_controller_command(
        workspace,
        "record-world-observation",
        {
            "sourceLoopId": loop_1_id,
            "sourceClass": "local",
            "label": "workspace-proof-reuse",
            "summary": "The grounded workspace fact is explicitly reused to keep later controller choices bounded.",
            "observationClass": "status",
            "evidenceStatus": "runtime_inference",
            "confidence": 0.9,
        },
    )
    loop_1_reused = ctl.fetch_curiosity_loop(conn, loop_1_id)
    reuse_ok = (
        world_reuse.get("status") == "PASS"
        and ctl.coerce_text((loop_1_reused or {}).get("state")) == "reused"
        and bool(ctl.coerce_text((loop_1_reused or {}).get("reuseSummary")))
    )
    cases.append(
        CaseResult(
            "explicit_behavioral_reuse_advances_prior_loop",
            reuse_ok,
            {
                "workspace": str(workspace),
                "worldReuse": world_reuse,
                "loop": loop_1_reused,
            },
        )
    )

    second_curiosity = run_controller_command(
        workspace,
        "idle-cognition-tick",
        {
            "profile": "monitor",
            "signals": [],
            "sessionKey": ctl.HEARTBEAT_SESSION_KEY,
            "source": "curiosity-stage-proof",
            "force": True,
        },
    )
    loop_2_id = ctl.coerce_text((second_curiosity.get("curiosityLoop") or {}).get("loopId"))
    reciprocity_record = run_controller_command(
        workspace,
        "record-reciprocity-observation",
        {
            "sourceLoopId": loop_2_id,
            "sessionKey": ctl.HEARTBEAT_SESSION_KEY,
            "eventType": "quality_observation",
            "initiativeClass": "manual_review",
            "reasonClass": "manual_observation",
            "summary": "Operator repair quality is strong enough to ground the contradiction as resolved.",
            "state": "observed",
            "answerQualityClass": "strong",
            "repairQualityClass": "strong",
            "disagreementClass": "resolved",
            "proposalPressure": "low",
            "replySource": "operator",
            "replyOverlapScore": 0.92,
            "transcriptOverlapScore": 0.91,
            "shouldPause": False,
        },
    )
    loop_2 = ctl.fetch_curiosity_loop(conn, loop_2_id)
    second_loop_ok = (
        second_curiosity.get("status") == "PASS"
        and second_curiosity.get("selectedMode") == "curiosity"
        and reciprocity_record.get("status") == "PASS"
        and ctl.coerce_text((loop_2 or {}).get("state")) == "update_realized"
        and ctl.coerce_text((loop_2 or {}).get("targetDomain")) == "operator"
        and bool(loop_2.get("outwardFacing"))
    )
    cases.append(
        CaseResult(
            "second_outward_loop_closes_through_operator_reciprocity",
            second_loop_ok,
            {
                "workspace": str(workspace),
                "secondCuriosity": second_curiosity,
                "reciprocityRecord": reciprocity_record,
                "loop": loop_2,
            },
        )
    )

    pre_dream_state = curiosity_parity_detail(workspace)
    dream_result = run_controller_command(
        workspace,
        "dream-cycle",
        {
            "force": True,
            "sessionKey": ctl.HEARTBEAT_SESSION_KEY,
            "source": "curiosity-stage-proof",
        },
    )
    post_dream_state = curiosity_parity_detail(workspace)
    dream_ok = (
        dream_result.get("status") == "PASS"
        and pre_dream_state["parityOk"]
        and post_dream_state["parityOk"]
        and pre_dream_state["statusCuriosityState"].get("closedLoopCount") == post_dream_state["statusCuriosityState"].get("closedLoopCount")
        and pre_dream_state["statusCuriosityState"].get("reusedLoopCount") == post_dream_state["statusCuriosityState"].get("reusedLoopCount")
    )
    cases.append(
        CaseResult(
            "dream_remains_non_counting_for_stage2",
            dream_ok,
            {
                "workspace": str(workspace),
                "dreamResult": dream_result,
                "preDreamCuriosityState": pre_dream_state["statusCuriosityState"],
                "postDreamCuriosityState": post_dream_state["statusCuriosityState"],
            },
        )
    )

    compatibility = mirror_paths_exist(workspace)
    consumed = ctl.read_json(workspace / ctl.HEADVOICE_CONSUMED_REL, {})
    contract_json = ctl.read_json(workspace / ctl.HEADVOICE_MAIN_CONTRACT_JSON_REL, {})
    final_parity = curiosity_parity_detail(workspace)
    final_state = final_parity["statusCuriosityState"]
    compat_ok = (
        final_parity["parityOk"]
        and all(compatibility.values())
        and ctl.coerce_text((consumed or {}).get("last_loader_status")) == "skipped"
        and ctl.coerce_text((consumed or {}).get("last_loader_reason")) == "controller_queue_owned"
        and ctl.coerce_text(((contract_json.get("autoMainConsumption") if isinstance(contract_json.get("autoMainConsumption"), dict) else {}) or {}).get("reason")) == "controller_queue_owned"
        and final_state.get("closedLoopCount", 0) >= 2
        and final_state.get("reusedLoopCount", 0) >= 1
        and bool(final_state.get("latestOutwardLoop"))
        and final_state.get("stage2ProofReadiness") == "ready"
        and count_operator_messages(conn) == 0
    )
    cases.append(
        CaseResult(
            "headvoice_compatibility_mirrors_without_regaining_authority",
            compat_ok,
            {
                "workspace": str(workspace),
                "compatibilityPaths": compatibility,
                "consumed": consumed,
                "mainContract": contract_json,
                "finalCuriosityParity": final_parity,
                "operatorMessageCount": count_operator_messages(conn),
            },
        )
    )

    return workspace, cases


def write_report(report_workspace: Path, report: dict[str, Any]) -> Path:
    stamp = ctl.now_utc().strftime("%Y%m%d-%H%M%S")
    target = report_workspace / "brain" / "_state" / "reports" / f"curiosity-stage-proof-{stamp}.json"
    ctl.write_json_file(target, report)
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Stage 2 curiosity proof matrix.")
    parser.add_argument("--workspace", default=str(repo_workspace()))
    args = parser.parse_args()
    source_workspace = Path(args.workspace).resolve()
    proof_workspace, cases = run_stage2_workspace(source_workspace)
    passed = sum(1 for case in cases if case.ok)
    overall_ok = passed == len(cases)
    report = {
        "kind": "me_anna_curiosity_stage_proof_v1",
        "generatedAt": ctl.now_iso(),
        "workspace": str(source_workspace),
        "proofWorkspace": str(proof_workspace),
        "stage": "curious",
        "overallStatus": "PASS" if overall_ok else "FAIL",
        "allowedClaim": "endogenously curious" if overall_ok else "controller-grounded aware system",
        "caseCount": len(cases),
        "passedCount": passed,
        "cases": [
            {
                "name": case.name,
                "ok": case.ok,
                "detail": case.detail,
            }
            for case in cases
        ],
    }
    report_path = write_report(source_workspace, report)
    print(json.dumps({**report, "reportPath": str(report_path)}, ensure_ascii=True, indent=2))
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
