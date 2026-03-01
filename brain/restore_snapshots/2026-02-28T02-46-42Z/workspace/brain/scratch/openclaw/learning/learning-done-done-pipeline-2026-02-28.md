# Learning Done-Done Pipeline (2026-02-28T01:06:26.972098Z)

- Status: **FAIL**
- Workspace: `C:\OpenClaw Brain FastLane\workspace`

## Steps

- **a2z_pipeline**: PASS
  - status: `PASS`
- **router_shadow_eval**: FAIL
  - status: `FAIL`
  - recommendation: `keep_shadow`
  - coverage: `0.2867`
  - precisionLift: `-0.2345`
  - riskDrop: `-0.2345`
- **auto_rollback_to_incumbent**: PASS
  - status: `PASS`
- **router_shadow_eval_post_rollback**: FAIL
  - status: `FAIL`
  - recommendation: `keep_shadow`
  - coverage: `0.0`
  - precisionLift: `-0.5833`
  - riskDrop: `0.4167`
- **done_done_report**: FAIL
  - status: `FAIL`
- **learning_compare_report**: PASS
  - status: `PASS`
  - winner: `baseline-deliberation`
