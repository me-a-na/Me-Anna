#!/usr/bin/env python3
"""Focused selftest for typed learning-notice awareness packaging."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import me_anna_awareness_packaging as packaging


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="awareness-packaging-learning-notice-"))
    try:
        write_json(
            workspace / "brain" / "_state" / "learning_v2" / "proposals" / "proposal-self-shape.json",
            {
                "proposalId": "proposal-self-shape",
                "domain": "self_shape",
                "proposalClass": "self_shape_state_update",
                "summary": "Self-shape proposal from trace: what is your name? and how do i call you usually?",
                "targetField": "identitySummary",
            },
        )
        self_shape_surface = packaging.package_awareness_delta(
            workspace,
            {
                "deltaClass": "learning_notice",
                "sourceClass": "11d_proposal",
                "sourceRef": "proposal-self-shape",
                "summary": "11D produced a live learning proposal: Self-shape proposal from trace: what is your name? and how do i call you usually?",
            },
            {},
        )
        expect(
            "self-shape refinement" in str(self_shape_surface.get("title") or "").lower(),
            "self-shape learning notice should use a self-shape title",
            failures,
        )
        expect(
            "self-shape refinement" in str(self_shape_surface.get("message") or "").lower(),
            "self-shape learning notice should describe a self-shape refinement",
            failures,
        )
        expect(
            "wrong internal route" not in str(self_shape_surface.get("message") or "").lower(),
            "self-shape learning notice should not reuse route-miss wording",
            failures,
        )
        expect(
            "no operator-facing send is implied" in str(self_shape_surface.get("boundedNextAction") or "").lower(),
            "self-shape learning notice should preserve the bounded no-send boundary",
            failures,
        )

        write_json(
            workspace / "brain" / "_state" / "learning_v2" / "proposals" / "proposal-consult.json",
            {
                "proposalId": "proposal-consult",
                "domain": "consult",
                "proposalClass": "consult_review",
                "summary": "consult learning proposal from trace: Consult classification drifted into fallback or mismatched shadow truth.",
                "proposedValue": {
                    "expectedBehavior": {
                        "consultClass": "self_identity",
                        "consultTarget": "controller_truth",
                    },
                    "actualBehavior": {
                        "parserClass": "consequence_boundary",
                    },
                },
            },
        )
        consult_surface = packaging.package_awareness_delta(
            workspace,
            {
                "deltaClass": "learning_notice",
                "sourceClass": "11d_proposal",
                "sourceRef": "proposal-consult",
                "summary": "11D produced a live learning proposal: consult learning proposal from trace: Consult classification drifted into fallback or mismatched shadow truth.",
            },
            {},
        )
        expect(
            "recurring handling problem" in str(consult_surface.get("title") or "").lower(),
            "consult learning notice should keep the handling-problem title",
            failures,
        )
        expect(
            "instead of" in str(consult_surface.get("message") or "").lower(),
            "consult learning notice should preserve route-miss comparison wording",
            failures,
        )
        expect(
            "self-shape refinement" not in str(consult_surface.get("message") or "").lower(),
            "consult learning notice should not borrow self-shape wording",
            failures,
        )
    finally:
        shutil.rmtree(workspace, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL awareness_packaging_learning_notice_selftest\n- " + "\n- ".join(failures))
    print("PASS awareness_packaging_learning_notice_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
