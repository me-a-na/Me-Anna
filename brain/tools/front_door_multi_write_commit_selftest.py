#!/usr/bin/env python3
"""Focused selftest for multi-write front-door commit order."""

from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-front-door-multi-write-")
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "brain" / "config").mkdir(parents=True, exist_ok=True)
        (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
        core.write_json_file(workspace / core.SELF_DOCTRINE_REGISTRY_REL, core.default_self_doctrine_registry())
        core.write_json_file(workspace / core.POLICY_REL, {})
        conn = core.connect_db(workspace)
        runtime = core.ensure_runtime_defaults({})
        ingress = {
            "acts": [
                {
                    "actId": "a1",
                    "actText": "remember this, this is who you are",
                    "actClass": "doctrine_assignment",
                    "targetDomain": "doctrine",
                    "operatorOverrideRequested": True,
                    "requiredWriter": "self_doctrine_identity",
                    "confidence": 0.95,
                    "rationaleShort": "Explicit doctrine assignment.",
                },
                {
                    "actId": "a2",
                    "actText": "from now on use xhigh as your thinking default",
                    "actClass": "command",
                    "targetDomain": "runtime_policy",
                    "operatorOverrideRequested": True,
                    "requiredWriter": "runtime_policy",
                    "confidence": 0.92,
                    "rationaleShort": "Explicit bounded runtime-policy command.",
                },
                {
                    "actId": "a3",
                    "actText": "remember that my naming law is me-an-na under the celestial principle",
                    "actClass": "memory_write_request",
                    "targetDomain": "memory",
                    "operatorOverrideRequested": True,
                    "requiredWriter": "memory_write",
                    "confidence": 0.9,
                    "rationaleShort": "Explicit memory write request.",
                },
            ]
        }
        decision = {
            "operatorOverrideContract": {
                "overrideType": "operator_sovereign_doctrine",
                "targetDomain": "doctrine",
                "mustExecute": True,
                "writerKey": "self_doctrine_identity",
                "normalizedStatements": ["ME-ANNA should retain the operator-bestowed doctrine statement."],
                "confidence": 0.96,
                "rationaleShort": "Primary doctrine contract.",
            }
        }
        contracts = core.build_operator_write_contracts(ingress, decision)
        writer_order = [core.coerce_text(item.get("writerKey")) for item in contracts]
        expect(writer_order == ["self_doctrine_identity", "runtime_policy", "memory_write"], "contracts should stay in ingress act order", failures)

        runtime, results = core.apply_operator_write_contracts(
            conn,
            workspace,
            runtime,
            contracts,
            session_key="agent:main:test-multi-write",
            source_turn_id="turn-front-door-1",
            source_ref="prompt-front-door-1",
        )
        result_order = [core.coerce_text(item.get("writerKey")) for item in results if isinstance(item, dict)]
        expect(result_order == ["self_doctrine_identity", "runtime_policy", "memory_write"], "writer commits should preserve ingress act order", failures)
        expect(bool(((runtime.get("runtimePolicyOverridesState") or {}) if isinstance(runtime.get("runtimePolicyOverridesState"), dict) else {}).get("available")), "runtime policy overrides state should be populated", failures)
        expect(bool(((runtime.get("operatorMemoryWriteState") or {}) if isinstance(runtime.get("operatorMemoryWriteState"), dict) else {}).get("available")), "operator memory write state should be populated", failures)
        conn.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL front_door_multi_write_commit_selftest\n- " + "\n- ".join(failures))
    print("PASS front_door_multi_write_commit_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
