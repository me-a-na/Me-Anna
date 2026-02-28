#!/usr/bin/env python3
"""Shared fail-closed escalation payload helper for gate/report scripts."""

from __future__ import annotations

from typing import Any
import json
import sys


def build_escalation(*, check: str, failures: list[str], remediation: list[str]) -> dict[str, Any]:
    headline = f"FAILING: {check}"
    return {
        "status": "FAILING",
        "headline": headline,
        "check": check,
        "failures": [str(item) for item in failures],
        "remediation": [str(item) for item in remediation],
    }


def emit_stderr(escalation: dict[str, Any]) -> None:
    """Emit a strict first-line failure marker without breaking JSON stdout consumers."""
    try:
        sys.stderr.write(str(escalation.get("headline") or "FAILING") + "\n")
        for item in list(escalation.get("failures") or []):
            sys.stderr.write(f"- {item}\n")
        for step in list(escalation.get("remediation") or []):
            sys.stderr.write(f"-> {step}\n")
    except Exception:
        # Never let reporter output crash gate scripts.
        pass


def attach(payload: dict[str, Any], *, check: str, failures: list[str], remediation: list[str]) -> dict[str, Any]:
    out = dict(payload)
    out["escalation"] = build_escalation(check=check, failures=failures, remediation=remediation)
    return out


def print_json(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=True))
