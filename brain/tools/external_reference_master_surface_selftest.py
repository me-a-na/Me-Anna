#!/usr/bin/env python3
"""Focused selftest for P14-020 External Reference Master Surface."""

from __future__ import annotations

import pathlib
import shutil
import tempfile
import http.server
import threading

import me_anna_external_reference as external_reference
import me_anna_main_ctl_semantic_engine as engine
import me_anna_organ_surface_catalog as catalog
import me_anna_surface_opening as surfaces


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def evidence_deck_from_external_payload(payload: dict[str, object]) -> engine.EvidenceDeck:
    facts: list[engine.EvidenceFact] = []
    for fact in payload.get("facts") if isinstance(payload.get("facts"), list) else []:
        if not isinstance(fact, dict):
            continue
        facts.append(
            engine.EvidenceFact(
                engine.coerce_text(fact.get("factId")),
                engine.coerce_text(fact.get("factKind")) or "external_reference_evidence",
                engine.coerce_text(fact.get("sourceRole")) or "external_reference_receipts",
                "external_reference_surface",
                engine.coerce_text(fact.get("sourceTurnId")) or None,
                engine.coerce_text(fact.get("sourceTimestamp")) or None,
                engine.coerce_text(fact.get("text")),
                float(fact.get("confidence") or 0.8),
                70,
                1,
                True,
                False,
            )
        )
    return engine.EvidenceDeck(
        turn_id="turn-external-reference-master",
        base_deck_ref="selected_surface_base",
        evidence_requests=[],
        facts=facts,
        excluded_facts=[],
        unresolved_requests=[],
    )


def main() -> int:
    failures: list[str] = []
    tmp = tempfile.mkdtemp(prefix="me-anna-external-reference-")
    server: http.server.ThreadingHTTPServer | None = None
    try:
        workspace = pathlib.Path(tmp)
        (workspace / "brain" / "_state" / "lifecycle").mkdir(parents=True, exist_ok=True)
        stale_receipt_result = external_reference.record_receipt(
            workspace,
            {
                "tool": "web_fetch",
                "provider": "controller_read_only_fetch",
                "query": "Sumerian an sky heaven ORACC",
                "url": "https://oracc.museum.upenn.edu/",
                "title": "ORACC",
                "snippet": "Receipt fixture for source-supported Sumerian philology claims.",
                "sourceType": "url_fetch",
                "reliabilityClass": "primary_or_scholarly_reference",
                "turnId": "old-turn",
                "extractedClaims": [
                    {
                        "claimId": "claim_an_heaven",
                        "claimText": "The Sumerian sign/word an is associated with sky or heaven in the cited source context.",
                        "sourceUrl": "https://oracc.museum.upenn.edu/",
                        "reliabilityClass": "source_claim",
                    }
                ],
            },
        )
        require(stale_receipt_result.get("status") == "PASS", f"stale receipt recording failed: {stale_receipt_result}", failures)

        class FixtureHandler(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802 - stdlib callback name
                if self.path.startswith("/search"):
                    body = (
                        '{"query":"fixture","results":['
                        '{"title":"Weak social mirror",'
                        '"url":"https://www.facebook.com/not-authoritative",'
                        '"content":"Social mirror should not outrank fetched source evidence."},'
                        '{"title":"Fixture source",'
                        f'"url":"http://127.0.0.1:{self.server.server_address[1]}/fixture",'
                        '"content":"The Sumerian sign/word an is associated with sky or heaven in the cited source context."}]}'
                    ).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                body = b"<html><title>Fixture source</title><body>The Sumerian sign/word an is associated with sky or heaven in the cited source context.</body></html>"
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, _format: str, *_args: object) -> None:
                return

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FixtureHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        fixture_base_url = f"http://127.0.0.1:{server.server_address[1]}"
        fixture_url = f"{fixture_base_url}/fixture"

        definition = catalog.surface_definitions().get("external_reference_surface", {})
        require(definition.get("status") == "openable_compact", f"external_reference_surface must be openable: {definition}", failures)
        require(definition.get("authority") == "read_only_evidence_only", f"external surface must be read-only evidence: {definition}", failures)

        fallback_query = surfaces.external_reference_query_from_plan(
            {
                "initialUnderstanding": {"primaryQuestion": "Plan the evidence needed to verify this claim."},
                "visibleAnswerScopeHint": "Name proof receipts and answer boundaries.",
                "evidenceRequests": [],
            },
            base_deck={"prompt": "Verify me an-na / 𒈨𒀭𒈾 against external sources."},
        )
        require(
            fallback_query == "Verify me an-na / 𒈨𒀭𒈾 against external sources.",
            f"external query fallback must use current operator request, not planner/scope prose: {fallback_query!r}",
            failures,
        )
        dedicated_query = surfaces.external_reference_query_from_plan(
            {
                "evidenceRequests": [
                    {
                        "allowedSources": ["external_reference_surface"],
                        "query": "Retrieve compact receipts about this.",
                        "semanticQuery": "Sumerian me an-na an heaven",
                        "intent": "external verification",
                    }
                ]
            },
            base_deck={"prompt": "ignored"},
        )
        require(
            dedicated_query == "Sumerian me an-na an heaven",
            f"external query should prefer semanticQuery over controller bookkeeping query: {dedicated_query!r}",
            failures,
        )
        refinement_request = {
            "surfaceIds": ["external_reference_surface"],
            "externalReferenceOpenRequest": {
                "requireCurrentTurn": True,
                "turnId": "turn-external-reference-refine",
                "sessionKey": "test-session",
                "url": "",
                "query": "bad initial query",
                "toolCallId": "selftest-refinement",
                "backend": "controller_basic",
            },
        }
        refinement_result = engine.execute_external_reference_refinement(
            workspace,
            refinement_request,
            {
                "semanticOwner": "main_ctl",
                "needsRefinement": True,
                "queries": [],
                "urls": [fixture_url],
                "reason": "opened doctrine facts need direct source fetch",
            },
        )
        require(refinement_result.get("status") == "PASS", f"external refinement execution failed: {refinement_result}", failures)
        refined_selected = surfaces.open_selected_surfaces(
            base_deck={"turnId": "turn-external-reference-refine", "sessionKey": "test-session", "sourceCatalog": {"workspace": str(workspace)}},
            request={
                **refinement_request,
                "externalReferenceOpenRequest": {
                    **refinement_request["externalReferenceOpenRequest"],
                    "skipExecution": True,
                },
            },
        )
        refined_payload = (refined_selected.get("openedSurfaces", {}).get("external_reference_surface") or {}).get("externalReferenceSurface", {})
        refined_receipts = [
            item
            for item in refined_payload.get("receipts", [])
            if isinstance(item, dict) and item.get("turnId") == "turn-external-reference-refine"
        ]
        require(refined_receipts, f"refined current-turn receipt missing from refreshed payload: {refined_payload}", failures)

        base = {"turnId": "turn-external-reference-master", "sessionKey": "test-session", "sourceCatalog": {"workspace": str(workspace)}}
        selected = surfaces.open_selected_surfaces(
            base,
            {
                "surfaceIds": ["external_reference_surface"],
                "externalReferenceOpenRequest": {
                    "requireCurrentTurn": True,
                    "turnId": "turn-external-reference-master",
                    "sessionKey": "test-session",
                    "url": fixture_url,
                    "toolCallId": "selftest-current-fetch",
                    "backend": "controller_basic",
                },
            },
        )
        require(selected.get("openedSurfaceIds") == ["external_reference_surface"], f"external surface did not open: {selected}", failures)
        payload = (selected.get("openedSurfaces", {}).get("external_reference_surface") or {}).get("externalReferenceSurface", {})
        current_receipts = [item for item in payload.get("receipts", []) if isinstance(item, dict) and item.get("turnId") == "turn-external-reference-master"]
        require(current_receipts, f"current-turn receipt missing from external payload: {payload}", failures)
        receipt_id = engine.coerce_text((current_receipts[-1] if current_receipts else {}).get("receiptId"))
        fact_ids = {fact.get("factId") for fact in payload.get("facts", []) if isinstance(fact, dict)}
        require(f"external_reference:receipt:{receipt_id}" in fact_ids, f"receipt fact missing from external payload: {payload}", failures)
        require(f"external_reference:{receipt_id}:content_excerpt" in fact_ids, f"content excerpt fact missing from external payload: {payload}", failures)
        claim_ref = f"external_reference:receipt:{receipt_id}"
        require(payload.get("available") is True, f"external payload must be available with receipt: {payload}", failures)
        fact_source_turns = {fact.get("sourceTurnId") for fact in payload.get("facts", []) if isinstance(fact, dict)}
        require("turn-external-reference-master" in fact_source_turns, f"external facts must carry current sourceTurnId: {payload}", failures)

        decision = engine.normalize_main_ctl_decision(
            {
                "semanticOwner": "main_ctl",
                "semanticFamily": "authority_boundary_external_verification",
                "requiredSurfaces": ["external_reference_surface"],
                "requiredFactsForAnswer": [claim_ref],
                "supportingFacts": [claim_ref],
                "answerDisposition": "direct_answer",
                "candidateVisibleAnswer": "Externally supported in this turn: an is associated with sky/heaven in the fetched source context.",
                "answerClaimLedger": [
                    {
                        "claimId": "claim_external_an_heaven",
                        "claimType": "external_reference_claim",
                        "claimText": "The an/heaven claim is externally supported by an opened read-only source receipt in this turn.",
                        "supportingFactIds": [claim_ref],
                        "status": "supported",
                    }
                ],
            },
            base_deck=base,
            evidence_deck=evidence_deck_from_external_payload(payload),
        )
        missing_validation = engine.validate_decision(
            decision,
            evidence_deck_from_external_payload(payload),
            prompt_text="verify an/heaven externally",
            selected_evidence_deck={"openedSurfaceIds": []},
        )
        require(
            "open_more_required:external_reference_surface" in missing_validation.get("issues", []),
            f"external claim must require opened external_reference_surface: {missing_validation}",
            failures,
        )
        opened_validation = engine.validate_decision(
            decision,
            evidence_deck_from_external_payload(payload),
            prompt_text="verify an/heaven externally",
            selected_evidence_deck={"openedSurfaceIds": ["external_reference_surface"]},
        )
        require(opened_validation.get("status") == "PASS", f"opened external reference claim must validate: {opened_validation}", failures)

        stale_fact = engine.EvidenceFact(
            claim_ref,
            "external_reference_evidence",
            "external_reference_receipts",
            "external_reference_surface",
            "old-turn",
            "2026-01-01T00:00:00Z",
            "Old external receipt fact.",
            0.8,
            70,
            1,
            True,
            False,
        )
        stale_deck = engine.EvidenceDeck(
            turn_id="turn-external-reference-master",
            base_deck_ref="selected_surface_base",
            evidence_requests=[],
            facts=[stale_fact],
            excluded_facts=[],
            unresolved_requests=[],
        )
        stale_validation = engine.validate_decision(
            {**decision, "supportingFacts": [claim_ref], "requiredFactsForAnswer": [claim_ref]},
            stale_deck,
            prompt_text="verify an/heaven externally",
            selected_evidence_deck={"openedSurfaceIds": ["external_reference_surface"]},
        )
        require(
            "external_reference_current_turn_receipt_required" in stale_validation.get("issues", []),
            f"stale external receipt must fail current-turn validation: {stale_validation}",
            failures,
        )

        escalation = surfaces.classify_surface_need_escalation(["external_reference_surface"], {"openedSurfaceIds": []})
        require(
            escalation.get("acceptedSurfaceIds") == ["external_reference_surface"]
            and not escalation.get("approvalRequiredSurfaceIds"),
            f"external reference should be read-only openable now, not approval-gated: {escalation}",
            failures,
        )

        native_payloads = external_reference.native_receipt_payloads_from_agent_text(
            '{"receipts":[{"url":"https://enheduana.org/me/","title":"The cosmic powers","snippet":"The Sumerian me are cosmic powers.","extractedClaims":[{"claimId":"me_cosmic_powers","claimText":"The Sumerian me are cosmic powers.","sourceUrl":"https://enheduana.org/me/"}]}]}',
            query="Sumerian me cosmic powers",
            turn_id="turn-native-parser",
            session_key="test-session",
            tool_call_id="selftest-native-parser",
            run_id="run-native-fixture",
        )
        require(native_payloads and native_payloads[0].get("provider") == "openclaw_native_agent_web", f"native parser did not create native receipt payload: {native_payloads}", failures)
        require(native_payloads[0].get("extractedClaims"), f"native parser must preserve extracted source claims: {native_payloads}", failures)
        capability = external_reference.installed_openclaw_web_capability_status()
        require(
            capability.get("authority") == "transport_diagnostic_only",
            f"OpenClaw web capability status must be diagnostic-only evidence: {capability}",
            failures,
        )
        require(
            "managedSearchProviderRisk" in capability,
            f"OpenClaw web capability status must expose provider fallback risk: {capability}",
            failures,
        )
        require(
            "nativeOrProviderBackedWebAvailable" in capability,
            f"OpenClaw web capability status must expose native/provider availability: {capability}",
            failures,
        )
        searxng_result = external_reference.build_external_reference_receipts_for_turn(
            workspace,
            {
                "requireCurrentTurn": True,
                "turnId": "turn-searxng-provider",
                "sessionKey": "test-session",
                "query": "Sumerian an heaven",
                "backend": "searxng",
                "searxngBaseUrl": fixture_base_url,
                "toolCallId": "selftest-searxng-provider",
            },
        )
        require(searxng_result.get("status") == "PASS", f"SearXNG backend should pass against fixture: {searxng_result}", failures)
        searxng_receipts = external_reference.current_turn_receipts(workspace, turn_id="turn-searxng-provider")
        require(
            any(item.get("provider") == "controller_read_only_search_searxng" for item in searxng_receipts)
            and any(item.get("provider") == "controller_read_only_fetch" for item in searxng_receipts),
            f"SearXNG backend must record search and fetched-source receipts: {searxng_receipts}",
            failures,
        )
        require(
            any(item.get("url") == fixture_url for item in searxng_receipts if item.get("tool") == "web_fetch"),
            f"SearXNG fetch ranking must prioritize fetched source evidence over weak social mirrors: {searxng_receipts}",
            failures,
        )
        original_root_for_block = external_reference.os.environ.get("ME_ANNA_EXTERNAL_REFERENCE_OPENCLAW_PACKAGE_ROOT")
        original_ignore_config = external_reference.os.environ.get("ME_ANNA_EXTERNAL_REFERENCE_IGNORE_OPENCLAW_CONFIG_SEARXNG")
        original_provider_env = {
            env_name: external_reference.os.environ.get(env_name)
            for env_names in external_reference.OPENCLAW_SEARCH_PROVIDER_ENV_VARS.values()
            for env_name in env_names
        }
        blocked_root = workspace / "openclaw-no-provider-fixture"
        (blocked_root / "dist").mkdir(parents=True, exist_ok=True)
        (blocked_root / "package.json").write_text('{"version":"2026.3.23-2"}', encoding="utf-8")
        try:
            external_reference.os.environ["ME_ANNA_EXTERNAL_REFERENCE_OPENCLAW_PACKAGE_ROOT"] = str(blocked_root)
            external_reference.os.environ["ME_ANNA_EXTERNAL_REFERENCE_IGNORE_OPENCLAW_CONFIG_SEARXNG"] = "1"
            for env_name in original_provider_env:
                external_reference.os.environ.pop(env_name, None)
            blocked_native = external_reference.run_openclaw_native_web_reference(
                workspace,
                query="Sumerian me cosmic powers",
                turn_id="turn-native-provider-block",
                session_key="test-session",
                tool_call_id="selftest-native-provider-block",
                request={"timeoutSeconds": 30},
            )
        finally:
            if original_root_for_block is None:
                external_reference.os.environ.pop("ME_ANNA_EXTERNAL_REFERENCE_OPENCLAW_PACKAGE_ROOT", None)
            else:
                external_reference.os.environ["ME_ANNA_EXTERNAL_REFERENCE_OPENCLAW_PACKAGE_ROOT"] = original_root_for_block
            if original_ignore_config is None:
                external_reference.os.environ.pop("ME_ANNA_EXTERNAL_REFERENCE_IGNORE_OPENCLAW_CONFIG_SEARXNG", None)
            else:
                external_reference.os.environ["ME_ANNA_EXTERNAL_REFERENCE_IGNORE_OPENCLAW_CONFIG_SEARXNG"] = original_ignore_config
            for env_name, value in original_provider_env.items():
                if value is None:
                    external_reference.os.environ.pop(env_name, None)
                else:
                    external_reference.os.environ[env_name] = value
        require(
            blocked_native.get("status") == "FAIL"
            and (
                "refusing keyless managed DuckDuckGo fallback" in str(blocked_native.get("reason") or "")
                or "configured SearXNG endpoint exists" in str(blocked_native.get("reason") or "")
            ),
            f"native web should fail closed when only keyless managed fallback is available: {blocked_native}",
            failures,
        )
        helper_cwd = external_reference.openclaw_helper_cwd(workspace)
        require(
            workspace.resolve() not in helper_cwd.resolve().parents and helper_cwd.resolve() != workspace.resolve(),
            f"native helper cwd must be isolated from ME-ANNA workspace: workspace={workspace} helper={helper_cwd}",
            failures,
        )

        original_run = external_reference.subprocess.run
        captured_run: dict[str, object] = {}

        class FakeCompleted:
            returncode = 0
            stderr = ""
            stdout = (
                '{"runId":"run-helper-quarantine","result":{"payloads":[{"text":"'
                '{\\"receipts\\":[{\\"url\\":\\"https://example.org/source\\",\\"title\\":\\"Source\\",'
                '\\"snippet\\":\\"Evidence snippet\\",\\"extractedClaims\\":[{\\"claimText\\":\\"Evidence claim\\",'
                '\\"sourceUrl\\":\\"https://example.org/source\\"}]}]}'
                '"}]}}'
            )

        def fake_run(cmd: object, **kwargs: object) -> FakeCompleted:
            captured_run["cmd"] = cmd
            captured_run["cwd"] = kwargs.get("cwd")
            captured_run["env"] = kwargs.get("env")
            return FakeCompleted()

        try:
            external_reference.subprocess.run = fake_run  # type: ignore[assignment]
            quarantine_result = external_reference.run_openclaw_native_web_reference(
                workspace,
                query="Sumerian me cosmic powers",
                turn_id="turn-native-helper-quarantine",
                session_key="test-session",
                tool_call_id="selftest-native-helper-quarantine",
                request={"timeoutSeconds": 30, "allowKeylessManagedSearch": True},
            )
        finally:
            external_reference.subprocess.run = original_run  # type: ignore[assignment]
        captured_env = captured_run.get("env") if isinstance(captured_run.get("env"), dict) else {}
        captured_cwd = pathlib.Path(str(captured_run.get("cwd") or ""))
        require(quarantine_result.get("status") == "PASS", f"native helper quarantine fake run should pass: {quarantine_result}", failures)
        require(
            isinstance(quarantine_result.get("openclawWebCapability"), dict),
            f"native helper result must include OpenClaw web capability diagnostics: {quarantine_result}",
            failures,
        )
        require(captured_env.get("ME_ANNA_EXTERNAL_REFERENCE_HELPER") == "1", f"native helper env flag missing: {captured_env}", failures)
        require(captured_env.get("ME_ANNA_SUPPRESS_CONTROLLER_HOOKS") == "external_reference", f"controller suppress env flag missing: {captured_env}", failures)
        require(
            workspace.resolve() not in captured_cwd.resolve().parents and captured_cwd.resolve() != workspace.resolve(),
            f"native helper subprocess cwd must be outside ME-ANNA workspace: {captured_cwd}",
            failures,
        )
        original_root = external_reference.os.environ.get("ME_ANNA_EXTERNAL_REFERENCE_OPENCLAW_ROOT")
        transcript_root = workspace / "openclaw-root"
        transcript_session = "meanna-external-web-transcript-fallback"
        transcript_path = transcript_root / "agents" / "main" / "sessions" / f"{transcript_session}.jsonl"
        transcript_path.parent.mkdir(parents=True, exist_ok=True)
        transcript_path.write_text(
            "\n".join(
                [
                    '{"type":"session","version":3,"id":"meanna-external-web-transcript-fallback"}',
                    '{"type":"message","message":{"role":"assistant","content":[{"type":"text","text":"{\\"receipts\\":[{\\"url\\":\\"https://example.org/transcript-source\\",\\"title\\":\\"Transcript Source\\",\\"snippet\\":\\"Transcript evidence\\",\\"extractedClaims\\":[{\\"claimText\\":\\"Transcript claim\\",\\"sourceUrl\\":\\"https://example.org/transcript-source\\"}]}]}"}]}}',
                ]
            ),
            encoding="utf-8",
        )

        class EmptyStdoutCompleted:
            returncode = 0
            stdout = ""
            stderr = ""

        def fake_empty_run(cmd: object, **kwargs: object) -> EmptyStdoutCompleted:
            return EmptyStdoutCompleted()

        try:
            external_reference.os.environ["ME_ANNA_EXTERNAL_REFERENCE_OPENCLAW_ROOT"] = str(transcript_root)
            external_reference.subprocess.run = fake_empty_run  # type: ignore[assignment]
            transcript_result = external_reference.run_openclaw_native_web_reference(
                workspace,
                query="transcript fallback query",
                turn_id="turn-native-transcript-fallback",
                session_key="test-session",
                tool_call_id="selftest-native-transcript-fallback",
                request={"timeoutSeconds": 30, "openclawSessionId": transcript_session, "allowKeylessManagedSearch": True},
            )
        finally:
            external_reference.subprocess.run = original_run  # type: ignore[assignment]
            if original_root is None:
                external_reference.os.environ.pop("ME_ANNA_EXTERNAL_REFERENCE_OPENCLAW_ROOT", None)
            else:
                external_reference.os.environ["ME_ANNA_EXTERNAL_REFERENCE_OPENCLAW_ROOT"] = original_root
        require(transcript_result.get("status") == "PASS", f"native transcript fallback should pass: {transcript_result}", failures)
        require(transcript_result.get("nativeTranscriptUsed") is True, f"native transcript fallback should be marked used: {transcript_result}", failures)
        transcript_receipts = external_reference.current_turn_receipts(workspace, turn_id="turn-native-transcript-fallback")
        require(
            transcript_receipts and transcript_receipts[-1].get("url") == "https://example.org/transcript-source",
            f"native transcript fallback receipt not recorded: {transcript_receipts}",
            failures,
        )

        original_native = external_reference.run_openclaw_native_web_reference

        def fake_native(workspace_arg: pathlib.Path, **kwargs: object) -> dict[str, object]:
            receipt = external_reference.record_receipt(
                workspace_arg,
                {
                    "tool": "web_search+web_fetch",
                    "provider": "openclaw_native_agent_web",
                    "query": kwargs.get("query"),
                    "url": "https://enheduana.org/me/",
                    "title": "The cosmic powers",
                    "snippet": "The Sumerian me are cosmic powers.",
                    "sourceType": "native_web_source",
                    "reliabilityClass": "openclaw_native_web_receipt",
                    "turnId": kwargs.get("turn_id"),
                    "sessionKey": kwargs.get("session_key"),
                    "toolCallId": kwargs.get("tool_call_id"),
                    "extractedClaims": [
                        {
                            "claimId": "me_cosmic_powers",
                            "claimText": "The Sumerian me are cosmic powers.",
                            "sourceUrl": "https://enheduana.org/me/",
                        }
                    ],
                },
            )
            return {
                "status": "PASS",
                "backend": "openclaw_native_agent_web",
                "events": [receipt],
                "currentTurnReceiptCount": len(external_reference.current_turn_receipts(workspace_arg, turn_id=str(kwargs.get("turn_id") or ""))),
            }

        try:
            external_reference.run_openclaw_native_web_reference = fake_native  # type: ignore[assignment]
            native_result = external_reference.build_external_reference_receipts_for_turn(
                workspace,
                {
                    "requireCurrentTurn": True,
                    "turnId": "turn-native-default",
                    "sessionKey": "test-session",
                    "query": "Sumerian me cosmic powers",
                    "backend": "openclaw_native_agent_web",
                    "toolCallId": "selftest-native-default",
                },
            )
        finally:
            external_reference.run_openclaw_native_web_reference = original_native  # type: ignore[assignment]
        require(native_result.get("backend") == "openclaw_native_agent_web", f"default backend must be native OpenClaw web: {native_result}", failures)
        native_receipts = external_reference.current_turn_receipts(workspace, turn_id="turn-native-default")
        require(native_receipts and native_receipts[-1].get("provider") == "openclaw_native_agent_web", f"native backend receipt not recorded: {native_receipts}", failures)
    finally:
        if server:
            server.shutdown()
            server.server_close()
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        raise SystemExit("FAIL external_reference_master_surface_selftest\n- " + "\n- ".join(failures))
    print("PASS external_reference_master_surface_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
