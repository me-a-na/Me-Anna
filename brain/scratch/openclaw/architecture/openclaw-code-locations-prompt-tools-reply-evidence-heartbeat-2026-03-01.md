---
id: openclaw/architecture/code-locations-prompt-tools-reply-evidence-heartbeat
title: OpenClaw code map for prompt/tooling/reply/evidence/heartbeat
type: note
kind: Scratch
status: active
scope: project
tags: [openclaw, architecture, prompt, tools, heartbeat, evidence]
created_at: 2026-02-28T22:44:00Z
updated_at: 2026-02-28T22:44:00Z
ttl_days: 30
promote_hint: true
confidence: 0.9
sources: [session, code]
---

# OpenClaw code map (5 architecture points)

Captured from direct code inspection in `vendor/openclaw-src` + installed `dist` bundle.

## 1) System + project prompt build per lane
- Core prompt builder: `vendor/openclaw-src/src/agents/system-prompt.ts`
  - `buildAgentSystemPrompt(...)` (line ~164)
  - tool-availability section text (line ~383)
  - project context injection `# Project Context` (line ~558)
  - heartbeat instruction section (line ~591)
- Lane prompt mode selection: `vendor/openclaw-src/src/agents/pi-embedded-runner/run/attempt.ts`
  - `promptMode = isSubagentSessionKey(...) ? "minimal" : "full"` (line ~340)
  - embedded prompt assembly call (line ~349)
- Embedded wrapper: `vendor/openclaw-src/src/agents/pi-embedded-runner/system-prompt.ts`
  - delegates to `buildAgentSystemPrompt(...)`.
- Bootstrap context files flow:
  - `vendor/openclaw-src/src/agents/bootstrap-files.ts` (`resolveBootstrapContextForRun`)
  - `vendor/openclaw-src/src/agents/workspace.ts` (`loadWorkspaceBootstrapFiles`, subagent allowlist)

## 2) Tool availability by mode/policy
- Main assembly/filter path: `vendor/openclaw-src/src/agents/pi-tools.ts`
  - `createOpenClawCodingTools(...)`
  - resolves effective policy, group policy, subagent policy, then filters toolset.
- Policy resolvers: `vendor/openclaw-src/src/agents/pi-tools.policy.ts`
  - `DEFAULT_SUBAGENT_TOOL_DENY`
  - `resolveSubagentToolPolicy(...)`
  - `resolveEffectiveToolPolicy(...)`
  - `resolveGroupToolPolicy(...)`

## 3) Reply serialization / normalization / routing
- Serialized dispatch queue: `vendor/openclaw-src/src/auto-reply/reply/reply-dispatcher.ts`
  - `createReplyDispatcher(...)`
  - queue comment: preserve tool/block/final order.
- Payload normalization: `vendor/openclaw-src/src/auto-reply/reply/normalize-reply.ts`
- Payload shaping + threading + dedupe: `vendor/openclaw-src/src/auto-reply/reply/agent-runner-payloads.ts`
- Outbound route/delivery: `vendor/openclaw-src/src/auto-reply/reply/route-reply.ts` -> `deliverOutboundPayloads(...)`

## 4) Evidence IDs + existence checks (body pipeline)
- Schema + evidence refs table: `brain/tools/body_v1_tick_once.py`
  - `CREATE TABLE IF NOT EXISTS evidence_refs ...`
  - mutation queue stores `evidence_ids_json` and `evidence_refs_json`.
- Evidence-ID normalization/gating in same file:
  - `looks_like_evidence_id(...)`
  - `normalize_evidence_ids(...)`
  - `verify_mutation_request_proof(...)` (can emit `missing_evidence_ids`).
- Existence query currently tied to evidence refs:
  - `fetch_evidence_ref_hashes(...)`
  - SQL `SELECT ref_id, ref_hash FROM evidence_refs WHERE ref_id IN (...)`.
- Important nuance: no separate table lookup for a standalone `evidence_ids` registry; validation resolves through `evidence_refs.ref_id`.

## 5) Heartbeat entrypoint + output routing
- Dist heartbeat runner: `C:/Users/Ceausexu/AppData/Roaming/npm/node_modules/openclaw/dist/health-format-BFOiImc1.js`
  - `runHeartbeatOnce(...)`
  - blocks when `getQueueSize(CommandLane.Main) > 0`
  - heartbeat AI call: `getReplyFromConfig(ctx, { isHeartbeat: true }, cfg)`
  - delivery: `deliverOutboundPayloads(...)`
  - wake hook registration in `startHeartbeatRunner(...)` via `setHeartbeatWakeHandler(...)`.
- Lane enum + wake function in dist loader:
  - `.../dist/loader-n6BPnYom.js`
  - `CommandLane`: `main`, `cron`, `subagent`, `nested`
  - `setHeartbeatWakeHandler(...)`, `requestHeartbeatNow(...)`
- Conclusion: heartbeat is wake-driven and checks main-lane pressure; there is no dedicated `heartbeat` command lane enum value.
