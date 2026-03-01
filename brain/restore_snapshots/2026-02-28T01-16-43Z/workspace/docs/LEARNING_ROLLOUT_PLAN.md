# ME-ANNA Final Frontier Rollout Plan

This plan enforces corrected execution order: finish final-frontier learning rollout before continuing Body hardening.

## Stage sequence

1. `shadow`
2. `canary10`
3. `canary50`
4. `active100`

Each stage requires fresh real-task evidence and a PASS gate report before promotion.

## Required evidence per stage

- Run 10-30 real tasks using `brain/tools/run_learning_eval_tasks.py`.
- Produce a rollout gate report using `brain/tools/learning_rollout_gate_report.py`.
- Keep deterministic credit-contract checks green (`net = success - inhibitory`).
- Keep stage/variant distribution inside expected bounds.
- Keep journal evidence present during the sampled window.

## Operator commands

Set stage (example: `canary10`):

```powershell
python brain/tools/set_learning_rollout_stage.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage canary10 --profile fastlane --clear-cooldown
```

Run bounded real-task suite:

```powershell
python brain/tools/run_learning_eval_tasks.py --workspace "C:\OpenClaw Brain FastLane\workspace" --profile fastlane --turns 20
```

Run rollout gate report:

```powershell
python brain/tools/learning_rollout_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --expected-stage canary10 --min-runs 10 --max-runs 30 --require-journal --require-hub-decay
```

## Promotion rule

- Promote only when gate report returns `PASS`.
- If gate report returns `FAIL`, keep or demote to the prior stage and rerun real-task evidence.

## Notes

- `set_learning_rollout_stage.py` pins canary percent and writes forced stage into `brain/_state/policy-tuner.json`.
- Body work is paused until this sequence reaches `active100` with a PASS gate.

## Latest execution

- Completed rollout sequence on 2026-02-25: `shadow -> canary10 -> canary50 -> active100`.
- Consolidated report: `brain/_state/reports/final-frontier-learning-rollout-2026-02-25_124242.json`.
