#!/usr/bin/env python3
"""Owner-lease enforcement selftest."""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import tempfile
from argparse import Namespace

import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def write_device(home: pathlib.Path, device_id: str) -> None:
    write_json(
        home / ".openclaw-fastlane" / "identity" / "device.json",
        {
            "version": 1,
            "deviceId": device_id,
            "createdAtMs": 0,
        },
    )


def minimal_failover_policy() -> dict:
    return {
        "kind": "me_anna_failover_policy_v1",
        "version": 1,
        "singleLiveOwnerRequired": True,
        "identitySwapAllowed": False,
        "automaticModelOrAuthSwapAllowed": False,
        "operatorNoticeOnActingModeChange": True,
        "operatorNoticeOnConsequencePostureChange": True,
        "actingModes": {
            "healthy": "main_execute",
            "backvoice_degraded": "main_without_backvoice",
            "gateway_degraded": "main_guarded_execute",
            "main_degraded": "main_guarded_execute",
            "main_unavailable": "backvoice_advisory_only",
        },
        "consequencePostures": {
            "healthy": "normal",
            "backvoice_degraded": "normal",
            "gateway_degraded": "guarded_transport",
            "main_degraded": "guarded_interactive",
            "main_unavailable": "hold_external_consequence",
        },
        "ownerLease": {
            "leaseAnchor": "bundle_root",
            "authoritativeFileName": "owner-lease.json",
            "authoritativeEventsFileName": "owner-lease-events.jsonl",
            "standbyMode": "read_only",
            "manualCutoverRequired": True,
            "allowManualForcedClaim": True,
            "enforcedActionClasses": [
                "main_execution",
                "operator_delivery",
                "gateway_activation",
                "healing_mutation",
            ],
        },
    }


def main() -> int:
    failures: list[str] = []
    original_userprofile = os.environ.get("USERPROFILE", "")
    original_home = os.environ.get("HOME", "")
    temp_root = pathlib.Path(tempfile.mkdtemp(prefix="owner-lease-selftest-"))
    try:
        workspace = temp_root / "workspace"
        bundle_root = temp_root / "bundle"
        home_one = temp_root / "home-one"
        home_two = temp_root / "home-two"
        for path in (workspace / "brain" / "config", workspace / "brain" / "_state" / "lifecycle", bundle_root, home_one, home_two):
            path.mkdir(parents=True, exist_ok=True)
        write_json(workspace / "brain" / "config" / "me_anna_failover_policy.json", minimal_failover_policy())
        write_json(
            workspace / "brain" / "config" / "me_anna_exact_recovery_policy.json",
            {
                "kind": "me_anna_exact_recovery_policy_v1",
                "enabled": True,
                "offsiteRoot": str(bundle_root),
                "latestDirName": "latest",
                "historyDirName": "history",
                "bundleBaseName": "me-anna-exact-recovery",
                "bundleManifestName": "me-anna-exact-recovery.manifest.json",
                "historyRetentionCount": 7,
                "maxBundleAgeHours": 24,
                "rotateOnManifestChange": True,
                "rotateOnAgeExpiry": True,
                "crypto": {"mode": "age_passphrase", "provider": "pyrage", "pythonPackageSpec": "pyrage==1.3.0", "allowTestStub": True},
                "dpapiSecret": {"relativePath": ".openclaw-fastlane\\secrets\\me-anna-exact-recovery-passphrase.dpapi.json", "entropyLabel": "me_anna_exact_recovery_passphrase_v1"},
                "bundleLayout": {
                    "fullSaveRelative": "private-state\\full-save",
                    "bootstrapManifestRelative": "brain\\config\\me_anna_host_bootstrap_manifest.json",
                    "taskTemplatesRelative": "brain\\config\\windows_task_templates",
                },
                "exactnessProfile": {
                    "knownOrganRecoveryOnly": True,
                    "forbidArbitrarySelfRebuild": True,
                    "requiresBackvoiceFunctionality": True,
                    "requiresPostRestoreBackvoiceDrill": True,
                    "dreamArtifactsIncludedWhenPersisted": True,
                    "constitutiveOrganIds": [],
                    "scheduledTaskPrimaryTaskNames": [],
                    "startupFallbackAllowedTaskNames": [],
                    "outOfScope": [],
                },
            },
        )
        write_json(
            workspace / "brain" / "config" / "me_anna_self_topology_registry.json",
            {
                "kind": "me_anna_self_topology_registry_v1",
                "version": 1,
                "summary": "owner lease selftest topology",
                "organs": [],
            },
        )
        write_device(home_one, "device-one")
        write_device(home_two, "device-two")

        conn = me_anna_ctl.connect_db(workspace)
        try:
            original_parse_json_stdin = me_anna_ctl.parse_json_stdin
            os.environ["USERPROFILE"] = str(home_one)
            os.environ["HOME"] = str(home_one)
            bootstrap = me_anna_ctl.cmd_owner_lease_bootstrap_live(
                Namespace(workspace=str(workspace), bundle_root=str(bundle_root))
            )
            owner_one_device_id = me_anna_ctl.coerce_text(((bootstrap.get("ownerLeaseState") or {}) if isinstance(bootstrap.get("ownerLeaseState"), dict) else {}).get("ownerDeviceId"))
            expect(bootstrap.get("status") == "PASS", "bootstrap-live should succeed for first device", failures)
            expect(
                owner_one_device_id == "device-one",
                "bootstrap-live should record the first local device identity as owner",
                failures,
            )

            review_one = me_anna_ctl.cmd_owner_lease_review(
                Namespace(workspace=str(workspace), bundle_root=str(bundle_root))
            )
            owner_state_one = review_one.get("ownerLeaseState") if isinstance(review_one.get("ownerLeaseState"), dict) else {}
            expect(bool(owner_state_one.get("localActivationAllowed")), "owner device should have activation allowed", failures)
            expect(me_anna_ctl.coerce_text(owner_state_one.get("localRoleState")) == "active_owner", "owner device should be active_owner", failures)

            os.environ["USERPROFILE"] = str(home_two)
            os.environ["HOME"] = str(home_two)
            review_two = me_anna_ctl.cmd_owner_lease_review(
                Namespace(workspace=str(workspace), bundle_root=str(bundle_root))
            )
            owner_state_two = review_two.get("ownerLeaseState") if isinstance(review_two.get("ownerLeaseState"), dict) else {}
            owner_two_device_id = me_anna_ctl.coerce_text(owner_state_two.get("localDeviceId"))
            expect(not bool(owner_state_two.get("localActivationAllowed")), "second device should be standby", failures)
            expect(me_anna_ctl.coerce_text(owner_state_two.get("localRoleState")) == "standby", "second device should have standby role", failures)

            blocked_gate = me_anna_ctl.owner_lease_gate(owner_state_two, "main_execution")
            expect(not bool(blocked_gate.get("allowed")), "standby device should be blocked for main_execution", failures)
            blocked_delivery = me_anna_ctl.owner_lease_gate(owner_state_two, "operator_delivery")
            expect(not bool(blocked_delivery.get("allowed")), "standby device should be blocked for operator_delivery", failures)
            blocked_gateway = me_anna_ctl.owner_lease_gate(owner_state_two, "gateway_activation")
            expect(not bool(blocked_gateway.get("allowed")), "standby device should be blocked for gateway_activation", failures)
            blocked_healing = me_anna_ctl.owner_lease_gate(owner_state_two, "healing_mutation")
            expect(not bool(blocked_healing.get("allowed")), "standby device should be blocked for healing_mutation", failures)

            me_anna_ctl.parse_json_stdin = lambda: {"prompt": "hello from standby", "sessionKey": "agent:main:telegram:direct:test"}
            blocked_turn = me_anna_ctl.cmd_turn_start(Namespace(workspace=str(workspace)))
            expect(blocked_turn.get("status") == "FAIL", "standby device should block turn-start main execution", failures)

            me_anna_ctl.parse_json_stdin = lambda: {"dryRun": False}
            blocked_delivery_cmd = me_anna_ctl.cmd_deliver_operator_messages(Namespace(workspace=str(workspace)))
            expect(blocked_delivery_cmd.get("status") == "FAIL", "standby device should block operator delivery command", failures)

            me_anna_ctl.parse_json_stdin = lambda: {"dryRun": False, "executeActions": True, "immediateNotices": True}
            blocked_healing_cmd = me_anna_ctl.cmd_healing_cycle(Namespace(workspace=str(workspace)))
            expect(blocked_healing_cmd.get("status") == "FAIL", "standby device should block healing mutation command", failures)

            me_anna_ctl.parse_json_stdin = lambda: {}
            blocked_gateway_cmd = me_anna_ctl.cmd_normalize_gateway_supervision(Namespace(workspace=str(workspace)))
            expect(blocked_gateway_cmd.get("status") == "FAIL", "standby device should block gateway normalization command", failures)

            denied_claim = me_anna_ctl.cmd_owner_lease_claim(
                Namespace(workspace=str(workspace), bundle_root=str(bundle_root), force=False)
            )
            expect(denied_claim.get("status") == "FAIL", "second device claim should fail without force", failures)

            current_two_device_id = me_anna_ctl.coerce_text(me_anna_ctl.load_local_device_identity().get("deviceId"))
            forced_claim = me_anna_ctl.cmd_owner_lease_claim(
                Namespace(workspace=str(workspace), bundle_root=str(bundle_root), force=True)
            )
            forced_state = forced_claim.get("ownerLeaseState") if isinstance(forced_claim.get("ownerLeaseState"), dict) else {}
            expect(forced_claim.get("status") == "PASS", "forced claim should succeed on second device", failures)
            expect(me_anna_ctl.coerce_text(forced_state.get("ownerDeviceId")) == current_two_device_id, "forced claim should move ownership to the current second-device identity", failures)
            expect(me_anna_ctl.coerce_text(forced_state.get("supersededOwnerDeviceId")) == owner_one_device_id, "forced claim should record the prior owner device id as superseded", failures)

            os.environ["USERPROFILE"] = str(home_one)
            os.environ["HOME"] = str(home_one)
            denied_release = me_anna_ctl.cmd_owner_lease_release(
                Namespace(workspace=str(workspace), bundle_root=str(bundle_root), reason="")
            )
            expect(denied_release.get("status") == "FAIL", "non-owner release should fail", failures)

            os.environ["USERPROFILE"] = str(home_two)
            os.environ["HOME"] = str(home_two)
            released = me_anna_ctl.cmd_owner_lease_release(
                Namespace(workspace=str(workspace), bundle_root=str(bundle_root), reason="selftest_release")
            )
            released_state = released.get("ownerLeaseState") if isinstance(released.get("ownerLeaseState"), dict) else {}
            expect(released.get("status") == "PASS", "owner release should succeed for current owner", failures)
            expect(me_anna_ctl.coerce_text(released_state.get("leaseStatus")) == "released", "release should set leaseStatus=released", failures)
            expect(not bool(released_state.get("localActivationAllowed")), "released lease should not allow activation until manual claim", failures)
        finally:
            me_anna_ctl.parse_json_stdin = original_parse_json_stdin
            conn.close()
            os.environ["USERPROFILE"] = original_userprofile
            os.environ["HOME"] = original_home
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)

    if failures:
        print(f"FAIL {len(failures)}")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS owner_lease_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
