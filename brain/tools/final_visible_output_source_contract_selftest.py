from __future__ import annotations

import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import me_anna_ctl_core as ctl


def _runtime_with_candidate(candidate: str) -> dict:
    return {
        "turnId": "source-contract-test-turn",
        "turnUnderstandingContract": {
            "contractId": "contract-source-contract-test",
            "turnId": "source-contract-test-turn",
            "frameSource": "main_ctl_shadow_authoritative",
            "semanticFamily": "self_identity",
            "answerSeed": {
                "candidateVisibleAnswer": candidate,
                "requiredSurfaceClass": "canonical_self_inventory",
            },
        },
        "turnUnderstandingRolloutMeta": {
            "rolloutMode": "authoritative",
            "authoritativeSource": "main_ctl_shadow",
        },
    }


def test_turn_end_prefers_committed_visible_contract() -> None:
    runtime = _runtime_with_candidate("Committed Main/CTL answer.")
    contract = ctl.build_final_visible_output_source_contract(runtime)
    assert contract["text"] == "Committed Main/CTL answer."
    runtime["finalVisibleOutputSourceContract"] = contract

    text, validation = ctl.enforce_turn_end_visible_answer_contract(
        "Clean but wrong outer model answer.",
        runtime,
    )

    assert text == "Committed Main/CTL answer."
    assert validation["status"] == "REPAIRED"
    assert "post_ctl_visible_answer_mismatch" in validation["issues"]
    assert validation["replacementSourceKind"] == "main_ctl_candidate_visible_answer"
    assert validation["committedTextSha256"] == contract["textSha256"]


def test_turn_start_contract_repairs_clean_mismatch() -> None:
    runtime = _runtime_with_candidate("Controller mouth answer.")
    result = {
        "turnId": "source-contract-test-turn",
        "controllerReplyOnly": "Different clean answer.",
    }

    repaired = ctl.apply_final_visible_answer_contract(result, runtime)

    assert repaired["controllerReplyOnly"] == "Controller mouth answer."
    assert repaired["finalVisibleOutputSourceContract"]["text"] == "Controller mouth answer."
    field = repaired["visibleAnswerValidation"]["fields"]["controllerReplyOnly"]
    assert field["status"] == "REPAIRED"
    assert "post_ctl_visible_answer_mismatch" in field["issues"]


def test_gateway_source_uses_final_visible_contract_for_exact_clamp() -> None:
    source = pathlib.Path(__file__).resolve().parents[2] / ".openclaw/extensions/brain-autorecall/index.ts"
    text = source.read_text(encoding="utf-8")
    assert "finalVisibleOutputSourceContract" in text
    assert "finalVisibleOutputContractText" in text
    assert "requireFinalVisibleContract" in text
    assert "options: MeAnnaTurnStateLoadOptions" in text
    assert "await sleep(Math.min(pollIntervalMs" in text
    assert "forceExact" in text
    assert "isBindableExactReplySessionKey" in text
    assert "EXACT_CONTROLLER_REPLY_CLAMP_TTL_MS" in text
    assert "FINAL_VISIBLE_CONTRACT_DELIVERY_TTL_MS" in text
    assert "PENDING_LIFECYCLE_TURN_BACKFILL_MAX_AGE_MS" in text
    assert "notBeforeIso" in text
    assert "createdAtMs + 5_000 < notBeforeMs" in text
    assert re.search(
        r"loadPendingMainTurnFromLifecycle\(\s*workspaceDir,\s*sessionKey,\s*\{\s*notBeforeIso:\s*gatewayHookStartedAt",
        text,
        re.S,
    )
    assert "activeTurnId !== entry.turnId" in text
    assert "meAnnaFinalVisibleContractReply || meAnnaControllerReplyOnly" in text
    assert "rememberFinalVisibleContractDelivery" in text
    assert "freshFinalVisibleContractDeliveryEntries" in text
    assert "singleFreshFinalVisibleContractDelivery" in text
    assert "loadFreshFinalVisibleContractDeliveryFromLifecycle" in text
    assert "freshExactControllerReplyClampEntries" in text
    assert "singleFreshExactControllerReplyClamp" in text
    assert "pendingTelegramSendByChatId.set(normalizedTarget, pending)" in text
    assert "!directTelegramChatId && !exactControllerReplyClampForSession(sessionKey)" in text
    assert "finalVisibleContractDeliveryForSession(sessionKey)" in text
    assert "telegramDeliveryMessageId" in text
    assert "messageId?: string | number" in text
    assert "record-telegram-delivery-receipt" in text
    assert "deliveryMessageId" in text
    assert "meAnnaFinalVisibleContractReply ||\n            meAnnaControllerReplyOnly ||\n            finalVisibleContractDeliveryForSession(sessionKey)" in text
    assert re.search(
        r"const replyOverrideText\s*=\s*(?:preContextReplyOverrideText\s*\|\|\s*)?meAnnaFinalVisibleContractReply\s*\|\|\s*meAnnaControllerReplyOnly\s*\|\|\s*finalVisibleContractDeliveryForSession\(sessionKey\)",
        text,
    )
    assert re.search(
        r"loadMeAnnaTurnState\(\s*workspaceDir,\s*meAnnaResult\.turnId,\s*requireFinalVisibleContract\s*\?\s*DEFAULT_ME_ANNA_CTL_TURN_START_TIMEOUT_MS",
        text,
        re.S,
    )
    assert "!inlineMeAnnaFinalVisibleContractText && !inlineMeAnnaControllerReplyOnly" in text
    assert "replyOverrideText" in text


if __name__ == "__main__":
    test_turn_end_prefers_committed_visible_contract()
    test_turn_start_contract_repairs_clean_mismatch()
    test_gateway_source_uses_final_visible_contract_for_exact_clamp()
    print("PASS final_visible_output_source_contract_selftest")
