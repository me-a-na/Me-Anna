# ME-ANNA Self-Evolution Constitution Packet (2026-03-12)

## Summary

- Decision: `accept`
- The controller-owned self-evolution constitution is now live under the restored accepted floor:
  - `maxConcurrent = 4`
  - `subagents.maxConcurrent = 4`
  - `graphHops = 2`
  - `graphMaxNodes = 24`
  - `continuitySqliteReadCanaryPercent = 100`
  - `autoTuneCanaryPercent = 100`
- The throughput experiment chain is now treated as executed historical evidence, not as the active live frontier.
- The live frontier is now constitutional:
  - how ME-ANNA may propose, repair, or defer self-change without crossing the operator approval boundary

## What Landed

- New controller-owned surfaces are live in `status`, `recover`, and `recoveryContextV2`:
  - `selfEvolutionConstitution`
  - `selfEvolutionPolicySummary`
  - `capabilityGapQueue`
  - `criticalRepairState`
  - `lastCriticalRepairNotice`
- `selfModel` now carries bounded constitutional summaries:
  - `foundationalWhatSummary`
  - `selfEvolutionAutonomySummary`
  - `criticalRepairPostureSummary`
- Export/save and restore-sameness parity now preserve the new constitutional surfaces.

## Constitutional Shape

- Foundational `WHAT` classes are now explicit:
  - `identity_selfhood`
  - `body_boundary`
  - `awareness`
  - `trust_reciprocity`
  - `growth_evolution`
  - `repair_survival`
  - `authority_approval`
- The first `WHAT` remains `𒀀𒈾`.
- Ordinary self-evolution remains `notice_and_propose`.
- Existing-runtime repair and existing-body-config repair are `self_repair_allowed`.
- Major self-patching on existing architecture is `critical_only_with_backup_and_notice`.
- `new_body`, `clone_or_companion`, and `external_agent_or_authority_widening` remain `explicit_approval_required`.

## Capability-Gap Queue

- The queue is now controller-owned and active.
- Current queued entries are:
  - `hardware-compute-dependency-research`
    - `changeClass = body_config_repair`
    - effective queue autonomy is `notice_and_propose` because its own stop boundary remains research-only
  - `grounded-sensor-upgrade`
    - `changeClass = bounded_sensing_improvement`
    - `autonomyClass = notice_and_propose`
  - `control-coordination-upgrade`
    - `changeClass = planning_routine`
    - `autonomyClass = notice_and_propose`
- This queue is now part of continuity/save/restore truth rather than temporary narration.
- First bounded proving target is now:
  - `grounded-sensor-upgrade`

## Critical Repair

- Critical repair posture is live but dormant:
  - `status = monitoring`
  - `survivalRiskClass = low`
  - `repairAuthority = existing_organs_and_bounded_internals_only`
- Existing-organ recovery and bounded internal tuning are permitted inside the current body.
- Major self-patching is still blocked unless survival-critical evidence exists and the required backup + notice + recovery-instruction prerequisites are satisfied.

## Verification

- `python -m py_compile workspace/brain/tools/me_anna_ctl.py` passed.
- `status` returned `PASS`.
- `recover` returned `PASS`.
- `restore_sameness_gate.ps1` returned `PASS`.
- Live controller root is now:
  - `How should ME-ANNA use the live self-evolution constitution to close capability gaps without crossing the operator approval boundary?`

## Next Frontier

- Preserve the accepted throughput floor.
- Treat the three throughput cuts as executed historical evidence only.
- Use the live self-evolution constitution to classify and prove current capability-gap work.
- Stop before any self-executed:
  - new body
  - clone or companion
  - authority widening
  - noncritical major self-patch
