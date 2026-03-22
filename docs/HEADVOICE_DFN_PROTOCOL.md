# Headvoice DFN Protocol (M1-M3, Advisory-Only Authority)

Last updated: 2026-03-03 (Europe/Bucharest)

## Purpose

Define a bounded mailbox protocol between:
- **Main executor** (authoritative; can act)
- **Headvoice advisor lane** (advisory; no autonomous external side effects)

This gives persistent inner-monologue style exploration while preserving single-authority execution.

M1/M2 path: built-in file-based advisory generator.

M3 path (distinct-context mode): a persistent isolated **DREAMER** session generates advisory content, while main remains the only authority.

## Safety Contract

1. Headvoice/DREAMER is **advisory only**.
2. Main remains final arbiter (`accept` / `reject` / `defer`).
3. Internal voice surface is **PLAN-only**; execute-mode requests are clamped to PLAN and audited.
4. Distinct DREAMER writes are constrained to headvoice mailbox/state files only.
5. No gateway lifecycle, policy-floor, or destructive actions are allowed in dreamer flow.
6. Body mutation ingress (`adopt_mutation`) requires explicit execute authority (`surface=main`, `mode=execute`, `operatorAuthorized=true`); otherwise denied and forced to PLAN fallback with audit.
7. Default debate budget is short and bounded; deeper debate requires explicit token.
8. Backvoice tool contract is deny-first with strict allowlist and required tool visibility; if visibility is missing, dispatch is blocked (strict fail-closed).

## Runtime Integration

### Built-in advisory mode (M1/M2)

`internal_voice_tick` runs `brain/tools/headvoice_mailbox_tick.py` every cycle.

- Reads telemetry context from `context-latest.json`.
- Emits unsolicited packets only when user-idle threshold is met and cooldown allows.
- Replies to pending `headvoice_query_v1` inbox entries.
- Suppresses noisy auto-memory/system preview lines from packet user-context anchoring.
- Optional auto-consumption hook: when `headvoiceMainPromptLoaderPath` is explicitly configured, writes a prompt-loader snapshot and updates `consumed.json`.
- Failures degrade parent plan status to WARN (adds `headvoice_tick_failed` signal).

### Ordinary-turn consult escalation (Phase 10A)

- Ordinary main operator-facing turns can now require explicit backvoice consult even when they are only `safe_prepare` / `safe_read`.
- This policy applies to bounded prompt classes:
  - self identity
  - relationship / permission / contact policy
  - uncertainty / contradiction / divergence reflection
  - meaning / mission reflection
- Rollout is controller-owned through:
  - `brain/_state/lifecycle/ordinary-turn-consult-rollout-state.json`
  - `python brain/tools/me_anna_ctl.py ordinary-turn-consult-rollout-set --mode off|shadow|enforce --visibility-mode always_inline|inline_relevant|controller_only`
- `shadow` mode runs real advisory consults but keeps main as non-binding final speaker.
- `enforce` mode still keeps main as final authority, but requires advisory consult first and degrades truthfully if consult is unavailable.
- This rollout does not widen authority and does not create a second advisory subsystem.

### Distinct-context dreamer mode (M3)

- Built-in headvoice generation is disabled when distinct mode is on (`brain/_state/body/headvoice/distinct_mode.json` => `{"enabled": true}`), or via scheduler payload (`headvoiceDistinctDreamerEnabled=true`).
- Controller tick script (`brain/tools/headvoice_dreamer_tick.py`) decides if a dreamer dispatch is needed (`query` or `unsolicited`).
- A cron controller run sends dispatch work to persistent isolated session label `dreamer-headvoice`.
- DREAMER writes plain text guidance and finalizes mailbox artifacts via `brain/tools/headvoice_dreamer_finalize.py`.
- Main continues consuming `outbox.jsonl` / `latest.json` using the same protocol.

Rate-limit autopause behavior:
- `internal_voice_tick` is allowlisted for API-budget pause (it still runs during pause windows).

## State Files

Under `brain/_state/body/headvoice/`:

- `inbox.jsonl` — main -> headvoice queries (`headvoice_query_v1`)
- `outbox.jsonl` — headvoice -> main packets/replies (and mirrored `handoff_note_v1` notes)
- `latest.json` — latest emitted packet/reply
- `meta.json` — cooldown, dedupe hash, answered query ids
- `consumed.json` — last artifact id consumed by optional prompt-loader hook
- `debate_token.json` — optional extension token for deeper roundtrips
- `runlog.jsonl` — execution ledger for each tick
- `internal_voice_thread.jsonl` — normalized thread ledger (`main_to_internal_voice`, `internal_voice_to_main`)
- `conversation_clean.jsonl` — clean, text-only conversation ledger (main<->backvoice + idle proposal payloads)
- `conversation_clean.md` — human-readable transcript view of backvoice conversations/proposals
- `policy_audit.jsonl` — PLAN/EXECUTE guard audit events (`execute_request_clamped`)
- `context-latest.json` — telemetry context written by scheduler
- `main_contract_latest.json` — machine-readable handoff contract for main
- `main_contract_latest.md` — concise human handoff contract for main
- `distinct_mode.json` — explicit distinct-context switch (`{"enabled": true}` disables built-in headvoice generation)
- `dreamer_bridge_meta.json` — distinct-context bridge bookkeeping (`processedQueryIds`, last unsolicited ts, dreamer write metadata)
- `dreamer_dispatch_latest.json` — latest dispatch for DREAMER (`query` or `unsolicited`)
- `dreamer_dispatch_log.jsonl` — dispatch ledger
- `dreamer_runlog.jsonl` — finalized dreamer artifact ledger
- `dreamer_text_latest.txt` — latest raw dreamer text (ephemeral handoff)
- `handoff_note_latest.json` — latest mirrored bounded-task handoff note (`handoff_note_v1`)

Additional shared files:
- `brain/_state/body/last_user_activity.json`
- `brain/_state/body/mutation-authority-audit.jsonl`

## Message Shapes

### 1) Unsolicited packet (`headvoice_packet_v1`)

```json
{
  "kind": "headvoice_packet_v1",
  "id": "hv_...",
  "created_at": "2026-03-02T01:52:09Z",
  "idle_minutes": 60,
  "topic": "self-improvement-while-idle",
  "tone": "artistic_exploratory",
  "internal_monologue": [{"q": "...", "a": "..."}],
  "proposals": [
    {
      "title": "...",
      "why": "...",
      "risk": "low",
      "requires_user_ok": true,
      "evidence_paths": ["brain/_state/body/cognitive-core.json"],
      "suggested_next_step": {"kind": "patch_plan", "summary": "..."}
    }
  ],
  "question_for_main": "...",
  "confidence": 0.72,
  "max_roundtrip_budget": 2,
  "surface": "internal_voice",
  "thread_id": "internal_voice",
  "interaction_mode": "PLAN",
  "mode_indicator": {
    "requestedMode": "PLAN",
    "effectiveMode": "PLAN",
    "nextMode": "PLAN",
    "autoReturnToPlan": true
  },
  "execution_authority": {
    "execute_allowed": false,
    "allowed_execute_surfaces": ["main"],
    "enforcement": "audit"
  }
}
```

### 2) Query (`headvoice_query_v1`) written by main

```json
{
  "kind": "headvoice_query_v1",
  "id": "hq_...",
  "created_at": "2026-03-02T02:00:00Z",
  "question": "Challenge proposal #1 from the packet.",
  "max_roundtrip_remaining": 2,
  "surface": "main",
  "thread_id": "internal_voice",
  "requested_mode": "PLAN"
}
```

Helper command (recommended):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_query_append.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --question "Challenge proposal #1 from latest packet" --max-roundtrip-remaining 2 --requested-mode PLAN
```

### 3) Reply (`headvoice_reply_v1`)

```json
{
  "kind": "headvoice_reply_v1",
  "id": "hr_...",
  "created_at": "2026-03-02T02:00:30Z",
  "reply_to": "hq_...",
  "answer": ["...", "..."],
  "recommendation": "Proceed with one bounded next question or close with accept/reject/defer.",
  "confidence": 0.69,
  "surface": "internal_voice",
  "thread_id": "internal_voice",
  "requested_mode": "PLAN",
  "effective_mode": "PLAN",
  "interaction_mode": "PLAN",
  "mode_indicator": {
    "requestedMode": "EXECUTE",
    "effectiveMode": "PLAN",
    "nextMode": "PLAN",
    "autoReturnToPlan": true,
    "reason": "execute_request_clamped"
  }
}
```

### 4) Bounded task handoff note mirror (`handoff_note_v1`)

Produced by `body_v1_tick_once.py` after each completed bounded task (`PASS`/`WARN`/`FAIL`), written to:
- `brain/_state/body/handoff_notes.jsonl`
- `brain/_state/body/handoff_note_latest.json`
- mirrored to headvoice mailbox paths (`outbox.jsonl`, `handoff_note_latest.json`)

```json
{
  "kind": "handoff_note_v1",
  "id": "hn_...",
  "created_at": "2026-03-03T00:20:00Z",
  "checkpoint": {
    "objective": "...",
    "boundedAction": "...",
    "passCriteria": "...",
    "verdict": "PASS"
  },
  "plan": {
    "planId": "heartbeat_check",
    "runId": "...",
    "runStatus": "PASS",
    "summary": "..."
  },
  "signals": ["..."],
  "evidence": [{"refId": "...", "path": "..."}]
}
```

## Budgeting

Plan payload knobs (`internal_voice_tick`):

- `headvoiceEnabled` (bool, default `true`)
- `headvoiceDistinctDreamerEnabled` (bool, default `false`; when true, built-in generation is skipped)
- `headvoiceIdleMinutes` (default `60`)
- `headvoiceCooldownMinutes` (default `60`)
- `headvoiceRoundtripBudget` (default `2`)
- `headvoiceTokenBudgetMax` (default `6`)
- `headvoiceTimeoutSeconds` (default `25`)
- `headvoiceStateRoot` (optional; test override for synthetic session-state roots)
- `headvoiceMainPromptLoaderPath` (optional; explicit file path for automatic main-consumption snapshot writeback)
- `headvoiceInternalSurface` (default `internal_voice`)
- `headvoiceThreadId` (default `internal_voice`)
- `headvoiceGuardEnforcement` (default `audit`)
- `headvoiceAllowExecuteSurfaces` (default `["main"]`)
- `profile` (default `fastlane`)

Tokenized extension:
- If query asks for more than default roundtrip budget, a valid `debate_token.json` (`enabled`, not expired, `budget_remaining>0`) is required.
- Otherwise headvoice returns bounded-closure guidance.

## Main Contract Workflow

1. Main reads `brain/_state/body/headvoice/main_contract_latest.md` (or `.json`) each cycle.
2. Optional: if `headvoiceMainPromptLoaderPath` is configured, consume the auto-written loader snapshot once per new headvoice artifact (`consumed.json` dedupe guard).
3. Main decides: `accept` / `reject` / `defer`.
4. If further debate is needed, main appends one bounded PLAN query via `headvoice_query_append.py` (`--requested-mode PLAN`).
5. Next headvoice cycle answers in outbox/latest, while authority remains with main.

## Distinct DREAMER Workflow (M3)

1. `headvoice_dreamer_tick.py` computes whether dispatch is needed (`query`/`unsolicited`/`noop`).
2. If dispatch exists, controller sends work to persistent isolated session label `dreamer-headvoice`.
3. DREAMER writes text handoff (`dreamer_text_latest.txt`) and runs `headvoice_dreamer_finalize.py`.
4. Finalizer appends `headvoice_reply_v1` or `headvoice_packet_v1` to `outbox.jsonl`, updates `latest.json`, and updates `dreamer_bridge_meta.json`.
5. Main consumes mailbox artifacts with unchanged authority model (`accept/reject/defer`).

## Verification Commands

Compile:

```powershell
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_tick.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_query_append.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_selftest.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_dreamer_tick.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_dreamer_finalize.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_conversation_clean_rebuild.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py"
```

Manual tick:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_tick.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --profile fastlane
```

Deterministic/local test tick (override state root):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_tick.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --profile fastlane --state-root "C:\temp\synthetic-openclaw-state"
```

Body dry-run with forced plan:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --plan-id internal_voice_tick --dry-run
```

Deterministic selftest suites:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_selftest.py" --workspace "C:\OpenClaw Brain FastLane\workspace"
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_execute_authority_selftest.py" --workspace "C:\OpenClaw Brain FastLane\workspace"
```

Distinct dreamer controller tick (manual):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_dreamer_tick.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --profile fastlane --idle-minutes 60 --cooldown-minutes 60
```

Distinct dreamer finalize (manual, after writing text file):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_dreamer_finalize.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --dispatch-path "C:\OpenClaw Brain FastLane\workspace\brain\_state\body\headvoice\dreamer_dispatch_latest.json" --text-file "C:\OpenClaw Brain FastLane\workspace\brain\_state\body\headvoice\dreamer_text_latest.txt"
```

Rebuild clean transcript from historical inbox/outbox (one-shot backfill/repair):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_conversation_clean_rebuild.py" --workspace "C:\OpenClaw Brain FastLane\workspace"
```

Expected evidence:
- `headvoice.context-latest.json` updated (built-in mode)
- `run.summary` includes `headvoice=<mode>` in built-in path
- `run.result.headvoice` block present with paths and reason in built-in path
- `internal_voice_thread.jsonl` receives normalized inbound/outbound thread events
- `conversation_clean.jsonl` + `conversation_clean.md` append clean conversation text for each query/response and each idle proposal
- `policy_audit.jsonl` records `execute_request_clamped` when EXECUTE-mode is requested in internal voice lane
- headvoice packet/reply payloads include `mode_indicator` (`requestedMode`, `effectiveMode`, `nextMode=PLAN`, auto-return contract)
- `brain/_state/body/mutation-authority-audit.jsonl` records allow/deny events for `adopt_mutation` execute authority checks
- when `headvoiceMainPromptLoaderPath` is configured: `run.result.headvoice.autoMainConsumption` populated and `consumed.json` updated
- distinct mode emits to `outbox.jsonl`/`latest.json` and updates `dreamer_bridge_meta.json`/`dreamer_runlog.jsonl`
