#!/usr/bin/env python3
"""Deterministic self-test for backvoice tool-contract enforcement."""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
from typing import Any


def load_router_module(router_path: Path):
    spec = importlib.util.spec_from_file_location("headvoice_direct_router", str(router_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"failed to load router module: {router_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def normalize_bool(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    raw = str(value or "").strip().lower()
    if raw in {"1", "true", "yes", "on"}:
        return True
    if raw in {"0", "false", "no", "off"}:
        return False
    return default


def main() -> int:
    parser = argparse.ArgumentParser(description="Headvoice tool-contract deterministic selftest")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--policy-path", default="")
    parser.add_argument("--main-profile", default="fastlane")
    parser.add_argument("--backvoice-profile", default="fastlane-backvoice")
    parser.add_argument("--main-agent", default="main")
    parser.add_argument("--backvoice-agent", default="backvoice")
    parser.add_argument("--allow-auth-profile-match", action="store_true")
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    router_path = workspace / "brain" / "tools" / "headvoice_direct_router.py"
    policy_path = (
        Path(str(args.policy_path or "").strip()).expanduser().resolve()
        if str(args.policy_path or "").strip()
        else (workspace / "brain" / "config" / "headvoice_backvoice_policy.json").resolve()
    )

    if not router_path.exists():
        print(json.dumps({"status": "FAIL", "error": f"router missing: {router_path}"}, ensure_ascii=True))
        return 2
    if not policy_path.exists():
        print(json.dumps({"status": "FAIL", "error": f"policy missing: {policy_path}"}, ensure_ascii=True))
        return 2

    router = load_router_module(router_path)

    policy_payload, policy_sha256, policy_load_error = router.load_policy_payload(policy_path)
    if policy_load_error:
        print(
            json.dumps(
                {
                    "status": "FAIL",
                    "error": policy_load_error,
                    "policyPath": str(policy_path),
                },
                ensure_ascii=True,
            )
        )
        return 2

    policy_ok, policy_errors, policy_details = router.validate_policy(
        policy_payload,
        main_profile=str(args.main_profile or "fastlane"),
        backvoice_profile=str(args.backvoice_profile or "fastlane-backvoice"),
        main_agent=str(args.main_agent or "main"),
        backvoice_agent=str(args.backvoice_agent or "backvoice"),
        allow_auth_profile_match=bool(args.allow_auth_profile_match),
    )
    if not policy_ok:
        print(
            json.dumps(
                {
                    "status": "FAIL",
                    "error": "policy validation failed",
                    "policyErrors": policy_errors,
                    "policyPath": str(policy_path),
                },
                ensure_ascii=True,
            )
        )
        return 2

    allow_read_tools = list(policy_details.get("allowReadTools") or [])
    deny_write_tools = list(policy_details.get("denyWriteTools") or [])
    strict_allowlist = normalize_bool(policy_details.get("strictAllowlist"), True)
    require_tool_visibility = normalize_bool(policy_details.get("requireToolVisibility"), True)

    tests = [
        {
            "name": "allowlist_only_pass",
            "visible": ["read", "glob", "grep", "list"],
            "expectOk": True,
        },
        {
            "name": "forbidden_write_rejected",
            "visible": ["read", "write"],
            "expectOk": False,
            "expectForbidden": "write",
        },
        {
            "name": "unexpected_tool_rejected",
            "visible": ["read", "memory_search"],
            "expectOk": False,
            "expectUnexpected": "memory_search",
        },
        {
            "name": "missing_visibility_policy_behavior",
            "visible": [],
            "expectOk": (not require_tool_visibility),
            "expectMissingVisibility": require_tool_visibility,
        },
        {
            "name": "name_normalization_pass",
            "visible": ["functions.read", "tools.grep"],
            "expectOk": True,
        },
    ]

    details: list[dict[str, Any]] = []
    passed = 0

    for test in tests:
        report = router.evaluate_tool_contract(
            visible_tools=list(test.get("visible") or []),
            allow_read_tools=allow_read_tools,
            deny_write_tools=deny_write_tools,
            strict_allowlist=strict_allowlist,
            require_tool_visibility=require_tool_visibility,
        )

        ok = bool(report.get("ok")) == bool(test.get("expectOk"))

        expected_forbidden = str(test.get("expectForbidden") or "").strip().lower()
        if expected_forbidden:
            ok = ok and expected_forbidden in [str(x).lower() for x in list(report.get("forbiddenVisible") or [])]

        expected_unexpected = str(test.get("expectUnexpected") or "").strip().lower()
        if expected_unexpected:
            ok = ok and expected_unexpected in [str(x).lower() for x in list(report.get("unexpectedVisible") or [])]

        if "expectMissingVisibility" in test:
            ok = ok and bool(report.get("missingVisibility")) == bool(test.get("expectMissingVisibility"))

        if ok:
            passed += 1

        details.append(
            {
                "name": str(test.get("name") or "unnamed"),
                "ok": ok,
                "expectedOk": bool(test.get("expectOk")),
                "report": report,
            }
        )

    status = "PASS" if passed == len(tests) else "FAIL"
    out = {
        "status": status,
        "tests": len(tests),
        "passed": passed,
        "failed": len(tests) - passed,
        "policyPath": str(policy_path),
        "policySha256": policy_sha256,
        "policy": {
            "allowReadTools": allow_read_tools,
            "denyWriteTools": deny_write_tools,
            "strictAllowlist": strict_allowlist,
            "requireToolVisibility": require_tool_visibility,
            "toolsEnforcement": policy_details.get("toolsEnforcement"),
        },
        "details": details,
    }
    print(json.dumps(out, ensure_ascii=True))
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
