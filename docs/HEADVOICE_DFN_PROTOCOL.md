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
- Inbox/outbox rows are schema-validated; invalid rows trigger a bounded `headvoice_diagnostic_v1` outbox event and tick status `FAIL`.
- Failures degrade parent plan status to WARN (adds `headvoice_tick_failed` signal).

Rate-limit autopause behavior:
- `internal_voice_tick` is now allowlisted for API-budget pause (it still runs during pause windows).

## State Files

Under `brain/_state/body/headvoice/`:

- `inbox.jsonl` — main -> headvoice queries (`headvoice_query_v1`)
- `outbox.jsonl` — headvoice -> main packets/replies
- `latest.json` — latest emitted packet/reply
- `meta.json` — cooldown, dedupe hash, answered query ids, schema diagnostic dedupe fingerprint
- `debate_token.json` — optional extension token for deeper roundtrips
- `runlog.jsonl` — execution ledger for each tick
- `context-latest.json` — telemetry context written by scheduler
- `main_contract_latest.json` / `main_contract_latest.md` — latest bounded decision contract snapshot for main
- `consumed.json` — auto-main-consumption cursor (`last_consumed_id`)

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

### 4) Diagnostic (`headvoice_diagnostic_v1`)

```json
{
  "kind": "headvoice_diagnostic_v1",
  "id": "hd_...",
  "created_at": "2026-03-02T02:01:00Z",
  "source": "headvoice_mailbox_tick",
  "error_code": "schema_invalid_inbox_object",
  "detail": "schema_missing_question",
  "related_direction": "inbox",
  "related_kind": "headvoice_query_v1",
  "status": "fail"
}
```

Diagnostics are deduped by fingerprint so malformed recurring rows do not flood outbox.

## Budgeting

Plan payload knobs (`internal_voice_tick`):

- `headvoiceEnabled` (bool, default `true`)
- `headvoiceIdleMinutes` (default `60`)
- `headvoiceCooldownMinutes` (default `60`)
- `headvoiceRoundtripBudget` (default `2`)
- `headvoiceTokenBudgetMax` (default `6`)
- `headvoiceTimeoutSeconds` (default `25`)
- `headvoiceMainPromptLoaderPath` (default empty; when set, writes bounded loader snapshot and advances `consumed.json`)
- `profile` (default `fastlane`)

Tokenized extension:
- If query asks for more than default roundtrip budget, a valid `debate_token.json` (`enabled`, not expired, `budget_remaining>0`) is required.
- Otherwise headvoice returns bounded-closure guidance.

## Verification Commands

Compile:

```powershell
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_tick.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_selftest.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py"
```

Deterministic selftest harness:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_selftest.py" --workspace "C:\OpenClaw Brain FastLane\workspace"
```

CI runner executes the same checks in `.github/workflows/headvoice-mailbox-ci.yml`.

Manual query append helper:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_query_append.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --question "Challenge proposal #1" --max-roundtrip-remaining 2
```

Manual tick:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_tick.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --profile fastlane
```

Body dry-run with forced plan:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --plan-id internal_voice_tick --dry-run
```

Expected evidence:
- `headvoice.context-latest.json` updated
- `run.summary` includes `headvoice=<mode>`
- `run.result.headvoice` block present with paths and reason
- schema failures produce `headvoice_diagnostic_v1` with bounded dedupe
