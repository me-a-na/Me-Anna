#!/usr/bin/env python3
from __future__ import annotations

import me_anna_kernel_validators as validators
import me_anna_surface_opening as surfaces


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def minimal_decision(candidate: str) -> dict:
    return {
        "semanticOwner": "main_ctl",
        "inventoryId": "canonical-self-test",
        "semanticFamily": "interpretive_completion",
        "requiredSurfaceClass": "visible_transcript_ledger",
        "requiredSurfaces": ["visible_transcript_ledger"],
        "primaryQuestion": "The operator is asking for the list or overview of the me that Inanna got in the prior myth context.",
        "answerScope": "Provide the bounded list/overview now, naming the evidence boundary instead of claiming external verification.",
        "styleObligations": ["Answer the requested list/overview directly."],
        "requiredFactsForAnswer": [],
        "supportingFacts": [],
        "answerClaimLedger": [],
        "candidateVisibleAnswer": candidate,
        "consultDecision": {"consultDecision": "none"},
    }


def main() -> int:
    failures: list[str] = []
    selected_empty = {"openedSurfaceIds": []}
    selected_visible = {"openedSurfaceIds": ["visible_transcript_ledger"]}

    punt = minimal_decision(
        "If you mean the Sumerian myth, I can give the gist. If you want, I can now give you a longer itemized list."
    )
    validation = validators.validate_main_ctl_decision(punt, {"facts": []}, {"prompt": "ok tell me all the me she got"})
    require(
        "declared_list_request_deferred_in_visible_answer" in validation.get("issues", []),
        f"declared list request must not pass when candidate punts to a later list: {validation}",
        failures,
    )

    open_more = surfaces.open_more_validation_issues(punt, selected_empty)
    require(
        "open_more_required:visible_transcript_ledger" in open_more,
        f"visible transcript required by the structured decision must force a surface open: {open_more}",
        failures,
    )
    require(
        not surfaces.open_more_validation_issues(punt, selected_visible),
        "visible transcript requirement should be satisfied once the surface is opened",
        failures,
    )
    deictic_plan = {
        "surfaceOpenRequestExplicit": True,
        "surfaceOpenRequest": {"surfaceIds": []},
        "turnOrientationFrame": {
            "selectedTools": ["visible_transcript_ledger", "current_operator_context_inventory"],
            "selectedTruthSurfaces": ["current_operator_context_inventory"],
            "selectedVisibleFrameRefs": ["vf-prior-inanna-answer"],
            "deicticResolutions": [{"pronoun": "she", "boundFrameRef": "vf-prior-inanna-answer"}],
        },
    }
    deictic_surface_ids = surfaces.surface_ids_from_evidence_plan(deictic_plan)
    require(
        deictic_surface_ids == ["visible_transcript_ledger"],
        f"explicit empty surface request may still open only protocol/deictic visible transcript evidence, got {deictic_surface_ids}",
        failures,
    )
    non_deictic_plan = {
        "surfaceOpenRequestExplicit": True,
        "surfaceOpenRequest": {"surfaceIds": []},
        "turnOrientationFrame": {
            "selectedTools": ["visible_transcript_ledger"],
            "selectedTruthSurfaces": ["current_operator_context_inventory"],
            "selectedVisibleFrameRefs": [],
            "deicticResolutions": [],
        },
    }
    require(
        not surfaces.surface_ids_from_evidence_plan(non_deictic_plan),
        f"selectedTools alone must not bypass an explicit no-surface request without structured visible/deictic need: {surfaces.surface_ids_from_evidence_plan(non_deictic_plan)}",
        failures,
    )

    bounded_list = minimal_decision(
        "I cannot prove an exhaustive canonical list from opened external sources here, but I can answer with a bounded itemized overview: kingship, priesthood, truth, judgment, craft, music, scribal art, sexual power, heroism, authority, and social order."
    )
    validation = validators.validate_main_ctl_decision(bounded_list, {"facts": []}, {"prompt": "ok tell me all the me she got"})
    require(
        "declared_list_request_deferred_in_visible_answer" not in validation.get("issues", []),
        f"bounded current list should not be treated as a deferral: {validation}",
        failures,
    )

    if failures:
        raise SystemExit("FAIL cultural_reference_followup_obedience_selftest\n- " + "\n- ".join(failures))
    print("PASS cultural_reference_followup_obedience_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
