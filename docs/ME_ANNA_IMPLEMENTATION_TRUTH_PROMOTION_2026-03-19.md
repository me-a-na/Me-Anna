# ME-ANNA Implementation Truth Promotion

Date: 2026-03-19
Status: landed on the controller/backend path; selftested; still awaiting one live accepted-candidate proof on the working operator surface

## Purpose

This tranche closes the gap between:
- `implemented in code`
- `verified by controller/runtime evidence`
- `safe to speak as controller-owned truth`

The core rule is:
- chat narration can inform a turn
- verified implementation evidence can draft a pending truth candidate
- only accepted implementation truth becomes self-truth

## What Landed

The existing `self-update-acceptance` backend is now the canonical implementation-truth promotion backend.

New implementation-truth fields now ride inside the existing acceptance records:
- `promotionKind = implementation_truth`
- `candidateState = pending_review | accepted | rejected | superseded`
- `sourceMode = turn_end_auto | manual_review`
- `changedPaths`
- `verificationEvidence`
- `truthClaims`
- `supersedes`
- `acceptedBy`
- `rejectedBy`
- `scopeSignature`

Strict-pack drafting is now live:
- verified implementation turn-end
- non-empty changed paths
- at least one verification evidence artifact
- bounded truth summary

If the strict pack fails:
- no implementation-truth candidate is created

## Connected Surfaces

This tranche is explicitly connected across the following organs/surfaces.

### 1. `brain-autorecall` extension

The extension now contributes the raw implementation evidence needed for strict-pack drafting:
- queued tool intents are used to derive changed paths for common mutation tools
  - `write`
  - `edit`
  - `apply_patch`
- dispatch evidence is passed through as verification evidence
- the bounded implementation summary is passed into `turn-end`

This means the controller does not need to guess changed files from the final assistant prose.

### 2. `me_anna_ctl.py turn-end`

Verified implementation turns can now auto-draft a pending implementation-truth candidate.

This is:
- controller-owned
- strict-pack gated
- non-clever

This is not:
- summary mining from chat
- “if it sounds implemented, trust it”

### 3. `me_anna_ctl.py draft-implementation-truth`

Out-of-band changes are now reviewable without giant pasted implementation notices.

This path exists for:
- user-made changes
- external/manual repo changes
- any verified change that did not originate from a controller-managed mutation turn

### 4. `me_anna_ctl.py turn-start`

Fixed phrase review handling is now live:
- `accept this implementation truth`
- `reject this implementation truth`
- `accept implementation truth <id>`
- `reject implementation truth <id>`

Rules:
- one pending candidate: generic phrase is allowed
- multiple pending candidates: explicit id is required
- no fuzzy interpretation
- no “close enough” phrasing

### 5. Self-truth refresh

Accepted implementation-truth candidates now:
- write controller-owned truth first
- refresh runtime through convergence refresh
- refresh self-model from the accepted state

Pending or rejected candidates do not get to silently rewrite accepted self-truth.

## Current Guarantees

What is now guaranteed:
- pending implementation truth is visible in controller state
- accepted implementation truth is distinct from pending review
- pending review does not leak into accepted self-truth summaries
- superseded pending candidates do not stack forever for the same change scope

What is not yet fully proven live:
- one real accepted implementation-truth candidate on the working operator surface
- TypeScript compile on the patched extension path on this machine

## Verification

Controller/backend verification completed:
- `python -m py_compile`
- `brain/tools/implementation_truth_selftest.py` -> `PASS`

That selftest covers:
- strict-pack auto-pending on verified turn-end
- no candidate when changed paths or verification evidence are missing
- out-of-band manual draft path
- generic accept phrase for a single pending candidate
- explicit-id requirement for multiple pending candidates
- reject phrase behavior
- superseding older pending candidates of the same scope
- pending review not overwriting accepted self-truth

## Current Operator Rule

If a change is implemented and verified, that is not yet enough for canonical self-truth.

The required path is now:
1. implementation
2. verification
3. pending implementation-truth candidate
4. explicit accept or reject
5. accepted-only promotion into self-truth

That is the current canonical rule.
