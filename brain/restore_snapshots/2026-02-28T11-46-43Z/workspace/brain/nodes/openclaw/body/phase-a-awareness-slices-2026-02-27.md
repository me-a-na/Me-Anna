# Phase A Awareness Slice Backlog (post-closeout)

## Completed in this slice
- Established explicit, implementation-ordered Phase A backlog for awareness latency and sensing cadence improvements.
- Locked next execution order to minimize risk while preserving verifier/rollback guarantees.

## Ordered slices
1. **Latency telemetry at source**
   - Add per-cycle timestamps for: wake, scheduler select, tool completion, persist, and next wake scheduling.
   - Emit compact deltas into existing body report artifacts.
2. **Cadence floor guard**
   - Add bounded minimum cadence checks for `internal_voice_tick` and `heartbeat_check` to detect drift early.
3. **Coverage counters**
   - Track sensor/event coverage counts per rolling window (signals observed vs expected).
4. **Adaptive but bounded wake tuning**
   - Allow cadence tightening under low load, with hard floor/ceiling and verifier-protected envelopes.

## Safety constraints (unchanged)
- No bypass of proof-carrying verifier.
- No rollback weakening.
- No unbounded recurrence/cadence mutation.

## Next planned slice
- Implement slice #1 (latency telemetry at source) in body tooling and surface it in hardening report output.
