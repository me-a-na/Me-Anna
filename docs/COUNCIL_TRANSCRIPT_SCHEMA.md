# Council Layer Neutral Transcript Contract (C1)

Last updated: 2026-02-27 (Europe/Bucharest)
Status: Draft for Post-v1 Expansion Slice C1

## Purpose

Define a neutral, bounded transcript envelope for `jarvis` <-> `me-anna` council exchanges without sharing runtime state.

This contract is documentation-only in C1. No transport/runtime changes are introduced in this slice.

## Safety Constraints (Non-Negotiable)

- Lane runtime state must remain isolated.
- Transcript payloads are advisory/decision context only.
- No raw DB, logs, process handles, or live scheduler state in payloads.
- Every message must be attributable (`lane_id`, `origin`, `correlation_id`).

## Envelope Schema (v1)

```json
{
  "schema_version": "1.0",
  "message_id": "uuid",
  "correlation_id": "uuid",
  "origin": {
    "lane_id": "me-anna|jarvis",
    "agent": "string",
    "session": "string"
  },
  "kind": "proposal|evidence|decision|ack|error",
  "topic": "string",
  "created_at": "ISO-8601",
  "integrity": {
    "algo": "sha256",
    "body_hash": "hex"
  },
  "body": {
    "summary": "string",
    "refs": [
      {
        "type": "path|report|commit|note",
        "value": "string"
      }
    ],
    "actions": ["string"],
    "constraints": ["string"]
  }
}
```

## Field Rules

- `schema_version`: required; current `1.0`.
- `message_id`: unique id for this message.
- `correlation_id`: shared across a council exchange thread.
- `origin.lane_id`: strictly `me-anna` or `jarvis`.
- `kind`: one of `proposal`, `evidence`, `decision`, `ack`, `error`.
- `created_at`: UTC timestamp preferred.
- `integrity.body_hash`: hash of canonicalized `body` JSON.
- `body.summary`: concise statement for humans.
- `body.refs`: pointers only (paths/reports/commits/notes), not embedded state dumps.

## Explicit Payload Denylist

The following are forbidden in any transcript payload body/refs:

- `brain/_state/**`
- `brain/_backups/**`
- `*.db`
- `*.jsonl`
- `*.log`
- `*_latest.json`
- raw process IDs/handles for active soak/gateway/server
- secrets/tokens/credentials
- machine-local config outside repo roots

If any denylisted material is detected, the message must be rejected as `kind=error` with reason `denylist_violation`.

## Example Messages

### 1) Proposal

```json
{
  "schema_version": "1.0",
  "message_id": "b3679ad4-0e7d-487f-9b2e-7f2e00e5f97d",
  "correlation_id": "1b0d9df4-f495-4f89-95a3-f0425d2f6359",
  "origin": {"lane_id": "me-anna", "agent": "main", "session": "fastlane-2026-02-27"},
  "kind": "proposal",
  "topic": "council/c2-transport-hook",
  "created_at": "2026-02-27T07:35:00Z",
  "integrity": {"algo": "sha256", "body_hash": "<hex>"},
  "body": {
    "summary": "Propose dry-run transport hook with denylist guard and audit IDs.",
    "refs": [{"type": "path", "value": "docs/POST_V1_EXPANSION_PLAN.md"}],
    "actions": ["draft transport skeleton", "add dry-run mode"],
    "constraints": ["no runtime-state transfer", "rollback-first"]
  }
}
```

### 2) Evidence

```json
{
  "schema_version": "1.0",
  "message_id": "a2fbc367-e495-4f65-90ac-399530569f74",
  "correlation_id": "1b0d9df4-f495-4f89-95a3-f0425d2f6359",
  "origin": {"lane_id": "jarvis", "agent": "main", "session": "control-2026-02-27"},
  "kind": "evidence",
  "topic": "council/c2-transport-hook",
  "created_at": "2026-02-27T07:42:00Z",
  "integrity": {"algo": "sha256", "body_hash": "<hex>"},
  "body": {
    "summary": "Dry-run rejected denylisted path as expected.",
    "refs": [
      {"type": "report", "value": "brain/_state/reports/council-c2-dryrun-2026-02-27.json"},
      {"type": "commit", "value": "<commit-sha>"}
    ],
    "actions": ["proceed to C3 drill"],
    "constraints": ["maintain lane isolation"]
  }
}
```

## Contract Validation Helper

Use the local checker to validate envelope structure + denylist guard:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\council_transcript_contract_check.py" "<path-to-transcript.json>"
```

Expected behavior:
- valid transcript => `PASS` (exit 0)
- denylist violation or schema mismatch => `FAIL` with explicit reason (exit 1)

## C1 Acceptance Checklist

- [x] Neutral envelope schema documented.
- [x] Explicit payload denylist documented.
- [x] At least two valid message examples included.
- [x] Lane-isolation guardrails restated.
- [x] Implemented transport/gating hooks (C2).
- [ ] Validation + rollback drill artifacts (C3).
