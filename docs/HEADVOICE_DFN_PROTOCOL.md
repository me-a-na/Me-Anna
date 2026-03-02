# Headvoice DFN Protocol (M2, Hard Preflight + Suspend/Resume)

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
5. **Hard preflight (M2):** Before restricted actions, main must hold a fresh preflight token issued by headvoice.

Restricted action tags (M2 allowlist):
- `brain_body_access`
- `future_plan_mutation`
- `scheduler_mutation`

## Runtime Integration

`internal_voice_tick` runs `brain/tools/headvoice_mailbox_tick.py` every cycle.

- Headvoice tick reads telemetry context from `context-latest.json`.
- It emits unsolicited packets only when user-idle threshold is met and cooldown allows.
- It replies immediately to pending inbox items, in priority order:
  1) `headvoice_interrupt_v1`
  2) `headvoice_task_complete_v1`
  3) `headvoice_preflight_v1`
  4) `headvoice_query_v1`
- Inbox/outbox rows are schema-validated; invalid rows trigger a bounded `headvoice_diagnostic_v1` outbox event and tick status `FAIL`.
- Failures degrade parent plan status to WARN (adds `headvoice_tick_failed` signal).

Rate-limit autopause behavior:
- `internal_voice_tick` is allowlisted for API-budget pause (it still runs during pause windows).

## State Files

Under `brain/_state/body/headvoice/`:

Mailbox:
- `inbox.jsonl` — main -> headvoice messages
- `outbox.jsonl` — headvoice -> main packets/replies
- `latest.json` — latest emitted outbox payload
- `meta.json` — cooldown, dedupe hash, answered/processed ids, schema diagnostic dedupe fingerprint
- `debate_token.json` — optional extension token for deeper roundtrips
- `runlog.jsonl` — execution ledger for each tick
- `context-latest.json` — telemetry context written by scheduler
- `main_contract_latest.json` / `main_contract_latest.md` — bounded decision contract snapshot for main
- `consumed.json` — auto-main-consumption cursor (`last_consumed_id`)

M2 thinking/interrupt:
- `thinking_state.json` — latest active/paused headvoice thread snapshot
- `suspended_threads.jsonl` — append-only snapshots of paused/cancelled threads
- `resume_queue.jsonl` — bounded queue of pending resume reminders

M2 preflight:
- `preflight_tokens.json` — short-lived preflight permits minted by headvoice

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

### 4) Preflight request (`headvoice_preflight_v1`) written by main

```json
{
  "kind": "headvoice_preflight_v1",
  "id": "hp_...",
  "created_at": "2026-03-02T02:10:00Z",
  "action_tags": ["brain_body_access"],
  "summary": "Read brain state to plan next patch",
  "urgency": "normal",
  "ttl_seconds": 900,
  "max_uses": 1,
  "task_id": "task_123"
}
```

### 5) Preflight response (`headvoice_preflight_v1`) emitted by headvoice

```json
{
  "kind": "headvoice_preflight_v1",
  "id": "hp_...",
  "created_at": "2026-03-02T02:10:10Z",
  "reply_to": "hp_...",
  "decision": "grant",
  "permit_token": "hvp_...",
  "expires_at": "2026-03-02T02:25:10Z",
  "allowed_tags": ["brain_body_access"],
  "action_summary": "Read brain state to plan next patch",
  "notes": ["Grant: attach this token to the next restricted action, then consume it."],
  "confidence": 0.74
}
```

### 6) Interrupt request (`headvoice_interrupt_v1`) written by main

```json
{
  "kind": "headvoice_interrupt_v1",
  "id": "hi_...",
  "created_at": "2026-03-02T02:12:00Z",
  "urgent_task_id": "task_now_456",
  "resume_after_task_id": "task_now_456",
  "interrupt_kind": "pause",
  "reason": "Operator sent a new urgent message"
}
```

### 7) Interrupt ack (`headvoice_interrupt_v1`) emitted by headvoice

```json
{
  "kind": "headvoice_interrupt_v1",
  "id": "hi_...",
  "created_at": "2026-03-02T02:12:05Z",
  "reply_to": "hi_...",
  "status": "paused",
  "thread_id": "hv_...",
  "resume_after_task_id": "task_now_456",
  "note": "Suspended active thread (paused). Resume queued for task_id=task_now_456.",
  "confidence": 0.78
}
```

### 8) Task completion (`headvoice_task_complete_v1`) written by main

```json
{
  "kind": "headvoice_task_complete_v1",
  "id": "htc_...",
  "created_at": "2026-03-02T02:20:00Z",
  "task_id": "task_now_456",
  "status": "done"
}
```

### 9) Resume note (`headvoice_resume_note_v1`) emitted by headvoice

```json
{
  "kind": "headvoice_resume_note_v1",
  "id": "rn_...",
  "created_at": "2026-03-02T02:20:05Z",
  "resume_after_task_id": "task_now_456",
  "thread_id": "hv_...",
  "status": "ready_to_resume",
  "resume_note": "Topic: self-improvement-while-idle | Last emitted: headvoice_packet_v1 hv_...",
  "confidence": 0.72
}
```

### 10) Diagnostic (`headvoice_diagnostic_v1`)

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

## Preflight Enforcement (M2)

Headvoice mints preflight permits into:
- `brain/_state/body/headvoice/preflight_tokens.json`

Main (or a hard tool gate) should validate + consume the permit before restricted actions.

Helper:
- `brain/tools/headvoice_preflight_consume.py`

Example (consume token for brain_body_access):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_preflight_consume.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --token "hvp_..." --require-tags brain_body_access --consume
```

## Interrupt / Resume Flow (M2)

1) Headvoice is thinking and has `thinking_state.json` status `active`.
2) Main receives urgent now-task.
3) Main writes `headvoice_interrupt_v1` (pause) with `urgent_task_id`.
4) Headvoice snapshots state to `suspended_threads.jsonl`, queues reminder in `resume_queue.jsonl`, and emits an interrupt ack.
5) When main completes urgent task, it writes `headvoice_task_complete_v1`.
6) Headvoice emits `headvoice_resume_note_v1` and restores thinking_state.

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

Tokenized debate extension:
- If query asks for more than default roundtrip budget, a valid `debate_token.json` (`enabled`, not expired, `budget_remaining>0`) is required.
- Otherwise headvoice returns bounded-closure guidance.

## Verification Commands

Compile:

```powershell
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_tick.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_selftest.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_query_append.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_preflight_consume.py"
python -m py_compile "C:\OpenClaw Brain FastLane\workspace\brain\tools\body_v1_tick_once.py"
```

Deterministic selftest harness:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_selftest.py" --workspace "C:\OpenClaw Brain FastLane\workspace"
```

CI runner executes similar checks in `.github/workflows/headvoice-mailbox-ci.yml`.

Manual inbox append helper:

```powershell
# Query
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_query_append.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --kind query --question "Challenge proposal #1" --max-roundtrip-remaining 2

# Preflight
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_query_append.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --kind preflight --summary "Read brain state" --action-tags brain_body_access

# Interrupt
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_query_append.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --kind interrupt --urgent-task-id task_now_456 --interrupt-kind pause --reason "urgent"

# Task complete
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_query_append.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --kind task_complete --task-id task_now_456
```

Manual tick:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_mailbox_tick.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --profile fastlane
```
