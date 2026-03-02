# Persistent Cognitive Loop Plan (Inner-Monologue Emulation, Safety-Bounded)

Last updated: 2026-03-02 (Europe/Bucharest)

## Why this is next

Operator set this as the next main step: evolve toward one coherent entity with persistent drive, feedback, and push-to-better behavior.

This plan does **not** claim human consciousness. It implements a durable, continuous cognitive process that *behaves* like an inner monologue loop while staying auditable and safe.

## Objective

Create a persistent cognitive loop that continuously:
- tracks intent pressure and unfinished loops,
- generates and refines hypotheses ("what if / maybe" style),
- evaluates outcomes against predictions,
- updates priorities,
- proposes next bounded actions.

## Non-goals

- No claims of subjective consciousness.
- No unrestricted autonomous self-modification.
- No gateway lifecycle/config/external side effects without explicit operator approval.

## Design Principles

1. **Continuity over theatrics**: persistent state + recurring cognition cycles.
2. **Evidence over vibes**: every update tied to concrete artifacts/metrics.
3. **One-entity behavior**: unified drive model, not disconnected cron silos.
4. **Safe autonomy envelope**: read/plan/journal default; bounded action only.
5. **Live visibility**: operator can inspect stream and latest cognitive state at any time.

## Architecture

### 1) Cognitive State Core (durable machine state)

Primary files (under `brain/_state/body/`):
- `cognitive-core.json` — current drives, pressures, confidence, risk budget.
- `cognitive-open-loops.json` — unresolved objectives/questions/blocked chains.
- `cognitive-feedback.jsonl` — predicted-vs-observed deltas.
- `cognitive-stream.jsonl` — timestamped thought-style entries.
- `cognitive-latest.md` — human-readable latest snapshot.

### 2) Cognitive Cycles (scheduler plans)

- `inner_stream_tick` (every 3-5 min):
  - ingest latest signals,
  - emit one compact thought entry,
  - update drive pressure and next micro-intent.

- `reflection_tick` (every 30-60 min):
  - cluster thought entries,
  - detect recurring failure motifs,
  - rebalance priorities.

- `integration_tick` (every 6-12h):
  - consolidate lessons,
  - refresh durable plan ranking,
  - trim noise.

### 3) Drive Model (explicit scores)

Each cycle updates bounded [0-100] scores:
- `goalPressure` (distance from operator-stated objective)
- `stabilityPressure` (continuity/fallback health)
- `uncertaintyPressure` (unknown/high-variance regions)
- `debtPressure` (unresolved blockers/technical debt)
- `trustPressure` (operator-visible reliability gaps)

Selection score for next candidate action:

`priority = impact * pressure * confidence * safetyFactor`

Where `safetyFactor` gates risky classes to zero unless explicitly allowed.

### 4) Feedback Contract (the push-to-better loop)

For each action/intended probe:
- predicted outcome (before)
- observed outcome (after)
- delta category: improve / neutral / regress
- confidence update
- next decision: reinforce / hold / rollback

No silent adaptation: all updates append to `cognitive-feedback.jsonl`.

## Safety Envelope

Always enforced:
- rollback-first
- verifier-required for mutation
- no safety-floor lowering
- no cross-lane runtime merge
- no lifecycle/external effects without explicit operator go

If uncertain, downgrade to plan-only + report.

## Operator Visibility Contract

- `brain/_state/body/cognitive-latest.md` always fresh (single-page status)
- `brain/_state/body/cognitive-stream.jsonl` append-only thought trail
- optional delta-only proactive pings (state-change only, no spam)

## Rollout Stages

### Stage D0 — Schema + Shadow Wiring
- Add files/state model and no-op writer cycle.
- No behavior influence, journaling only.

Current status (2026-02-28):
- Implemented `brain/tools/cognitive_d0_tick.py`.
- Active files: `brain/_state/body/cognitive-core.json`, `cognitive-open-loops.json`, `cognitive-feedback.jsonl`, `cognitive-stream.jsonl`, `cognitive-latest.md`.
- Scheduled shadow tick: cron `9e0cece1-bffe-420b-b209-dfd795e9750e` (every 5 min, delivery none).

Acceptance:
- Stream and latest snapshot files rotate correctly.
- No impact on existing continuity/hardening gates.

### Stage D1 — Passive Thought Stream
- Enable real thought entries from existing telemetry.
- Still no planning influence.

Current status (2026-02-28):
- Enabled D1 mode in `brain/tools/cognitive_d0_tick.py` (`--stage D1`) with passive telemetry snapshot fields (`nonForcedFallbackCount`, `rollbackCount`, `negativeEventRuns`, dominant reason).
- Scheduled runner updated: cron `9e0cece1-bffe-420b-b209-dfd795e9750e` (`cognitive-d1-passive-stream-tick`).
- Safety unchanged: `mutationAllowance=none`.

Acceptance:
- Thought entries coherent and non-repetitive.
- Noise budget respected.

### Stage D2 — Advisory Priority Re-ranker
- Cognitive loop proposes ranked next actions.
- Existing executor remains authoritative.

Current status (2026-03-02 closeout):
- Landed benign-vs-non-benign negative-event split in `cognitive_d0_tick.py` telemetry.
- Reweighted D2 quality scoring in `cognitive_d2_compare_tick.py` to prioritize non-forced fallback, rollback, and non-benign negatives.
- Fresh bounded compare window completed at `24/24` with `deltaStatus=NEUTRAL` and `qualityDelta=0`.
- Compare-window cron (`eb17d2bf-290d-4ddb-8e31-a5a39726e419`) paused after bounded-window completion.

Acceptance:
- Proposal quality improves blocker-to-resolution latency.
- No safety regressions.

### Stage M1 — Headvoice Mailbox (Advisory-Only Inner Debate)
- Add a mailbox protocol between main executor and a read-only headvoice lane.
- Unsolicited packets trigger only on idle + cooldown rules.
- Solicited reply path supports bounded roundtrip debate with optional tokenized extension.

Current status (2026-03-02):
- Implemented `brain/tools/headvoice_mailbox_tick.py`.
- Integrated into `internal_voice_tick` in `brain/tools/body_v1_tick_once.py`.
- Added state artifacts under `brain/_state/body/headvoice/*`, including `main_contract_latest.{json,md}`, plus last-user activity tracking (`brain/_state/body/last_user_activity.json`).
- Added query helper: `brain/tools/headvoice_query_append.py`.
- Added protocol doc: `docs/HEADVOICE_DFN_PROTOCOL.md`.
- Added deterministic selftest harness: `brain/tools/headvoice_mailbox_selftest.py` (idle/cooldown/query/token paths + optional auto-main-consumption hook dedupe).
- Added optional auto-main-consumption hook (`headvoiceMainPromptLoaderPath`) that writes prompt-loader snapshots and updates `consumed.json` once per new artifact.
- API-budget pause allowlist now keeps `internal_voice_tick` active during pause windows.

Acceptance:
- Unsolicited packets appear only when idle threshold and cooldown both pass.
- Pending inbox query receives deterministic bounded reply.
- Headvoice remains read-only (no side-effect execution path).

### Stage M3 — Distinct DREAMER Context Bridge (Advisory)
- Upgrade from single built-in advisory generator to two distinct reasoning contexts (main + persistent isolated dreamer lane).
- Keep shared space/time via the same headvoice mailbox state files.
- Preserve single-authority execution contract.

Current status (2026-03-03):
- Added dispatch detector: `brain/tools/headvoice_dreamer_tick.py`.
- Added finalizer bridge writer: `brain/tools/headvoice_dreamer_finalize.py`.
- Added persistent isolated session label: `dreamer-headvoice`.
- Added controller cron for dispatch -> dreamer -> mailbox finalize loop.
- Enabled `brain/_state/body/headvoice/distinct_mode.json` (`{"enabled": true}`) to avoid double-generation with built-in path.
- Updated protocol doc: `docs/HEADVOICE_DFN_PROTOCOL.md`.

Acceptance:
- Dispatches produce artifacts only through persistent isolated dreamer lane.
- Artifacts still land in standard mailbox (`outbox.jsonl`, `latest.json`) for unchanged main consumption.
- Main remains authoritative (`accept/reject/defer`).

### Stage D3 — Bounded Micro-Action Autonomy
- Allow one bounded low-risk action per cycle when confidence high.

Current status (2026-03-02 closeout):
- Added D3 micro-action gate in `internal_voice_tick`:
  - computes confidence from fallback/mismatch/critical/headvoice signals,
  - checks integrity-check staleness,
  - schedules one bounded `integrity_check` refresh (`recurrence=once`) when eligible.
- Normalized runtime snapshot fallback classification so benign mirror-parity fallbacks do not inflate non-forced/gate-breach counters.
- Captured live applied-action evidence (`d3Requested=true`, `d3Executed=true`, `d3Applied=true`) in controlled validation run.
- Captured rollback proof for scheduler-shape mutation class (temporary mutation + restore via `body_v1_seed_plans.py` + explicit shape restore).

Acceptance:
- measurable improvement in recurrence/latency metrics.
- rollback path proven for each mutation class.

### Stage D4 — Adaptive Cadence + Long-Horizon Closure
- Cadence adapts to pressure and open-loop debt.
- Multi-cycle objective closure tracking.

Current status (2026-03-02 closeout):
- Bounded adaptive cadence is active in `internal_voice_tick` (stabilize/monitor/green profiles with guardrails).
- Cadence drift telemetry is persisted per run (`cadenceFloor/actual/drift/dueLateness` + breach signal).
- Long-horizon stability evidence refreshed with strict validation pack PASS and stabilized runtime fallback metrics (`nonForcedFallbackCount=0` over tail window after benign-fallback normalization).

Acceptance:
- sustained gate stability + fewer repeated failures.

## Metrics (must trend better)

- fallback recurrence rate
- blocker closure latency
- unresolved open-loop age p95
- repeated error signature frequency
- operator-visible progress freshness

## Validation Pack

- `python -m py_compile` on touched tools
- `python brain/tools/continuity_stage_gate_report.py --workspace "C:\OpenClaw Brain FastLane\workspace" --stage active --min-runs 40 --nonforced-fallback-window-runs 120 --max-nonforced-fallback 2`
- `python brain/tools/body_v1_hardening_report.py --workspace "C:\OpenClaw Brain FastLane\workspace"`
- `python brain/tools/sqlite_integrity_check.py --workspace "C:\OpenClaw Brain FastLane\workspace" --include-counts`

## Stop Conditions

Stop and mark BLOCKED if:
- continuity gate fails twice with no deterministic fix,
- any safety invariant breach appears,
- cognitive stream causes noise loops without measurable value,
- mutation attempts occur outside allowlist/proof envelope.

## Immediate Execution Backlog (ordered)

1. Validate live operator workflow around file-based main contract (`main_contract_latest.{json,md}` + `headvoice_query_append.py`) and tune message shape if needed.
2. Validate live operator selection of `headvoiceMainPromptLoaderPath` and tune snapshot shape for the chosen interactive prompt loader.
3. Run D2 remediation pass for advisory quality regression, then execute a fresh bounded comparison window vs baseline.
4. Decide promotion path (merge/cherry-pick) from experiment branch into `me-anna` after evidence review.
5. Keep continuity/hardening/integrity validation pack green through the rollout window.
