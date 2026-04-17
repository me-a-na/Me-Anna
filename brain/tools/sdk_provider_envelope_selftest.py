#!/usr/bin/env python3
from __future__ import annotations

import me_anna_sdk_provider_envelope as sdk_envelope


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    aliases = {
        "me-anna-main": {"lane": "main"},
        "me-anna-backvoice": {"lane": "backvoice"},
    }
    valid = sdk_envelope.normalize_chat_completion_request(
        {
            "model": "me-anna-main",
            "messages": [{"role": "user", "content": [{"type": "text", "text": "Hello from the SDK envelope."}]}],
            "metadata": {
                "trace_id": "trace-1",
                "origin_class": "operator",
                "thinking_level": "xhigh",
                "request_kind": "turn_understanding_judge",
            },
            "request_id": "req-valid",
        },
        aliases,
    )
    request = valid.get("request") if isinstance(valid.get("request"), dict) else {}
    metadata = request.get("metadata") if isinstance(request.get("metadata"), dict) else {}
    expect(bool(valid.get("ok")), "valid request should normalize", failures)
    expect(str(request.get("lane") or "") == "main", "valid request should resolve main lane", failures)
    expect(str(request.get("promptText") or "") == "Hello from the SDK envelope.", "structured text should normalize", failures)
    expect(str(metadata.get("origin_class") or "") == "synthetic_probe", "metadata should force synthetic_probe origin", failures)
    expect(str(metadata.get("visibility_class") or "") == "hidden_synthetic", "metadata should force hidden_synthetic visibility", failures)
    expect(str(metadata.get("thinking_level") or "") == "xhigh", "metadata should preserve requested thinking level", failures)
    expect(str(metadata.get("request_kind") or "") == "turn_understanding_judge", "metadata should preserve requested request kind", failures)
    expect(str(request.get("thinkingLevel") or "") == "xhigh", "normalized request should surface thinking level", failures)
    expect(str(request.get("requestKind") or "") == "turn_understanding_judge", "normalized request should surface request kind", failures)
    expect(str(request.get("providerEnvelopeVersion") or "") == sdk_envelope.PROVIDER_ENVELOPE_VERSION, "request should carry provider envelope version", failures)

    invalid_stream = sdk_envelope.normalize_chat_completion_request(
        {"model": "me-anna-main", "messages": [{"role": "user", "content": "hi"}], "stream": True},
        aliases,
    )
    expect(not bool(invalid_stream.get("ok")), "streaming should be rejected", failures)
    expect(int(invalid_stream.get("status") or 0) == 400, "streaming rejection should be 400", failures)

    invalid_alias = sdk_envelope.normalize_chat_completion_request(
        {"model": "unknown-model", "messages": [{"role": "user", "content": "hi"}]},
        aliases,
    )
    expect(not bool(invalid_alias.get("ok")), "unknown alias should be rejected", failures)

    hidden_prompt = sdk_envelope.hidden_probe_prompt("hello", lane="backvoice")
    expect(hidden_prompt.startswith("[SDK-1 hidden synthetic backvoice handshake]"), "hidden probe prompt should carry the stable SDK marker", failures)

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS: sdk provider envelope selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
