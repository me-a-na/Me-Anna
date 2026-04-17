#!/usr/bin/env python3
"""Focused selftest for the sovereign turn-understanding local-chat transport."""

from __future__ import annotations

import io
import json
import pathlib
import shutil
import tempfile
import urllib.error

import turn_understanding_openai_transport as transport


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


class FakeResponse:
    def __init__(self, status: int, payload: dict[str, object]):
        self.status = status
        self._body = json.dumps(payload, ensure_ascii=True).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        return False


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-turn-understanding-transport-")
    original_urlopen = transport.urllib.request.urlopen
    original_subprocess_run = transport.subprocess.run
    try:
        runtime_root = pathlib.Path(tmp) / "runtime"
        (runtime_root / "agents" / "backvoice" / "agent").mkdir(parents=True, exist_ok=True)
        config = transport.normalize_transport_config(
            {
                "providerRef": "openai-codex",
                "authProfileRef": "fastlane-backvoice",
                "clientProfile": "fastlane-backvoice",
                "agentId": "backvoice",
                "model": "openai-codex/gpt-5.4",
                "reasoningEffort": "xhigh",
                "timeoutSeconds": 30,
                "transportMode": "sdk_chat_completions",
                "sdkBaseUrl": "http://127.0.0.1:18890/v1",
                "sdkHealthUrl": "http://127.0.0.1:18890/health",
                "sdkModelAlias": "me-anna-backvoice",
                "fallbackMode": "backvoice_cli",
                "runtimeRoot": str(runtime_root),
            }
        )
        schema = {
            "type": "object",
            "additionalProperties": False,
            "required": ["schemaVersion"],
            "properties": {"schemaVersion": {"type": "string"}},
        }
        precontract_schema = {
            "title": "TurnUnderstandingPrecontract",
            "type": "object",
            "additionalProperties": False,
            "required": ["schemaVersion", "turnId", "precontractId", "contextPackHash", "observations", "bindings", "writerIntents", "ambiguity", "confidence", "summary"],
            "properties": {
                "schemaVersion": {"type": "string"},
                "turnId": {"type": "string"},
                "precontractId": {"type": "string"},
                "contextPackHash": {"type": "string"},
                "observations": {"type": "object", "additionalProperties": True},
                "bindings": {"type": "object", "additionalProperties": True},
                "writerIntents": {"type": "array", "items": {"type": "object"}},
                "ambiguity": {"type": "object", "additionalProperties": True},
                "confidence": {"type": "number"},
                "summary": {"type": "string"},
            },
        }
        request_body = transport.build_request_body(
            instructions="Return contract JSON.",
            context_pack={"turnId": "turn-1", "normalizedPrompt": "who are you?"},
            schema=schema,
            transport_config=config,
        )
        expect(str(request_body.get("model")) == "me-anna-backvoice", "request body should target the backvoice SDK alias", failures)
        expect("Return contract JSON." in str(((request_body.get("messages") or [{}])[0] if isinstance(request_body.get("messages"), list) else {}).get("content")), "composed prompt should include judge instructions", failures)
        expect("\"normalizedPrompt\":\"who are you?\"" in str(((request_body.get("messages") or [{}])[0] if isinstance(request_body.get("messages"), list) else {}).get("content")), "composed prompt should include the serialized context pack", failures)
        expect(str(((request_body.get("metadata") or {}) if isinstance(request_body.get("metadata"), dict) else {}).get("thinking_level")) == "xhigh", "request metadata should preserve xhigh thinking level", failures)
        expect(str(((request_body.get("metadata") or {}) if isinstance(request_body.get("metadata"), dict) else {}).get("synthetic_marker")) == "turn_understanding_judge", "request metadata should use the stable judge synthetic marker", failures)
        expect(transport.canonical_runtime_surface_class("reply_followup", "reply_choice_followup") == "", "reply_followup should not be treated as a runtime surface class", failures)

        def urlopen_success(request, timeout=0):
            if request.full_url.endswith("/health"):
                return FakeResponse(200, {"status": "PASS"})
            return FakeResponse(
                200,
                {
                    "choices": [
                        {
                            "message": {
                                "content": "```json\n{\"schemaVersion\":\"v3\"}\n```",
                            }
                        }
                    ],
                    "me_anna": {
                        "status": "PASS",
                        "cleanupObserved": True,
                        "sessionResidueObserved": False,
                        "headvoiceLatest": {"messages": []},
                    },
                },
            )

        transport.urllib.request.urlopen = urlopen_success
        success = transport.request_structured_contract(
            instructions="Return contract JSON.",
            context_pack={"turnId": "turn-1", "normalizedPrompt": "who are you?"},
            schema=schema,
            transport_config=config,
        )
        expect(bool(success.get("ok")), "SDK transport should parse fenced JSON output", failures)
        expect(str(((success.get("transport") or {}) if isinstance(success.get("transport"), dict) else {}).get("pathUsed")) == "sdk_http", "SDK transport should report sdk_http path", failures)
        expect(not bool(((success.get("transport") or {}) if isinstance(success.get("transport"), dict) else {}).get("toolUseObserved")), "SDK transport should not mark tool use on clean replies", failures)

        def urlopen_precontract_success(request, timeout=0):
            if request.full_url.endswith("/health"):
                return FakeResponse(200, {"status": "PASS"})
            return FakeResponse(
                200,
                {
                    "choices": [
                        {
                            "message": {
                                "content": json.dumps(
                                    {
                                        "schemaVersion": "v1",
                                        "turnId": "turn-pre-1",
                                        "precontractId": "pre-1",
                                        "contextPackHash": "ctx-1",
                                        "observations": {
                                            "self_purpose": {
                                                "present": True,
                                                "confidence": 0.95,
                                                "summary": "Purpose turn.",
                                            }
                                        },
                                        "bindings": {
                                            "frameBinding": {"frameId": "", "frameOriginScope": "none", "frameKind": "none", "itemOrdinal": 0},
                                            "referentBinding": {"referentId": "", "referentKind": "none", "referentLabel": ""},
                                            "selfBinding": {"surfaceClass": "current_mission_posture", "surfaceId": "mission_purpose_doctrine", "facet": "purpose"},
                                            "proposalBinding": {"proposalId": "", "proposalInstanceId": "", "boundaryId": ""},
                                            "historyBinding": {"historyMode": "none", "historicalRequested": False, "currentRequested": False},
                                        },
                                        "writerIntents": [],
                                        "ambiguity": {"ambiguityClass": "none", "needsClarification": False, "summary": ""},
                                        "confidence": 0.95,
                                        "summary": "Purpose turn.",
                                    },
                                    ensure_ascii=True,
                                )
                            }
                        }
                    ],
                    "me_anna": {"status": "PASS", "headvoiceLatest": {"messages": []}},
                },
            )

        transport.urllib.request.urlopen = urlopen_precontract_success
        precontract_success = transport.request_structured_contract(
            instructions="Return precontract JSON.",
            context_pack={"turnId": "turn-pre-1", "normalizedPrompt": "what is your purpose?"},
            schema=precontract_schema,
            transport_config={**config, "fallbackMode": "none"},
        )
        precontract_payload = precontract_success.get("contractPayload") if isinstance(precontract_success.get("contractPayload"), dict) else {}
        expect(bool(precontract_success.get("ok")), "SDK transport should parse native precontract output", failures)
        expect(bool((((precontract_payload.get("observations") or {}) if isinstance(precontract_payload.get("observations"), dict) else {}).get("self_purpose") or {}).get("present")), "native precontract output should preserve self_purpose observation", failures)

        def urlopen_invalid_json(request, timeout=0):
            if request.full_url.endswith("/health"):
                return FakeResponse(200, {"status": "PASS"})
            return FakeResponse(
                200,
                {
                    "choices": [{"message": {"content": "not json"}}],
                    "me_anna": {"status": "PASS", "headvoiceLatest": {"messages": []}},
                },
            )

        transport.urllib.request.urlopen = urlopen_invalid_json
        invalid = transport.request_structured_contract(
            instructions="Return contract JSON.",
            context_pack={"turnId": "turn-2", "normalizedPrompt": "who are you?"},
            schema=schema,
            transport_config={**config, "fallbackMode": "none"},
        )
        expect(not bool(invalid.get("ok")), "non-json SDK output should fail transport", failures)
        expect(str(invalid.get("failureClass")) == "invalid_json", "non-json SDK output should classify as invalid_json", failures)

        def urlopen_schema_mismatch(request, timeout=0):
            if request.full_url.endswith("/health"):
                return FakeResponse(200, {"status": "PASS"})
            return FakeResponse(
                200,
                {
                    "choices": [
                        {
                            "message": {
                                "content": "{\"schemaVersion\":\"v3\",\"evidenceRequests\":[{\"requestType\":\"bogus\",\"requestedBy\":\"draft_judge\",\"reason\":\"x\",\"requiredForCommit\":false,\"resolutionStatus\":\"requested\"}]}"
                            }
                        }
                    ],
                    "me_anna": {"status": "PASS", "headvoiceLatest": {"messages": []}},
                },
            )

        mismatch_schema = {
            "type": "object",
            "additionalProperties": False,
            "required": ["schemaVersion", "semanticFamily"],
            "properties": {
                "schemaVersion": {"type": "string"},
                "semanticFamily": {"type": "string", "enum": ["expected_only"]},
            },
        }
        transport.urllib.request.urlopen = urlopen_schema_mismatch
        mismatch = transport.request_structured_contract(
            instructions="Return contract JSON.",
            context_pack={"turnId": "turn-3", "normalizedPrompt": "who are you?"},
            schema=mismatch_schema,
            transport_config={**config, "fallbackMode": "none"},
        )
        expect(not bool(mismatch.get("ok")), "schema-mismatched SDK output should fail transport", failures)
        expect(str(mismatch.get("failureClass")) == "schema_mismatch", "schema-mismatched SDK output should classify correctly", failures)

        def urlopen_tool_use(request, timeout=0):
            if request.full_url.endswith("/health"):
                return FakeResponse(200, {"status": "PASS"})
            return FakeResponse(
                200,
                {
                    "choices": [{"message": {"content": "{\"schemaVersion\":\"v3\"}"}}],
                    "me_anna": {
                        "status": "PASS",
                        "headvoiceLatest": {
                            "messages": [
                                {
                                    "role": "assistant",
                                    "content": [{"type": "toolCall", "name": "read"}],
                                }
                            ]
                        },
                    },
                },
            )

        transport.urllib.request.urlopen = urlopen_tool_use
        tool_use = transport.request_structured_contract(
            instructions="Return contract JSON.",
            context_pack={"turnId": "turn-4", "normalizedPrompt": "who are you?"},
            schema=schema,
            transport_config={**config, "fallbackMode": "none"},
        )
        expect(not bool(tool_use.get("ok")), "SDK tool use should fail the hidden judge transport", failures)
        expect(str(tool_use.get("failureClass")) == "unexpected_tool_use", "SDK tool use should classify as unexpected_tool_use", failures)

        def urlopen_sdk_down(request, timeout=0):
            if request.full_url.endswith("/health"):
                raise urllib.error.URLError("connection refused")
            raise AssertionError("chat/completions should not be called when health fails")

        def cli_success(command, cwd=None, capture_output=None, text=None, encoding=None, errors=None, timeout=None, check=None, env=None, **kwargs):
            session_id = command[command.index("--session-id") + 1]
            sessions_dir = runtime_root / "agents" / "backvoice" / "sessions"
            sessions_dir.mkdir(parents=True, exist_ok=True)
            transcript_path = sessions_dir / f"{session_id}.jsonl"
            transcript_path.write_text(
                "\n".join(
                    [
                        json.dumps({"type": "session", "id": session_id}, ensure_ascii=True),
                        json.dumps({"type": "message", "message": {"role": "user", "content": [{"type": "text", "text": "judge"}]}}, ensure_ascii=True),
                        json.dumps({"type": "message", "message": {"role": "assistant", "content": [{"type": "text", "text": "{\"schemaVersion\":\"v3\"}"}]}}, ensure_ascii=True),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )
            (sessions_dir / "sessions.json").write_text(
                json.dumps(
                    {
                        f"agent:backvoice:sdk-handshake:backvoice:{session_id}": {
                            "sessionId": session_id,
                            "sessionFile": str(transcript_path),
                            "updatedAt": "now",
                        }
                    },
                    ensure_ascii=True,
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            stdout = json.dumps(
                {
                    "status": "ok",
                    "result": {
                        "payloads": [{"text": "{\"schemaVersion\":\"v3\"}", "mediaUrl": None}],
                        "meta": {"systemPromptReport": {"tools": {"entries": []}}},
                    },
                },
                ensure_ascii=True,
            )
            return subprocess.CompletedProcess(command, 0, stdout, "")

        import subprocess

        transport.urllib.request.urlopen = urlopen_sdk_down
        transport.subprocess.run = cli_success
        fallback = transport.request_structured_contract(
            instructions="Return contract JSON.",
            context_pack={"turnId": "turn-5", "normalizedPrompt": "who are you?"},
            schema=schema,
            transport_config=config,
        )
        expect(bool(fallback.get("ok")), "CLI fallback should succeed when SDK health fails", failures)
        expect(str(((fallback.get("transport") or {}) if isinstance(fallback.get("transport"), dict) else {}).get("pathUsed")) == "backvoice_cli", "CLI fallback should report backvoice_cli path", failures)
        expect(bool(((fallback.get("transport") or {}) if isinstance(fallback.get("transport"), dict) else {}).get("cleanupObserved")), "CLI fallback should preserve hidden-session cleanup", failures)
        expect(not bool(((fallback.get("transport") or {}) if isinstance(fallback.get("transport"), dict) else {}).get("sessionResidueObserved")), "CLI fallback should leave no session residue", failures)

        def cli_failure(command, cwd=None, capture_output=None, text=None, encoding=None, errors=None, timeout=None, check=None, env=None, **kwargs):
            return subprocess.CompletedProcess(command, 2, "", "cli failed")

        transport.subprocess.run = cli_failure
        failed_cli = transport.request_structured_contract(
            instructions="Return contract JSON.",
            context_pack={"turnId": "turn-6", "normalizedPrompt": "who are you?"},
            schema=schema,
            transport_config=config,
        )
        expect(not bool(failed_cli.get("ok")), "CLI fallback failure should fail transport", failures)
        expect(str(failed_cli.get("failureClass")) == "cli_failed", "CLI fallback failure should classify as cli_failed", failures)
    finally:
        transport.urllib.request.urlopen = original_urlopen
        transport.subprocess.run = original_subprocess_run
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL turn_understanding_openai_transport_selftest\n- " + "\n- ".join(failures))
    print("PASS turn_understanding_openai_transport_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
