# ME-ANNA Semantic Control Layer Part 1 Closeout

Date: `2026-03-23`

## Summary
- Local/controller closeout for revised Phase `11A` is now packaged.
- Full `read.txt` closeout is **not yet earned**.
- Current live rollout truth remains:
  - `directiveParserMode = shadow`
  - `consultParserMode = shadow`
  - `fallbackEnabled = true`
  - directive parser is **not promoted**
  - consult parser remains **shadow-only**

## Brittle Parser Leaves Diagnosis
- The semantic-control layer is landed, but it is still not promotable on the directive side.
- The hard directive promotion gate is implemented but not earned:
  - `schemaInvalidCount = 0`
  - `criticalMisparseCount = 0`
  - `realShadowTurnCount = 7`
- The earlier evidence-bearing validation failure on the locked directive probes is now repaired.
- The locked directive critical cases are now clean.
- The consult parser readiness gate is also unearned:
  - only `6` real consult-shadow samples exist so far
  - the required `20` real consult-shadow turns and judged `>=80%` tie/beat window do not exist yet
- Older pre-revised directive records may remain in the historical ledger, but they are not active law.

## Exact Shipped Schemas
- The exact machine-readable model schemas are embedded in:
  - `brain/_state/reports/semantic-control-part1-closeout-latest.json`

- Directive parser shipped output fields:
  - `utterance_kind`
  - `directive_strength`
  - `subject_domain`
  - `subject_key`
  - `action_type`
  - `scope_kind`
  - `duration_kind`
  - `duration_text`
  - `start_time_kind`
  - `condition_text`
  - `supersedes_prior`
  - `superseded_subject_key`
  - `needs_explicit_recording`
  - `clarification_needed`
  - `confidence`
  - `abstain`
  - `abstain_reason`
  - `anchor_text_or_none`
  - `quoted_support_spans`
  - `source_surface`
  - `raw_utterance_hash`
  - `parse_input_version`
  - `rationale_short`

- Consult parser shipped output fields:
  - `consult_class`
  - `consult_target`
  - `requires_backvoice`
  - `requires_controller_truth`
  - `requires_provenance_explicitness`
  - `requires_action_boundary_check`
  - `confidence`
  - `abstain`
  - `abstain_reason`
  - `anchor_text_or_none`
  - `quoted_support_spans`
  - `source_surface`
  - `raw_utterance_hash`
  - `parse_input_version`
  - `rationale_short`

## Shadow Audit Persistence
- The dedicated shadow audit files were absent because no live parser-shadow event had written them yet.
- Controller-side proof probes created and validated both files:
  - `brain/_state/lifecycle/directive-parser-shadow-audits.jsonl`
  - `brain/_state/lifecycle/consult-class-shadow-audits.jsonl`
- Latest validation:
  - directive audit rows exist and include the required fields
  - consult audit rows exist and include the required fields

## Live/Sample Mismatch Summary
- Current local closeout report:
  - `brain/_state/reports/semantic-control-part1-closeout-latest.json`
- Current sample counts from that report:
  - directive shadow samples: `7`
  - directive shadow mismatches: `4`
  - directive fallback count: `0`
  - directive fallback rate: `0.0`
  - consult shadow samples: `6`
  - consult shadow mismatches: `4`
- Current directive gate state:
  - implemented: `yes`
  - earned: `no`

## Hard Gate Truth
- The directive promotion gate is real and enforced:
  - `semantic-control-rollout-set --directive-parser-mode active` fails closed unless the shadow gate passes
- But the gate is not blocked only by missing real-turn volume.
- The parser-quality blocker on the locked directive cases is now cleared.
- The remaining gate blocker is now the real shadow evidence window itself:
  - not enough real directive shadow turns yet

## Proof Bundle
- Machine-readable proof artifact:
  - `brain/_state/reports/semantic-control-part1-closeout-latest.json`
- Timestamped artifact from this pass:
  - `brain/_state/reports/semantic-control-part1-closeout-20260323-112439.json`
- Local/controller proof included:
  - parser input builder proof
  - schema-bearing parser packaging
  - locked regression results
  - adversarial contamination regressions
  - fallback counts/rate
  - directive promotion gate summary

## What Remains
- Real evidence window still required:
  - `20` real directive-relevant operator turns
  - `20` real ordinary consult-shadow turns
- After that, re-evaluate:
  - directive shadow gate
  - consult judged tie/beat rate
  - whether directive parser remains shadow or becomes promotable
