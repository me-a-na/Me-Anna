# Gated Online Skill Learning — A to Z (Implemented)

This is the executable fastlane pipeline for continuous, gated learning with verifier + rollback controls.

## Safety Envelope

- No gateway restart required for this pipeline.
- No lifecycle mutation is performed by default.
- Promotion only happens after gate PASS **and** at least one newly gate-passed candidate exists.
- If gate returns PASS with incumbent retained (`passedCandidates=0`), promotion is skipped as a valid no-op (prevents false FAIL).
- Rollback has explicit one-command path.

## Script Chain

All scripts live in `brain/tools/`.

1. `learning_trace_capture.py`
   - Reads run logs (`brain/_state/runs/*.jsonl`)
   - Emits structured traces to `brain/_state/learning/traces/`
   - Treats mirror-parity continuity fallback signatures as benign telemetry (`benignMirrorParityFallback=true`) so they do not inflate `nonForcedFallback` learning risk labels

2. `learning_candidate_synth.py`
   - Groups traces by taskClass/tool signature
   - Emits candidate JSON to `brain/_state/learning/candidates/`
   - Writes review notes to `brain/scratch/openclaw/learning/candidates/`

3. `learning_evaluator.py`
   - Evaluates candidate holdout metrics vs baseline
   - Emits summaries to `brain/_state/learning/evaluations/`
   - Emits per-candidate reports in `brain/_state/reports/`

4. `learning_gatekeeper.py`
   - Applies hard thresholds
   - Emits PASS/FAIL gate report to:
     - `brain/_state/learning/gates/`
     - `brain/_state/reports/learning-gate-report-*.json`
   - Retains incumbent candidate if no new pass candidate exists (prevents brittle pipeline stops)
   - When multiple candidates pass, prefers a router-ready candidate (`recommendedCandidateSource=router_gate_ready`) so promotion aligns with shadow-eval thresholds

5. `learning_promote.py`
   - Activates gate-passed candidate in registry
   - Registry path: `brain/_state/learning/registry.json`
   - If candidate is already active, promotion exits PASS as a no-op (prevents registry churn)

6. `learning_rollback.py`
   - Rollback command path for immediate reversion
   - Emits rollback evidence report

7. `learning_pipeline.py`
   - Orchestrates A->Z chain end-to-end
   - Writes digest:
     - `brain/scratch/openclaw/learning/learning-pipeline-run-YYYY-MM-DD.md`
   - Writes summary report:
     - `brain/_state/reports/learning-pipeline-report-*.json`

8. `learning_fastpath_router.py`
   - Runtime route decision helper:
     - `fastpath` when active candidate + preconditions + confidence pass
     - `deliberation` fallback otherwise
   - Writes router decision logs to `brain/_state/learning/router-decisions.jsonl`

9. `learning_router_shadow_eval.py`
   - Compares fastpath route quality vs baseline on recent traces
   - Reports coverage, precision lift, and risk drop
   - Emits reports to:
     - `brain/_state/learning/router-eval/`
     - `brain/_state/reports/learning-router-shadow-eval-*.json`

10. `learning_route_mode_set.py`
    - Sets router mode (`shadow` or `active`)
    - Can require PASS router-shadow evaluation before activating fastpath mode

11. `learning_done_done_report.py`
    - Computes done-done readiness status from pipeline/gate/router/registry state
    - Emits reports to:
      - `brain/_state/learning/done-done/`
      - `brain/_state/reports/learning-done-done-*.json`

12. `learning_done_done_pipeline.py`
    - Extended orchestrator:
      - A->Z pipeline
      - router shadow eval
      - optional mode activation
      - done-done report
    - Status semantics:
      - `PASS`: ready-to-activate fastpath criteria satisfied
      - `HOLD`: A->Z is healthy but router shadow is not yet ready (`keep_shadow` recommendation)
      - `FAIL`: hard pipeline break (A->Z step failures, rollback failure, or other non-hold errors)
    - Writes digest:
      - `brain/scratch/openclaw/learning/learning-done-done-pipeline-YYYY-MM-DD.md`

13. `learning_compare_report.py`
    - Compares fastpath-online candidate route vs baseline deliberation
    - Uses router eval metrics (coverage, precision lift, risk drop)
    - Emits winner report to:
      - `brain/_state/learning/compare/`
      - `brain/_state/reports/learning-compare-*.json`

## Manual Run (Full A->Z)

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\learning_pipeline.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --max-runs 300 --min-traces 6 --min-samples 6 --promote-if-pass --reason "manual-a2z"
```

## Manual Run (Done-Done Extended)

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\learning_done_done_pipeline.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --max-runs 300 --min-traces 6 --min-samples 6 --promote-if-pass --activate-router-if-pass --reason "manual-done-done"
```

## Compare Winner (Fastpath vs Baseline)

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\learning_compare_report.py" --workspace "C:\OpenClaw Brain FastLane\workspace"
```

## Promotion + Rollback Commands

Promote (explicit):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\learning_promote.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --reason "manual-promote"
```

Rollback (explicit):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\learning_rollback.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --rollback-to baseline-control --reason "manual-rollback"
```

## Scheduled Automation

Cron job:

- id: `26150716-09ee-4528-af29-c57512430b74`
- name: `learning-a2z-gated-pipeline`
- schedule: every 6h
- target: isolated session
- delivery: none
- payload now runs `learning_done_done_pipeline.py` (extended mode)
- scheduled `HOLD` means "keep shadow and continue collecting evidence" (non-critical, expected until router-shadow thresholds are met)

Runlog path:

- `brain/_state/body/learning-a2z-runlog.jsonl`

## Current Defaults (Gatekeeper)

- `minSamples = 6`
- `minSuccessDelta = 0.0`
- `maxNonForcedDelta = 0.02`
- `maxRollbackDelta = 0.0`
- `maxNegativeDelta = 0.05`
- `minPassCandidates = 1`

## Current Defaults (Router Shadow Eval)

- `requireTraces = 80`
- `minCoverage = 0.30`
- `minPrecisionLift = 0.04`
- `minRiskDrop = 0.04`
- `minConfidence = 0.70`

These values can be overridden via CLI flags per run.
