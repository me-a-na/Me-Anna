# Hermes Shipped Feature Inventory — 2026-04-18

## Purpose

Build a concrete shipped-surface inventory of Hermes Agent so ME-ANNA can prototype against real donor material instead of vague inspiration.

This is an inventory of **feature surfaces**, not every single tool/plugin implementation detail.

## Source scope

Primary sources used:

- Hermes GitHub repo README: <https://github.com/nousresearch/hermes-agent>
- Hermes docs overview: <https://hermes-agent.nousresearch.com/docs/>
- Features overview: <https://hermes-agent.nousresearch.com/docs/user-guide/features/overview>
- Sessions: <https://hermes-agent.nousresearch.com/docs/user-guide/sessions/>
- Skills: <https://hermes-agent.nousresearch.com/docs/user-guide/features/skills>
- Persistent memory: <https://hermes-agent.nousresearch.com/docs/user-guide/features/memory/>
- Memory providers: <https://hermes-agent.nousresearch.com/docs/user-guide/features/memory-providers>
- Event hooks: <https://hermes-agent.nousresearch.com/docs/user-guide/features/hooks/>
- Subagent delegation: <https://hermes-agent.nousresearch.com/docs/user-guide/features/delegation/>
- Code execution: <https://hermes-agent.nousresearch.com/docs/user-guide/features/code-execution/>
- Cron: <https://hermes-agent.nousresearch.com/docs/user-guide/features/cron/>
- API server: <https://hermes-agent.nousresearch.com/docs/user-guide/features/api-server/>
- Batch processing: <https://hermes-agent.nousresearch.com/docs/user-guide/features/batch-processing/>
- Trajectories/training format: <https://hermes-agent.nousresearch.com/docs/developer-guide/trajectory-format/>
- Environments / benchmarks / RL: <https://hermes-agent.nousresearch.com/docs/developer-guide/environments/>
- Context compression and prompt caching: <https://hermes-agent.nousresearch.com/docs/developer-guide/context-compression-and-caching/>
- Webhooks: <https://hermes-agent.nousresearch.com/docs/user-guide/messaging/webhooks>
- Tools & toolsets: <https://hermes-agent.nousresearch.com/docs/user-guide/features/tools/>
- Browser automation: <https://hermes-agent.nousresearch.com/docs/user-guide/features/browser/>
- Voice mode: <https://hermes-agent.nousresearch.com/docs/user-guide/features/voice-mode>
- Voice & TTS: <https://hermes-agent.nousresearch.com/docs/user-guide/features/tts/>
- Personality / SOUL: <https://hermes-agent.nousresearch.com/docs/user-guide/features/personality>
- ACP editor integration: <https://hermes-agent.nousresearch.com/docs/user-guide/features/acp/>

## Disposition legend

- `Steal now`: useful for freestyle prototype in current frontier
- `Adapt later`: useful donor, but not the next thing to wire into core truth
- `Reject as owner`: may exist as donor/helper, but must not become selfhood or semantic truth owner

## Inventory

### 1. Runtime shells and interfaces

| Surface | What Hermes ships | Prototype value for ME-ANNA | Disposition |
| --- | --- | --- | --- |
| CLI / TUI chat | Full terminal interface with multiline editing, history, interrupt-and-redirect, streaming tool output | Useful as reference for operator tooling and session UX, not core selfhood | Adapt later |
| Messaging gateway | One gateway serving Telegram, Discord, Slack, WhatsApp, Signal, Matrix, Mattermost, Email, SMS, DingTalk, Feishu, WeCom, BlueBubbles, Home Assistant, webhook | Strong donor for transport shell patterns and cross-platform session routing | Adapt later |
| OpenAI-compatible API server | Gateway can expose Hermes as `/v1` HTTP backend with tools/memory/skills | Strong donor for local compatibility surfaces and lab frontends | Adapt later |
| ACP editor server | Editor-native agent mode with file tools, terminal, web, memory, skills, execute_code, delegate_task | Useful for coding/editor integration, not relevant to current semantic frontier | Adapt later |
| Multiple terminal backends | Local, Docker, SSH, Daytona, Singularity, Modal | Useful for execution substrate and experiments | Adapt later |
| Gateway pairing / platform onboarding | Platform-specific pairing/onboarding helpers and session setup shells | Useful donor for transport bring-up and operator-facing setup | Adapt later |
| Channel/session directory surfaces | Channel directory, session context, stream consumers, delivery wrappers | Useful donor for transport/session shell discipline | Adapt later |
| Restart / gateway supervision helpers | Gateway restart and status shells | Useful donor for runtime supervision patterns | Adapt later |

### 2. Context and personality surfaces

| Surface | What Hermes ships | Prototype value for ME-ANNA | Disposition |
| --- | --- | --- | --- |
| Context files | Loads `.hermes.md`, `AGENTS.md`, `CLAUDE.md`, `SOUL.md`, `.cursorrules` | Good donor for hierarchical context discovery discipline | Adapt later |
| SOUL / personality | `SOUL.md` as primary identity file plus `/personality` overlays | Strong warning surface: this is exactly the kind of thing that must not become ME-ANNA’s truth owner | Reject as owner |
| Prompt caching | Stable system prompt prefix caching | Good donor for transport efficiency, not semantic truth | Adapt later |
| Context compression | Summarizes middle of long sessions, protects ends, can flush memory pre-compression | Useful donor for continuity/compression later | Adapt later |
| Session lineage after compression | Compression can split session while preserving searchable parent lineage | Good donor for continuity lineage and recall ancestry | Adapt later |
| Subdirectory hints / context references | Extra repo-context shaping helpers in `agent/subdirectory_hints.py` and `agent/context_references.py` | Useful donor for file-aware context shaping | Adapt later |

### 3. Memory and recall

| Surface | What Hermes ships | Prototype value for ME-ANNA | Disposition |
| --- | --- | --- | --- |
| Built-in bounded memory | `MEMORY.md` and `USER.md`, persisted immediately, injected as frozen snapshot at session start | Useful donor for bounded always-visible memory discipline, not as live truth owner | Adapt later |
| Session transcripts | JSONL/raw session storage | Very useful donor for literal transcript export and archive evidence | Steal now |
| Structured session DB | SQLite session metadata and message history | Useful donor for persistent searchable recall | Adapt later |
| FTS5 session search | `session_search` across past conversations with summarization | Strong donor for cross-session recall and history retrieval | Steal now |
| External memory providers | Additive providers that prefetch before turns, sync after responses, mirror memory writes, and add provider-specific tools | Useful donor for auxiliary evidence providers, but must not own semantic truth | Adapt later |
| Honcho user modeling | Dialectic cross-session user modeling as memory provider | Interesting donor for operator model synthesis | Adapt later |
| Memory manager / provider abstraction | `agent/memory_manager.py` and `agent/memory_provider.py` abstract built-in + provider memory | Useful donor for ME-ANNA memory bridge architecture | Adapt later |
| Memory tool | Explicit memory add/replace/remove management tool | Useful donor for durable memory operator surfaces | Adapt later |
| Transcript/raw session persistence | JSONL sessions with tool calls and raw turn history | Strong donor for literal transcript, audit, and replay tooling | Steal now |

### 4. Procedural memory and learning loop

| Surface | What Hermes ships | Prototype value for ME-ANNA | Disposition |
| --- | --- | --- | --- |
| Skills system | On-demand `SKILL.md` knowledge with progressive disclosure | Strong donor for procedural memory | Steal now |
| Agent-managed skill creation | Agent can create, patch, edit, delete skills after complex work | Strong donor for notice -> propose -> commit procedural learning | Adapt later |
| External skill directories | Shared read-only skill dirs alongside local writable skills | Useful donor for curated/shared procedural memory layers | Adapt later |
| Learning loop posture | README/docs explicitly center self-improvement through memory, skills, and recall | Good donor as workflow discipline, not as direct ontology import | Adapt later |
| Skills hub / sync / guard | Skill registry, sync, hub lookup, and guard layers under `tools/skills_*` | Useful donor for curated procedural memory distribution and activation control | Adapt later |
| Todo tool | Built-in todo management | Useful donor for operator-facing working memory / execution scaffolding | Adapt later |

### 5. Hooks, plugins, and extensibility

| Surface | What Hermes ships | Prototype value for ME-ANNA | Disposition |
| --- | --- | --- | --- |
| Gateway hooks | `HOOK.yaml` + `handler.py`, non-blocking lifecycle observers | Strong donor for transport/session/turn event audit taps | Steal now |
| Plugin hooks | `pre_tool_call`, `post_tool_call`, `pre_llm_call`, `post_llm_call`, session hooks | Strong donor for LLM/tool observability and guardrail instrumentation | Steal now |
| Plugin system | Drop-in custom tools/hooks/integrations via `~/.hermes/plugins/` | Strong donor for auxiliary adapters without core rewrites | Adapt later |
| MCP integration | External tool servers via MCP | Useful donor for external system adapters | Adapt later |
| Context engine plugin slot | Dedicated `plugins/context_engine/` area | Useful donor for future custom context-engine experiments | Adapt later |
| Memory provider plugin registry | Concrete shipped provider plugins: byterover, hindsight, holographic, honcho, mem0, openviking, retaindb, supermemory | Useful donor catalog for auxiliary memory bridges | Adapt later |

### 6. Delegation, orchestration, and automation

| Surface | What Hermes ships | Prototype value for ME-ANNA | Disposition |
| --- | --- | --- | --- |
| Isolated subagent delegation | `delegate_task` spawns fresh-context child agents, only final summary returns | Strong donor for bounded adjudication workers and isolated experiments | Steal now |
| Different model for subagents | Delegation config can route children to a different provider/model | Strong donor for conflict-adjudication or specialist subworkers | Steal now |
| Restricted subagent toolsets | Children can be heavily restricted and cannot recurse/delegate further | Strong donor for safe bounded semantic adjudicator workers | Steal now |
| `execute_code` RPC scripts | Python child process calls tools programmatically; only stdout returns | Strong donor for evidence packing, batch filtering, and hidden intermediate logic | Steal now |
| Cron scheduler | Built-in scheduled jobs, fresh session per due job, delivery to any platform | Useful donor for Temporal-owned scheduled work, not fresh-session cognition | Adapt later |
| Webhooks | HTTP routes turn external events into prompts and responses | Useful donor for external trigger ingestion | Adapt later |
| Toolset distributions | Probability-based toolset sampling for batch runs | Useful donor for eval coverage and stress-testing different capability bundles | Adapt later |
| Smart model routing | `agent/smart_model_routing.py` and provider/model abstractions | Useful donor for model specialization and adjudicator-model routing | Adapt later |
| Credential pools | Automatic key rotation / shared pool behavior across children | Useful donor for resilient multi-model or adjudicator routing | Adapt later |
| Title generator | Background session titling with auxiliary fast model | Useful donor for archive/search hygiene | Adapt later |

### 7. Web, media, and multimodal

| Surface | What Hermes ships | Prototype value for ME-ANNA | Disposition |
| --- | --- | --- | --- |
| Web search / extract | Core web toolsets | Useful donor where current ME-ANNA transport already has similar shells | Adapt later |
| Browser automation | Browserbase/Browser Use/local browser backends | Useful donor for explicit web execution tasks | Adapt later |
| Vision / image paste | Multimodal image handling | Peripheral to current front-door semantic problem | Adapt later |
| Image generation | Integrated text-to-image flow | Peripheral | Adapt later |
| Voice mode | CLI + messaging voice interaction | Peripheral to current semantic frontier | Adapt later |
| Voice & TTS | TTS + voice transcription across messaging platforms | Peripheral | Adapt later |
| Vision tools | Dedicated vision/image analysis helpers | Peripheral to current semantic frontier | Adapt later |

### 8. Training, evaluation, and research

| Surface | What Hermes ships | Prototype value for ME-ANNA | Disposition |
| --- | --- | --- | --- |
| Batch processing | Run many prompts in parallel and collect structured trajectories | Good donor for proof packs and evaluation sweeps | Adapt later |
| Trajectory format | Training/eval/debug trajectory persistence and normalization | Useful donor for audit/replay data products | Adapt later |
| Trajectory compression | Compression/post-processing pipelines | Useful donor for data hygiene and large proof runs | Adapt later |
| Environments / benchmarks | Environment abstraction for agent tasks | Useful donor for formal eval harnesses | Adapt later |
| RL / Atropos integration | RL training and environment-driven evaluation | Interesting but far beyond current front-door closure | Adapt later |
| Mixture-of-agents tooling | `tools/mixture_of_agents_tool.py` | Interesting donor for ensemble experiments, not current truth path | Adapt later |

### 9. Safety, approvals, and execution governance

| Surface | What Hermes ships | Prototype value for ME-ANNA | Disposition |
| --- | --- | --- | --- |
| Approval tool / approval prompts | Explicit approval surfaces under `tools/approval.py` | Useful donor for operator approval boundary UX | Adapt later |
| Budget config / usage pricing | Token/cost budgeting and pricing helpers | Useful donor for bounded adjudicator cost control | Adapt later |
| Path security / env passthrough / process registry | Execution-safety helpers and process management | Useful donor for safe worker/adjudicator shells | Adapt later |
| URL safety / website policy / OSV check | Safety/policy helpers around web and packages | Useful donor for bounded external evidence retrieval | Adapt later |
| Tool result storage | Intermediate tool-output storage helpers | Useful donor for hidden-evidence packing and replay | Adapt later |
| Clarify tool | Explicit clarification surface | Useful donor where ME-ANNA needs bounded operator clarification law | Adapt later |

### 10. Repo-discoverable shipped surfaces worth noting

These are not all first-class docs pages, but they are clearly present in the shipped repo tree and matter for donor inventory:

- `agent/credential_pool.py`
- `agent/smart_model_routing.py`
- `agent/title_generator.py`
- `agent/insights.py`
- `tools/todo_tool.py`
- `tools/approval.py`
- `tools/session_search_tool.py`
- `tools/skill_manager_tool.py`
- `tools/tool_result_storage.py`
- `gateway/mirror.py`
- `gateway/channel_directory.py`
- `gateway/session_context.py`
- `cron/scheduler.py`
- `cron/jobs.py`
- `environments/hermes_base_env.py`
- `batch_runner.py`
- `trajectory_compressor.py`

## Concrete things worth stealing for the current reducer/judge problem

These are the highest-value freestyle-prototype donors for the specific current failure family:

### A. Bounded semantic adjudication worker

Use Hermes-style isolated delegation pattern, but keep CTL as the only committer.

Prototype:

- when precontract/reduction sees a real collision:
  - `self_purpose` vs `same_self_followup`
  - `self_identity` vs stale frame carry
  - `history_recall` vs `reply_choice_followup`
- spawn one bounded adjudicator worker with:
  - prompt text
  - precontract observations
  - frame candidates
  - active self surface
  - current packet/seal snapshot
- accept only strict JSON back:
  - `primaryFamily`
  - `secondaryTags`
  - `requiredSurfaceClass`
  - `requiredScopeClass`
  - `mustPreserveFrameBinding`
  - `reason`
- CTL validates and commits one canonical contract

Why:

- gets you out of patch-forever prompt helpers
- gives you a fresh-context resolver for hard collisions
- keeps final authority singular

### B. Different model only for the adjudicator

Hermes already supports subagents on a different provider/model.

Prototype:

- ordinary turns stay on the normal path
- only semantic-conflict adjudication uses a stronger/specialist model

Why:

- you pay for “smart” only on conflict cases
- avoids turning every reduction into a heavy model pass

### C. Programmatic evidence packer

Use a Hermes-style `execute_code` analogue to prepare compact adjudication input.

Prototype:

- child script collects:
  - recent frames
  - current active self surface
  - recall/history candidates
  - contract candidates
  - stale carry residue
- returns a compact structured pack to the adjudicator

Why:

- keeps the adjudicator small and focused
- avoids flooding it with raw turn state

### D. Hook-based semantic trace

Use Hermes hook ideas around LLM/tool calls.

Prototype:

- log semantic conflict escalation
- log adjudicator input summary
- log adjudicator output
- log CTL accept/reject reason

Why:

- makes semantic conflicts inspectable instead of mysterious
- gives proof and replay artifacts

### E. Session search / transcript recall for debugging semantic families

Use Hermes-like literal session/transcript recall ideas.

Prototype:

- searchable archive of past misroutes
- queryable examples for:
  - `same_self_followup` collisions
  - `self_purpose` misses
  - `history_recall` failures

Why:

- useful for proof packs
- useful for evaluating whether a new adjudicator actually reduces recurrence

## Things to reject as owners even in freestyle prototype

These may exist as donors/helpers, but should not become the truth owner:

- `SOUL.md` / Hermes-native personality ontology as ME-ANNA doctrine owner
- fresh-session cron semantics as ME-ANNA cognition
- isolated child agents as inner selves or organs with selfhood
- external memory providers as semantic truth owners
- plugin or provider outputs directly committing visible answer truth

## Recommended next prototype order

If the goal is to prototype against Hermes-style donor material without derailing the current repo:

1. Build a **semantic conflict inventory** from current ME-ANNA turn-state failures
2. Add a **bounded adjudicator input schema**
3. Add a **dry-run adjudicator worker** with no commit authority
4. Log **adjudicator vs reducer disagreement** for a proof band
5. Only then decide whether to promote adjudicator output into reduction precedence

## Bottom line

The best Hermes surfaces for the current semantic problem are:

- isolated bounded delegation
- separate-model delegation
- execute-code style evidence packing
- pre/post LLM hook tracing
- session search / transcript recall

The wrong Hermes surfaces for this problem are:

- SOUL/selfhood import
- fresh-session cron cognition
- child agents as inner persons
- provider memory as truth owner
