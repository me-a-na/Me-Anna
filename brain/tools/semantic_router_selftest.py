#!/usr/bin/env python3
"""Regression selftest for semantic router routing, shadow audit, and cutover context assembly."""

from __future__ import annotations

import json
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path

import me_anna_ctl as ctl


SOURCE_WORKSPACE = Path(__file__).resolve().parents[2]
FIXTURES_PATH = SOURCE_WORKSPACE / "_tmp" / "context-drift-test" / "semantic-router-fixtures.json"


@dataclass
class TestResult:
    name: str
    ok: bool
    detail: str


def make_workspace(prefix: str) -> Path:
    root = Path(tempfile.mkdtemp(prefix=prefix))
    workspace = root / "workspace"
    for rel in [
        Path("brain") / "_state" / "body" / "headvoice",
        Path("brain") / "_state" / "lifecycle",
        Path("brain") / "_state" / "router",
        Path("brain") / "tools",
        Path("docs"),
        Path("private-state") / "full-save",
    ]:
        (workspace / rel).mkdir(parents=True, exist_ok=True)
    for tool_name in ["turn_route_audit.py", "router_policy.py", "router_context_registry.py"]:
        shutil.copy2(SOURCE_WORKSPACE / "brain" / "tools" / tool_name, workspace / "brain" / "tools" / tool_name)
    return workspace


def write_rollout_state(workspace: Path, mode: str) -> None:
    ctl.write_json_file(
        workspace / ctl.ROUTER_ROLLOUT_STATE_REL,
        {
            "kind": "me_anna_router_rollout_state_v1",
            "mode": mode,
            "activatedAt": ctl.now_iso(),
            "lastValidationAt": "",
            "notes": f"selftest {mode}",
        },
    )


def base_self_model() -> dict[str, object]:
    return {
        "identitySummary": "ME-ANNA test identity",
        "subjectiveStateSummary": "subjective state",
        "agencySummary": "bounded_execute",
        "reentrySummary": "re-entry pending",
        "worldStateSummary": "world summary",
        "bodyEventSummary": "body summary",
        "operatorRelationshipSummary": "operator summary",
        "externalConsequenceSummary": "consequence summary",
        "constraintSummary": "constraint summary",
        "selfEvolutionAutonomySummary": "autonomy summary",
    }


def route_payload(prompt: str, *, legacy_turn_mode: str = "interactive_execute", legacy_backvoice: bool = False, legacy_subsystems: list[str] | None = None) -> dict[str, object]:
    return {
        "sessionKey": "agent:main:main",
        "legacyTurnMode": legacy_turn_mode,
        "legacyBackvoiceRequired": legacy_backvoice,
        "legacySubsystems": legacy_subsystems or ["main", "brain"],
        "prompt": prompt,
    }


def load_fixtures() -> list[dict[str, object]]:
    raw = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
    return raw if isinstance(raw, list) else []


def fixture_routing_case() -> TestResult:
    workspace = make_workspace("semantic-router-fixtures-")
    write_rollout_state(workspace, "shadow")
    conn = ctl.connect_db(workspace)
    failures: list[dict[str, object]] = []
    for fixture in load_fixtures():
        prompt = ctl.coerce_text(fixture.get("prompt"))
        result = ctl.resolve_route_turn(conn, workspace, prompt, "main", route_payload(prompt))
        frame = result.get("routeFrame") if isinstance(result.get("routeFrame"), dict) else {}
        primary_family = ctl.coerce_text(frame.get("primary_family"))
        change_target = ctl.coerce_text(frame.get("change_target"))
        heavy = bool(frame.get("heavy_mutation_unlocked"))
        backvoice_required = bool(((result.get("backvoiceRequirement") or {}) if isinstance(result.get("backvoiceRequirement"), dict) else {}).get("required"))
        expected_primary = ctl.coerce_text(fixture.get("expectedPrimaryFamily"))
        expected_change_target = ctl.coerce_text(fixture.get("expectedChangeTarget"))
        expected_heavy = bool(fixture.get("expectedHeavyMutation"))
        expected_backvoice = bool(fixture.get("expectedBackvoiceRequired"))
        if (
            primary_family != expected_primary
            or (expected_change_target and change_target != expected_change_target)
            or heavy != expected_heavy
            or backvoice_required != expected_backvoice
        ):
            failures.append(
                {
                    "name": fixture.get("name"),
                    "primaryFamily": primary_family,
                    "changeTarget": change_target,
                    "heavyMutation": heavy,
                    "backvoiceRequired": backvoice_required,
                    "expectedPrimaryFamily": expected_primary,
                    "expectedChangeTarget": expected_change_target,
                    "expectedHeavyMutation": expected_heavy,
                    "expectedBackvoiceRequired": expected_backvoice,
                }
            )
    return TestResult("fixture_routing", not failures, json.dumps(failures or {"count": len(load_fixtures())}, ensure_ascii=False))


def shadow_audit_preserves_legacy_case() -> TestResult:
    workspace = make_workspace("semantic-router-shadow-")
    write_rollout_state(workspace, "shadow")
    conn = ctl.connect_db(workspace)
    prompt = ctl.coerce_text(load_fixtures()[0].get("prompt"))
    route = ctl.resolve_route_turn(conn, workspace, prompt, "main", route_payload(prompt))
    plan = {
        "turnMode": ctl.TURN_MODE_DEFAULT,
        "authorityClass": ctl.AUTHORITY_DEFAULT,
        "verificationState": ctl.VERIFICATION_PENDING,
        "planSummary": prompt,
    }
    context = ctl.render_turn_context(plan, [], [], {}, base_self_model(), [], [], runtime={}, route_result=route)
    audit = ctl.record_route_self_audit(workspace, "agent:main:main", "shadow-turn", ctl.normalize_preview(prompt, 180), ctl.normalize_route_turn_result(route))
    latest_audit = ctl.read_json(workspace / ctl.ROUTER_STATE_DIR_REL / "turn-route-audit-latest.json", {})
    ok = (
        "Mutation scope" not in context
        and "Continuity / reentry" in context
        and ctl.coerce_text(audit.get("status")).upper() == "PASS"
        and ctl.coerce_text(latest_audit.get("promptSummary"))
        and ctl.coerce_text((((latest_audit.get("routeFrame") or {}) if isinstance(latest_audit.get("routeFrame"), dict) else {}).get("primary_family"))) == "continuity_reentry"
    )
    return TestResult(
        "shadow_audit_preserves_legacy",
        ok,
        json.dumps(
            {
                "context": context,
                "audit": audit,
                "latestAuditPrimaryFamily": (((latest_audit.get("routeFrame") or {}) if isinstance(latest_audit.get("routeFrame"), dict) else {}).get("primary_family")),
            },
            ensure_ascii=False,
        ),
    )


def cutover_awareness_context_case() -> TestResult:
    workspace = make_workspace("semantic-router-cutover-awareness-")
    write_rollout_state(workspace, "cutover")
    conn = ctl.connect_db(workspace)
    prompt = ctl.coerce_text(load_fixtures()[0].get("prompt"))
    route = ctl.normalize_route_turn_result(ctl.resolve_route_turn(conn, workspace, prompt, "main", route_payload(prompt)))
    authority = ctl.choose_authority_class(prompt, {}, 0.45, route, ctl.coerce_text(route.get("turnMode")))
    plan = {
        "turnMode": ctl.coerce_text(route.get("turnMode")) or ctl.TURN_MODE_DEFAULT,
        "authorityClass": authority,
        "verificationState": ctl.VERIFICATION_PENDING,
        "planSummary": prompt,
    }
    context = ctl.render_turn_context(plan, [], [], {}, base_self_model(), [], [], runtime={}, route_result=route)
    backvoice_required = bool(((route.get("backvoiceRequirement") or {}) if isinstance(route.get("backvoiceRequirement"), dict) else {}).get("required"))
    ok = (
        authority == ctl.AUTHORITY_DEFAULT
        and not backvoice_required
        and "Continuity / reentry" in context
        and "Mutation scope" not in context
        and "Authority class: safe_prepare" in context
        and "World state" not in context
    )
    return TestResult(
        "cutover_awareness_context",
        ok,
        json.dumps(
            {
                "authorityClass": authority,
                "backvoiceRequired": backvoice_required,
                "context": context,
            },
            ensure_ascii=False,
        ),
    )


def cutover_mutation_authority_case() -> TestResult:
    workspace = make_workspace("semantic-router-cutover-mutation-")
    write_rollout_state(workspace, "cutover")
    conn = ctl.connect_db(workspace)
    prompt = ctl.coerce_text(load_fixtures()[5].get("prompt"))
    route = ctl.normalize_route_turn_result(
        ctl.resolve_route_turn(
            conn,
            workspace,
            prompt,
            "main",
            route_payload(prompt, legacy_turn_mode="interactive_plan", legacy_backvoice=True, legacy_subsystems=["main", "brain", "backvoice"]),
        )
    )
    authority = ctl.choose_authority_class(prompt, {}, 0.95, route, ctl.coerce_text(route.get("turnMode")))
    frame = route.get("routeFrame")
    context = ctl.render_turn_context(
        {
            "turnMode": ctl.coerce_text(route.get("turnMode")) or ctl.TURN_MODE_DEFAULT,
            "authorityClass": authority,
            "verificationState": ctl.VERIFICATION_PENDING,
            "planSummary": prompt,
        },
        [],
        [],
        {},
        base_self_model(),
        [],
        [],
        runtime={},
        route_result=route,
    )
    ok = (
        isinstance(frame, ctl.RouteFrame)
        and frame.primary_family == "mutation_planning_coding"
        and frame.heavy_mutation_unlocked
        and authority == "guarded_execute"
        and bool(((route.get("backvoiceRequirement") or {}) if isinstance(route.get("backvoiceRequirement"), dict) else {}).get("required"))
        and "Mutation scope: implement / router" in context
        and "Mutation workspace: artifact-primary context unlocked" in context
    )
    return TestResult(
        "cutover_mutation_authority",
        ok,
        json.dumps(
            {
                "route": {
                    **route,
                    "routeFrame": frame.to_dict() if isinstance(frame, ctl.RouteFrame) else {},
                },
                "authorityClass": authority,
                "context": context,
            },
            ensure_ascii=False,
        ),
    )


def main() -> int:
    tests = [
        fixture_routing_case(),
        shadow_audit_preserves_legacy_case(),
        cutover_awareness_context_case(),
        cutover_mutation_authority_case(),
    ]
    passed = sum(1 for test in tests if test.ok)
    for test in tests:
        marker = "PASS" if test.ok else "FAIL"
        print(f"{marker} {test.name}: {test.detail}")
    print(f"PASS {passed}/{len(tests)}")
    return 0 if passed == len(tests) else 1


if __name__ == "__main__":
    raise SystemExit(main())
