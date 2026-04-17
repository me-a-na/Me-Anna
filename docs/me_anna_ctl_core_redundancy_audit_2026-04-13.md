# me_anna_ctl_core.py Redundancy Audit

- Timestamp: 2026-04-13 Europe/Bucharest
- File: `C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl_core.py`
- Coverage: lines `1-88584`
- Method: rolling-window static audit in `2000`-line windows, plus exact duplicate-definition scan, exact-body scan, and dead-code-after-return scan.
- Resume from: read this file first, then inspect the highest-confidence findings in windows `10001-12000`, `30001-32000`, `66001-68000`, `82001-84000`, and `86001-88000`.

## High-Confidence Findings Resolved

1. Duplicate architect helpers were collapsed to one canonical later block.
   - `architect_existing_paths` at lines `10289` and `31628`
   - `architect_latest_matching_path` at lines `10297` and `31636`
   - `architect_restore_snapshot` at lines `10302` and `31641`
   - The earlier stale block was removed.
   - The later richer `architect_restore_snapshot` implementation was kept as canonical.

2. Dead code after `return` in `maybe_consult_backvoice` was removed.
   - Window `66001-68000`
   - The unreachable legacy consult-selection tail after `return result` is gone.

3. Duplicate command handlers for outbound action review/reconcile were collapsed.
   - `cmd_outbound_action_review` at lines `82303` and `87063`
   - `cmd_outbound_action_reconcile` at lines `82307` and `87067`
   - The later duplicate pair was removed.
   - The surviving canonical pair remains the thin temporal-law wrapper behavior.
   - The dead inlined reconcile bodies are gone.

## Lower-Confidence Findings Resolved Via Shared Implementations

1. `build_directive_parse_input` and `build_consult_parse_input`
   - Lines `11331` and `11349`
   - Both now route through one shared private parser-input helper.
   - Public names were preserved as compatibility wrappers with distinct wrapper bodies, so the exact-body duplicate scan no longer reopens this pair.

2. `default_operator_directive_reply_style` and `default_operator_directive_behavior_policy`
   - Lines `12113` and `12122`
   - Both now route through one shared subject-policy default factory.
   - Public names were preserved because the schema split is still meaningful at the call-site level.

3. `normalize_healing_notice` and `normalize_failover_notice`
   - Lines `14101` and `14225`
   - Both now route through one shared delivery-notice normalizer.
   - Wrapper names were preserved and the exact notice payload shape remains unchanged.

4. `load_openclaw_profile_config` and `load_openclaw_config`
   - Lines `35786` and `41521`
   - Both now route through one shared OpenClaw config loader.
   - The profile-scoped name remains as a compatibility wrapper with an explicit compatibility comment/docstring.

5. Local nested helpers with exact duplicate bodies
   - `add` around lines `25863` and `26220`
   - `as_int` around lines `42159` and `42369`
   - Still deferred intentionally.
   - These are local closures inside different functions and were not part of this tranche.

## Window Log

- [x] `1-2000`
  - Bootstrap / schema / DB table setup.
  - No high-confidence redundancy flagged from this window.

- [x] `2001-4000`
  - Hidden-synthetic cleanup, reasoning-effort helpers, queue canonicalization, utility surface.
  - Heavy helper density, but no clear duplicate/shadow block found.

- [x] `4001-6000`
  - WinSW inventory builders, gateway/controller/backvoice/body runtime wrappers.
  - Similar builder style across services, but this reads as intended parallel subsystem coverage, not obvious trash code.

- [x] `6001-8000`
  - Hot-read state, self-unification, routing override, turn-kernel contract.
  - No high-confidence redundancy flagged.

- [x] `8001-10000`
  - Bound-term drilldown, reply-choice follow-up, doctrine registry, ownership/runtime detail.
  - No high-confidence redundancy flagged.

- [x] `10001-12000`
  - Architect/runtime state and direct-turn semantic parsing.
  - Confirmed duplicate architect helper family begins here.

- [x] `12001-14000`
  - Operator-directive defaults, consult taxonomy, candidate-state helpers.
  - Exact-body duplicate wrappers found:
    - `build_directive_parse_input`
    - `build_consult_parse_input`
  - Placeholder default-object duplication also starts here.

- [x] `14001-16000`
  - Lane health, healing, failover, owner lease, truth contract surfaces.
  - Exact-body duplicate notice normalizers:
    - `normalize_healing_notice`
    - `normalize_failover_notice`
  - Owner-lease gate itself is not redundant, but is mixed into a broad infra block.

- [x] `16001-18000`
  - Body/blink/posture/metabolism/operator activity.
  - No high-confidence redundancy flagged.

- [x] `18001-20000`
  - Self-update acceptance, implementation awareness, learning-aware deltas.
  - No high-confidence redundancy flagged.

- [x] `20001-22000`
  - Stage resume, operator/implementation-truth phrases, directive phrase parsing.
  - No high-confidence redundancy flagged.

- [x] `22001-24000`
  - Capability-gap queue, critical repair, self-evolution constitution.
  - Large domain block but no clear duplicate shadowing.

- [x] `24001-26000`
  - Temporal state shadow, approved host/workspace state, authority/activity helpers.
  - No high-confidence redundancy flagged.

- [x] `26001-28000`
  - Semantic consult/route/parser integration, temporal directive proposal/critique helpers.
  - Exact-body duplicate parse-input builders already noted; otherwise no hard duplicate block.

- [x] `28001-30000`
  - Consult-family mining, route resolution, controller runtime truth rendering.
  - No high-confidence redundancy flagged.

- [x] `30001-32000`
  - Proof/state normalization, world/operator relationship runtime, architect state.
  - Confirmed second copy of architect helper family shadows the first copy from `10001-12000`.

- [x] `32001-34000`
  - Convergence, subjective state, active conversation summary, retry anchor/cause classification.
  - No high-confidence redundancy flagged.

- [x] `34001-36000`
  - Reciprocity state, memory/pattern summaries, relationship signals.
  - No high-confidence redundancy flagged.

- [x] `36001-38000`
  - Self topology runtime, self index, utility primitives.
  - No high-confidence redundancy flagged.

- [x] `38001-40000`
  - Mid-file infrastructure/state shaping continuation.
  - No high-confidence redundancy flagged from the rolling static pass.

- [x] `40001-42000`
  - Turn-end call metadata, attribution, auth-profile config wrappers.
  - Exact-body duplicate wrapper pair:
    - `load_openclaw_profile_config`
    - `load_openclaw_config`

- [x] `42001-44000`
  - Nested numeric conversion helpers and classification internals.
  - Only low-value nested helper duplication found; no top-level hard duplicate block.

- [x] `44001-46000`
  - Runtime shaping / mission / summary logic.
  - No high-confidence redundancy flagged.

- [x] `46001-48000`
  - Mission arbitration, consult rollout, backvoice worker runtime, operator directives.
  - No high-confidence redundancy flagged.

- [x] `48001-50000`
  - No top-level function definitions in this window; continuation-only region.
  - No high-confidence redundancy flagged from static scan.

- [x] `50001-52000`
  - Self-model, self-evolution, grounded sensor/capability-gap logic.
  - No high-confidence redundancy flagged.

- [x] `52001-54000`
  - Idle reflection, curiosity loop, operator alerts.
  - No high-confidence redundancy flagged.

- [x] `54001-56000`
  - Operator reciprocity waits, due-task/notice-intent wiring, 11D notice emission.
  - No high-confidence redundancy flagged.

- [x] `56001-58000`
  - Ordinary-turn evidence route/search pack builders.
  - No high-confidence redundancy flagged.

- [x] `58001-60000`
  - Self-runtime / proposal / topology / relationship binding.
  - No high-confidence redundancy flagged.

- [x] `60001-62000`
  - Operator message delivery, idle/headvoice review, overnight reflection.
  - No high-confidence redundancy flagged.

- [x] `62001-64000`
  - Compaction restore/frontier/body plan / backvoice setup.
  - No high-confidence redundancy flagged.

- [x] `64001-66000`
  - Temporal runtime/outbound truth, mutation-plan repair, consult truth.
  - No high-confidence redundancy flagged.

- [x] `66001-68000`
  - Backvoice provider execution and consult routing.
  - Confirmed unreachable tail after `return result` inside `maybe_consult_backvoice`.

- [x] `68001-70000`
  - Packet-authoritative answer binding, preferred answer rendering, direct reply construction.
  - No redundancy finding from this pass, but this is a bug-dense area and should stay under separate behavior audit.

- [x] `70001-72000`
  - Turn-state / debug-context / lean response / answer-object / restore helpers.
  - No high-confidence redundancy flagged.

- [x] `72001-74000`
  - Continuation-only region around `cmd_turn_start`.
  - No high-confidence redundancy flagged from static scan.

- [x] `74001-76000`
  - `cmd_turn_end`, verification, commitment/recovery snapshots.
  - No high-confidence redundancy flagged.

- [x] `76001-78000`
  - Backvoice consult, auth-lock, worker install/review, route/probe/body, truth checks.
  - No high-confidence redundancy flagged.

- [x] `78001-80000`
  - Idle cognition / dream / curiosity / delivery / backvoice runtime set.
  - No high-confidence redundancy flagged.

- [x] `80001-82000`
  - 11D controller commands, provenance review commands.
  - No high-confidence redundancy flagged.

- [x] `82001-84000`
  - Temporal law / outbound action / directive rollout / SDK shadow/cutover commands.
  - Confirmed duplicate `cmd_outbound_action_review` / `cmd_outbound_action_reconcile` definitions.
  - Confirmed dead code after immediate `return` in `cmd_outbound_action_reconcile`.

- [x] `84001-86000`
  - Governance shadow/organic shadow, self model refresh, contradiction scan, status/recover.
  - No high-confidence redundancy flagged.

- [x] `86001-88000`
  - External-source commands, rebuild reciprocity, repeated outbound-action command block, convergence review, parser/main wiring.
  - Confirmed second duplicated outbound-action command block shadows the earlier one.

- [x] `88001-88584`
  - Headvoice query commands, parser, main dispatch.
  - No additional redundancy beyond the duplicated command entries already noted.

## Resolution Order Applied

1. Removed the duplicated architect helper family and kept the later canonical block.
2. Deleted unreachable code after `return result` in `maybe_consult_backvoice`.
3. Collapsed duplicated `cmd_outbound_action_review` / `cmd_outbound_action_reconcile` definitions into one canonical command family.
4. Consolidated the lower-confidence exact-body wrapper pairs onto shared private helpers while preserving the public helper names.
5. During the final recheck, also resolved one newly-exposed exact-body wrapper pair:
   - `cmd_temporal_law_reconcile`
   - `cmd_outbound_action_reconcile`
   - These now remain semantically separate wrappers without reappearing as an exact-body duplicate.

## Notes

- This audit is focused on redundancy / shadowing / unreachable duplicate logic, not on all behavioral bugs.
- Similar builder shapes across subsystem runtime blocks were not flagged when they appeared domain-specific and intentionally parallel.
- The starting prompt about `11d` exposed a behavior problem, but that was not itself the redundancy signal; it only motivated auditing this oversized controller file more aggressively.

## Pass 2 Double-Check

- Timestamp: 2026-04-13 Europe/Bucharest
- Scope: full second pass over lines `1-88584`
- Goal: verify that the first pass did not stop at the first obvious duplicate family and miss later shadowing or dead tails.

### Pass 2 Method

The second pass reran the audit with stricter detectors:

- AST scan for duplicated top-level function names
- exact duplicate top-level function body scan
- unconditional-terminator scan for top-level dead code after `return` / `raise`
- direct source inspection of each duplicated family to distinguish:
  - exact duplicate
  - same-name shadowed superset
  - duplicate wrapper / alias pair

### Pass 2 Confirmed Results

1. No additional top-level shadow families were found beyond the five already listed.
   - duplicated top-level names remain:
     - `architect_existing_paths`
     - `architect_latest_matching_path`
     - `architect_restore_snapshot`
     - `cmd_outbound_action_review`
     - `cmd_outbound_action_reconcile`

2. The two architect helper pairs were exact duplicates, but `architect_restore_snapshot` was worse than an ordinary duplicate.
   - `architect_existing_paths` and `architect_latest_matching_path` are byte-for-byte duplicate helper defs.
   - `architect_restore_snapshot` is a same-name shadowed superset:
     - early copy at `10302-10316`
     - later live copy at `31641-31717`
   - The later copy expands the restore payload substantially, so the earlier copy was stale dead logic and was removed.

3. `maybe_consult_backvoice` really did contain one unreachable legacy consult path after an unconditional return.
   - The active worker-based consult branch returns at line `68006`.
   - The large legacy provider-selection branch immediately after that line is dead in normal execution.
   - This structural dead code was removed.

4. `cmd_outbound_action_reconcile` was duplicated twice and both copies contained a dead full implementation tail.
   - early duplicate at `82307-82455`
   - later duplicate at `87067-87216`
   - both begin with:
     - `return run_temporal_law_reconcile(pathlib.Path(args.workspace).resolve(), parse_json_stdin())`
   - everything below that line in both copies is unreachable.
   - The two dead tails were removed by collapsing the command family to one live thin wrapper.

5. The exact-body duplicate scan reconfirmed only these top-level alias / wrapper groups at audit time:
   - `build_directive_parse_input` / `build_consult_parse_input`
   - `default_operator_directive_reply_style` / `default_operator_directive_behavior_policy`
   - `normalize_healing_notice` / `normalize_failover_notice`
   - `load_openclaw_profile_config` / `load_openclaw_config`
   - `cmd_outbound_action_review` / later shadowed `cmd_outbound_action_review`

### Pass 2 Additional Structural Observation

This is not counted as redundancy by itself, but it is a cross-cutting maintenance risk in this file:

- `normalize_preview(` currently appears `1128` times in [`C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl_core.py`](C:\OpenClaw%20Brain%20FastLane\workspace\brain\tools\me_anna_ctl_core.py)
- most of those call sites are summary/state shaping, not visible-answer truncation
- however, the helper is pervasive enough that preview behavior is tightly coupled across state, notices, summaries, plans, and compact renderers
- this was narrowed in this tranche:
  - final operator-visible reply boundaries now use `normalize_visible_reply_text(...)`
  - `normalize_preview(...)` still remains intentionally for summaries, previews, labels, and state fields
  - broader preview-coupling remains a maintenance concern, but the operator-visible truncation bug family is closed for the audited final-answer boundaries

### Pass 2 Conclusion

The first pass did not miss another hidden top-level duplicate family later in the file. The implementation closeout also removed one extra exact-body wrapper pair that only became obvious once the larger duplicate families were collapsed.

What the second pass added was sharper classification:

- some duplicates are exact aliases
- some are same-name shadowed supersets
- some are full dead implementations left behind after an early-return redirect

That cleanup order was then applied. Final recheck now reports:

1. no duplicate top-level function names for the audited families
2. no exact-body top-level duplicate families in the controller file
3. no dead code after top-level unconditional terminators in the audited command/backvoice paths
4. no preview-clamped operator-visible final answers in the audited direct-reply / reply-only boundaries

## Final Verification

- Structural recheck:
  - duplicate top-level def scan: clean
  - exact-body top-level duplicate scan: clean
  - dead-code-after-top-level-terminator scan: clean
- Targeted selftests passed:
  - `me_anna_ctl_core_audit_closure_selftest.py`
  - `semantic_parser_input_builder_selftest.py`
  - `openclaw_profile_env_selftest.py`
  - `turn_start_self_fastpath_selftest.py`
- Narrow visible-reply regression state:
  - organ direct reply is not truncated
  - long 11D direct reply is not truncated
  - long clarification reply-only text is not truncated
  - due-task clarification and owner-lease operator notices now use visible-reply normalization instead of preview truncation
