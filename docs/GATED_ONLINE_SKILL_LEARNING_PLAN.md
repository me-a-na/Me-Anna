# Gated Online Skill Learning Plan (Fastlane Tailored)

## Scope

Design a continuous, safe learning loop for ME-ANNA/OpenClaw that:

1. Learns from successful traces.
2. Proposes reusable skills/workflows.
3. Promotes only through verifier-gated evidence.
4. Keeps one-command rollback at every stage.

This plan is intentionally **hybrid**:

- deterministic control plane (memory/rules/verifiers/rollback),
- optional model-based scoring in **shadow first**,
- no uncontrolled core-weight retraining in production path.

---

## Current Baseline (already true)

- SQLite authority is active with JSON mirror/fallback safety rails.
- Continuity/fallback gates exist and are evidence-checked.
- Autonomy contract C1/C2 are closed; C3 is bounded validation closeout.
- Brain memory and scratch→promotion workflow are active.
- Cron-based supervised automation already runs in isolated sessions.

This lets us build learning as a **new layer**, not a risky core rewrite.

---

## Architecture (Target)

## A) Trace Capture Layer

Capture candidate traces from successful runs:

- Inputs: session transcripts (`~/.openclaw-fastlane/agents/main/sessions/*.jsonl`), tool outcomes, verifier reports.
- Filter: keep only traces with explicit success outcome.
- Output artifact path:
  - `brain/_state/learning/traces/YYYY-MM-DD/*.json`

Required fields per trace:

- `traceId`, `sessionKey`, `taskClass`, `steps[]`, `tools[]`, `durationMs`, `result`,
- `safetyFlags`, `verifierRefs[]`, `rollbackHandle`, `confidence`.

## B) Candidate Synthesizer

Batch process traces into skill candidates:

- Group by `taskClass` + stable tool sequence.
- Generate a candidate spec:
  - intent,
  - preconditions,
  - bounded steps,
  - failure signatures,
  - rollback action,
  - test vectors.

Candidate artifact path:

- `brain/scratch/openclaw/learning/candidates/<candidate-id>.md`

## C) Evaluator (Shadow)

Before any promotion:

- Replay candidate on held-out traces and synthetic tests.
- Compare vs baseline policy (latency, retries, success, safety).
- Fail closed on regressions.

Evaluation report path:

- `brain/_state/reports/learning-eval-<candidate-id>-<ts>.json`

## D) Gatekeeper (Hard Rules)

Promotion allowed only if all are PASS:

1. Success-rate delta >= threshold.
2. Non-forced fallback delta <= cap.
3. No new critical safety failures.
4. Rollback drill PASS.
5. Evidence completeness (artifacts present + checksums).

## E) Promotion + Registry

When candidate passes:

- Promote to skill package or policy increment.
- Register immutable version + rollback pointer.

Registry path:

- `brain/_state/learning/registry.json`

Fields:

- `id`, `version`, `sourceCandidate`, `promotedAt`, `rollbackTo`, `status`.

## F) Runtime Policy

Production policy order:

1. Safety floors + verifier hard constraints.
2. Approved skill/policy registry.
3. Base planner fallback.

No candidate bypasses the verifier chain.

---

## Rollout Plan (Phased)

## L0 — Instrumentation (read-only)

Deliverables:

- Trace schema + collector script.
- Candidate scratch templates.
- Daily learning queue snapshot.

Exit criteria:

- >= 3 days of stable trace capture.
- No runtime behavior changes.

## L1 — Candidate generation (offline)

Deliverables:

- Candidate synthesizer command.
- Candidate scorecard format.

Exit criteria:

- >= 5 candidate docs generated from real traces.
- Manual review confirms candidate quality.

## L2 — Shadow evaluator

Deliverables:

- Replay harness + baseline comparator.
- PASS/FAIL evaluator report.

Exit criteria:

- Evaluator reproducible across two runs.
- Report artifacts written in `brain/_state/reports`.

## L3 — Controlled canary promotion

Deliverables:

- Registry + activation flag per candidate.
- Canary percent routing (small subset only).

Exit criteria:

- Canary run count threshold reached.
- No safety regression.
- Rollback drill PASS.

## L4 — Active promotion governance

Deliverables:

- Auto-propose + manual-approve workflow.
- Scheduled drift checks + demotion triggers.

Exit criteria:

- At least one full promote→monitor→retain cycle with evidence.

---

## Verifier + Rollback Contract (must stay hard)

Every candidate/promotion must provide:

- `rollbackHandle` (exact command/procedure),
- `preflightChecks[]`,
- `abortConditions[]`,
- `postChecks[]`,
- `artifactManifest`.

Automatic demotion triggers:

- Success drop > threshold window,
- Fallback spike above cap,
- New critical verifier fail,
- Missing telemetry/manifest.

---

## Safety Budgets

- Bounded execution budgets per run.
- No lifecycle/restart actions unless explicit operator timing confirmation.
- Isolated sessions for drills/evals by default.
- No cross-lane runtime state merge.

---

## Metrics to track continuously

Primary:

- task success rate,
- median/95p completion latency,
- retry count,
- verifier fail rate,
- non-forced fallback count.

Secondary:

- candidate throughput,
- promotion acceptance rate,
- rollback frequency,
- regression recovery time.

---

## Operator Controls

Required toggles:

- `learning.capture.enabled`
- `learning.evaluate.shadowEnabled`
- `learning.promote.canaryPercent`
- `learning.promote.autoApprove` (default false)
- `learning.rollback.autoDemoteEnabled`

(Implement as plugin config surface; default conservative.)

---

## Immediate Next Actions (post-C3 closeout)

1. Build L0 trace collector + schema validation script.
2. Add candidate template + synthesizer draft.
3. Add evaluator harness with PASS/FAIL JSON report.
4. Wire registry file + one-step rollback metadata.
5. Run first closed-loop on one narrow task class (desktop routine).

---

## Done-Done Criteria (runtime-ready)

A-to-Z implementation alone is not considered final completion. Done-done requires:

1. A->Z pipeline PASS on sustained windows.
2. Active candidate present in registry with rollback target.
3. Router shadow evaluation PASS (coverage + precision lift + risk drop).
4. Router mode activated (`active`) with PASS guard.
5. Done-done readiness report PASS.
6. Multi-run stability window with no safety-regression alerts.

Artifacts:

- `brain/_state/learning/done-done/latest.json`
- `brain/_state/reports/learning-done-done-*.json`

## Practical note on model adaptation

If you later add a tiny NN scorer (LSTM/LTC or transformer head), keep it in this envelope:

- shadow-only first,
- canary only after verifier PASS,
- scoring advisory (not safety-authoritative),
- hard rollback switch.

This preserves continuous learning without giving up deterministic safety control.
