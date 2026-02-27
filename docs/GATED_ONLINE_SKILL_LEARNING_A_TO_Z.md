# Gated Online Skill Learning — A to Z (Implemented)

This is the executable fastlane pipeline for continuous, gated learning with verifier + rollback controls.

## Safety Envelope

- No gateway restart required for this pipeline.
- No lifecycle mutation is performed by default.
- Promotion only happens after gate PASS.
- Rollback has explicit one-command path.

## Script Chain

All scripts live in `brain/tools/`.

1. `learning_trace_capture.py`
   - Reads run logs (`brain/_state/runs/*.jsonl`)
   - Emits structured traces to `brain/_state/learning/traces/`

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

## Manual Run (Full A->Z)

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\learning_pipeline.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --max-runs 300 --min-traces 6 --min-samples 6 --promote-if-pass --reason "manual-a2z"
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

Runlog path:

- `brain/_state/body/learning-a2z-runlog.jsonl`

## Current Defaults (Gatekeeper)

- `minSamples = 6`
- `minSuccessDelta = 0.0`
- `maxNonForcedDelta = 0.02`
- `maxRollbackDelta = 0.0`
- `maxNegativeDelta = 0.02`
- `minPassCandidates = 1`

These values can be overridden via CLI flags per run.
