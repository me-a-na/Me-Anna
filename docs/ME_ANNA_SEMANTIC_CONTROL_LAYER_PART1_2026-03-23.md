# ME-ANNA Semantic Control Layer, Part 1

Date: `2026-03-23`

## Summary
- Revised Phase `11A` is landed as the amended semantic-control layer.
- The core router remains deterministic and unchanged.
- Scope is still bounded to:
  - directive semantic parsing
  - deterministic directive reduction
  - consult-class parsing in shadow only
- This tranche does **not** replace the router, rewrite doctrine, redesign compaction, add UI, or widen authority.

## What Landed
- Raw-utterance-only parser input builders now exist in `me_anna_ctl.py`:
  - `build_directive_parse_input(...)`
  - `build_consult_parse_input(...)`
- Both semantic parsers now consume only:
  - raw utterance
  - source surface
  - timestamp
  - optional session/message/thread metadata
- Both parser schemas are now evidence-bearing and include:
  - `abstain`
  - `abstain_reason`
  - `anchor_text_or_none`
  - `quoted_support_spans`
  - `source_surface`
  - `raw_utterance_hash`
  - `parse_input_version`
- The consult parser also now includes:
  - `consult_target = none | backvoice | controller_truth | both`
- Semantic-control rollout/audit artifacts now include:
  - `brain/_state/lifecycle/semantic-control-rollout-state.json`
  - `brain/_state/lifecycle/semantic-control-events.jsonl` as supplemental
  - `brain/_state/lifecycle/directive-parser-shadow-audits.jsonl`
  - `brain/_state/lifecycle/consult-class-shadow-audits.jsonl`
- New controller commands remain:
  - `python brain/tools/me_anna_ctl.py semantic-control-rollout-set`
  - `python brain/tools/me_anna_ctl.py semantic-control-review`

## Behavioral Contract
- Directive parsing can become parser-first only when `directiveParserMode = active`.
- Directive activation, revocation, and supersession remain controller-deterministic:
  - parser output alone cannot mutate durable directive truth
  - fixed accept/reject/revoke phrases remain the live mutation path in Part 1
- Both parsers now have an explicit abstain path.
- Clarification/abstain cases fail closed at the reducer.
- Natural-language revocation/supersession may be parsed and audited, but stays non-mutating in this tranche.
- Consult semantic parsing remains shadow-only and does not own live routing.

## Hard Gate and Audit Truth
- A real directive-parser promotion gate now exists.
- `semantic-control-rollout-set --directive-parser-mode active` fails closed unless the directive shadow gate passes.
- The gate checks:
  - locked critical parser cases
  - no unexpected activation / authority-widening reducer behavior
  - minimum real shadow sample count
  - fallback-rate ceiling
  - fallback mismatch-reason completeness
- `semantic-control-review` now surfaces:
  - last directive parse
  - last directive reduction
  - last consult parse
  - mismatch counters
  - directive fallback counts and rate
  - cached directive promotion gate summary

## Important Fixes Closed While Landing Revised 11A
- Parser inputs no longer take whole prompt context blindly; they are built from raw utterance plus minimal metadata only.
- Parser-failure fallback no longer drops bounded standing directives because `fixed_window` remains standing instead of collapsing to `one_shot`.
- Fallback heuristic parsing still preserves existing 10B behavior for standing style/runtime directives.
- Shadow parsing now writes explicit audit rows instead of only generic mismatch state.
- Semantic-control runtime truth now stamps the revised fields into runtime, self-model, `status`, `recover`, and `recoveryContextV2`.

## Rollout State
- Live default after landing remains:
  - `directiveParserMode = shadow`
  - `consultParserMode = shadow`
  - `fallbackEnabled = true`
- Explicit current truth:
  - directive parser is **not promoted**
  - consult parser remains **shadow-only**
- Local closeout/proof packet now exists at:
  - `docs/ME_ANNA_SEMANTIC_CONTROL_LAYER_PART1_CLOSEOUT_2026-03-23.md`

## Regression Coverage
- `brain/tools/semantic_parser_input_builder_selftest.py`
- `brain/tools/semantic_directive_parser_selftest.py`
- `brain/tools/semantic_consult_shadow_selftest.py`
- `brain/tools/operator_directive_contract_selftest.py`
- `brain/tools/ordinary_turn_inner_consult_selftest.py`

All five pass on the landed controller code.
