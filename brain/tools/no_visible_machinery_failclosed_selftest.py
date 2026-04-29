#!/usr/bin/env python3
from __future__ import annotations

import me_anna_internal_notice_ledger as notices


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    for marker in notices.MACHINERY_DIAGNOSTICS:
        issues = notices.validate_no_visible_machinery_text(f"Visible answer leaked {marker}.")
        require(bool(issues), f"machinery marker must be blocked: {marker}", failures)
    require(
        not notices.validate_no_visible_machinery_text("I need the exact visible item clarified before I answer."),
        "concrete clarification text should be allowed",
        failures,
    )
    if failures:
        raise SystemExit("FAIL no_visible_machinery_failclosed_selftest\n- " + "\n- ".join(failures))
    print("PASS no_visible_machinery_failclosed_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
