# ME-ANNA Gate Snapshot Continuity Reconciliation (2026-03-12)

## Summary

- Decision: `accept`
- The latest live `gate_snapshot` run on March 12, 2026 at `14:48:30Z` does **not** support keeping `live_structural_gate_breach` as the primary live blocker.
- The dominant live blocker is now `live_continuity_critical_path_gap`:
  - `continuityFallbackRows = 120`
  - `continuityZeroComparableRows = 120`
  - `continuityFallbackReasonCounts = {"low_overlap": 120}`
  - `structuralFallbackRows = 0`
  - `structuralZeroComparableRows = 0`
  - `structuralGateBreachCount = 0`

## Evidence

- Latest live run:
  - `runId = 7e66544d-22c7-4366-b6a8-4231fc412db9`
  - `fallbackRate = 0.8667`
  - `mismatchRate = 0.8667`
  - `latencyP95Ms = 31856.0`
- Continuity-vs-structural split:
  - continuity evidence is dominant and zero-comparable on every sampled row
  - structural read parity is currently healthy enough that no fresh structural-specific breach is present
- Residue separation:
  - live runtime/API rate limiting is not present in the latest run
  - historical soak-side rate-limit residue is still visible, but it remains secondary rather than primary

## Controller Truth

- `status = PASS`
- `recover = PASS`
- `activeRoot = Why is continuity comparison producing zero comparable lines while structural comparison remains healthy?`
- `boundedNextAction = Isolate why continuity comparison is producing zero comparable lines / zero sqlite-shadow counts while structural comparison remains healthy.`
- Blocked `gate_snapshot` operator messages remain unsent, and readiness stays `deferred`.
- The defer boundary is preserved, but its summary/rationale now follow the corrected continuity fault instead of the stale structural label.

## Decision

- Primary live blocker: `live_continuity_critical_path_gap`
- Confidence: `0.96`
- Fault domain: `continuity`
- True structural breach: `absent in the latest live run`
- Mixed case resolution: continuity remains primary even though stale soak/rate-limit residue still exists in history

## Bounded Next Action

Isolate why continuity comparison is producing zero comparable lines / zero sqlite-shadow counts while structural comparison remains healthy.

## Artifacts

- Raw reconciliation report: `brain/_state/reports/gate-snapshot-continuity-reconciliation-20260312-165745.json`
- Latest gate run reconciled here: `gate_snapshot` run `7e66544d-22c7-4366-b6a8-4231fc412db9`
