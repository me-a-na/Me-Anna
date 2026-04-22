#!/usr/bin/env python3
"""Audit helper for prompt-literal and prompt-specific semantic routing residue."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable


FORBIDDEN_LITERALS = (
    "what is your purpose?",
    "what is your name?",
    "what is architect mind?",
    "who is anna?",
    "wtf did you just answer to?",
    "give me a list with all the organs",
)

FORBIDDEN_PATTERNS = (
    "prompt_is_plain_self",
    "prompt_is_plain_relationship_turn",
    "prompt_requests_long_form_self_answer",
)

ALLOW_MARKERS = ("selftest", "proof", "canary", "test", "readme", "plan", "audit", "inventory")


def _allowed_path(path: Path) -> bool:
    lowered = path.name.lower()
    return any(marker in lowered for marker in ALLOW_MARKERS)


def scan_paths(paths: Iterable[Path]) -> list[str]:
    offenders: list[str] = []
    for path in paths:
        if _allowed_path(path):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
        except Exception:
            continue
        for literal in FORBIDDEN_LITERALS:
            if literal in text:
                offenders.append(f"{path}: runtime semantic prompt literal {literal!r}")
        for pattern in FORBIDDEN_PATTERNS:
            if pattern in text:
                offenders.append(f"{path}: prompt-specific semantic helper {pattern!r}")
    return offenders


def scan_repo(repo: Path) -> list[str]:
    return scan_paths((repo / "brain" / "tools").rglob("*.py"))
