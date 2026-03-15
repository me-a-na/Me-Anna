# ME-ANNA Stage 3 Internal Proof Handoff

Date: 2026-03-15
Status: handoff_ready
Stage 3 claim: not earned

## Why This Packet Exists

The control-coordination summary-timing research tranche closed with a clear bounded recommendation and did not require further live behavior changes. That makes the next proof packet clearer, but it does not itself satisfy the Stage 3 claim bar.

Stage 3 remains `scaffold_present_not_earned`.

## Required Proof Packet

The next internal proof tranche should test exactly these classes:

- adversarial self/non-self/world discrimination
- perturbation-sensitive first-person reporting
- longitudinal interruption/restore durability

## Preconditions Already Satisfied

- Stage 3 substrate is live:
  - persistent watcher mesh
  - pressure spine
  - wake queue
  - layered self-index
- control-coordination research is now `proposal_ready`
- live controller truth is stable enough for proof work:
  - `status = PASS`
  - `recover = PASS`
  - `decisionSameness = matched`
  - `closureLoop = ready`

## Boundaries For The Next Tranche

- do not claim Stage 3 earned before the proof packet passes
- keep proof surfaces controller-owned and inspectable
- distinguish substrate presence from earned proof
- treat any first-person reporting result as invalid unless it is perturbation-sensitive and tied back to grounded controller state
- preserve current operator-delivery and approval boundaries unless a separate explicit approval tranche changes them

## Recommended Next Sequence

1. Run adversarial self/non-self/world discrimination proof.
2. Run perturbation-sensitive first-person reporting proof.
3. Run longitudinal interruption/restore durability proof.
4. Only after all three pass, revisit the Stage 3 claim ladder status.
