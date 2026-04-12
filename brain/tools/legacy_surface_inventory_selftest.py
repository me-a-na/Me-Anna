#!/usr/bin/env python3
from __future__ import annotations

import pathlib

import legacy_surface_inventory as inventory


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def find_surface(result: dict, surface_id: str) -> dict:
    for item in result.get("surfaces") if isinstance(result.get("surfaces"), list) else []:
        if isinstance(item, dict) and str(item.get("surfaceId") or "") == surface_id:
            return item
    return {}


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace").resolve()
    result = inventory.build_inventory(workspace, persist=False)
    expect(str(result.get("status")) == "PASS", "inventory should build successfully", failures)
    executive = find_surface(result, "brain_autorecall.executive_context_wrapper")
    recall = find_surface(result, "brain_autorecall.accessed_memory_wrapper")
    carrier = find_surface(result, "brain_autorecall.controller_self_turn_carrier")
    contract = find_surface(result, "ctl_core.controller_owned_self_turn_contract")
    bridge_audit = find_surface(result, "ctl_core.controller_owned_self_turn_bridge_audit")
    expect(str(executive.get("classification") or "") == "compatibility", "executive wrapper should now be classified compatibility after controller-owned self-turn de-legacy", failures)
    expect(not bool((((executive.get("deleteGate") or {}) if isinstance(executive.get("deleteGate"), dict) else {}).get("provenSafeToDelete"))), "executive wrapper should not be marked safe to delete", failures)
    expect(str(recall.get("classification") or "") == "compatibility", "accessed-memory wrapper should be compatibility", failures)
    expect(str(carrier.get("classification") or "") == "canonical", "controller self-turn carrier should be canonical", failures)
    expect("main_lane" in (carrier.get("viewerRole") or []), "controller self-turn carrier should map to main_lane in the viewer", failures)
    expect(str(contract.get("classification") or "") == "canonical", "controller-owned self-turn contract should be canonical", failures)
    expect(str(bridge_audit.get("classification") or "") == "canonical", "controller-owned self-turn bridge audit should be canonical", failures)
    counts = result.get("classificationCounts") if isinstance(result.get("classificationCounts"), dict) else {}
    expect(int(counts.get("compatibility") or 0) >= 4, "compatibility count should reflect the retired self-turn authorship slice now living as compatibility only", failures)
    expect(int(counts.get("transitional") or 0) == 0, "there should be no remaining transitional surfaces in the current scoped inventory", failures)
    expect(int(counts.get("dead") or 0) == 0, "initial conservative inventory should not auto-mark any surface dead", failures)
    expect(bool((result.get("viewer") or {}).get("available")), "inventory should confirm the unified viewer is available", failures)
    if failures:
        raise SystemExit("FAIL legacy_surface_inventory_selftest\n- " + "\n- ".join(failures))
    print("PASS legacy_surface_inventory_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
