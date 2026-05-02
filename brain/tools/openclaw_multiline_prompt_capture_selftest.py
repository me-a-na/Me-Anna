#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import re


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    source_path = pathlib.Path(__file__).resolve().parents[2] / ".openclaw" / "extensions" / "brain-autorecall" / "index.ts"
    source = source_path.read_text(encoding="utf-8")
    match = re.search(
        r"function extractUserTranscriptPrompt\(text: string\) \{(?P<body>.*?)\n\}\n\nfunction extractTranscriptTurnTextForStartup",
        source,
        flags=re.S,
    )
    require(bool(match), "extractUserTranscriptPrompt function must exist", failures)
    body = match.group("body") if match else ""
    require("looksLikeTranscript" in body, "plain multi-line direct prompts must be distinguished from transcript extraction", failures)
    require("!looksLikeTranscript" in body, "plain multi-line preservation branch must run before tail-line extraction", failures)
    require(".join(\"\\n\")" in body, "plain multi-line direct prompt branch must preserve newlines instead of selecting one line", failures)
    require("cleanMessageIdSuffix" in body, "message_id suffix cleanup must remain protocol-only", failures)
    tail_loop = body.find("for (let i = lines.length - 1")
    preserve_branch = body.find("!looksLikeTranscript")
    require(preserve_branch >= 0 and tail_loop >= 0 and preserve_branch < tail_loop, "preservation branch must precede last-line transcript fallback", failures)
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        return 1
    print("PASS openclaw_multiline_prompt_capture_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
