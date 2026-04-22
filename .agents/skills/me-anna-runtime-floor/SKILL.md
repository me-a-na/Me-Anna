---
name: me-anna-runtime-floor
description: Diagnose ME-ANNA runtime floor issues on the real workspace. Use when status/recover are slow, services duplicate, WinSW or guardian residue appears, helper/probe sprawl is suspected, or controller read paths and hot paths are unhealthy. Do not use for pure semantic routing or wording work.
---

# ME-ANNA Runtime Floor

## Use this skill when

- `status` or `recover` is slow, timing out, or inconsistent
- the runtime floor looks duplicated or dirty
- WinSW, guardian, or service residue is suspected
- subprocess/helper sprawl or DB lock contention is suspected
- a patch touched runtime code and needs restart/readiness verification

## Do not use this skill when

- the issue is purely about answer semantics, consult family choice, or prompt wording
- the real problem is memory quality, self-routing, or proposal continuation

## Workflow

1. Establish the current floor from canonical runtime truth, not from stale summaries.
2. Inventory the exact lanes/services/processes that should exist.
3. Separate:
   - true current owner
   - residue/fallback/rollback surfaces
   - debug-only surfaces
4. Trace the slow path or contamination point:
   - controller read path
   - lock class
   - subprocess fan-out
   - gateway preflight
   - replay/idempotence
5. Fix the smallest real owner first.
6. Prefer existing cleanup/helpers before adding new supervision machinery.
7. Restart only the touched lanes.
8. Verify readiness with exact commands and process evidence.

## Special ME-ANNA rules

- WinSW is the default Windows supervision model unless current evidence proves otherwise.
- Treat guardian-era code as rollback/residue surface until proven active.
- Do not push giant debug payloads onto hot ordinary-turn responses.
- Status/recover/debug surfaces may be rich; hot-path turn flow must stay thin.

## Output contract

Return:
- observed symptom
- owning surface
- exact contamination or latency source
- patch shape
- restart set
- verification commands/results
- one honest remaining boundary
