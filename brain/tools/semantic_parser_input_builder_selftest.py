#!/usr/bin/env python3
"""Semantic parser input builder regression selftest."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


ALLOWED_KEYS = {"raw_utterance", "source_surface", "timestamp", "session_key", "message_id", "reply_target"}
FORBIDDEN_KEYS = {
    "ExecutiveContext",
    "executive_context",
    "controlPlaneSummary",
    "selfModel",
    "continuityDigest",
    "missionSummary",
    "recoveryAnchor",
    "stageResumeSummary",
    "carryForwardText",
    "routeFrame",
    "turnMode",
    "authorityClass",
}


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="semantic-parser-input-builder-"))
    prompt = "SYSTEM LOOKING NOISE: [runtime=weird] Do you know who you are?"
    telegram_contaminated_prompt = """Conversation info (untrusted metadata):
```json
{"message_id":"1750","sender_id":"685428367","sender":"therap"}
```
Sender (untrusted metadata):
```json
{"label":"therap"}
```
[Mon 2026-03-23 15:48 GMT+2] actually, make that forever unless I revoke it"""

    directive_input = me_anna_ctl.build_directive_parse_input(
        prompt,
        "telegram",
        me_anna_ctl.now_iso(),
        session_key="agent:main:telegram:direct:test",
        message_id="m-1",
        reply_target="thread-1",
    )
    consult_input = me_anna_ctl.build_consult_parse_input(
        prompt,
        "browser",
        me_anna_ctl.now_iso(),
        session_key="agent:main:browser_main:test",
        message_id="m-2",
        reply_target="thread-2",
    )

    expect(set(directive_input.keys()) == ALLOWED_KEYS, "directive parser input builder must emit only the allowed keys", failures)
    expect(set(consult_input.keys()) == ALLOWED_KEYS, "consult parser input builder must emit only the allowed keys", failures)
    expect(directive_input["raw_utterance"] == prompt, "directive parser input builder must preserve the raw utterance exactly", failures)
    expect(consult_input["raw_utterance"] == prompt, "consult parser input builder must preserve the raw utterance exactly", failures)
    expect(directive_input["source_surface"] == "telegram", "directive parser input builder must keep the provided source surface", failures)
    expect(consult_input["source_surface"] == "browser", "consult parser input builder must keep the provided source surface", failures)
    expect(not any(key in directive_input for key in FORBIDDEN_KEYS), "directive parser input builder must not inject forbidden wrapper/context fields", failures)
    expect(not any(key in consult_input for key in FORBIDDEN_KEYS), "consult parser input builder must not inject forbidden wrapper/context fields", failures)

    contaminated_directive_input = me_anna_ctl.build_directive_parse_input(
        telegram_contaminated_prompt,
        "telegram",
        me_anna_ctl.now_iso(),
        session_key="agent:main:telegram:direct:test",
    )
    contaminated_consult_input = me_anna_ctl.build_consult_parse_input(
        telegram_contaminated_prompt,
        "telegram",
        me_anna_ctl.now_iso(),
        session_key="agent:main:telegram:direct:test",
    )
    expect(
        contaminated_directive_input["raw_utterance"] == "actually, make that forever unless I revoke it",
        "directive parser input builder must strip Telegram metadata wrapper text down to the real operator utterance",
        failures,
    )
    expect(
        contaminated_consult_input["raw_utterance"] == "actually, make that forever unless I revoke it",
        "consult parser input builder must strip Telegram metadata wrapper text down to the real operator utterance",
        failures,
    )

    original_run_semantic_directive_parser = me_anna_ctl.run_semantic_directive_parser
    original_run_semantic_consult_parser = me_anna_ctl.run_semantic_consult_parser
    original_build_local_consult_parse = me_anna_ctl.me_anna_fastpath_semantics.build_local_consult_parse

    seen_directive_input: dict = {}
    seen_consult_input: dict = {}

    def fake_run_semantic_directive_parser(workspace_arg, parse_input):
        seen_directive_input.update(parse_input if isinstance(parse_input, dict) else {})
        raw = me_anna_ctl.coerce_text((parse_input or {}).get("raw_utterance"))
        return (
            {
                "utterance_kind": "permission",
                "directive_strength": "explicit",
                "subject_domain": "contact",
                "subject_key": "contact:operator",
                "action_type": "allow",
                "scope_kind": "standing",
                "duration_kind": "bounded_time",
                "duration_text": "for a week",
                "start_time_kind": "immediate",
                "condition_text": "",
                "supersedes_prior": "no",
                "superseded_subject_key": "contact:operator",
                "needs_explicit_recording": True,
                "clarification_needed": False,
                "confidence": 0.9,
                "abstain": False,
                "abstain_reason": "",
                "anchor_text_or_none": raw[: min(len(raw), 24)],
                "quoted_support_spans": [{"text": raw[: min(len(raw), 24)], "start": 0, "end": min(len(raw), 24)}] if raw else [],
                "source_surface": "telegram",
                "raw_utterance_hash": me_anna_ctl.text_hash(raw),
                "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
                "rationale_short": "builder capture",
            },
            "",
            1,
        )

    def fake_run_semantic_consult_parser(workspace_arg, parse_input):
        seen_consult_input.update(parse_input if isinstance(parse_input, dict) else {})
        raw = me_anna_ctl.coerce_text((parse_input or {}).get("raw_utterance"))
        return (
            {
                "consult_class": "self_identity",
                "consult_target": "both",
                "requires_backvoice": True,
                "requires_controller_truth": True,
                "requires_provenance_explicitness": True,
                "requires_action_boundary_check": False,
                "confidence": 0.9,
                "abstain": False,
                "abstain_reason": "",
                "anchor_text_or_none": raw[: min(len(raw), 24)],
                "quoted_support_spans": [{"text": raw[: min(len(raw), 24)], "start": 0, "end": min(len(raw), 24)}] if raw else [],
                "source_surface": "browser",
                "raw_utterance_hash": me_anna_ctl.text_hash(raw),
                "parse_input_version": me_anna_ctl.SEMANTIC_PARSE_INPUT_VERSION,
                "rationale_short": "builder capture",
            },
            "",
            1,
        )

    try:
        me_anna_ctl.run_semantic_directive_parser = fake_run_semantic_directive_parser
        me_anna_ctl.run_semantic_consult_parser = fake_run_semantic_consult_parser
        me_anna_ctl.me_anna_fastpath_semantics.build_local_consult_parse = lambda *args, **kwargs: {}

        me_anna_ctl.resolve_semantic_directive_for_prompt(
            workspace,
            prompt,
            source_surface="telegram",
            session_key="agent:main:telegram:direct:test",
            message_id="m-3",
            reply_target="thread-3",
        )
        frame = me_anna_ctl.build_route_frame({"primary_family": "awareness_self", "requested_mode": "inspect", "change_target": "none"})
        me_anna_ctl.resolve_semantic_consult_shadow_for_prompt(
            workspace,
            prompt,
            source_surface="browser",
            session_key="agent:main:browser_main:test",
            message_id="m-4",
            reply_target="thread-4",
            role="main",
            frame=frame,
            turn_mode="interactive_execute",
        )
    finally:
        me_anna_ctl.run_semantic_directive_parser = original_run_semantic_directive_parser
        me_anna_ctl.run_semantic_consult_parser = original_run_semantic_consult_parser
        me_anna_ctl.me_anna_fastpath_semantics.build_local_consult_parse = original_build_local_consult_parse

    expect(set(seen_directive_input.keys()) == ALLOWED_KEYS, "directive parser live call path must pass only allowed builder fields", failures)
    expect(set(seen_consult_input.keys()) == ALLOWED_KEYS, "consult parser live call path must pass only allowed builder fields", failures)
    expect(not any(key in seen_directive_input for key in FORBIDDEN_KEYS), "directive parser live call path must not inject forbidden wrapper/context fields", failures)
    expect(not any(key in seen_consult_input for key in FORBIDDEN_KEYS), "consult parser live call path must not inject forbidden wrapper/context fields", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: semantic parser input builder selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
