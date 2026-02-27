# checklist.md — Body Evolution / Animation Target

Last updated: 2026-02-27 (Europe/Bucharest)

This is the checklist I will follow for your primary goal: tighter body↔awareness ping-pong, higher sensing coverage, and continuous safe self-evolution.

## Hard Rules (always on)

- [x] Body-only execution scope (council/MCP deferred unless you explicitly request).
- [x] Keep rollback-first, verifier-required, no safety-floor lowering.
- [x] One safe increment at a time with evidence.
- [x] Validation pack after every body/scheduler code change.
- [x] Commit every completed increment on `me-anna`.

## Baseline Already Completed

- [x] Animation closeout strict gates PASS.
- [x] Phase A slices 1-5 completed.
- [x] Phase B slice 1 completed.
- [x] Phase B slice 2: API-budget autopause + resume guard.
- [x] Phase B slice 3: coverage-imbalance sensing signal.
- [x] Phase B slice 4: non-novel-backoff remediation.
- [x] Phase B slice 5: adaptive wake latency tightening (`2c0d4cc`).
- [x] Phase B slice 6: wake-hint elevation on coverage skew (`b0c96f1`).

## Remaining Ordered Checklist (what is left)

### B7 — Surface Starvation Mitigation
- [x] Add explicit per-surface starvation age/counter signal to sensing fusion.
- [x] Add bounded forced-attention path when a surface is stale for too long.
- [x] Keep changes telemetry-first; no unsafe mutation-path expansion.

Acceptance:
- [x] `sensingFusion` exposes starvation telemetry.
- [x] Strong-signal/wake hint reacts to true starvation.
- [x] Validation pack PASS.

### B8 — Latency Budget Governor
- [x] Add rolling latency budget tracking from existing source telemetry (`wakeToPersistFinishMs` etc.).
- [x] Add bounded early-attention behavior when latency budget breaches persist.

Acceptance:
- [x] Budget metrics emitted in output/report.
- [x] Breach path visible and bounded (no runaway loop).
- [x] Validation pack PASS.

### B9 — Fusion Quality Hardening
- [x] Refine sensing-fusion health scoring for better priority ordering under mixed signals.
- [x] Preserve non-novel backoff behavior while improving sensitivity.

Acceptance:
- [x] No regression in hardening drills (especially non_novel_backoff).
- [x] Continuity/integrity PASS.

### B10 — 72h Unattended Body-Only Stability Window
- [ ] Run a bounded unattended body-only window.
- [ ] Verify no unsafe mutation attempts, no verifier bypass, no lane contamination.
- [ ] Collect before/after latency + cadence + coverage evidence.

Acceptance:
- [ ] Hardening/continuity/integrity PASS across window.
- [ ] Evidence note + report artifacts committed.

### B11 — Closeout Comparison (Now vs Improved)
- [ ] Publish concise comparison report: baseline vs post-checklist behavior.
- [ ] Include practical user-facing expectation for multi-day absence.

Acceptance:
- [ ] Report committed in `brain/scratch/openclaw/body/` and promoted if durable.

## Validation Pack (mandatory for body code changes)

- `python -m py_compile brain/tools/body_v1_tick_once.py`
- `python brain/tools/body_v1_hardening_report.py --workspace "C:\OpenClaw Brain FastLane\workspace"`
- `python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40`
- `python brain/tools/sqlite_integrity_check.py --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts`

## Execution Mode

- Autonomous loop remains active and should use this checklist as execution order.
- If any item blocks twice safely, mark BLOCKED with reason + bounded retry plan.
