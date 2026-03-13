# ME-ANNA Throughput Option Selection Checkpoint (2026-03-12)

Last updated: `2026-03-12T17:49:36.1658266+02:00`

## Purpose

This file is the compaction-safe continuation checkpoint for the throughput-first option selection tranche. It records the exact decision, artifact chain, and controller sync so the thread can resume cleanly if the Codex app compacts or freezes.

## Entry Conditions

- The live gate blocker is already cleared as `benign_continuity_empty_overlap`.
- Current controller root is throughput-first again.
- March 12 evidence extension passed with unchanged ranking:
  - `concurrency_and_fanout_pressure`
  - `autorecall_graph_retrieval_overhead`
  - `maintenance_recompression_pressure`
- The user asked for one chosen next bounded experiment, but not for execution of that experiment.

## Stop Boundary

- No runtime/config/provider/hardware/backvoice-mode/delivery changes.
- No restart, soak launch, or guardian intervention.
- No blocked `gate_snapshot` message send.
- Recommendation only; later execution must be a separate approved tranche.

## Step Ledger

| Step | Status | Notes |
| --- | --- | --- |
| Create compaction-safe checkpoint doc | completed | This file is the durable resume point for the tranche. |
| Compare exactly 3 next experiment candidates on the March 11-12 evidence floor | completed | Compared `concurrency_stepdown_4_to_2`, `retrieval_breadth_cut`, and `sqlite_canary_sampling_cut`. |
| Select exactly 1 winner | completed | Winner is `concurrency_stepdown_4_to_2`. |
| Sync live controller wording if the winner is unambiguous | completed | `status` / `recover` now surface the exact later experiment recommendation. |
| Write raw report and dated signoff doc | completed | Raw report and signoff landed with the selected winner and superseded stale memory recommendation. |
| Refresh current docs and verify closeout | completed | Runtime packet, roadmap, audit, and stale relief wording were synced; compile and controller checks passed. |

## Work Log

### 2026-03-12T17:47:11.6715824+02:00

- Confirmed fresh live controller truth:
  - `status = PASS`
  - `recover = PASS`
  - active root still throughput-first
  - prior continuity blocker remains cleared as `benign_continuity_empty_overlap`
- Re-grounded the tranche only on the authoritative evidence inputs:
  - March 11 runtime/software causality packet
  - March 12 repeated throughput evidence extension pass
  - March 11 throughput relief execution history
  - current live fastlane config
  - fresh controller `status` / `recover`
- Compared exactly three later experiments:
  - `concurrency_stepdown_4_to_2`
  - `retrieval_breadth_cut`
  - `sqlite_canary_sampling_cut`
- Selected `concurrency_stepdown_4_to_2` because:
  - repeated March 11-12 evidence kept concurrency/fan-out pressure first
  - the earlier subagent-only `8 -> 4` cut produced only a partial win
  - a full `4 -> 2` step across both main and subagent concurrency is the cleanest remaining attribution test
- Synced the live controller wording:
  - `wrapperFocus.nextAction` now names the selected later experiment exactly
  - top throughput proposal narrative and stop-at boundary now match that recommendation
  - `throughput_evidence_extension.py` now expects the sharpened bounded next action for future compatibility
- Wrote the durable artifact chain:
  - raw report: `brain/_state/reports/throughput-option-selection-20260312-174711.json`
  - signoff: `docs/ME_ANNA_THROUGHPUT_OPTION_SELECTION_REALITY_GATE_2026-03-12.md`
- Synced current docs:
  - `docs/ME_ANNA_RUNTIME_SOFTWARE_CAUSALITY_PACKET.md`
  - `docs/ME_ANNA_CONSCIOUSNESS_CHECKPOINT_ROADMAP.md`
  - `docs/ME_ANNA_MASTER_IMPLEMENTATION_AUDIT.md`
  - `docs/ME_ANNA_THROUGHPUT_RELIEF_EXECUTION_2026-03-11.md`
- Final verification passed:
  - `python -m py_compile workspace/brain/tools/me_anna_ctl.py workspace/brain/tools/body_v1_tick_once.py workspace/brain/tools/throughput_evidence_extension.py`
  - `status = PASS`
  - `recover = PASS`
  - `statusNext = recoverNext = Queue concurrency_stepdown_4_to_2 as the next bounded live experiment: later lower maxConcurrent and subagents.maxConcurrent from 4 to 2, pair it with one bounded soak and canonical closeout, and stop before any config change or restart in this tranche.`

## Safe Resume Point

If the app compacts again, resume from this file first. The throughput-first roadmap is back on track, the winner is already selected, and the next actual work is not more read-only comparison. The next work is the separate approved execution tranche for `concurrency_stepdown_4_to_2`.
