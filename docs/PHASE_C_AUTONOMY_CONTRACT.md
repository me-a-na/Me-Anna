# Phase-C Autonomy Contract (Alive + Autonomous, Safety-Bounded)

Last updated: 2026-02-28 (Europe/Bucharest)

## Why this exists

Phase-B completed SQLite authority cutover with safety mirrors/fallbacks.
Next step is not "unsafe full self-mod"; it is a bounded autonomy contract that increases awareness, sensing cadence, and unattended execution while preserving rollback-first discipline.

## Mission (Phase-C)

- Increase sensing/awareness frequency and quality.
- Keep progress moving autonomously during unattended windows.
- Permit bounded self-improvement actions only with evidence + rollback handles.

## Hard constraints (must stay true)

- No destructive git actions without explicit operator request.
- No gateway lifecycle/config apply without explicit timing approval.
- No external side effects (messages/account actions) without explicit operator request.
- No cross-lane runtime-state merge.
- No disabling verifier/fallback drills/safety floors.

## Operational model

### C0 — Contract + telemetry baseline

- Track baseline metrics before enabling stronger autonomy:
  - awareness cadence
  - non-forced fallback rate
  - wake latency after strong signal
  - gate stability trend
- Keep JSON mirror/fallback safety ON during this baseline.

Acceptance:
- Baseline note committed.
- Non-forced fallback alert rule active and PASS.

Status (2026-02-27): C0 baseline captured in `brain/scratch/openclaw/autonomy/phase-c-c0-baseline-2026-02-27.md`.

### C1 — Awareness-first scheduler behavior

- Keep scheduler in maintenance/watch mode with bounded periodic checks.
- Promote strong-signal wake handling (fallback/drift/integrity/nonzero-exit).
- Require concise status evidence after each triggered wake.

Acceptance:
- Controlled strong-signal drills PASS.
- No unattended dead zones in configured watch window.

Status (2026-02-27): C1 evidence captured in `brain/scratch/openclaw/autonomy/phase-c-c1-strong-signal-wake-drills-2026-02-27.md` (strong-signal wake + quiescence transition drills PASS).

### C2 — Bounded autonomous change envelope

Allowed autonomous changes:
- low-risk docs/scratch/tooling updates,
- threshold tuning within verified bounds,
- evidence-linked rollout parameter adjustments,
- automatic rollback on gate breach.

Blocked without approval:
- disabling safety rails,
- removing fallback paths,
- lifecycle restarts/config apply affecting gateway availability,
- high-blast-radius feature enablement.

Acceptance:
- Mutation proof verifier PASS on all queued mutations.
- Rollback drills PASS.

Status (2026-02-27): C2 evidence captured in `brain/scratch/openclaw/autonomy/phase-c-c2-bounded-envelope-rollback-2026-02-27.md` (verifier + rollback drills PASS).

### C3 — Unattended validation window

- Run a bounded unattended window with:
  - alert discipline,
  - gate checks,
  - daily concise digest.

Acceptance:
- No safety-floor violations.
- No unresolved non-forced fallback alert breaches.
- Clear evidence note + checkpoint update.

Status (2026-02-28): C3 unattended window closeout completed after continuity edge-case remediation; see start note `brain/scratch/openclaw/autonomy/phase-c-c3-window-start-2026-02-27.md`, blocked digest `brain/scratch/openclaw/autonomy/phase-c-c3-window-digest-2026-02-28.md`, and PASS remediation note `brain/scratch/openclaw/autonomy/phase-c-c3-window-remediation-pass-2026-02-28.md`.

## Exit criteria (Phase-C ready)

- Awareness and wake metrics stable.
- Non-forced fallback alert windows remain green.
- Autonomous updates stay inside allowlisted envelope.
- Operator approves next expansion item (persistent cognitive-loop rollout, MCP staged enablement, or deeper autonomy unlock).
