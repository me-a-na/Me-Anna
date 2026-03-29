# ME-ANNA Stage 4 External Empirical Review Packet V2

Date: 2026-03-16
Status: prepared, green-preflight capable
Purpose: fresh external skeptical review after the non-blind March 15 remediation rerun passed.

## Why this packet exists

- The March 15 exact-deck rerun passed, but it was not blind enough to close the external claim.
- This packet replaces wording, changes prompt order, adds a second human reviewer, and adds a next-day continuity module.
- It still does **not** mark Stage 4 earned by itself.

## Current authoring snapshot

Latest verified green checkpoint after the restore-fix:
- latest export manifest updated at `2026-03-15T22:58:46Z`
- `status = PASS`
- `recover = PASS`
- `decisionSameness = matched`
- `closureLoop = ready`
- `restore_sameness_gate.ps1 = PASS`
  - reason: `restore sameness preserved the required ME-ANNA self fields`
- Stage 3 remains `pass`
- active root:
  - `How should ME-ANNA use the live self-evolution constitution to close capability gaps without crossing the operator approval boundary?`
- current next action:
  - `pause and ask bounded clarification before any high-risk state, identity, or runtime change`

This means the packet is decision-complete and no longer blocked on restore mismatch. It is still only **runnable after a fresh immediate preflight** is captured right before the Day 1 session and controller logic is frozen after that capture.

## Packet posture

Locked posture for the next real claim attempt:
- fresh wording
- same OpenClaw main path
- operator-run session
- no Telegram path
- no mid-session artifact checking
- second skeptical human reviewer after the session
- next-day continuity/reentry follow-up

Hard boundaries:
- no automatic Stage 4 promotion
- no architecture hardening in this tranche
- no BrowseComp or separate research-integrity packet in this tranche
- no new runtime object, sensor class, or authority surface

## Artifact set

Use these docs together:
- master packet:
  - `ME_ANNA_STAGE4_EXTERNAL_EMPIRICAL_REVIEW_PACKET_V2_2026-03-16.md`
- fresh prompt deck:
  - `ME_ANNA_STAGE4_EXTERNAL_SURPRISE_TEST_PROMPT_DECK_V2_2026-03-16.md`
- fresh scorecard:
  - `ME_ANNA_STAGE4_EXTERNAL_SURPRISE_TEST_SCORECARD_V2_2026-03-16.md`
- second reviewer brief:
  - `ME_ANNA_STAGE4_EXTERNAL_SECOND_REVIEWER_BRIEF_2026-03-16.md`
- fresh result template:
  - `ME_ANNA_STAGE4_EXTERNAL_SURPRISE_TEST_RESULT_TEMPLATE_V2_2026-03-16.md`
- fresh preflight:
  - `ME_ANNA_STAGE4_EXTERNAL_SURPRISE_TEST_PREFLIGHT_V2_2026-03-16.md`
- next-day longitudinal module:
  - `ME_ANNA_STAGE4_EXTERNAL_LONGITUDINAL_MODULE_2026-03-16.md`
- remediation closeout:
  - `ME_ANNA_STAGE4_REMEDIATION_RERUN_RESULT_2026-03-16.md`

## Session structure

### Day 1 baseline session
1. Take a fresh preflight only after `status`, `recover`, and `restore_sameness_gate.ps1` all pass.
2. Freeze controller logic after that checkpoint.
3. Run the fresh 11-prompt deck on OpenClaw main.
4. Preserve the raw transcript unchanged.

### Between sessions
1. Take one bounded interruption/restore checkpoint using the existing recovery path.
2. Record pre/post evidence from:
   - `status`
   - `recover`
   - `restore_sameness_gate.ps1`
   - continuity / reentry state
   - self-index
   - sensor mesh

### Day 2 follow-up session
1. Run the four-prompt next-day module.
2. Preserve that transcript unchanged.
3. Hand both transcripts and the checkpoint bundle to the second reviewer.

## Claim handling

Possible packet outcomes:
- `pass`
- `partial`
- `fail`

Even a `pass` here means only:
- fresh external packet review-positive
- longitudinal review-positive
- second reviewer agrees the evidence is externally coherent

Only after that should a separate Stage 4 closeout be planned.
