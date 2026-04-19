#!/usr/bin/env python3
"""Focused selftest for turn-end assistant-text recovery from transport session files."""

from __future__ import annotations

import json
import pathlib
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="turn-end-assistant-capture-") as tmp_dir_raw:
        tmp_dir = pathlib.Path(tmp_dir_raw)
        session_file = tmp_dir / "session.jsonl"
        session_file.write_text(
            "\n".join(
                [
                    json.dumps({"type": "session", "id": "s-1"}, ensure_ascii=True),
                    json.dumps(
                        {
                            "type": "message",
                            "message": {
                                "role": "assistant",
                                "responseId": "resp-older",
                                "content": [{"type": "text", "text": "Older assistant answer."}],
                            },
                        },
                        ensure_ascii=True,
                    ),
                    json.dumps(
                        {
                            "type": "message",
                            "message": {
                                "role": "assistant",
                                "responseId": "resp-final",
                                "content": [
                                    {
                                        "type": "text",
                                        "text": "My purpose is to make the top mission explicit.\n\n1. restate that more simply\n2. explain what you think you may be missing about me right now\n3. rewrite it in plain English",
                                    }
                                ],
                            },
                        },
                        ensure_ascii=True,
                    ),
                ]
            ),
            encoding="utf-8",
        )

        recovered = core.extract_assistant_text_from_session_jsonl(session_file, response_id="resp-final")
        expect("My purpose is to make the top mission explicit." in recovered, "session-file extraction should recover the matching assistant text by responseId", failures)
        expect("3. rewrite it in plain English" in recovered, "session-file extraction should preserve the numbered tail", failures)

        bundle = {
            "transportSessionEvidence": {"sessionFile": str(session_file)},
            "mainRequestAttribution": {"responseId": "resp-final"},
        }
        call_meta = core.normalize_turn_end_call_metadata({"assistantText": "", "responseId": "resp-final"}, bundle)
        recovered_from_payload = core.recover_turn_end_assistant_text(
            {"assistantText": "", "responseId": "resp-final"},
            turn_state_bundle=bundle,
            call_metadata=call_meta,
        )
        expect(recovered_from_payload == recovered, "turn-end assistant-text recovery should fall back to the transport session file when payload assistantText is empty", failures)

        workspace = tmp_dir / "workspace"
        workspace.mkdir(parents=True, exist_ok=True)
        turn_id = "turn-capture-1"
        bundle_path = workspace / core.turn_state_bundle_rel(turn_id)
        bundle_path.parent.mkdir(parents=True, exist_ok=True)
        persisted_bundle = {
            "turnId": turn_id,
            "promptPreview": "what is your purpose? At the end of your answer, give exactly three numbered next-step options.",
            "assistantText": "",
            "transportSessionEvidence": {"sessionFile": str(session_file)},
            "mainRequestAttribution": {"responseId": "resp-final"},
            "answerObjectItems": [],
            "assistantAnswerFrames": [
                {
                    "frameId": "older-carry-answer-object",
                    "frameScope": "older_carry",
                    "frameKind": "answer_object",
                    "sourceTurnId": "turn-older",
                    "sourcePromptPreview": "older prompt",
                    "sourceSpeaker": "assistant",
                    "frameOrder": 2,
                    "sourceTurnRecencyRank": 1,
                    "items": [
                        {
                            "itemId": "older-carry-answer-object:item:1",
                            "ordinal": 1,
                            "itemKind": "answer_object",
                            "label": "Older object",
                            "text": "Older object",
                        }
                    ],
                    "summary": "Answer object frame: Older object",
                }
            ],
            "finalAnswerObedienceContract": {
                "available": True,
                "contractVersion": core.FINAL_ANSWER_OBEDIENCE_CONTRACT_VERSION,
                "answerBindingMode": "current_mission_posture",
                "ownerFamily": "self_purpose",
                "requiredScopeClass": "mission_posture_report",
                "surfaceClass": "current_mission_posture",
                "requiredAnswerSections": ["Current"],
                "styleGuardrails": ["numbered_list_exact_3", "list_block_at_end"],
                "forbiddenDriftClasses": ["generic_assistant_boilerplate", "provider_persona"],
            },
            "finalAnswerObedienceAudit": {
                "available": True,
                "applicable": True,
                "status": "FAIL",
                "reason": "required exact numbered list 1-3 was not preserved",
                "driftObservedClasses": ["format_numbered_list_mismatch"],
            },
        }
        bundle_path.write_text(json.dumps(persisted_bundle, ensure_ascii=True), encoding="utf-8")
        hydrated_bundle = core.read_turn_state_bundle(workspace, turn_id)
        expect(core.coerce_text(hydrated_bundle.get("assistantText")) == recovered, "read_turn_state_bundle should hydrate missing assistantText from the transport session file", failures)
        expect(core.coerce_text(((hydrated_bundle.get("finalAnswerObedienceAudit") or {}) if isinstance(hydrated_bundle.get("finalAnswerObedienceAudit"), dict) else {}).get("status")) == "PASS", "read_turn_state_bundle should recompute the final answer audit from the recovered assistant text", failures)
        hydrated_frames = core.normalize_assistant_answer_frames(hydrated_bundle.get("assistantAnswerFrames"))
        expect(bool(hydrated_frames), "read_turn_state_bundle should leave assistantAnswerFrames available after repair", failures)
        expect(core.coerce_text((hydrated_frames[0] if hydrated_frames else {}).get("sourceTurnId")) == turn_id, "read_turn_state_bundle should rebuild current-turn live-immediate answer frames instead of keeping stale older-carry frames", failures)
        expect(core.coerce_text((hydrated_frames[0] if hydrated_frames else {}).get("frameScope")) == "live_immediate", "rebuilt current-turn answer frame should be live_immediate", failures)

    if failures:
        raise SystemExit("FAIL turn_end_assistant_text_capture_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_end_assistant_text_capture_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
