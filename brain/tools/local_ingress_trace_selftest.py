#!/usr/bin/env python3
"""Focused selftest for local ingress trace artifacts."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="me-anna-ingress-trace-") as tmp:
        workspace = pathlib.Path(tmp)
        (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
        event = core.append_ingress_trace_event(
            workspace,
            {
                "turnId": "turn-test",
                "sessionKey": "agent:main:telegram:direct:test",
                "promptPreview": "yes, do point 3 for me",
                "ingressUnderstanding": {
                    "available": True,
                    "acts": [
                        {
                            "actId": "a1",
                            "actText": "yes, do point 3 for me",
                            "actClass": "followup_reference",
                            "targetDomain": "recent_context",
                            "referentNeed": "recent_context",
                            "requiredJudges": ["recent_context_referent"],
                        }
                    ],
                    "summary": "a1=followup_reference->recent_context",
                },
                "recentContextReferentResolution": {
                    "available": True,
                    "chosenReferent": {
                        "referentId": "turn-prev:bullet:3",
                        "referentLabel": "check whether me-anna has any direct attested cuneiform parallel",
                        "referentClass": "assistant_list_item",
                    },
                    "rationaleShort": "The clause points to the third immediate bullet item.",
                },
                "operatorOverrideContract": {
                    "overrideType": "none",
                    "targetDomain": "none",
                    "writerKey": "none",
                },
            },
        )
        expect(core.coerce_text(event.get("turnId")) == "turn-test", "trace event should preserve turn id", failures)
        state = core.load_ingress_trace_state(workspace)
        expect(core.coerce_text(state.get("lastTraceTurnId")) == "turn-test", "trace state should track the latest traced turn", failures)
        expect(core.coerce_int(state.get("traceCount"), 0) == 1, "trace state should increment trace count", failures)

    if failures:
        raise SystemExit("FAIL local_ingress_trace_selftest\n- " + "\n- ".join(failures))
    print("PASS local_ingress_trace_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
