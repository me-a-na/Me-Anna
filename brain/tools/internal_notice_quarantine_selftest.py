#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import shutil
import tempfile

import me_anna_internal_notice_ledger as notices


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    workspace = pathlib.Path(tempfile.mkdtemp(prefix="internal-notice-"))
    try:
        notice = notices.record_internal_notice(
            workspace,
            turn_id="turn-1",
            session_key="session-1",
            source_organ="11d",
            notice_kind="review_candidate",
            text="Bounded review candidate for controller review.",
            source_ref="trace-1",
        )
        block = notices.delivery_block_reason(
            visibility_class="internal_only",
            origin_class="internal",
            source_mode="11d",
            title="review",
            message="Bounded review candidate for controller review.",
        )
        visible_block = notices.delivery_block_reason(
            visibility_class="operator_visible",
            origin_class="operator",
            source_mode="main",
            title="answer",
            message="This is an ordinary visible answer.",
        )
        machinery_issues = notices.validate_no_visible_machinery_text(notices.MACHINERY_DIAGNOSTICS[0])
        require(notice.get("visibility") == "internal_only", "internal notices must default internal_only", failures)
        require(bool(block), "internal notice delivery must be blocked", failures)
        require(not visible_block, "ordinary operator-visible answer should not be blocked", failures)
        require(bool(machinery_issues), "machinery diagnostics must be blocked from visible output", failures)
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
    if failures:
        raise SystemExit("FAIL internal_notice_quarantine_selftest\n- " + "\n- ".join(failures))
    print("PASS internal_notice_quarantine_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
