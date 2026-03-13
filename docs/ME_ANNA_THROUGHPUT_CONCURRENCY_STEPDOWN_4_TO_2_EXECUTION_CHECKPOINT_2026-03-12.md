# ME-ANNA Throughput Concurrency Stepdown 4 To 2 Execution Checkpoint (2026-03-12)

Last updated: `2026-03-12T18:34:39.2972787+02:00`

## Purpose

This file is the compaction-safe checkpoint for the approved execution tranche after throughput option selection. It exists so the `concurrency_stepdown_4_to_2` run can be resumed or audited cleanly if the Codex app compacts or freezes.

## Entry Conditions

- Throughput-first option selection is already landed and selected `concurrency_stepdown_4_to_2` as the next bounded live experiment.
- Current live floor before execution:
  - `maxConcurrent = 4`
  - `subagents.maxConcurrent = 4`
  - `memorySearch.extraPaths = ["brain/nodes"]`
  - `graphHops = 2`
  - `graphMaxNodes = 24`
  - `continuitySqliteReadCanaryPercent = 100`
  - `autoTuneCanaryPercent = 100`
- Fresh live controller truth before execution:
  - `status = PASS`
  - `recover = PASS`
  - active root remains throughput-first
  - blocked `gate_snapshot` messages remain unsent with readiness still `deferred`

## Planned Execution

1. Lower fastlane `maxConcurrent` from `4` to `2`.
2. Lower fastlane `subagents.maxConcurrent` from `4` to `2`.
3. Restart the gateway via the canonical supervised fastlane handoff path.
4. Run one bounded soak using the canonical soak script.
5. Run canonical post-soak closeout.
6. Re-check live `status` / `recover`.
7. Write dated execution artifacts and sync docs only if the run reaches a clean terminal state.

## Stop Boundary

- No provider/model change.
- No graph/retrieval/canary setting changes.
- No hardware/procurement move.
- No blocked `gate_snapshot` message send.
- Only this one selected concurrency experiment is in scope.

## Step Ledger

| Step | Status | Notes |
| --- | --- | --- |
| Create execution checkpoint doc | completed | This file is the durable resume point. |
| Apply `4 -> 2` concurrency config cut | completed | Fastlane `maxConcurrent` and `subagents.maxConcurrent` now both equal `2`. |
| Restart gateway on canonical supervised path | completed | Supervised restart request `35ca84d1-bae6-4812-b1b8-4fba11ad5f93` passed with a healthy new owner on port `18790`. |
| Run bounded soak | completed | Canonical soak completed at the dated checkpoint `me_anna_soak_postconcurrency2_20260312.json`. |
| Run canonical post-soak closeout | completed | Canonical closeout passed and wrote `control-post-soak-closeout-20260312-161858.json`. |
| Verify controller truth and write dated execution signoff | completed | Initial post-soak execution signoff/report written before the later same-turn regression surfaced. |
| Restore known-good `4 / 4` floor after later gate regression | completed | Fastlane concurrency restored, supervised restart requested, and live port owner rotated to `pid=17296`. |
| Run fresh post-restore `gate_snapshot` and final reality gate | completed | Advisory-readonly `gate_snapshot` run `4ed7f4e0-b0c0-4f6a-b10a-f7bb6488996f` passed as `benign_continuity_empty_overlap`; superseding reality gate written. |

## Work Log

### 2026-03-12T18:23:49.9869818+02:00

- Applied the selected config cut in `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`:
  - `agents.defaults.maxConcurrent: 4 -> 2`
  - `agents.defaults.subagents.maxConcurrent: 4 -> 2`
- Restarted the runtime via the canonical supervised gateway handoff path:
  - request `35ca84d1-bae6-4812-b1b8-4fba11ad5f93`
  - old owner `pid=13664`
  - new owner `pid=20180`
  - completion result `PASS`
- Ran the canonical soak at:
  - `brain/_state/me_anna_soak_postconcurrency2_20260312.json`
  - `sessionKey = me-anna-soak-postconcurrency2`
  - `phase = final`
  - `stageCount = 10`
- Promoted the dated soak artifact to:
  - `brain/_state/me_anna_soak_latest.json`
- Ran canonical closeout:
  - `brain/_state/reports/control-post-soak-closeout-20260312-161858.json`
  - `status = PASS`
- Compared the new run against the earlier throughput relief surfaces:
  - dream cycle improved versus baseline and `8 -> 4`, but stayed slower than the earlier `nodes only` run
  - curiosity cycle improved to the best measured value so far
  - `poolPressure` cleared from `["background"]` to `[]`
  - top proposal shifted from `hardware_compute_dependency_research` to `grounded_sensor_upgrade`
  - maintenance bottleneck signature shifted from `runtime_throughput_constraint|...` to `operator_timing_constraint|...`
- Fresh live controller reads passed but revealed a residual sync mismatch:
  - `status = PASS`
  - `recover = PASS`
  - `activeRoot` still says throughput-first
  - `wrapperFocus.nextAction` still says to queue the already-executed `concurrency_stepdown_4_to_2`
  - proposal/digest layer already moved away from throughput
- Wrote the execution artifact chain:
  - raw report: `brain/_state/reports/throughput-concurrency-stepdown-4-to-2-execution-20260312-182349.json`
  - signoff: `docs/ME_ANNA_THROUGHPUT_CONCURRENCY_STEPDOWN_4_TO_2_EXECUTION_2026-03-12.md`

### 2026-03-12T18:34:39.2972787+02:00

- A later same-turn `gate_snapshot` run on the `2 / 2` floor surfaced a real blocked regression:
  - run `56ed0bd2-a067-4cf9-960c-5d5965d6c490`
  - controller fault flipped to `runtime_gate_instability`
  - handoff note `hn_20260312T162507Z_47c936` recorded `BLOCKED`
- Restored the known-good floor in `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`:
  - `agents.defaults.maxConcurrent: 2 -> 4`
  - `agents.defaults.subagents.maxConcurrent: 2 -> 4`
- Observed the live restored gateway owner on port `18790`:
  - `pid=17296`
  - `startedAt=2026-03-12T18:27:16.7394412+02:00`
- Forced a real post-restore `gate_snapshot` by bypassing the background scheduler gate with:
  - `python brain/tools/body_v1_tick_once.py --workspace ... --plan-id gate_snapshot --probe-scope advisory_readonly`
- Fresh post-restore run passed:
  - run `4ed7f4e0-b0c0-4f6a-b10a-f7bb6488996f`
  - `primaryFault = benign_continuity_empty_overlap`
  - `fallbackRate = 0.0000`
  - `mismatchRate = 0.0000`
- Restored `brain/_state/me_anna_soak_latest.json` to the stable accepted-floor soak:
  - source `brain/_state/me_anna_soak_a2z_postnodesonly_20260311.json`
- Wrote the superseding final-truth artifact chain:
  - raw report: `brain/_state/reports/throughput-concurrency-stepdown-4-to-2-reality-gate-20260312-183439.json`
  - signoff: `docs/ME_ANNA_THROUGHPUT_CONCURRENCY_STEPDOWN_4_TO_2_REALITY_GATE_2026-03-12.md`
- Marked the earlier execution report/signoff as historical initial interpretation only.

## Closeout

- The runtime experiment itself is complete and preserved as dated evidence.
- `concurrency_stepdown_4_to_2` is rejected as the accepted live floor.
- The accepted current runtime floor is back at:
  - `maxConcurrent = 4`
  - `subagents.maxConcurrent = 4`
- The next work is not rerunning `4 -> 2`.
- The next throughput experiment should move to `retrieval_breadth_cut`, under a separate approved execution tranche.
