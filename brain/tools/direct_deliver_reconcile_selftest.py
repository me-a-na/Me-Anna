#!/usr/bin/env python3
"""Focused P18-002e direct deliver reconcile proof."""

from __future__ import annotations

import json
import pathlib
import shutil
import tempfile

import me_anna_direct_deliver_reconcile as reconcile
import me_anna_surface_opening as surfaces
import me_anna_visible_transcript_ledger as ledger


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_turn_state(workspace: pathlib.Path, turn_id: str, *, prompt: str, answer: str, delivery_id: str = "") -> None:
    path = workspace / reconcile.TURN_STATE_DIR_REL / f"{turn_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "turnId": turn_id,
        "sessionKey": "agent:main:main",
        "promptText": prompt,
        "deliveryMessageId": delivery_id,
        "telegramDeliveryMessageId": delivery_id,
        "deliveryReceiptStatus": "delivered" if delivery_id else "",
        "telegramDeliveryReceipt": {
            "status": "delivered" if delivery_id else "",
            "channel": "telegram",
            "messageId": delivery_id,
            "deliveryMessageId": delivery_id,
            "target": "685428367",
            "deliveredAt": "2026-05-02T00:00:00Z",
        },
        "visibleAnswerValidation": {"status": "PASS"},
        "universalTurnContractValidation": {"status": "PASS"},
        "turnExperienceTrace": {
            "validationTrace": {
                "visibleStatus": "PASS",
                "shadowStatus": "PASS",
                "universalStatus": "PASS",
                "receiptStatus": "delivered" if delivery_id else "",
            }
        },
        "finalVisibleOutputSourceContract": {
            "text": answer,
            "textSha256": reconcile.text_sha256(answer),
            "immutableForTurnEnd": True,
        },
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def seed_turn(workspace: pathlib.Path, turn_id: str, *, prompt: str, answer: str, delivery_id: str = "", ledger_answer: str = "", source_message_id: str = "") -> None:
    ledger.record_operator_frame(
        workspace,
        turn_id=turn_id,
        session_key="agent:main:main",
        text=prompt,
        channel="telegram",
        message_id="",
    )
    ledger.record_me_anna_frame(
        workspace,
        turn_id=turn_id,
        session_key="agent:main:main",
        text=ledger_answer or answer,
        channel="telegram",
        message_id=source_message_id,
        delivery_message_id=delivery_id,
        delivery_receipt_at="2026-05-02T00:00:00Z" if delivery_id else "",
    )
    write_turn_state(workspace, turn_id, prompt=prompt, answer=answer, delivery_id=delivery_id)


def main() -> int:
    failures: list[str] = []
    root = pathlib.Path(tempfile.mkdtemp(prefix="direct-deliver-reconcile-"))
    try:
        prompt = "P18-002e direct deliver reconcile prompt"
        answer = "P18-002e direct deliver reconcile answer"
        seed_turn(root, "turn-success", prompt=prompt, answer=answer, delivery_id="9001", source_message_id="internal-1")
        success_run = reconcile.reconcile_run(
            root,
            {
                "runId": "run-success",
                "createdAt": "2026-05-02T00:00:00Z",
                "sessionId": "p18-002e-success",
                "prompt": prompt,
                "cliExitCode": 0,
                "cliFailureClass": "success",
            },
        )
        require(success_run.get("reconcileStatus") == "delivered_before_cli_return", f"success run should deliver before CLI return: {success_run}", failures)
        require(success_run.get("deliveryMessageId") == "9001", "success run must persist delivery id", failures)
        require(success_run.get("textMatchStatus") == "match", "success run must prove text match", failures)
        require(success_run.get("sourceMessageId") == "internal-1", "sourceMessageId must be preserved", failures)

        late_run = reconcile.reconcile_run(
            root,
            {
                "runId": "run-late",
                "createdAt": "2026-05-02T00:00:00Z",
                "sessionId": "p18-002e-late",
                "prompt": prompt,
                "cliExitCode": None,
                "cliFailureClass": "gateway_timeout",
            },
        )
        require(late_run.get("reconcileStatus") == "delivered_after_cli_timeout", f"timeout run should reconcile late delivery: {late_run}", failures)
        reconcile.save_state(root, late_run)

        missing_run = reconcile.reconcile_run(
            root,
            {
                "runId": "run-no-turn",
                "createdAt": "2026-05-02T00:00:00Z",
                "sessionId": "p18-002e-no-turn",
                "prompt": "prompt with no turn",
                "cliExitCode": 1,
                "cliFailureClass": "session_lock",
            },
        )
        require(missing_run.get("reconcileStatus") == "session_lock_no_turn_created", f"session lock without turn must not fake delivery: {missing_run}", failures)
        reconcile.save_state(root, missing_run)
        seed_turn(root, "turn-late-after-window", prompt="prompt with no turn", answer="late answer", delivery_id="9003")
        resumed_run = reconcile.resume_reconcile_run(root, run_id="run-no-turn", reconcile_seconds=0)
        require(resumed_run.get("reconcileStatus") == "delivered_after_cli_timeout", f"resume must attach later controller-visible delivery without resending: {resumed_run}", failures)
        require(resumed_run.get("deliveryMessageId") == "9003", "resume must persist late delivery id", failures)
        require(resumed_run.get("reconcileMode") == "resume_controller_truth_only", "resume must be controller-truth-only", failures)

        seed_turn(root, "turn-missing-id", prompt="prompt missing id", answer="answer missing id", delivery_id="")
        no_id_run = reconcile.reconcile_run(
            root,
            {
                "runId": "run-missing-id",
                "createdAt": "2026-05-02T00:00:00Z",
                "sessionId": "p18-002e-missing-id",
                "prompt": "prompt missing id",
                "cliExitCode": 0,
                "cliFailureClass": "success",
            },
        )
        require(no_id_run.get("reconcileStatus") == "delivery_receipt_missing", f"turn without numeric id must be missing receipt: {no_id_run}", failures)

        ledger.record_me_anna_frame(
            root,
            turn_id="turn-success",
            session_key="agent:main:main",
            text="stale undelivered clarification",
            channel="telegram",
            message_id="",
            delivery_message_id="",
        )
        ledger.record_me_anna_frame(
            root,
            turn_id="turn-success",
            session_key="agent:main:main",
            text=answer,
            channel="telegram",
            message_id="9004",
            delivery_message_id="9004",
            delivery_receipt_at="2026-05-02T00:02:00Z",
        )
        stale_then_delivered_run = reconcile.reconcile_run(
            root,
            {
                "runId": "run-stale-then-delivered",
                "createdAt": "2026-05-02T00:00:00Z",
                "sessionId": "p18-002e-stale-then-delivered",
                "prompt": prompt,
                "cliExitCode": 0,
                "cliFailureClass": "success",
            },
        )
        require(
            stale_then_delivered_run.get("reconcileStatus") == "delivered_before_cli_return",
            f"stale undelivered frame must not beat delivered exact frame: {stale_then_delivered_run}",
            failures,
        )
        require(stale_then_delivered_run.get("textMatchStatus") == "match", "delivered exact frame must prove text match after stale frame", failures)

        seed_turn(root, "turn-mismatch", prompt="prompt mismatch", answer="committed answer", ledger_answer="different delivered answer", delivery_id="9002")
        mismatch_run = reconcile.reconcile_run(
            root,
            {
                "runId": "run-mismatch",
                "createdAt": "2026-05-02T00:00:00Z",
                "sessionId": "p18-002e-mismatch",
                "prompt": "prompt mismatch",
                "cliExitCode": 0,
                "cliFailureClass": "success",
            },
        )
        require(mismatch_run.get("reconcileStatus") == "delivery_receipt_text_mismatch", f"text mismatch must fail provenance: {mismatch_run}", failures)

        selected = surfaces.open_selected_surfaces({"sourceCatalog": {"workspace": str(root)}}, {"surfaceIds": ["delivery_receipt_surface"]})
        payload = (selected.get("openedSurfaces", {}).get("delivery_receipt_surface") or {}).get("deliveryReceiptSurface", {})
        fact_ids = {fact.get("factId") for fact in payload.get("facts", []) if isinstance(fact, dict)}
        require(selected.get("openedSurfaceIds") == ["delivery_receipt_surface"], "delivery_receipt_surface must open", failures)
        require("delivery_receipt:latest" in fact_ids, f"delivery surface must expose latest receipt: {fact_ids}", failures)
        require("delivery_receipt:late_after_cli_timeout" in fact_ids, f"delivery surface must expose late timeout fact: {fact_ids}", failures)
        surface_text = json.dumps(payload, ensure_ascii=True, sort_keys=True)
        require("different delivered answer" not in surface_text and "committed answer" not in surface_text, "delivery surface must not dump raw answer text", failures)
    finally:
        shutil.rmtree(root, ignore_errors=True)
    if failures:
        raise SystemExit("FAIL direct_deliver_reconcile_selftest\n- " + "\n- ".join(failures))
    print("PASS direct_deliver_reconcile_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
