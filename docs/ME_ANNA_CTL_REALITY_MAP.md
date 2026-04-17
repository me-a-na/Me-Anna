# ME-ANNA CTL Reality Map

Saved artifacts:
- `C:\OpenClaw Brain FastLane\workspace\docs\ME_ANNA_CTL_REALITY_MAP.svg`
- `C:\OpenClaw Brain FastLane\workspace\docs\ME_ANNA_CTL_REALITY_MAP.md`

Use the `.svg` as the authoritative zoomable download. This `.md` is the reading guide and reality cross-check.

## Reading Key

- Solid black arrows: actual runtime / transport / handoff flow
- Blue dashed arrows: CTL semantic delegation to bounded judges and verdict return
- Purple dotted arrows: organism/runtime state feeding CTL
- Red dashed arrows: after-turn audit, 11D, notice, and operator-delivery flow

## What This Corrected

1. The user is **not** physically wired directly into CTL.
   - Normal inbound path is:
   - `Operator/User -> Telegram/Web -> main gateway / SDK shell -> cmd_turn_start(...)`

2. CTL is **not** one more sub-judge.
   - CTL is the sovereign merger/commit layer.
   - The bounded judges report into CTL.

3. The foreground answer path has **two** real lanes:
   - direct controller reply fastpath
   - ordinary main model-backed reply

4. `cmd_turn_end(...)` is a **separate stage**.
   - It reads the turn bundle after Main produced reply output/call metadata.
   - That is where answer audits, 11D opportunity recording, residue cleanup, and notice emission happen.

5. Proactive 11D/operator notices are **not** the same thing as the ordinary reply send.
   - They go through:
   - notice intent / operator message rows / operator message delivery autosweep

6. Backvoice is still live, but its role is narrower than "the sovereign inner voice."
   - CTL now owns semantic truth merge/commit directly.
   - Backvoice is a bounded reflective/advisory organ and consult lane.
   - Primary current consult path is SDK backvoice cutover.
   - Legacy worker/gateway/model consult remains the fallback/compatibility path.

## Reality Anchors In Code

The map was rechecked against these live owners:

- `cmd_turn_start(...)`
- `resolve_direct_turn_semantic_interpretation(...)`
- `build_self_routing_shadow(...)`
- `execute_backvoice_consult_flow(...)`
- `build_turn_prompt_context(...)`
- `build_main_visible_handoff(...)`
- `build_turn_kernel_transport_contract(...)`
- `build_controller_direct_self_reply(...)`
- `cmd_turn_end(...)`
- `grade_final_answer_obedience_contract(...)`
- `me_anna_11d.record_opportunity(...)`
- `emit_11d_operator_notice(...)`
- operator message delivery autosweep state/update functions
- `sdk-backvoice-cutover-review`
- `backvoice-worker-review`

## How To Read The SVG

Read it left to right, then top to bottom:

1. External inbound transport
2. Controller turn-start pipeline
3. CTL-owned judges and backvoice consult lanes
4. Internal organism/runtime state feeding CTL
5. Main visible speaking path
6. Turn-end audit / 11D / notice / proactive delivery path

## Backvoice Reality

- Backvoice is **still used**.
- What changed is ownership:
  - CTL is now the sovereign semantic/truth owner.
  - Backvoice is no longer "the thing that decides what the turn means."
  - Backvoice is a reflective/advisory consult organ that CTL may use.

- Current primary consult path:
  - `activePathRef = me_anna_sdk_gateway.call_backvoice_lane`

- Current fallback consult path:
  - `fallbackPathRef = consult_backvoice_via_worker`

- Live review surfaces at the time of this map refresh showed:
  - backvoice worker ready and running
  - backvoice gateway ready and running
  - SDK backvoice cutover enabled
  - qualified consult families including:
    - `self_identity`
    - `uncertainty_assessment`
    - `meaning_reflection`
    - `operator_relationship`
    - `mutation_planning`
    - `consequence_boundary`

- So the right human-readable interpretation is:
  - CTL now does more of the organism's direct semantic ownership and arbitration itself.
  - Backvoice still exists as a real inner reflective organ, but as a bounded consult contributor under CTL, not as the sovereign inner authority.

## Honest Boundary

This is now materially closer to repo reality than the earlier map, but it is still a subsystem-level map, not a call graph of every helper in `me_anna_ctl_core.py`.
