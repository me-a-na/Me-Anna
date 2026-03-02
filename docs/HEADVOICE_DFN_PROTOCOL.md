# Headvoice DFN Protocol (M1, Advisory-Only)

Last updated: 2026-03-02 (Europe/Bucharest)

## Purpose

Define a bounded mailbox protocol between:
- **Main executor** (authoritative; can act)
- **Headvoice advisor** (read-only; can only suggest)

This gives persistent inner-monologue style exploration without granting autonomous side effects.

## Safety Contract

1. Headvoice is **advisory only**.
2. Headvoice cannot execute tools, run plans, or mutate policy/config directly.
3. Main remains final arbiter (`accept` / `reject` / `defer`).
4. Default debate budget is short and bounded; deeper debate requires explicit token.

## Runtime Integration

`internal_voice_tick` now runs `brain/tools/headvoice_mailbox_tick.py` every cycle.

- Headvoice tick reads telemetry context from `context-latest.json`.
- It emits unsolicited packets only when user-idle threshold is met and cooldown allows.
- It replies immediately to pending `headvoice_query_v1` inbox entries.
- It suppresses noisy auto-memory/system preview lines from packet user-context anchoring.
- Optional auto-consumption hook: when `headvoiceMainPromptLoaderPath` is explicitly configured, tick writes a prompt-loader snapshot and updates `consumed.json` with the last consumed artifact id.
- Failures degrade parent plan status to WARN (adds `headvoice_tick_failed` signal).

Rate-limit autopause behavior:
- `internal_voice_tick` is now allowlisted for API-budget pause (it still runs during pause windows).

## State Files

Under `brain/_state/body/headvoice/`:

- `inbox.jsonl` — main -> headvoice queries (`headvoice_query_v1`)
- `outbox.jsonl` — headvoice -> main packets/replies
- `latest.json` — latest emitted packet/reply
- `meta.json` — cooldown, dedupe hash, answered query ids
- `consumed.json` — last artifact id consumed by optional prompt-loader hook
- `debate_token.json` — optional extension token for deeper roundtrips
- `runlog.jsonl` — execution ledger for each tick
- `context-latest.json` — telemetry context written by scheduler
- `main_contract_latest.json` — machine-readable handoff contract for main
- `main_contract_latest.md` — concise human handoff contract for main

Additional shared file:
- `brain/_state/body/last_user_activity.json`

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
  "max_roundtrip_budget": 2
}
```

### 2) Query (`headvoice_query_v1`) written by main

```json
{
  "kind": "headvoice_query_v1",
  "id": "hq_...",
  "created_at": "2026-03-02T02:00:00Z",
  "question": "Challenge proposal #1 from the packet.",
  "max_roundtrip_remaining": 2
}
```

Helper command (recommended):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_query_append.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --question "Challenge proposal #1 from latest packet" --max-roundtrip-remaining 2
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
  "confidence": 0.69
}
```

## Budgeting

Plan payload knobs (`internal_voice_tick`):

- `headvoiceEnabled` (bool, default `true`)
- `headvoiceIdleMinutes` (default `60`)
- `headvoiceCooldownMinutes` (default `60`)
- `headvoiceRoundtripBudget` (default `2`)
- `headvoiceTokenBudgetMax` (default `6`)
- `headvoiceTimeoutSeconds` (default `25`)
- `headvoiceStateRoot` (optional; test override for synthetic session-state roots)
- `headvoiceMainPromptLoaderPath` (optional; explicit file path for automatic main-consumption snapshot writeback)
- `profile` (default `fastlane`)

Tokenized extension:
- If query asks for more than default roundtrip budget, a valid `debate_token.json` (`enabled`, not expired, `budget_remaining>0`) is required.
- Otherwise headvoice returns bounded-closure guidance.

## Main Contract Workflow

1. Main reads `brain/_state/body/headvoice/main_contract_latest.md` (or `.json`) each cycle.
2. Optional: if `headvoiceMainPromptLoaderPath` is configured, consume the auto-written loader snapshot once per new headvoice artifact (`consumed.json` dedupe guard).
3. Main decides: `accept` / `reject` / `defer`.
4. If further debate is needed, main appends one bounded query via `headvoice_query_append.py`.
5. Next `internal_voice_tick` answers in outbox/latest, while authority remains with main.

## Verification Commands

Compile:

```powershell
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_tick.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_query_append.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_selftest.py"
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

Deterministic selftest suite:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_selftest.py" --workspace "C:\OpenClaw Brain FastLane\workspace"
```

Expected evidence:
- `headvoice.context-latest.json` updated
- `run.summary` includes `headvoice=<mode>`
- `run.result.headvoice` block present with paths and reason
- when `headvoiceMainPromptLoaderPath` is configured: `run.result.headvoice.autoMainConsumption` populated and `consumed.json` updated
