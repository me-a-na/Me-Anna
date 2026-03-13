# Throughput Retrieval Breadth Cut Reality Gate

## Summary

- Decision: `revert_non_accept`
- `retrieval_breadth_cut` stayed gate-safe, but it did not outperform the accepted `4/4` graph floor on the bounded soak.
- The graph breadth cut was reverted, and the accepted floor remains:
  - `maxConcurrent = 4`
  - `subagents.maxConcurrent = 4`
  - `graphHops = 2`
  - `graphMaxNodes = 24`
  - `memorySearch.extraPaths = ["brain/nodes"]`

## What Ran

- Retrieval experiment change:
  - `graphHops: 2 -> 1`
  - `graphMaxNodes: 24 -> 12`
- Soak artifact:
  - [me_anna_soak_postretrievalbreadth_20260312.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/me_anna_soak_postretrievalbreadth_20260312.json)
- Canonical closeout:
  - [control-post-soak-closeout-20260312-183615.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/reports/control-post-soak-closeout-20260312-183615.json)
- Fresh post-test gate:
  - run `f5251ba2-f78b-4f9f-90cf-55e7a235dfbc`
  - `status = PASS`
  - `primaryFault = benign_continuity_empty_overlap`

## Outcome

The cut is not rejected for gate instability. It is rejected for lack of throughput win.

Compared with the accepted `4/4` baseline [me_anna_soak_a2z_postnodesonly_20260311.json](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/_state/me_anna_soak_a2z_postnodesonly_20260311.json):

- `dream-cycle`: `164.88s -> 259.83s`
- `idle-deliberation-drain`: `179.38s -> 372.84s`
- `curiosity-cycle`: `283.72s -> 267.79s`

So the experiment produced one narrower improvement, but the broader bounded soak got materially slower on the core reflective stages. That is not good enough to promote this cut as the new live floor.

## Revert

The runtime was restored to the accepted graph floor in [openclaw.json](/C:/Users/Ceausexu/.openclaw-fastlane/openclaw.json):

- `graphHops = 2`
- `graphMaxNodes = 24`

Fresh post-revert controller reads are back to:

- `status = PASS`
- `recover = PASS`
- `primaryFault = benign_continuity_empty_overlap`

## Next

The next bounded candidate is `sqlite_canary_sampling_cut`, not a rerun of `retrieval_breadth_cut`.
