# Learning Done-Done Pipeline (2026-03-03T09:07:36.974288Z)

- Status: **HOLD**
- Hold reason: `router_shadow_not_ready_keep_shadow`
- Workspace: `C:\OpenClaw Brain FastLane\workspace`

## Steps

- **a2z_pipeline**: PASS
  - status: `PASS`
- **router_shadow_eval**: FAIL
  - status: `FAIL`
  - recommendation: `keep_shadow`
  - coverage: `0.18`
  - precisionLift: `0.5174`
  - riskDrop: `0.5174`
- **auto_rollback_to_incumbent**: PASS
  - status: `PASS`
- **router_shadow_eval_post_rollback**: FAIL
  - status: `FAIL`
  - recommendation: `keep_shadow`
  - coverage: `0.18`
  - precisionLift: `0.5174`
  - riskDrop: `0.5174`
- **done_done_report**: FAIL
  - status: `FAIL`
- **learning_compare_report**: PASS
  - status: `PASS`
  - winner: `baseline-deliberation`
