# Learning Done-Done Pipeline (2026-02-27T23:06:28.086430Z)

- Status: **FAIL**
- Workspace: `C:\OpenClaw Brain FastLane\workspace`

## Steps

- **a2z_pipeline**: PASS
  - status: `PASS`
- **router_shadow_eval**: FAIL
  - status: `FAIL`
  - recommendation: `keep_shadow`
  - coverage: `0.1833`
  - precisionLift: `-0.3109`
  - riskDrop: `-0.3109`
- **auto_rollback_to_incumbent**: PASS
  - status: `PASS`
- **router_shadow_eval_post_rollback**: PASS
  - status: `PASS`
  - recommendation: `activate_fastpath`
  - coverage: `0.4467`
  - precisionLift: `0.0591`
  - riskDrop: `0.0591`
- **route_mode_set_active**: PASS
  - status: `PASS`
  - mode: `active`
- **done_done_report**: PASS
  - status: `PASS`
- **learning_compare_report**: PASS
  - status: `PASS`
  - winner: `fastpath-online-candidate`
