#!/usr/bin/env python3
"""Backvoice gateway supervision normalization regression selftest."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def base_runtime() -> dict:
    runtime = me_anna_ctl.default_runtime_state({})
    runtime = me_anna_ctl.ensure_runtime_defaults(runtime)
    runtime["backvoiceGatewayGuardianState"] = {
        "available": True,
        "running": False,
        "summary": "Backvoice gateway guardian is retired under WinSW supervision.",
    }
    return runtime


def duplicate_service_state() -> dict:
    return {
        "kind": "me_anna_backvoice_gateway_service_state_v1",
        "manager": "winsw_service",
        "serviceExists": True,
        "serviceStarted": True,
        "serviceState": "Running",
        "servicePath": "C:\\fake\\MEAnnaBackvoiceGateway.exe",
        "serviceUser": ".\\Ceausexu",
        "winswExeExists": True,
        "winswConfigExists": True,
        "serviceDirectLaunchConfigured": True,
        "scheduledTaskEnabled": False,
        "singleLiveOwner": False,
        "gatewayHealthy": True,
        "warnings": ["backvoice_gateway_duplicate_live_owner"],
        "summary": "Backvoice gateway service is installed under WinSW and running. Active service warnings: backvoice gateway duplicate live owner.",
        "compliant": False,
    }


def clean_service_state() -> dict:
    return {
        "kind": "me_anna_backvoice_gateway_service_state_v1",
        "manager": "winsw_service",
        "serviceExists": True,
        "serviceStarted": True,
        "serviceState": "Running",
        "servicePath": "C:\\fake\\MEAnnaBackvoiceGateway.exe",
        "serviceUser": ".\\Ceausexu",
        "winswExeExists": True,
        "winswConfigExists": True,
        "serviceDirectLaunchConfigured": True,
        "scheduledTaskEnabled": False,
        "singleLiveOwner": True,
        "gatewayHealthy": True,
        "warnings": [],
        "summary": "Backvoice gateway service is installed under WinSW and running.",
        "compliant": True,
    }


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="backvoice-gateway-supervision-"))
    conn = me_anna_ctl.connect_db(workspace)

    original_build_service_state = me_anna_ctl.build_backvoice_gateway_service_state
    original_build_guardian_state = me_anna_ctl.build_backvoice_gateway_guardian_runtime
    original_backvoice_runtime = me_anna_ctl.backvoice_gateway.build_runtime_state
    original_action = me_anna_ctl.run_backvoice_gateway_supervision_action
    original_refresh_runtime = me_anna_ctl.refresh_runtime_after_convergence_mutation
    original_build_owner_lease_state_runtime = me_anna_ctl.build_owner_lease_state_runtime
    original_owner_lease_gate = me_anna_ctl.owner_lease_gate
    try:
        state = {"normalized": False}

        def fake_refresh_runtime(*args, **kwargs):
            return {"runtime": base_runtime()}

        me_anna_ctl.refresh_runtime_after_convergence_mutation = fake_refresh_runtime
        me_anna_ctl.build_owner_lease_state_runtime = lambda _workspace: {
            "localRoleState": "active_owner",
            "localActivationAllowed": True,
            "summary": "Local device is the active owner.",
            "authoritativeLeasePath": "bundle/owner-lease.json",
            "authoritativeEventsPath": "bundle/owner-lease-events.jsonl",
        }
        me_anna_ctl.owner_lease_gate = lambda owner_state, action_kind: {"allowed": True, "reason": ""}
        me_anna_ctl.build_backvoice_gateway_guardian_runtime = lambda _workspace: {
            "available": True,
            "running": False,
            "summary": "Backvoice gateway guardian is retired under WinSW supervision.",
        }
        me_anna_ctl.backvoice_gateway.build_runtime_state = lambda _workspace: {
            "kind": "me_anna_backvoice_gateway_state_v1",
            "available": True,
            "ready": True,
            "running": True,
            "pid": 27932,
            "summary": "Backvoice gateway is ready.",
        }
        me_anna_ctl.build_backvoice_gateway_service_state = lambda _workspace: clean_service_state() if state["normalized"] else duplicate_service_state()

        pre_state = me_anna_ctl.build_backvoice_gateway_service_state(workspace)
        expect(not bool(pre_state.get("singleLiveOwner")), "precondition should model duplicate backvoice gateway ownership", failures)

        def cleanup_action(_workspace, **kwargs):
            state["normalized"] = True
            return {
                "status": "PASS",
                "reason": "backvoice gateway cleanup removed orphaned gateway.cmd owner",
                "action": "cleanup",
                "evidencePaths": [str(me_anna_ctl.BACKVOICE_GATEWAY_SERVICE_STATE_REL), str(me_anna_ctl.BACKVOICE_GATEWAY_GUARDIAN_STATE_REL)],
            }

        me_anna_ctl.run_backvoice_gateway_supervision_action = cleanup_action
        result_ok = me_anna_ctl.cmd_normalize_backvoice_gateway_supervision(type("Args", (), {"workspace": str(workspace)})())
        expect(
            result_ok.get("status") == "PASS",
            "backvoice normalization should pass once cleanup converges to one WinSW-owned live gateway",
            failures,
        )

        state["normalized"] = False
        me_anna_ctl.run_backvoice_gateway_supervision_action = lambda _workspace, **kwargs: {
            "status": "PASS",
            "reason": "cleanup attempted but duplicate ownership remained",
            "action": "cleanup",
            "evidencePaths": [str(me_anna_ctl.BACKVOICE_GATEWAY_SERVICE_STATE_REL)],
        }
        result_fail = me_anna_ctl.cmd_normalize_backvoice_gateway_supervision(type("Args", (), {"workspace": str(workspace)})())
        expect(
            result_fail.get("status") == "FAIL",
            "backvoice normalization must fail when duplicate gateway ownership remains after cleanup",
            failures,
        )
    finally:
        me_anna_ctl.build_backvoice_gateway_service_state = original_build_service_state
        me_anna_ctl.build_backvoice_gateway_guardian_runtime = original_build_guardian_state
        me_anna_ctl.backvoice_gateway.build_runtime_state = original_backvoice_runtime
        me_anna_ctl.run_backvoice_gateway_supervision_action = original_action
        me_anna_ctl.refresh_runtime_after_convergence_mutation = original_refresh_runtime
        me_anna_ctl.build_owner_lease_state_runtime = original_build_owner_lease_state_runtime
        me_anna_ctl.owner_lease_gate = original_owner_lease_gate
        conn.close()
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        print(f"FAIL {len(failures)}")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("PASS backvoice_gateway_supervision_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
