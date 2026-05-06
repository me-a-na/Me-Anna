#!/usr/bin/env python3
"""Focused proof for WB-002 OpenClaw workbench task evidence."""

from __future__ import annotations

import json
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import me_anna_dreamer_lite_rollout as p23
import me_anna_dreamerv3_candidate as p24
import me_anna_openclaw_workbench_task_env as task_env
import me_anna_organ_surface_catalog as catalog
import me_anna_procedural_execution_allowlist as allowlist
import me_anna_procedural_schema_registry as schema_registry
import me_anna_surface_opening as surfaces
import me_anna_temporal_prior_compiler as p21
import me_anna_turn_experience_trace as p15
import me_anna_workbench_trajectory as trajectory_mod


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def action_names(trace: dict) -> set[str]:
    actions = (trace.get("actionTrace") or {}).get("actions")
    return {
        str(item.get("action"))
        for item in (actions if isinstance(actions, list) else [])
        if isinstance(item, dict)
    }


def main() -> int:
    failures: list[str] = []
    root = pathlib.Path(tempfile.mkdtemp(prefix="wb002-openclaw-workbench-"))
    try:
        registry = schema_registry.refresh_registry_state(
            root,
            action_kinds=[],
            due_task_classes=[],
            consult_registry={},
        )
        prepare_schema = schema_registry.workbench_task_schema_id("openclaw_workbench_task_prepare")
        execute_schema = schema_registry.workbench_task_schema_id("openclaw_workbench_task_execute")
        require(bool(schema_registry.find_entry(registry, prepare_schema)), "registry must expose workbench prepare schema", failures)
        require(bool(schema_registry.find_entry(registry, execute_schema)), "registry must expose workbench execute schema", failures)

        gate = allowlist.refresh_state(root, registry)
        prepare_gate = allowlist.evaluate_route_allowlist(
            root,
            schema_id_value=prepare_schema,
            authority_class="safe_prepare",
            turn_mode="foreground",
            backvoice_required=False,
            route_primary_family="workbench",
        )
        require(gate.get("disabledCount", 0) >= 2, f"allowlist must keep workbench entries disabled: {gate}", failures)
        require(prepare_gate.get("allowed") is False, f"workbench prepare must not be executable in WB-002: {prepare_gate}", failures)
        require(prepare_gate.get("reasonClass") == "disabled", f"disabled gate expected: {prepare_gate}", failures)

        envelope = task_env.build_task_envelope(
            objective="Build a bounded OpenClaw-native workbench task environment without granting speaker, truth, commit, scheduling, model-training, or live mutation authority.",
            operator_ref="operator:wb002",
            request_ref="request:wb002",
            target_boundary_id="timed_action_contract_boundary",
            read_scope=["PLANS.md", "docs/ME_ANNA_PHASE_12_13_PROBLEM_FIX_LEDGER_2026-04-24.md", "brain/tools/me_anna_ctl_core.py"],
            write_scope=["brain/tools/me_anna_openclaw_workbench_task_env.py", "brain/tools/me_anna_workbench_trajectory.py"],
            rollback_boundary="Temp workspace/local static fixture only; no live controller mutation.",
            required_tests=["openclaw_workbench_task_env_selftest.py", "python -m py_compile", "git diff --check"],
            verifier_target="openclaw_workbench_task_env_selftest",
            created_at="2026-05-06T10:00:00Z",
        )
        task_env.persist_task_envelope(root, envelope)
        require(envelope.get("proceduralSchemaId") == prepare_schema, f"envelope schema id mismatch: {envelope}", failures)
        for law_id in task_env.REQUIRED_LAW_IDS:
            require(law_id in envelope.get("acceptedLawIds", []), f"missing required law id: {law_id}", failures)
        require("p24_005_no_direct_literal_due_lane" in envelope.get("acceptedLawIds", []), "P24-005 direct-literal due law must be present", failures)
        require("no_script_stdout_operator_facing_delivery" in envelope.get("forbiddenShortcutIds", []), "no script stdout shortcut must be forbidden", failures)
        authority = envelope.get("authority") if isinstance(envelope.get("authority"), dict) else {}
        for key in (
            "maySpeak",
            "mayCommitTruth",
            "mayMutateLiveControllerTruth",
            "mayScheduleOperatorFacingDueContent",
            "mayTrainDreamerV3",
            "mayActivateP25",
        ):
            require(authority.get(key) is False, f"envelope authority must keep {key}=False: {authority}", failures)
        for hook in (
            "p15TurnExperienceTrace",
            "proposalCompiler",
            "evaluationPlan",
            "commitDecision",
            "operatorEvolutionContract",
            "imaginarium",
            "temporalPrior",
            "hermesDonorRegistry",
            "dreamerLite",
            "dreamerV3",
            "p25NeuralCfc",
        ):
            require(hook in envelope.get("downstreamEvidenceHooks", {}), f"missing downstream hook: {hook}", failures)

        trajectory = trajectory_mod.build_trajectory(
            task_envelope=envelope,
            tool_actions=[
                {"tool": "read", "path": "brain/tools/me_anna_openclaw_workbench_task_env.py", "result": "observed"},
                {"tool": "test", "command": "python brain/tools/openclaw_workbench_task_env_selftest.py", "result": "PASS"},
            ],
            observations=[
                {"ref": "openclaw_workbench_task_surface", "summary": "Task envelope stayed evidence-only."},
                {"ref": "workbench_trajectory_surface", "summary": "Trajectory exposed clean outcome refs."},
            ],
            diff_summary="WB-002 local/static fixture records no live diff mutation.",
            file_refs=["brain/tools/me_anna_openclaw_workbench_task_env.py", "brain/tools/me_anna_workbench_trajectory.py"],
            tests_run=["openclaw_workbench_task_env_selftest.py", "python -m py_compile", "git diff --check"],
            verifier_result={"status": "PASS", "passed": True, "verifier": "wb002_static_fixture"},
            outcome_class="proof_passed",
            contamination_status="clean",
            started_at="2026-05-06T10:00:00Z",
            completed_at="2026-05-06T10:02:30Z",
        )
        trajectory_mod.persist_trajectory(root, trajectory)
        require(trajectory.get("dtSeconds") == 150.0, f"trajectory dt must be exact: {trajectory}", failures)
        require(trajectory.get("rewardProxy") == 1.0, f"trajectory reward must reflect verifier pass: {trajectory}", failures)
        require(trajectory.get("cleanForP23P24") is True, f"clean trajectory must be marked consumable: {trajectory}", failures)
        traj_authority = trajectory.get("authority") if isinstance(trajectory.get("authority"), dict) else {}
        require(traj_authority.get("mayExecuteTools") is False, f"trajectory must not execute tools: {traj_authority}", failures)
        require(trajectory.get("activatesDreamerV3") is False and trajectory.get("activatesP25") is False, f"trajectory must not activate models: {trajectory}", failures)

        base_deck = {"workspace": str(root), "sourceCatalog": {"workspace": str(root)}}
        opened = surfaces.open_selected_surfaces(
            base_deck,
            {
                "surfaceIds": [
                    task_env.WORKBENCH_TASK_SURFACE_ID,
                    trajectory_mod.WORKBENCH_TRAJECTORY_SURFACE_ID,
                ]
            },
        )
        selected = opened
        require(
            task_env.WORKBENCH_TASK_SURFACE_ID in selected.get("openedSurfaceIds", []),
            f"task surface must open: {opened}",
            failures,
        )
        require(
            trajectory_mod.WORKBENCH_TRAJECTORY_SURFACE_ID in selected.get("openedSurfaceIds", []),
            f"trajectory surface must open: {opened}",
            failures,
        )
        catalog_task = catalog.open_surface(base_deck, task_env.WORKBENCH_TASK_SURFACE_ID) or {}
        catalog_traj = catalog.open_surface(base_deck, trajectory_mod.WORKBENCH_TRAJECTORY_SURFACE_ID) or {}
        require("openclawWorkbenchTaskSurface" in catalog_task, f"catalog must wrap task surface: {catalog_task}", failures)
        require("workbenchTrajectorySurface" in catalog_traj, f"catalog must wrap trajectory surface: {catalog_traj}", failures)

        bundle = {
            "turnId": "wb002-turn",
            "sessionKey": "agent:main:main",
            "createdAt": "2026-05-06T10:03:00Z",
            "prompt": "WB-002 local static proof",
            "assistantText": "WB-002 local/static proof complete.",
            "selectedEvidenceDeck": {"openedSurfaceIds": [task_env.WORKBENCH_TASK_SURFACE_ID, trajectory_mod.WORKBENCH_TRAJECTORY_SURFACE_ID]},
            "openclawWorkbenchTaskSurface": task_env.surface_payload(base_deck),
            "workbenchTrajectorySurface": trajectory_mod.surface_payload(base_deck),
            "visibleAnswerValidation": {"status": "PASS"},
        }
        trace = p15.compile_turn_experience_trace(bundle, compiled_at="2026-05-06T10:03:10Z")
        names = action_names(trace)
        require("workbench_task_prepare" in names, f"P15 must record workbench task action: {trace}", failures)
        require("workbench_trajectory_record" in names, f"P15 must record workbench trajectory action: {trace}", failures)

        temporal = p21.compile_temporal_priors(root, compiled_at="2026-05-06T10:04:00Z")
        require(temporal.get("activatesNeuralCfC") is False, f"P21 must not activate neural CfC: {temporal}", failures)
        temporal_sources = {
            kind
            for prior in temporal.get("updatedPriors", [])
            for kind in (prior.get("sourceKinds") if isinstance(prior, dict) and isinstance(prior.get("sourceKinds"), list) else [])
        }
        require("workbench_trajectory" in temporal_sources, f"P21 must consume workbench trajectory timing signal: {temporal}", failures)

        rollouts = p23.compile_rollouts(root, compiled_at="2026-05-06T10:05:00Z")
        require(rollouts.get("activatesDreamerV3") is False, f"P23 must not activate DreamerV3: {rollouts}", failures)
        rollout_state = rollouts.get("state") if isinstance(rollouts.get("state"), dict) else {}
        rollout_records = rollout_state.get("rolloutsByKey") if isinstance(rollout_state.get("rolloutsByKey"), dict) else {}
        require(
            any("workbench_trajectory" in (item.get("sourceKinds") if isinstance(item, dict) and isinstance(item.get("sourceKinds"), list) else []) for item in rollout_records.values()),
            f"P23 must produce a workbench trajectory rollout source: {rollouts}",
            failures,
        )

        candidate = p24.compile_candidate_dataset(root, compiled_at="2026-05-06T10:06:00Z")
        require(candidate.get("activatesDreamerV3") is False, f"P24 must not activate DreamerV3: {candidate}", failures)
        require(candidate.get("activatesNeuralCfC") is False, f"P24 must not activate neural CfC: {candidate}", failures)
        dataset = candidate.get("dataset") if isinstance(candidate.get("dataset"), dict) else {}
        examples = dataset.get("examplesByKey") if isinstance(dataset.get("examplesByKey"), dict) else {}
        wb_examples = [item for item in examples.values() if isinstance(item, dict) and item.get("sourceKind") == "workbench_trajectory"]
        require(wb_examples, f"P24 must compile workbench trajectory examples: {dataset}", failures)
        require(
            all(item.get("labelQuality") == p24.QUALITY_OBSERVED_TRANSITION for item in wb_examples),
            f"clean workbench trajectories must be observed transitions: {wb_examples}",
            failures,
        )
        p25 = (candidate.get("evaluation") or {}).get("p25NeuralCfCReadiness") if isinstance(candidate.get("evaluation"), dict) else {}
        require(p25.get("status") == p24.STATUS_BLOCKED_INSUFFICIENT_DATA, f"P25 must remain blocked: {p25}", failures)

        if failures:
            print("FAIL openclaw_workbench_task_env_selftest")
            for failure in failures:
                print(f"- {failure}")
            return 1
        print("PASS openclaw_workbench_task_env_selftest")
        return 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
