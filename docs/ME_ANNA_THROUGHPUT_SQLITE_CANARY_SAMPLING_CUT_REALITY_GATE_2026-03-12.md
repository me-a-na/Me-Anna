# Throughput SQLite Canary Sampling Cut Reality Gate

## Summary

- Decision: `revert_non_accept`
- `sqlite_canary_sampling_cut` stayed gate-safe on fresh advisory reads, but it failed the canonical continuity closeout and materially slowed the core reflective soak stages.
- The accepted live floor is restored and remains:
  - `maxConcurrent = 4`
  - `subagents.maxConcurrent = 4`
  - `graphHops = 2`
  - `graphMaxNodes = 24`
  - `continuitySqliteReadCanaryPercent = 100`
  - `autoTuneCanaryPercent = 100`

## What Ran

- Experiment change:
  - `continuitySqliteReadCanaryPercent: 100 -> 50`
  - `autoTuneCanaryPercent: 100 -> 50`
- Soak artifact:
  - [me_anna_soak_postsqlitecanary_20260312.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/me_anna_soak_postsqlitecanary_20260312.json)
- Canonical closeout:
  - [control-post-soak-closeout-20260312-202251.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/reports/control-post-soak-closeout-20260312-202251.json)
  - `status = FAIL`
- Fresh post-test gate:
  - run `e56d8403-8af1-457d-8e35-6b0a2d475c97`
  - `status = PASS`
  - `primaryFault = benign_continuity_empty_overlap`

## Outcome

The cut is not rejected for a live gate blocker. It is rejected because the accepted floor performed better on the canonical closeout and on the soak’s core reflective stages.

The canonical closeout failed on the `50/50` floor because the continuity gate saw only `3` canary-compared runs in the soak window and recorded:

- `overlap min 0.0000 < 1.0`
- `json_fallback = 117`
- `json_primary = 3`

Compared with the accepted `4/4 + 2/24 + 100/100` baseline [me_anna_soak_a2z_postnodesonly_20260311.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/me_anna_soak_a2z_postnodesonly_20260311.json):

- `dream-cycle`: `164.88s -> 381.17s`
- first `idle-deliberation-drain`: `179.38s -> 263.28s`
- `curiosity-cycle`: `283.72s -> 405.68s`
- second `idle-deliberation-drain`: `300.41s -> 294.64s`

So the cut produced one narrow late-stage improvement, but it materially slowed the broader reflective soak and failed the canonical continuity gate. That is not good enough to promote it as the new live floor.

## Revert

The runtime was restored to the accepted canary floor in [openclaw.json](/C:/Users/Ceausexu/.openclaw-fastlane/openclaw.json):

- `continuitySqliteReadCanaryPercent = 100`
- `autoTuneCanaryPercent = 100`

The supervised restart rotated the gateway owner to PID `15896`, started at `2026-03-12T22:25:48.2760134+02:00`.

Fresh post-revert verification is clean:

- advisory `gate_snapshot` run `cd47b2a2-f247-410e-9351-d1ee65a333da`
- `primaryFault = benign_continuity_empty_overlap`
- `status = PASS`
- `recover = PASS`

The accepted soak pointer in [me_anna_soak_latest.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/me_anna_soak_latest.json) remains on the accepted pre-experiment `100/100` floor.

## Next

There is no fourth live throughput cut queued from the current evidence.

The next roadmap tranche is:

- preserve the accepted `4/4 + 2/24 + 100/100` floor
- treat `concurrency_stepdown_4_to_2`, `retrieval_breadth_cut`, and `sqlite_canary_sampling_cut` as executed historical evidence
- advance into the controller-owned self-evolution constitution tranche under the restored floor
