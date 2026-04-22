---
name: me-anna-gateway-handoff-audit
description: Trace controller-to-gateway-to-model handoff failures in ME-ANNA. Use when controller truth is correct but the visible answer is wrong, sparse, stale, slow, or contaminated by old wrapper context. Do not use for pure service supervision or unrelated code cleanup.
---

# ME-ANNA Gateway Handoff Audit

## Use this skill when

- controller/runtime truth looks correct but the live visible answer does not
- route/consult/referent truth diverges between layers
- packet/seal truth seems to disappear before the model call
- sparse inline handoff, stale wrapper text, or late prompt contamination is suspected
- targeted self turns are slower than controller/model timings suggest

## Workflow

1. Trace one real turn end to end:
   - turn start
   - controller refresh
   - packet/seal build
   - consult prompt construction
   - main prompt construction
   - gateway wrapper
   - provider call
   - turn-end persistence
2. Check whether the same packet/seal/referent survives every layer.
3. Look for:
   - sparse handoff
   - wrapper contamination
   - old semantic parser residue
   - duplicate canonical writers
   - extra subprocess or DB reads on hot paths
   - shadow/audit state re-entering authoritative truth
4. Fix the earliest downstream layer that reinterprets controller truth.
5. Keep heavy telemetry/debug in debug surfaces, not in the hot prompt path.

## Invariants

- Authoritative truth must seal before prompt shaping.
- Shadow/audit may compare or explain; they must not mutate authoritative truth.
- There should be one canonical owner per turn-truth field.
- Route-family and referent truth should be packet-driven, not reconstructed from raw prompt text later.

## Output contract

Return:
- exact hop where truth drift begins
- owner of that hop
- whether the issue is correctness, latency, or both
- smallest patch
- proof that packet/seal truth survives further than before
