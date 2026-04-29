from __future__ import annotations

import json

import me_anna_main_ctl_semantic_engine as engine


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    payload = (
        '{"semanticOwner":"main_ctl",'
        '"semanticFamily":"history_recall",'
        '"candidateVisibleAnswer":"Line one.\n\nLine two.",'
        '"frameBinding":{"turnId":"turn-1"}}'
    )
    parsed, error = engine.parse_shadow_json_object(payload)
    require(not error, f"raw newline JSON string should parse without error, got {error}", failures)
    require(parsed.get("semanticOwner") == "main_ctl", "root object must be preserved", failures)
    require(parsed.get("semanticFamily") == "history_recall", "root semantic family must be preserved", failures)
    require(parsed.get("candidateVisibleAnswer") == "Line one.\n\nLine two.", "answer text must preserve raw newlines", failures)
    require(parsed.get("frameBinding", {}).get("turnId") == "turn-1", "nested object must remain nested, not become the root payload", failures)

    wrapped = json.dumps({"answer": payload})
    outer = json.loads(wrapped)
    parsed_inner, inner_error = engine.parse_shadow_json_object(outer["answer"])
    require(not inner_error, f"wrapped answer should parse without error, got {inner_error}", failures)
    require(parsed_inner.get("candidateVisibleAnswer") == "Line one.\n\nLine two.", "wrapped answer payload must preserve answer text", failures)

    if failures:
        raise SystemExit("FAIL main_ctl_structured_parse_selftest\n- " + "\n- ".join(failures))
    print("PASS main_ctl_structured_parse_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
