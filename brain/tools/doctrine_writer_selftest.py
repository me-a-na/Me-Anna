#!/usr/bin/env python3
"""Focused selftest for operator-bestowed doctrine writes."""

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
    tmp = tempfile.mkdtemp(prefix="me-anna-doctrine-writer-")
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "brain" / "config").mkdir(parents=True, exist_ok=True)
        (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
        registry = core.default_self_doctrine_registry()
        core.write_json_file(workspace / core.SELF_DOCTRINE_REGISTRY_REL, registry)
        conn = core.connect_db(workspace)
        runtime = core.ensure_runtime_defaults({})
        runtime["selfDoctrineRegistry"] = core.load_self_doctrine_registry(workspace)
        runtime["selfModel"] = {"identitySummary": registry["identityDoctrine"]["summary"]}
        runtime["activeSelfWorkspace"] = {"identitySummary": registry["identityDoctrine"]["summary"]}

        updated_runtime, result = core.apply_operator_bestowed_doctrine_write(
            conn,
            workspace,
            runtime,
            {
                "overrideType": "operator_sovereign_doctrine",
                "targetDomain": "doctrine",
                "mustExecute": True,
                "writerKey": "self_doctrine_identity",
                "normalizedStatements": [
                    "ME-ANNA is the articulated powers/principles of anna under the celestial principle."
                ],
            },
            session_key="agent:main:telegram:direct:test",
            source_turn_id="turn-doctrine-writer-selftest",
            source_ref="prompt-test",
        )
        expect(bool(result.get("available")), "doctrine writer should report an available write result", failures)
        loaded = core.load_self_doctrine_registry(workspace)
        operator_bestowed = ((loaded.get("identityDoctrine") or {}) if isinstance(loaded.get("identityDoctrine"), dict) else {}).get("operatorBestowedDoctrine")
        operator_bestowed = operator_bestowed if isinstance(operator_bestowed, dict) else {}
        statements = core.coerce_string_list(operator_bestowed.get("statements"), max_items=8)
        expect(any("articulated powers/principles of anna" in item for item in statements), "canonical doctrine registry should store the new operator-bestowed doctrine statement", failures)
        identity_summary = core.coerce_text(((updated_runtime.get("selfModel") or {}) if isinstance(updated_runtime.get("selfModel"), dict) else {}).get("identitySummary"))
        expect("Operator-bestowed doctrine" in identity_summary, "runtime self-model identity summary should reflect the canonical doctrine write", failures)
        conn.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL doctrine_writer_selftest\n- " + "\n- ".join(failures))
    print("PASS doctrine_writer_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
