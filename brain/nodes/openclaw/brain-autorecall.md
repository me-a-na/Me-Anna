---
id: openclaw/brain-autorecall
title: OpenClaw Brain Auto-Recall
kind: Decision
status: active
scope: general
tags: [openclaw, brain, memory, autorecall]
updated_at: 2026-02-20T13:56:00Z
confidence: 0.8
sources: [user]
---

# OpenClaw Brain Auto-Recall

OpenClaw brain behavior (current implementation):

- Auto-recall on every run (plugin `before_agent_start`), selective + budgeted.
- Structured memory tree:
  - `brain/nodes/**` = durable long-term nodes
  - `brain/scratch/**` = short-term scratch (TTL)
  - `brain/archive/**` + `brain/_state/**` are plugin-managed (not indexed)
- Scratch -> nodes promotion:
  - promote after reinforcement (default 2 recall hits)
  - promote immediately when `promote_hint: true`
  - promoted scratch is archived and suppressed from recall
- Auto-capture:
  - plugin can auto-create scratch capture nodes under `brain/scratch/capture/**` when a prompt looks durable
  - default: 1 capture per run, TTL 14 days, secret-aware filters
- Compaction integration:
  - compaction memory flush is enabled and instructed to write scratch with `promote_hint: true`
- Recall quality on Windows:
  - current runtime path merges vector + lexical index + graph expansion; sqlite shadowing is best-effort and non-blocking when `sqlite3` is unavailable.
- Guardrails:
  - block git commands by default
  - block direct writes/patches to `brain/nodes/**` (durable writes are plugin-managed)
- Tier-1 learning loop:
  - every tool outcome is classified into an error signature and logged to `brain/_state/error-events.jsonl`
  - rolling signature state lives in `brain/_state/error-signatures.json` with escalation levels: observe -> suggest -> preflight -> enforce
  - durable policy state includes confidence + promotion/demotion/hold windows and transition journaling to `brain/_state/error-policy-transitions.jsonl`
  - capture path uses `before_tool_call` guardrails plus `tool_result_persist` ingestion so local runs still learn when `after_tool_call` is missing
  - run logs include capture-source breakdown, intent-correlation misses (`unmatchedResults`), persisted-result failure coverage (`persistedFailures` vs persisted failure events), transition rate, demotion lag, and flap rate for reliability tuning
  - high-level policies are auto-injected each run as `Operational Policies (auto)` to reduce repeated mistakes
- Phase-7 map/reduce ingestion:
  - map stage ingests bounded deltas from `brain/_state/runs/*.jsonl`, `brain/_state/error-events.jsonl`, and `brain/scratch/lessons/**` into `brain/_state/episodes-map.jsonl` with cursors in `brain/_state/ingest-cursors.json`
  - reduce stage compacts mapped episodes into deduped lesson candidates in `brain/_state/episodes-reduce.jsonl`
  - durable promotion writes high-confidence lessons to `brain/nodes/openclaw/lessons/**` and fingerprints to `brain/_state/lesson-fingerprints.json`
  - ingestion is backpressure-safe via per-run map/reduce/promote caps and backlog metrics in run logs
- Phase-8 adaptive policy control:
  - tuner state is persisted in `brain/_state/policy-tuner.json` with a rollout sequence: `shadow -> canary (20%) -> active`
  - run-level canary assignment is deterministic by session seed; control/canary use different threshold sets without changing architecture
  - rollback triggers compare canary vs control deltas (negative-events rate, unmatched-result rate, flap-rate) and force a cooldown back to shadow when regression spikes
  - deterministic credit contract now tracks per-run success vs inhibitory pressure (failure/blocked/unmatched/flap/transition penalties) and is logged for both run-level and window-level analysis
  - shadow/control windows retain success+inhibitory credit totals so stage promotion decisions can include net-credit evidence, not just error-rate deltas
  - canary rollback guard includes net-credit regression (`controlNetCredit - canaryNetCredit`) in addition to error/unmatched/flap deltas
  - run logs emit tuner decision, stage transitions, applied thresholds, rollback flags, credit contract snapshots, and KPIs: recurrence rate, prevented-repeat ratio, intervention precision, token-savings estimate
- Tier-2 continuity (session identity + rolling context):
  - session keys are normalized into canonical continuity buckets (including stable anon buckets when runtime session keys are missing)
  - rolling continuity state is persisted in `brain/_state/session-continuity.json` with recent prompt previews, touched paths, injected recall paths, and signature hints
  - continuity context selection is freshness-weighted (recency + frequency half-life) to keep stale noise from dominating injections
  - continuity state now tracks operational episode refs/IDs and policy transition refs/IDs to link Phase-7/8 artifacts back into resume context
  - pre-run memory injection includes a compact `Session Continuity (auto)` section, and stale session buckets are TTL-pruned
- Tier-3 foundation (Hebbian co-access graph):
  - tool path access sequences are captured per session (read/edit/write/memory search/get + injected recall hits)
  - co-accessed files within a sliding window reinforce bidirectional synapses in `brain/_state/hebbian-graph.json`
  - synapses and node strength use exponential decay (half-life), with hub suppression and myelination-style reinforcement from repeated use
  - multi-hop associative expansion (`graph:hebbian`) is merged into recall ranking with configurable boost/window/hops/node caps
  - structural code graph now persists in `brain/_state/structural-graph.json` and learns import-driven edges from recently accessed source files
  - parser path prefers tree-sitter when language parsers are present, and falls back to deterministic regex extraction when unavailable
  - structural recall expansion uses a Personalized-PageRank/HITS-style blend (`graph:structure`) with decay, fan-out suppression, and configurable boost/hops/node caps
  - structural edges now maintain two decay bands (`shortWeight`, `longWeight`) with blended effective recall weight at read time
  - hub suppression is applied at seed scoring and ranking (with explicit-match exceptions), and run logs emit hub-dominance metrics (`hubTopKRatio`, `hubTop3Hits`, `hubPenaltyAppliedAvg`)
  - run logs now include structural diagnostics (`seed/candidate/hop/drop/zeroReason`) to explain zero-recall cases quickly
- SQLite convergence (shadow phase):
  - JSON remains source-of-truth (`structural-graph.json`, `session-continuity.json`), while shadow parity state is tracked in `brain/_state/sqlite-shadow-parity.json`
  - on each state write, plugin attempts dual-write to `brain/_state/brain.db` (schema for structural nodes/edges + continuity sessions/stats); failures never block the main memory path
  - pre-run parity quality telemetry compares JSON vs SQLite-derived structural recall top-K overlap/rank drift/missing-critical-paths before any SQLite read-path canary switch
  - deterministic SQLite structural read canary (default 100% sessions) is now guarded by overlap/rank/missing-critical gates and auto-falls back to JSON when any gate fails
  - deterministic SQLite continuity read canary is independently flag-gated (default off); with canary `% = 0` it runs shadow compare-only, then switches reads at canary percentages with overlap/runCount-drift/missing-critical guards
  - rollback drill support: set `BRAIN_SQLITE_FORCE_FALLBACK=1` to force guarded fallback (`forced_drill`) without mutating plugin defaults
  - diversified matrix checkers: `python brain/tools/sqlite_structural_matrix.py` (structural) and `python brain/tools/sqlite_continuity_matrix.py` (continuity) analyze leaf/root/mixed/noisy prompts against overlap/drift/missing/fallback gates
  - policy-tuner eval checker: `python brain/tools/policy_tuner_eval_suite.py` validates deterministic credit-contract invariants and rollback credit-delta signaling in run logs (`--tail-modern N` restricts to newest contracted rows during rollout)
  - promotion-readiness aggregator: `python brain/tools/phase9_promotion_readiness.py` runs policy-tuner eval + structural matrix + continuity shadow-matrix and emits one PASS/FAIL payload
  - SQLite integrity checker: `python brain/tools/sqlite_integrity_check.py --workspace <workspace> --include-counts` verifies `PRAGMA integrity_check`, `quick_check`, and expected journal mode
  - sovereignty drill validator: `python brain/tools/sqlite_sovereignty_drill.py --workspace <workspace> --surface both` confirms logs contain forced fallback (`forced_drill`) followed by clean SQLite recovery
  - post-soak closeout wrapper: `python brain/tools/control_post_soak_closeout.py --control-workspace <control-ws> --tools-workspace <tools-ws> --stage active --prompt-token <token>` bundles gate + integrity + sovereignty checks into one verdict
  - pre-merge backup helper: `powershell -File brain/tools/backup_control_premerge.ps1 -WorkspaceRoot <control-ws> -FullBackupRoot <backup-root>` creates evidence snapshot zip and full workspace backup zip in required order
