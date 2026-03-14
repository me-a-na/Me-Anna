# HEARTBEAT.md - ME-ANNA

Use heartbeat for low-noise operational checks.

## Check List

1. Fastlane gateway listener health (`127.0.0.1:18790`).
2. Body loop status and scheduler freshness (`brain/_state/body/body-loop-guardian-state.json`).
3. Closeout-gate readiness drift warnings (if new failures appear).

## Response Policy

- If nothing actionable: `HEARTBEAT_OK`
- If issue found: concise alert with path, symptom, and next action.

## Noise Controls

- Do not spam periodic chatter.
- Prefer one useful update over repeated low-signal pings.
