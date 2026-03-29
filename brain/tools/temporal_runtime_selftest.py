#!/usr/bin/env python3
"""Temporal runtime/worker scaffold selftest."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl
import me_anna_temporal_runtime
from compaction_truth_selftest import call_with_payload


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="temporal-runtime-"))
    sdk_available = me_anna_temporal_runtime.temporal_sdk_available()
    live_runtime_template = me_anna_temporal_runtime.load_temporal_runtime_config(pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace"))

    disabled_review = call_with_payload(
        me_anna_ctl.cmd_temporal_runtime_review,
        {"attemptConnect": False, "sourceRef": "temporal-runtime-selftest-disabled"},
        workspace=workspace,
    )
    expect(disabled_review.get("status") == "PASS", "temporal-runtime-review should pass when runtime is disabled", failures)
    disabled_state = disabled_review.get("temporalRuntimeState") if isinstance(disabled_review.get("temporalRuntimeState"), dict) else {}
    expect(not bool(disabled_state.get("configured")), "disabled config should not count as configured", failures)
    expect(not bool(disabled_state.get("connected")), "disabled config should not count as connected", failures)
    expect("disabled" in me_anna_ctl.coerce_text(disabled_state.get("summary")).lower(), "disabled review should say the runtime config is disabled", failures)

    me_anna_temporal_runtime.write_json_file(
        workspace / me_anna_temporal_runtime.TEMPORAL_RUNTIME_CONFIG_REL,
        {
            "enabled": True,
            "mirrorMode": True,
            "liveExecutionEnabled": False,
            "endpoint": str(live_runtime_template.get("endpoint") or "127.0.0.1:9233"),
            "namespace": str(live_runtime_template.get("namespace") or "default"),
            "taskQueue": "me-anna-outbound",
            "workerIdentity": "me-anna-temporal-worker-selftest",
        },
    )

    configured_review = call_with_payload(
        me_anna_ctl.cmd_temporal_runtime_review,
        {"attemptConnect": False, "sourceRef": "temporal-runtime-selftest-configured"},
        workspace=workspace,
    )
    expect(configured_review.get("status") == "PASS", "temporal-runtime-review should pass when runtime config is enabled", failures)
    configured_state = configured_review.get("temporalRuntimeState") if isinstance(configured_review.get("temporalRuntimeState"), dict) else {}
    expect(bool(configured_state.get("configured")), "enabled config should count as configured", failures)
    expect(not bool(configured_state.get("connected")), "no-connect review should leave connected=false", failures)
    expect("no connectivity attempt" in me_anna_ctl.coerce_text(configured_state.get("summary")).lower(), "configured no-connect review should say no connectivity attempt was requested", failures)
    expect(bool(configured_state.get("sdkAvailable")) == sdk_available, "runtime review should expose current SDK availability", failures)

    worker_review = call_with_payload(
        me_anna_ctl.cmd_temporal_worker_review,
        {},
        workspace=workspace,
    )
    expect(worker_review.get("status") == "PASS", "temporal-worker-review should pass", failures)
    worker_state = worker_review.get("temporalWorkerReview") if isinstance(worker_review.get("temporalWorkerReview"), dict) else {}
    expect("OutboundCheckInWorkflow" in (worker_state.get("workflowTypes") if isinstance(worker_state.get("workflowTypes"), list) else []), "worker review should expose the OutboundCheckInWorkflow skeleton", failures)
    expect(bool(worker_state.get("configured")), "worker review should inherit configured=true from enabled runtime config", failures)
    expect(bool(worker_state.get("ready")) == bool(sdk_available), "worker ready should match SDK availability when config is enabled", failures)

    if failures:
        raise SystemExit("FAIL temporal_runtime_selftest\n- " + "\n- ".join(failures))
    print("PASS temporal_runtime_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
