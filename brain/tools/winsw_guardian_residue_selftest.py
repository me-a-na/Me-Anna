#!/usr/bin/env python3
"""Selftest for WinSW guardian residue hardening."""

from __future__ import annotations

import json

import me_anna_ctl as ctl


def assert_true(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> int:
    winsw_service = {"manager": "winsw_service", "scheduledTaskEnabled": False}

    gateway_guardian = ctl.sanitize_winsw_gateway_guardian_state(
        winsw_service,
        {
            "running": False,
            "stale": True,
            "guardianPid": 1234,
            "heartbeatAt": "2026-04-05T10:00:00Z",
            "scheduledTaskEnabled": False,
            "summary": "Gateway port guardian is stale or absent.",
        },
    )
    assert_true(not gateway_guardian.get("running"), "gateway guardian should be archived under WinSW")
    assert_true(int(gateway_guardian.get("guardianPid") or 0) == 0, "gateway guardian pid should be zeroed")
    assert_true(not gateway_guardian.get("stale"), "gateway guardian stale flag should be cleared")
    assert_true(str(gateway_guardian.get("summary")) == "Main gateway guardian is retired under WinSW supervision.", "gateway guardian summary should be retired")

    controller_guardian = ctl.sanitize_winsw_controller_guardian_state(
        winsw_service,
        {
            "running": False,
            "guardianPid": 4321,
            "lastPassAt": "2026-04-05T09:00:00Z",
            "lockState": {"path": "brain/_state/lifecycle/controller-daemon-guardian.lock", "lockPid": 4321, "active": True, "stale": True, "acquiredAt": "2026-04-05T09:00:00Z"},
            "summary": "Controller daemon guardian state is file-backed.",
        },
    )
    assert_true(not controller_guardian.get("running"), "controller guardian should be archived under WinSW")
    assert_true(int(controller_guardian.get("guardianPid") or 0) == 0, "controller guardian pid should be zeroed")
    assert_true(str(controller_guardian.get("lastPassAt") or "") == "", "controller guardian lastPassAt should be cleared")
    assert_true(not bool(((controller_guardian.get("lockState") or {}) if isinstance(controller_guardian.get("lockState"), dict) else {}).get("active")), "controller guardian lock should not stay active")

    backvoice_gateway_guardian = ctl.sanitize_winsw_backvoice_gateway_guardian_state(
        winsw_service,
        {
            "guardianPid": 2222,
            "running": False,
            "lockState": {"path": "brain/_state/lifecycle/backvoice-gateway-guardian.lock", "lockPid": 2222, "active": True, "stale": True, "acquiredAt": "2026-04-05T08:00:00Z"},
            "summary": "Backvoice gateway guardian is not currently visible.",
        },
    )
    assert_true(int(backvoice_gateway_guardian.get("guardianPid") or 0) == 0, "backvoice gateway guardian pid should be zeroed")
    assert_true(not bool(((backvoice_gateway_guardian.get("lockState") or {}) if isinstance(backvoice_gateway_guardian.get("lockState"), dict) else {}).get("active")), "backvoice gateway guardian lock should not stay active")

    backvoice_worker_service = ctl.sanitize_winsw_backvoice_worker_service_state(
        {
            "manager": "winsw_service",
            "scheduledTaskEnabled": False,
            "guardianRunning": False,
            "guardianLockState": {"path": "brain/_state/lifecycle/backvoice-worker-guardian.lock", "lockPid": 999, "active": True, "stale": True, "acquiredAt": "2026-04-05T07:00:00Z"},
            "guardianSummary": "Backvoice worker guardian is not currently visible.",
        }
    )
    assert_true(not backvoice_worker_service.get("guardianRunning"), "backvoice worker guardian should stay non-live under WinSW")
    assert_true(int(((backvoice_worker_service.get("guardianLockState") or {}) if isinstance(backvoice_worker_service.get("guardianLockState"), dict) else {}).get("lockPid") or 0) == 0, "backvoice worker guardian lock pid should be zeroed")

    body_state = ctl.sanitize_winsw_body_loop_state(
        {"manager": "winsw_service", "scheduledTaskEnabled": False},
        {
            "running": True,
            "guardianRunning": False,
            "guardianPid": 123,
            "guardianHeartbeatAt": "2026-04-05T06:00:00Z",
            "guardianStale": True,
            "summary": "Body loop running under guardian. Next due at 2026-04-05T20:00:00Z.",
        },
    )
    assert_true(not body_state.get("guardianRunning"), "body loop guardian should be archived under WinSW")
    assert_true(int(body_state.get("guardianPid") or 0) == 0, "body loop guardian pid should be zeroed")
    assert_true(str(body_state.get("guardianHeartbeatAt") or "") == "", "body loop guardian heartbeat should be cleared")
    assert_true(not body_state.get("guardianStale"), "body loop guardian stale should be cleared")

    print(
        json.dumps(
            {
                "status": "PASS",
                "gatewayGuardianSummary": gateway_guardian.get("summary"),
                "controllerGuardianSummary": controller_guardian.get("summary"),
                "bodyGuardianSummary": body_state.get("summary"),
            },
            ensure_ascii=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
