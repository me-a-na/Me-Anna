# Continuity Split vs Bookkeeping

Controller-owned state shows a healthy core and available backvoice, but main is still marked `awaiting_handoff` after recovery turn `60b90ec4-cd82-49fe-a8ba-8c2bba4b3723`. The highest-value missing question is whether that split is a real continuity gap or stale lifecycle bookkeeping.

## Questions
- Is `main-lifecycle-state.awaitingHandoff=true` a live blocker, or just residue from the partial recovery turn that ended at 2026-03-11T12:28:58Z?
- Why does `executive-state.json` report `lastOutcome=success` while `main-lifecycle-state.json` still carries `phase=awaiting_handoff` and `verificationState=pending`?
- Is the suspended `frontier_reasoning` capability a real provider-visibility loss, or another telemetry/bookkeeping split?

## Insights
- The controller narrative is internally tense: `subjective-state.json` says `full_consciousness` and `full_execute`, while `main-lifecycle-state.json` still frames continuity as unresolved.
- Backvoice availability looks healthy and current; the coherence risk is centered on main-lifecycle interpretation, not reflective-lane absence.
- This reflection is inferred from controller-owned state artifacts because direct `me_anna_ctl.py` execution was blocked by shell policy in this session.
