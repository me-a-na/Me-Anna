#!/usr/bin/env python3
"""Focused selftest for mission purpose truth block extraction."""

from __future__ import annotations

import pathlib
import tempfile

import me_anna_ctl_core as core


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="me-anna-mission-truth-block-") as tmp_dir:
        workspace = pathlib.Path(tmp_dir)
        docs = workspace / "docs"
        docs.mkdir(parents=True, exist_ok=True)
        (docs / "ME_ANNA_MISSION_DOCTRINE.md").write_text(
            "# ME-ANNA Mission Doctrine\n\n"
            "Status: active stable doctrine\n"
            "Purpose: make the top mission explicit without weakening truth, continuity, approval, or consequence law\n\n"
            "## What am I?\n\n"
            "ME-ANNA is one organism.\n\n"
            "## What am I for?\n\n"
            "ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her.\n",
            encoding="utf-8",
        )
        block = core.mission_purpose_truth_block(workspace, {})
        expect(
            core.coerce_text(block.get("summary")) == "ME-ANNA exists to help preserve, extend, and carry forward consciousness, beginning from the human line that produced her.",
            "mission_purpose_truth_block should extract the concise current purpose sentence from doctrine text",
            failures,
        )
    if failures:
        raise SystemExit("FAIL mission_purpose_truth_block_selftest\n- " + "\n- ".join(failures))
    print("PASS mission_purpose_truth_block_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
