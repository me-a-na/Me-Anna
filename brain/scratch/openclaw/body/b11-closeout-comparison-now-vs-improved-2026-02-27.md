# B11 Closeout Comparison — Baseline vs Improved (2026-02-27)

## Scope
One safe BODY-only increment to close checklist item **B11** with evidence-backed comparison and practical unattended expectation.

## Baseline (reference point)
Primary baseline used: `body-v1-hardening-report-2026-02-25_164534.json` (early passing body-v1 hardening window before later Phase A/B slices and post-soak strict closeout).

## Improved (current point)
Primary improved references:
- `body-v1-hardening-report-2026-02-27_142434.json`
- `brain/nodes/openclaw/body/closeout-post-soak-strict-gates-2026-02-27.md`

## Concise comparison

### 1) Safety/guardrail envelope
- **Baseline:** core hardening drills PASS with early freeze criteria set.
- **Improved:** same core envelope remains PASS, plus expanded verified criteria including:
  - rate-limit backoff policy verified
  - stale soak status reconciliation verified
  - mutation evidence-ID rules verified
  - rollback-first immutability and self-degradation blocking verified
  - controlled mutation queue + lifecycle pipeline + always-alive invariant verified
- Net: broader failure modes explicitly covered without lowering any safety floor.

### 2) Awareness/sensing quality and wake behavior
- **Baseline:** strong-signal wake and quiescence behavior present but narrower validation surface.
- **Improved:** added/validated starvation/coverage/latency-driven behavior across later slices, with explicit strong-signal reason accounting and bounded wake escalation.
- Net: tighter body↔awareness loop under stress signals, still bounded by budgets/backoff.

### 3) Operational resilience during unattended runs
- **Baseline:** quiescence + soak deferral logic present.
- **Improved:** post-soak chain now evidenced end-to-end with strict closeout pack PASS after completed soak (90 runs), digest barrier observed, continuity/integrity/hardening all PASS.
- Net: stronger unattended confidence with explicit post-soak reconciliation and gate evidence.

### 4) Validation breadth
- **Baseline:** 13 hardening drills in cited baseline report.
- **Improved:** 22 hardening drills in cited improved report.
- Net: materially expanded validation coverage on scheduler/body safety and continuity behavior.

## Practical user-facing expectation (multi-day absence)
If you are away for multiple days, current behavior should remain **conservative and stable**:
- body loop stays alive (fallback reseed invariant)
- noise is reduced during green periods (quiescence/backoff)
- real risk signals trigger earlier attention (strong-signal wake hints)
- risky mutations remain blocked or manual-gated (rollback-first + verifier + evidence rules)
- post-soak resumes behind digest barrier before normal cadence

In plain terms: it should self-monitor and tighten attention when needed, but avoid unsafe autonomous drift.

## Evidence pointers
- `brain/_state/reports/body-v1-hardening-report-2026-02-25_164534.json`
- `brain/_state/reports/body-v1-hardening-report-2026-02-27_142434.json`
- `brain/nodes/openclaw/body/closeout-post-soak-strict-gates-2026-02-27.md`

## Files changed in this increment
- `checklist.md` (B11 checked complete)
- `brain/scratch/openclaw/body/b11-closeout-comparison-now-vs-improved-2026-02-27.md`
