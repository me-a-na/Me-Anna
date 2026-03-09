# Headvoice Main Contract Snapshot

Generated: 2026-03-02T22:53:30Z
Run mode: noop
Run reason: not_idle(19<60)

## Latest headvoice artifact
- kind: `headvoice_reply_v1`
- id: `hr_20260302T225116Z_34890c`
- created_at: `2026-03-02T22:51:16Z`

## Recommendation
Proceed with one bounded next question or close with accept/reject/defer.

## Main decision contract
- Main is final arbiter: accept / reject / defer.
- For follow-up debate, append one bounded query:
  `python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_query_append.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --question "<question>" --max-roundtrip-remaining 2`
