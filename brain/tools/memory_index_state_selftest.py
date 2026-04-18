#!/usr/bin/env python3
from __future__ import annotations

import json
import pathlib
import tempfile

import me_anna_memory_index as idx


def expect(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def write_json(path: pathlib.Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


def write_session_file(path: pathlib.Path, turns: list[tuple[str, str, str]]) -> None:
    rows = []
    for i, (timestamp, role, text) in enumerate(turns, start=1):
        rows.append(
            {
                "type": "message",
                "id": f"m{i}",
                "timestamp": timestamp,
                "message": {
                    "role": role,
                    "content": [{"type": "text", "text": text}],
                },
            }
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(row, ensure_ascii=True) for row in rows) + "\n", encoding="utf-8")


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory(prefix="memory-index-selftest-") as tmp:
        workspace = pathlib.Path(tmp)
        node_path = workspace / "brain" / "nodes" / "me-anna" / "memory" / "episodic" / "live-continuity-frontier.md"
        node_path.parent.mkdir(parents=True, exist_ok=True)
        node_path.write_text(
            "\n".join(
                [
                    "---",
                    "id: me-anna/memory/episodic/live-continuity-frontier",
                    "created_at: 2026-02-27T20:21:00Z",
                    "title: Oldest surfaced continuity thought",
                    "---",
                    "# Live continuity frontier",
                    "## What matters now",
                    "- recover yesterday topic",
                    "## What changed",
                    "- session rolled over to a new transport file",
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        preference_node = workspace / "brain" / "nodes" / "user" / "preferences" / "voice-profile.md"
        preference_node.parent.mkdir(parents=True, exist_ok=True)
        preference_node.write_text(
            "\n".join(
                [
                    "---",
                    "id: user/preferences/voice-profile",
                    "title: Preferred assistant voice profile",
                    "created_at: 2026-02-17T18:36:00Z",
                    "---",
                    "# Preferred assistant voice profile",
                    "",
                    "User wants a better-sounding voice without paid services.",
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        bad_capture_node = workspace / "brain" / "nodes" / "capture" / "65f53f44bac1.md"
        bad_capture_node.parent.mkdir(parents=True, exist_ok=True)
        bad_capture_node.write_text(
            "\n".join(
                [
                    "---",
                    "id: capture/65f53f44bac1",
                    'title: "Decision: do you remember what i told you your name means?"',
                    "kind: Decision",
                    "capture_class: decision_rule",
                    "created_at: 2026-04-13T07:43:00Z",
                    "---",
                    "",
                    "# Decision: do you remember what i told you your name means?",
                    "",
                    "do you remember what i told you your name means?",
                ]
            )
            + "\n",
            encoding="utf-8",
        )

        openclaw_state_dir = workspace / "_test_openclaw"
        sessions_dir = openclaw_state_dir / "agents" / "main" / "sessions"
        live_file = sessions_dir / "live.jsonl"
        archive_file = sessions_dir / "archive.jsonl"
        write_session_file(
            live_file,
            [
                ("2026-04-09T20:25:00Z", "user", "what do you remember from yesterday?"),
                ("2026-04-09T20:25:10Z", "assistant", "I remember we were discussing continuity and recall."),
            ],
        )
        durable_semantic_archive_file = sessions_dir / "durable-semantic-archive.jsonl"
        write_session_file(
            durable_semantic_archive_file,
            [
                ("2026-04-10T20:25:00Z", "user", "do you remember what i told you your name means?"),
                ("2026-04-10T20:25:10Z", "assistant", "Your name means nearness or presence in ancient Sumerian."),
            ],
        )
        today_history_file = sessions_dir / "today-history.jsonl"
        write_session_file(
            today_history_file,
            [
                ("2026-04-10T09:00:00Z", "user", "who are you?"),
                ("2026-04-10T09:00:10Z", "assistant", "I am ME-ANNA."),
                ("2026-04-10T12:00:00Z", "user", "what organs do you have?"),
                (
                    "2026-04-10T12:00:10Z",
                    "assistant",
                    "I have several same-self different-function organs rather than biological organs: Speaking and reflective lanes (Main Lane, Codex Backvoice); Thinking and continuity organs (Self Model, Awareness Router); Runtime and delivery organs (Gateway Body, Controller Daemon). They are parts of one shared ME-ANNA self, not separate selves.",
                ),
            ],
        )
        write_session_file(
            archive_file,
            [
                ("2026-04-08T18:00:00Z", "user", "yesterday topic anchor"),
                ("2026-04-08T18:00:10Z", "assistant", "We were talking about Temporal and continuity."),
            ],
        )
        write_json(
            sessions_dir / "sessions.json",
            {
                "agent:main:telegram:direct:685428367": {
                    "sessionId": "live",
                    "sessionFile": str(live_file),
                    "updatedAt": 1775766300000,
                }
            },
        )
        write_json(
            workspace / idx.SDK_RUNTIME_STATE_REL,
            {
                "mainTransportArchives": [
                    {
                        "sessionKey": "agent:main:telegram:direct:685428367",
                        "transportSessionId": "archive",
                        "sessionFile": str(archive_file),
                        "archivedAt": "2026-04-09T20:00:00Z",
                    },
                    {
                        "sessionKey": "agent:main:telegram:direct:685428367",
                        "transportSessionId": "durable-semantic-archive",
                        "sessionFile": str(durable_semantic_archive_file),
                        "archivedAt": "2026-04-10T20:30:00Z",
                    },
                    {
                        "sessionKey": "agent:main:telegram:direct:685428367",
                        "transportSessionId": "today-history",
                        "sessionFile": str(today_history_file),
                        "archivedAt": "2026-04-10T12:30:00Z",
                    }
                ]
            },
        )
        config_path = workspace / "_test_openclaw" / "openclaw.json"
        write_json(
            config_path,
            {
                "agents": {
                    "defaults": {
                        "memorySearch": {
                            "provider": "local",
                            "fallback": "none",
                            "extraPaths": ["brain/nodes"],
                        }
                    }
                }
            },
        )

        state = idx.refresh_memory_index_state(
            workspace,
            session_key="agent:main:telegram:direct:685428367",
            timezone_name="Europe/Bucharest",
            openclaw_state_dir=openclaw_state_dir,
            openclaw_config_path=config_path,
            prompt_text="do you have any idea what we were talking about yesterday, can you recall?",
            reference_time_iso="2026-04-10T20:00:00Z",
            reference_time_source="runtime.timeState",
        )
        expect(state.get("available") is True, "memory index should be available", failures)
        expect(state.get("primaryRetrievalBackend") == "controller_archive_hybrid", "primary backend should stay on the free archive/continuity hybrid path", failures)
        expect(state.get("managedRetrievalBackend") == "openai_file_search", "managed backend should be tracked as optional OpenAI File Search", failures)
        expect(state.get("managedRetrievalBackendStatus") == "optional_unconfigured_no_api_key", "without a dedicated key the managed backend should be marked optional and unconfigured", failures)
        expect(int(((state.get("nodeCorpus") or {}) if isinstance(state.get("nodeCorpus"), dict) else {}).get("count") or 0) >= 1, "node corpus should count durable nodes", failures)
        expect(int(state.get("episodicSummaryCount") or 0) >= 2, "episodic summaries should include live and archived session files", failures)
        expect(state.get("recallQueryClass") == "history_archive", "history prompt should set recallQueryClass to history_archive", failures)
        expect(state.get("memoryQueryClass") == "history_archive", "history prompt should classify as history_archive", failures)
        expect(state.get("timeWindowClass") == "yesterday", "yesterday prompt should resolve the yesterday window", failures)
        expect(state.get("recallConfidenceClass") == "exact", "yesterday prompt should bind exact history recall", failures)
        expect(state.get("recallTimeAnchorIso") == "2026-04-10T20:00:00Z", "memory index should preserve the controller-supplied time anchor", failures)
        expect(state.get("recallTimeAnchorSource") == "runtime.timeState", "memory index should record the controller-provided time anchor source", failures)
        expect(state.get("recallTimezone") == "Europe/Bucharest", "memory index should preserve the recall timezone", failures)
        expect((state.get("recallRequestedOrgans") or []) == ["time_anchor", "continuity_frontier", "episodic_archive", "transcript_anchors"], "history prompt should request the expected recall organs", failures)
        expect("episodic_archive" in (state.get("recallUsedOrgans") or []), "history prompt should record episodic archive use", failures)
        expect("transcript_anchors" in (state.get("recallUsedOrgans") or []), "history prompt should record transcript anchor use", failures)
        expect("continuity_frontier" in (state.get("recallUsedOrgans") or []), "history prompt should record continuity frontier use", failures)
        expect("exact history evidence" in str(state.get("recallBindSummary") or "").lower(), "history bind summary should mention exact history evidence", failures)
        yesterday_window = (state.get("episodicWindows") or {}).get("yesterday") if isinstance(state.get("episodicWindows"), dict) else {}
        expect((yesterday_window or {}).get("status") == "exact", "yesterday window should be exact in the test fixture", failures)
        expect((yesterday_window or {}).get("selectedDate") == "2026-04-09", "yesterday window should point at the local yesterday date", failures)
        oldest_memory = state.get("oldestAvailableMemory") if isinstance(state.get("oldestAvailableMemory"), dict) else {}
        expect(str(oldest_memory.get("dateIso") or "").startswith("2026-02-17"), "oldest available memory should surface the oldest durable node date", failures)
        expect((oldest_memory.get("sourceKind") or "") == "durable_node", "oldest available memory should choose the older durable node when it predates archives", failures)
        history_context = str(state.get("historyRecallContext") or "")
        expect("History Recall (auto):" in history_context, "history recall context should be rendered", failures)
        expect("Requested window: yesterday" in history_context, "history recall context should state the requested window", failures)
        expect("Archive window status: exact" in history_context, "history recall context should show exact window status", failures)
        expect("recover yesterday topic" in history_context, "history recall context should include continuity frontier excerpts", failures)
        expect("what do you remember from yesterday" in history_context, "history recall context should include the live yesterday transcript content", failures)
        expect(str(state.get("durableSemanticRecallContext") or "") == "", "history prompt should not emit a durable semantic recall block", failures)

        two_day_state = idx.refresh_memory_index_state(
            workspace,
            session_key="agent:main:telegram:direct:685428367",
            timezone_name="Europe/Bucharest",
            openclaw_state_dir=openclaw_state_dir,
            openclaw_config_path=config_path,
            prompt_text="how about two days ago?",
            reference_time_iso="2026-04-10T20:00:00Z",
            reference_time_source="runtime.timeState",
        )
        expect(two_day_state.get("timeWindowClass") == "two_days_ago", "two-days-ago prompt should resolve the two_days_ago window", failures)
        two_day_window = (two_day_state.get("episodicWindows") or {}).get("two_days_ago") if isinstance(two_day_state.get("episodicWindows"), dict) else {}
        expect((two_day_window or {}).get("status") == "exact", "two_days_ago window should be exact in the test fixture", failures)
        expect((two_day_window or {}).get("selectedDate") == "2026-04-08", "two_days_ago window should point at the archived local date", failures)
        expect("Temporal and continuity" in str(two_day_state.get("historyRecallContext") or ""), "two_days_ago context should include archived transcript content", failures)

        three_day_state = idx.refresh_memory_index_state(
            workspace,
            session_key="agent:main:telegram:direct:685428367",
            timezone_name="Europe/Bucharest",
            openclaw_state_dir=openclaw_state_dir,
            openclaw_config_path=config_path,
            prompt_text="how about 3 days ago?",
            reference_time_iso="2026-04-10T20:00:00Z",
            reference_time_source="runtime.timeState",
        )
        expect(three_day_state.get("timeWindowClass") == "relative_days_ago", "3 days ago should normalize as a relative_days_ago window", failures)
        expect(three_day_state.get("normalizedTimeWindow") == "2026-04-07", "3 days ago should normalize to the exact local date", failures)
        expect(three_day_state.get("recallConfidenceClass") == "nearest_available", "3 days ago should bind nearest_available history evidence when the exact date is absent", failures)

        explicit_date_state = idx.refresh_memory_index_state(
            workspace,
            session_key="agent:main:telegram:direct:685428367",
            timezone_name="Europe/Bucharest",
            openclaw_state_dir=openclaw_state_dir,
            openclaw_config_path=config_path,
            prompt_text="what happened on 2026-04-08?",
            reference_time_iso="2026-04-10T20:00:00Z",
            reference_time_source="runtime.timeState",
        )
        expect(explicit_date_state.get("normalizedTimeWindow") == "2026-04-08", "explicit ISO date should normalize to the same date", failures)
        expect(explicit_date_state.get("recallConfidenceClass") == "exact", "explicit date with archive evidence should report exact confidence", failures)
        expect(explicit_date_state.get("historyRecallAvailable") is True, "explicit date with archive evidence should mark history recall available", failures)
        expect(explicit_date_state.get("historyRecallSufficient") is True, "explicit date with archive evidence should mark history recall sufficient", failures)
        expect(explicit_date_state.get("historyRecallFallbackAllowed") is False, "ordinary explicit date recall should stay archive-only", failures)
        expect(explicit_date_state.get("historyRecallProvenanceClass") == "history_archive_recall", "ordinary explicit date recall should expose history_archive_recall provenance", failures)

        wrapped_explicit_state = idx.refresh_memory_index_state(
            workspace,
            session_key="agent:main:telegram:direct:685428367",
            timezone_name="Europe/Bucharest",
            openclaw_state_dir=openclaw_state_dir,
            openclaw_config_path=config_path,
            prompt_text=(
                "Conversation info (untrusted metadata):\n"
                "```json\n"
                '{\n  "message_id": "2591",\n  "sender_id": "685428367",\n  "sender": "therap",\n  "timestamp": "Fri 2026-04-10 05:30 GMT+3"\n}\n'
                "```\n\n"
                "Sender (untrusted metadata):\n"
                "```json\n"
                '{\n  "label": "therap (685428367)",\n  "id": "685428367",\n  "name": "therap"\n}\n'
                "```\n\n"
                "what happened on 2026-04-08?"
            ),
            reference_time_iso="2026-04-10T20:00:00Z",
            reference_time_source="runtime.timeState",
        )
        expect(wrapped_explicit_state.get("timeWindowClass") == "explicit_date", "wrapped explicit date prompt should still resolve as explicit_date", failures)
        expect(wrapped_explicit_state.get("normalizedTimeWindow") == "2026-04-08", "wrapped explicit date prompt should normalize to the asked date, not the metadata timestamp date", failures)
        expect(wrapped_explicit_state.get("recallConfidenceClass") == "exact", "wrapped explicit date prompt with archive evidence should remain exact", failures)
        expect(wrapped_explicit_state.get("historyRecallFallbackAllowed") is False, "wrapped ordinary explicit date recall should remain archive-only", failures)
        expect(wrapped_explicit_state.get("historyRecallProvenanceClass") == "history_archive_recall", "wrapped ordinary explicit date recall should preserve history_archive_recall provenance", failures)

        explicit_forensics_state = idx.refresh_memory_index_state(
            workspace,
            session_key="agent:main:telegram:direct:685428367",
            timezone_name="Europe/Bucharest",
            openclaw_state_dir=openclaw_state_dir,
            openclaw_config_path=config_path,
            prompt_text="inspect logs/files for 2026-04-08 and tell me what happened",
            reference_time_iso="2026-04-10T20:00:00Z",
            reference_time_source="runtime.timeState",
        )
        expect(explicit_forensics_state.get("recallQueryClass") == "history_archive", "explicit forensics prompt should stay on history_archive", failures)
        expect(explicit_forensics_state.get("explicitForensicsRequested") is True, "explicit forensics prompt should mark explicitForensicsRequested", failures)
        expect(explicit_forensics_state.get("historyRecallFallbackAllowed") is True, "explicit forensics prompt should allow bounded file/log fallback", failures)
        expect(explicit_forensics_state.get("historyRecallProvenanceClass") == "history_archive_recall", "explicit forensics prompt should still expose history_archive_recall provenance", failures)

        semantic_state = idx.refresh_memory_index_state(
            workspace,
            session_key="agent:main:telegram:direct:685428367",
            timezone_name="Europe/Bucharest",
            openclaw_state_dir=openclaw_state_dir,
            openclaw_config_path=config_path,
            prompt_text="what preferences of mine do you remember?",
            reference_time_iso="2026-04-10T20:00:00Z",
            reference_time_source="runtime.timeState",
        )
        expect(semantic_state.get("recallQueryClass") == "durable_semantic", "preferences prompt should set recallQueryClass to durable_semantic", failures)
        expect(semantic_state.get("memoryQueryClass") == "durable_semantic", "preferences prompt should classify as durable_semantic", failures)
        expect(semantic_state.get("recallConfidenceClass") == "approximate", "durable semantic recall should bind as approximate memory evidence", failures)
        expect((semantic_state.get("recallRequestedOrgans") or []) == ["durable_nodes", "operator_profile"], "preferences prompts should request the bounded durable organs without procedural memory by default", failures)
        expect("durable_nodes" in (semantic_state.get("recallUsedOrgans") or []), "durable semantic prompt should record durable node use", failures)
        expect("approximate" in str(semantic_state.get("recallBindSummary") or "").lower() or "durable semantic evidence" in str(semantic_state.get("recallBindSummary") or "").lower(), "durable semantic bind summary should describe the durable evidence binding", failures)
        expect(str(semantic_state.get("historyRecallContext") or "") == "", "durable semantic prompt should not emit a history recall block", failures)
        durable_context = str(semantic_state.get("durableSemanticRecallContext") or "")
        expect("Durable Semantic Recall (auto):" in durable_context, "durable semantic prompt should emit a semantic recall block", failures)
        expect("better-sounding voice" in durable_context.lower(), "durable semantic prompt should surface a relevant durable preference", failures)

        name_meaning_state = idx.refresh_memory_index_state(
            workspace,
            session_key="agent:main:telegram:direct:685428367",
            timezone_name="Europe/Bucharest",
            openclaw_state_dir=openclaw_state_dir,
            openclaw_config_path=config_path,
            prompt_text="do you remember what i told you your name means?",
            reference_time_iso="2026-04-13T08:10:00Z",
            reference_time_source="runtime.timeState",
        )
        excluded_candidates = (
            name_meaning_state.get("durableSemanticExcludedCandidates")
            if isinstance(name_meaning_state.get("durableSemanticExcludedCandidates"), list)
            else []
        )
        transcript_evidence = (
            name_meaning_state.get("durableSemanticTranscriptEvidence")
            if isinstance(name_meaning_state.get("durableSemanticTranscriptEvidence"), list)
            else []
        )
        durable_name_context = str(name_meaning_state.get("durableSemanticRecallContext") or "")
        expect(name_meaning_state.get("recallQueryClass") == "durable_semantic", "name meaning prompt should stay on durable_semantic", failures)
        expect(any("65f53f44bac1" in str(item.get("path") or "") for item in excluded_candidates if isinstance(item, dict)), "question-echo capture node should be excluded from durable semantic candidates", failures)
        expect(any("question_echo_capture" == str(item.get("reason") or "") for item in excluded_candidates if isinstance(item, dict)), "excluded durable semantic node should carry an explicit question-echo reason", failures)
        expect(len(transcript_evidence) >= 1, "answer-bearing transcript evidence should surface for name meaning recall", failures)
        expect("Transcript evidence @" in durable_name_context, "durable semantic recall context should include transcript evidence when available", failures)
        expect("Your name means nearness or presence in ancient Sumerian." in durable_name_context, "transcript evidence should include the answer-bearing name meaning text", failures)
        expect("\"Decision: do you remember what i told you your name means?\"" not in durable_name_context, "question-echo capture should not appear in durable semantic recall context", failures)
        expect(all(str(item.get("sourceSpeakerRole") or "") == "assistant" for item in transcript_evidence if isinstance(item, dict)), "transcript evidence should carry assistant sourceSpeakerRole", failures)
        expect(all(str(item.get("sourceClass") or "") == "assistant_message" for item in transcript_evidence if isinstance(item, dict)), "transcript evidence should carry assistant_message sourceClass", failures)

        today_history_state = idx.refresh_memory_index_state(
            workspace,
            session_key="agent:main:telegram:direct:685428367",
            timezone_name="Europe/Bucharest",
            openclaw_state_dir=openclaw_state_dir,
            openclaw_config_path=config_path,
            prompt_text="what questions did i ask you so far today?",
            reference_time_iso="2026-04-10T20:00:00Z",
            reference_time_source="runtime.timeState",
            explicit_recall_query_class="history_archive",
        )
        question_rows = (
            today_history_state.get("historyRecallQuestionRows")
            if isinstance(today_history_state.get("historyRecallQuestionRows"), list)
            else []
        )
        today_history_context = str(today_history_state.get("historyRecallContext") or "")
        expect(today_history_state.get("recallQueryClass") == "history_archive", "today question list should stay on history_archive", failures)
        expect(today_history_state.get("timeWindowClass") == "today", "today question list should resolve the today window", failures)
        expect(today_history_state.get("historyRecallAvailable") is True, "today question list should mark history recall available", failures)
        expect(any("who are you?" == str(item.get("text") or "") for item in question_rows if isinstance(item, dict)), "today question rows should include who are you?", failures)
        expect(any("what organs do you have?" == str(item.get("text") or "") for item in question_rows if isinstance(item, dict)), "today question rows should include what organs do you have?", failures)
        expect("If the operator asks what they asked" in today_history_context, "history recall context should instruct question-row rendering for today question list", failures)
        expect(today_history_state.get("historyRecallFailureReplyOnly") == "", "available history recall should not emit a fallback reply-only failure line", failures)
        expect(all(str(item.get("sourceSpeakerRole") or "") == "operator" for item in question_rows if isinstance(item, dict)), "history question rows should carry operator sourceSpeakerRole", failures)
        expect(all(str(item.get("sourceClass") or "") == "operator_message" for item in question_rows if isinstance(item, dict)), "history question rows should carry operator_message sourceClass", failures)

        prior_answer_state = idx.refresh_memory_index_state(
            workspace,
            session_key="agent:main:telegram:direct:685428367",
            timezone_name="Europe/Bucharest",
            openclaw_state_dir=openclaw_state_dir,
            openclaw_config_path=config_path,
            prompt_text='what answer did you give before when i asked you "what organs do you have"?',
            reference_time_iso="2026-04-10T20:00:00Z",
            reference_time_source="runtime.timeState",
            explicit_recall_query_class="history_archive",
        )
        prior_answer_candidates = (
            prior_answer_state.get("historyRecallPriorAnswerCandidates")
            if isinstance(prior_answer_state.get("historyRecallPriorAnswerCandidates"), list)
            else []
        )
        prior_answer_context = str(prior_answer_state.get("historyRecallContext") or "")
        expect(prior_answer_state.get("recallQueryClass") == "history_archive", "prior-answer recall should stay on history_archive", failures)
        expect(len(prior_answer_candidates) >= 1, "prior-answer recall should surface at least one matched assistant answer candidate", failures)
        expect(any("what organs do you have?" in str(item.get("question") or "") for item in prior_answer_candidates if isinstance(item, dict)), "prior-answer recall should match the organ question anchor", failures)
        expect(any("same-self different-function organs" in str(item.get("answer") or "") for item in prior_answer_candidates if isinstance(item, dict)), "prior-answer recall should surface the matched prior assistant answer", failures)
        expect("Matched prior assistant answer" in prior_answer_context or "Prior assistant answer candidates:" in prior_answer_context, "history recall context should include prior-answer guidance", failures)
        expect("..." not in str((prior_answer_candidates[0] if prior_answer_candidates and isinstance(prior_answer_candidates[0], dict) else {}).get("answer") or ""), "prior-answer recall candidate should not be preview-truncated in test fixtures", failures)
        expect(all(str(item.get("sourceSpeakerRole") or "") == "assistant" for item in prior_answer_candidates if isinstance(item, dict)), "prior-answer candidates should carry assistant sourceSpeakerRole", failures)
        expect(all(str(item.get("sourceClass") or "") == "assistant_message" for item in prior_answer_candidates if isinstance(item, dict)), "prior-answer candidates should carry assistant_message sourceClass", failures)

        controller_truth_state = idx.refresh_memory_index_state(
            workspace,
            session_key="agent:main:telegram:direct:685428367",
            timezone_name="Europe/Bucharest",
            openclaw_state_dir=openclaw_state_dir,
            openclaw_config_path=config_path,
            prompt_text="who are you?",
            reference_time_iso="2026-04-10T20:00:00Z",
            reference_time_source="runtime.timeState",
        )
        expect(controller_truth_state.get("recallQueryClass") == "controller_truth_only", "identity prompt should remain controller_truth_only in the recall binder", failures)
        expect((controller_truth_state.get("recallRequestedOrgans") or []) == [], "controller truth prompts should not request recall organs", failures)
        expect((controller_truth_state.get("recallUsedOrgans") or []) == [], "controller truth prompts should not use recall organs", failures)
        expect(str(controller_truth_state.get("historyRecallContext") or "") == "", "controller truth prompts should not emit history recall context", failures)
        expect(str(controller_truth_state.get("durableSemanticRecallContext") or "") == "", "controller truth prompts should not emit durable semantic recall context", failures)

        reviewed = idx.review_memory_index_state(workspace)
        expect(reviewed.get("available") is True, "review should read back the written state", failures)
        expect(str(reviewed.get("episodicSummariesPath") or "").endswith("memory-episodic-summaries.json"), "state should point at episodic summaries", failures)

    if failures:
        raise SystemExit("FAIL memory_index_state_selftest\n- " + "\n- ".join(failures))
    print("PASS memory_index_state_selftest")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
