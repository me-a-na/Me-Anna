---
id: openclaw/council/c2-transport-dry-run-increment-2026-02-27
title: "Council layer C2 increment: dry-run transport hook + denylist rejection"
kind: Scratch
status: active
scope: project
tags: [openclaw, council-layer, c2, transport, validation]
created_at: 2026-02-27T08:26:00Z
updated_at: 2026-02-27T08:26:00Z
ttl_days: 14
promote_hint: false
confidence: 0.87
sources: [tasklist, docs, tool-output]
---

## Increment
Implemented bounded council transport helper:
- `brain/tools/council_transcript_bus.py`
- Enforces transcript contract via `validate_envelope(...)`.
- Enforces cross-lane guard (`origin.lane_id != --to-lane`).
- Dry-run only; emits audit report under `brain/_state/reports/`.
- On accept, writes envelope copy to `brain/scratch/council/transcripts/<lane>/`.

## Validation
- `python brain/tools/council_transcript_contract_check.py _tmp/council_valid.json` => PASS
- `python brain/tools/council_transcript_contract_check.py _tmp/council_invalid.json` => FAIL (expected denylist violation)
- `python brain/tools/council_transcript_bus.py --workspace ... --input _tmp/council_valid.json --to-lane jarvis` => ok=true
  - report: `brain/_state/reports/council-c2-transport-audit-2026-02-27_082521.json`
  - accepted copy: `brain/scratch/council/transcripts/jarvis/c2-valid-001.json`
- `python brain/tools/council_transcript_bus.py --workspace ... --input _tmp/council_invalid.json --to-lane jarvis` => ok=false (expected denylist rejection)
  - report: `brain/_state/reports/council-c2-transport-audit-2026-02-27_082526.json`
- `python brain/tools/sqlite_integrity_check.py --workspace ... --include-counts` => PASS (`integrityCheck=ok`, `journalMode=wal`)

## Next Action
Advance C2 by adding a deterministic roundtrip harness (proposal -> ack simulation between lane envelopes) and then move into C3 controlled exchange + rollback drill artifacts.
