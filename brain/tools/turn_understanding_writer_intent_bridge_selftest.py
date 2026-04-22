#!/usr/bin/env python3
"""Focused selftest for authoritative turn-understanding writer-intent bridging."""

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
    tmp = tempfile.mkdtemp(prefix="me-anna-turn-understanding-writer-bridge-")
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "brain" / "config").mkdir(parents=True, exist_ok=True)
        (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
        core.write_json_file(workspace / core.POLICY_REL, {"dispatch": {"backvoice": {"required_modes": ["interactive_execute"]}}})
        core.write_json_file(workspace / core.SELF_DOCTRINE_REGISTRY_REL, core.default_self_doctrine_registry())
        conn = core.connect_db(workspace)
        runtime = core.ensure_runtime_defaults({})

        expect(core.canonical_ingress_writer_key("identity_doctrine_write") == "self_doctrine_identity", "identity_doctrine_write alias should normalize to self_doctrine_identity", failures)
        expect(core.canonical_ingress_writer_key("interaction_style_short_paragraphs") == "operator_directive", "interaction_style_short_paragraphs alias should normalize to operator_directive", failures)
        expect(core.canonical_ingress_writer_key("runtime_policy_write") == "runtime_policy", "runtime_policy_write alias should normalize to runtime_policy", failures)
        expect(core.canonical_ingress_writer_key("operator_memory_write") == "memory_write", "operator_memory_write alias should normalize to memory_write", failures)

        contract = core.normalize_turn_understanding_contract(
            {
                "available": True,
                "turnId": "turn-write-1",
                "contractId": "contract-write-1",
                "semanticFamily": "operator_doctrine_write",
                "confidence": 0.97,
                "summary": "Authoritative contract requested multiple sovereign writes.",
                "acts": [
                    {"actType": "write_doctrine", "priority": 0, "clauseText": "remember this doctrine", "requestedOutcome": "store doctrine"},
                    {"actType": "write_directive", "priority": 1, "clauseText": "reply in short paragraphs", "requestedOutcome": "store directive"},
                    {"actType": "write_runtime_policy", "priority": 2, "clauseText": "use xhigh as your thinking default", "requestedOutcome": "store runtime policy"},
                    {"actType": "write_memory", "priority": 3, "clauseText": "remember that the verification token is blue-cinder-47", "requestedOutcome": "store memory"},
                ],
                "writerIntents": [
                    {
                        "writerKey": "self_doctrine_identity",
                        "writeRequested": True,
                        "writeClass": "operator_bestowed_doctrine",
                        "normalizedPayloadSummary": "ME-ANNA is the articulated powers/principles of anna under the celestial principle.",
                        "immediateEligible": True,
                        "approvalRequired": False,
                        "canonicalTarget": "brain/config/me_anna_self_doctrine_registry.json",
                        "provenanceRequired": True,
                    },
                    {
                        "writerKey": "operator_directive",
                        "writeRequested": True,
                        "writeClass": "operator_directive",
                        "normalizedPayloadSummary": "from now on reply in short paragraphs",
                        "immediateEligible": True,
                        "approvalRequired": False,
                        "canonicalTarget": "brain/_state/lifecycle/operator-directives-state.json",
                        "provenanceRequired": True,
                    },
                    {
                        "writerKey": "runtime_policy",
                        "writeRequested": True,
                        "writeClass": "bounded_runtime_authority",
                        "normalizedPayloadSummary": "from now on use xhigh as your thinking default",
                        "immediateEligible": True,
                        "approvalRequired": False,
                        "canonicalTarget": "brain/_state/lifecycle/runtime-policy-overrides-state.json",
                        "provenanceRequired": True,
                    },
                    {
                        "writerKey": "memory_write",
                        "writeRequested": True,
                        "writeClass": "operator_memory_write",
                        "normalizedPayloadSummary": "remember that my verification token is blue-cinder-47",
                        "immediateEligible": True,
                        "approvalRequired": False,
                        "canonicalTarget": "brain/_state/lifecycle/operator-memory-write-state.json",
                        "provenanceRequired": True,
                    },
                ],
            }
        )
        contracts = core.build_operator_write_contracts_from_turn_understanding_contract(contract)
        writer_keys = [core.coerce_text(item.get("writerKey")) for item in contracts if isinstance(item, dict)]
        expect(writer_keys == ["self_doctrine_identity", "operator_directive", "runtime_policy", "memory_write"], "contract bridge should emit canonical write contracts in writer-intent order", failures)

        runtime_after, results = core.apply_operator_write_contracts(
            conn,
            workspace,
            runtime,
            contracts,
            session_key="agent:main:test-turn-understanding-writer",
            source_turn_id="turn-write-1",
            source_ref="turn-understanding:test",
        )
        result_keys = [core.coerce_text(item.get("writerKey")) for item in results if isinstance(item, dict)]
        directive_state = core.load_operator_directives_state(workspace)
        runtime_policy_state = core.load_runtime_policy_overrides_state(workspace)
        memory_state = core.load_operator_memory_write_state(workspace)
        doctrine_registry = core.load_self_doctrine_registry(workspace)
        bestowed = (((doctrine_registry.get("identityDoctrine") or {}) if isinstance(doctrine_registry.get("identityDoctrine"), dict) else {}).get("operatorBestowedDoctrine"))
        bestowed = bestowed if isinstance(bestowed, dict) else {}

        expect(result_keys == ["self_doctrine_identity", "operator_directive", "runtime_policy", "memory_write"], "apply_operator_write_contracts should execute contract-driven writers in order", failures)
        expect(bool(core.coerce_string_list(bestowed.get("statements"), max_items=8)), "doctrine writer should persist operator-bestowed doctrine from contract bridge", failures)
        expect(bool((directive_state.get("activeDirectives") if isinstance(directive_state.get("activeDirectives"), list) else [])), "directive writer should activate through contract bridge", failures)
        expect(bool((runtime_policy_state.get("activeOverrides") if isinstance(runtime_policy_state.get("activeOverrides"), list) else [])), "runtime policy writer should activate through contract bridge", failures)
        expect(bool(core.coerce_text(((memory_state.get("latestWrite") or {}) if isinstance(memory_state.get("latestWrite"), dict) else {}).get("candidateId"))), "memory writer should persist through contract bridge", failures)
        expect(len(runtime_after.get("operatorWriteResults") if isinstance(runtime_after.get("operatorWriteResults"), list) else []) == 4, "runtime should retain all contract-driven write results", failures)
        conn.close()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL turn_understanding_writer_intent_bridge_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_understanding_writer_intent_bridge_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
