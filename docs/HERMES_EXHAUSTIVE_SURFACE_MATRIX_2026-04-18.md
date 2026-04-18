# Hermes Exhaustive Surface Matrix ? 2026-04-18

## Purpose

Exhaustive pass for the categories explicitly requested:

- all built-in tools
- all provider plugins
- all gateway platforms
- all core hooks
- all bundled skill families
- all optional skill families
- all environment / benchmark surfaces
- each tagged as `steal now`, `adapt later`, `reject`, or `irrelevant`

This is a shipped-surface matrix, not a claim that every listed surface should be imported.

## Primary sources

- https://github.com/nousresearch/hermes-agent
- https://hermes-agent.nousresearch.com/docs/user-guide/features/overview
- https://hermes-agent.nousresearch.com/docs/user-guide/features/delegation/
- https://hermes-agent.nousresearch.com/docs/user-guide/features/code-execution/
- https://hermes-agent.nousresearch.com/docs/user-guide/features/hooks/
- https://hermes-agent.nousresearch.com/docs/user-guide/features/memory/
- https://hermes-agent.nousresearch.com/docs/user-guide/features/memory-providers
- https://hermes-agent.nousresearch.com/docs/user-guide/sessions/
- https://hermes-agent.nousresearch.com/docs/user-guide/features/skills
- https://hermes-agent.nousresearch.com/docs/user-guide/features/cron/
- https://hermes-agent.nousresearch.com/docs/user-guide/features/api-server/
- https://hermes-agent.nousresearch.com/docs/developer-guide/environments/
- https://hermes-agent.nousresearch.com/docs/user-guide/features/batch-processing/
- https://hermes-agent.nousresearch.com/docs/developer-guide/trajectory-format/
- https://hermes-agent.nousresearch.com/docs/developer-guide/context-compression-and-caching/
- https://hermes-agent.nousresearch.com/docs/user-guide/features/personality
- https://hermes-agent.nousresearch.com/docs/user-guide/features/acp/

## Tag meaning

- `steal now`: good donor for immediate freestyle prototype work
- `adapt later`: real donor surface, but not the next thing to wire into current core truth
- `reject`: should not be imported as a controlling ME-ANNA owner or organism-level pattern
- `irrelevant`: shipped Hermes surface, but not useful to current ME-ANNA direction

## 1. Built-in tools

Direct user-facing tool modules found in repo tree: **26**

| Tool module | Tag | Notes |
| --- | --- | --- |
| `tools/approval.py` | `adapt later` | approval boundary UX |
| `tools/browser_tool.py` | `adapt later` |  |
| `tools/clarify_tool.py` | `adapt later` |  |
| `tools/code_execution_tool.py` | `steal now` | programmatic tool-calling / hidden intermediate logic |
| `tools/cronjob_tools.py` | `adapt later` | scheduled work shell |
| `tools/delegate_tool.py` | `steal now` | isolated fresh-context subagents |
| `tools/feishu_doc_tool.py` | `adapt later` |  |
| `tools/feishu_drive_tool.py` | `adapt later` |  |
| `tools/file_operations.py` | `adapt later` |  |
| `tools/file_tools.py` | `adapt later` |  |
| `tools/homeassistant_tool.py` | `irrelevant` |  |
| `tools/image_generation_tool.py` | `irrelevant` |  |
| `tools/mcp_tool.py` | `adapt later` | external tool-server adapter |
| `tools/memory_tool.py` | `adapt later` | bounded memory mutation surface |
| `tools/mixture_of_agents_tool.py` | `adapt later` | ensemble/mixture experimentation |
| `tools/rl_training_tool.py` | `adapt later` | RL orchestration surface |
| `tools/send_message_tool.py` | `adapt later` |  |
| `tools/session_search_tool.py` | `steal now` | cross-session recall/search |
| `tools/skill_manager_tool.py` | `adapt later` | agent-managed skill mutation |
| `tools/skills_tool.py` | `steal now` | skill loading/use |
| `tools/terminal_tool.py` | `adapt later` |  |
| `tools/todo_tool.py` | `adapt later` | execution working-memory scaffold |
| `tools/transcription_tools.py` | `irrelevant` |  |
| `tools/tts_tool.py` | `irrelevant` |  |
| `tools/vision_tools.py` | `irrelevant` |  |
| `tools/web_tools.py` | `adapt later` |  |

Supporting tool-runtime modules found in repo tree: **48**

- `tools/__init__.py` ? `adapt later`
- `tools/ansi_strip.py` ? `irrelevant`
- `tools/binary_extensions.py` ? `irrelevant`
- `tools/browser_camofox.py` ? `adapt later`
- `tools/browser_camofox_state.py` ? `adapt later`
- `tools/browser_providers/__init__.py` ? `adapt later`
- `tools/browser_providers/base.py` ? `adapt later`
- `tools/browser_providers/browser_use.py` ? `adapt later`
- `tools/browser_providers/browserbase.py` ? `adapt later`
- `tools/browser_providers/firecrawl.py` ? `adapt later`
- `tools/budget_config.py` ? `adapt later`
- `tools/checkpoint_manager.py` ? `adapt later`
- `tools/credential_files.py` ? `adapt later`
- `tools/debug_helpers.py` ? `irrelevant`
- `tools/env_passthrough.py` ? `adapt later`
- `tools/environments/__init__.py` ? `adapt later`
- `tools/environments/base.py` ? `adapt later`
- `tools/environments/daytona.py` ? `adapt later`
- `tools/environments/docker.py` ? `adapt later`
- `tools/environments/file_sync.py` ? `adapt later`
- `tools/environments/local.py` ? `adapt later`
- `tools/environments/managed_modal.py` ? `adapt later`
- `tools/environments/modal.py` ? `adapt later`
- `tools/environments/modal_utils.py` ? `adapt later`
- `tools/environments/singularity.py` ? `adapt later`
- `tools/environments/ssh.py` ? `adapt later`
- `tools/fuzzy_match.py` ? `irrelevant`
- `tools/interrupt.py` ? `adapt later`
- `tools/managed_tool_gateway.py` ? `adapt later`
- `tools/mcp_oauth.py` ? `adapt later`
- `tools/mcp_oauth_manager.py` ? `adapt later`
- `tools/neutts_synth.py` ? `irrelevant`
- `tools/openrouter_client.py` ? `adapt later`
- `tools/osv_check.py` ? `adapt later`
- `tools/patch_parser.py` ? `adapt later`
- `tools/path_security.py` ? `adapt later`
- `tools/process_registry.py` ? `adapt later`
- `tools/registry.py` ? `adapt later`
- `tools/skills_guard.py` ? `adapt later`
- `tools/skills_hub.py` ? `adapt later`
- `tools/skills_sync.py` ? `adapt later`
- `tools/tirith_security.py` ? `adapt later`
- `tools/tool_backend_helpers.py` ? `adapt later`
- `tools/tool_result_storage.py` ? `adapt later`
- `tools/url_safety.py` ? `adapt later`
- `tools/voice_mode.py` ? `irrelevant`
- `tools/website_policy.py` ? `adapt later`
- `tools/xai_http.py` ? `adapt later`

## 2. Memory provider plugins

Shipped provider plugins found: **8**

- `plugins/memory/byterover` ? `adapt later`
- `plugins/memory/hindsight` ? `adapt later`
- `plugins/memory/holographic` ? `adapt later`
- `plugins/memory/honcho` ? `adapt later`
- `plugins/memory/mem0` ? `adapt later`
- `plugins/memory/openviking` ? `adapt later`
- `plugins/memory/retaindb` ? `adapt later`
- `plugins/memory/supermemory` ? `adapt later`

## 3. Gateway platforms and platform-adjacent shells

Actual platform / delivery adapters: **18**

- `gateway/platforms/api_server` ? `adapt later`
- `gateway/platforms/bluebubbles` ? `irrelevant`
- `gateway/platforms/dingtalk` ? `irrelevant`
- `gateway/platforms/discord` ? `adapt later`
- `gateway/platforms/email` ? `adapt later`
- `gateway/platforms/feishu` ? `adapt later`
- `gateway/platforms/feishu_comment` ? `adapt later`
- `gateway/platforms/homeassistant` ? `irrelevant`
- `gateway/platforms/matrix` ? `adapt later`
- `gateway/platforms/mattermost` ? `adapt later`
- `gateway/platforms/signal` ? `adapt later`
- `gateway/platforms/slack` ? `adapt later`
- `gateway/platforms/sms` ? `irrelevant`
- `gateway/platforms/telegram` ? `adapt later`
- `gateway/platforms/webhook` ? `adapt later`
- `gateway/platforms/wecom` ? `irrelevant`
- `gateway/platforms/weixin` ? `irrelevant`
- `gateway/platforms/whatsapp` ? `adapt later`

Platform-adjacent support modules:

- `gateway/platforms/base` ? `adapt later`
- `gateway/platforms/feishu_comment_rules` ? `adapt later`
- `gateway/platforms/helpers` ? `adapt later`
- `gateway/platforms/telegram_network` ? `adapt later`
- `gateway/platforms/wecom_callback` ? `adapt later`
- `gateway/platforms/wecom_crypto` ? `adapt later`

Nested platform package support:

- `gateway/platforms/qqbot/__init__.py` ? `adapt later`
- `gateway/platforms/qqbot/adapter.py` ? `adapt later`
- `gateway/platforms/qqbot/constants.py` ? `adapt later`
- `gateway/platforms/qqbot/crypto.py` ? `adapt later`
- `gateway/platforms/qqbot/onboard.py` ? `adapt later`
- `gateway/platforms/qqbot/utils.py` ? `adapt later`

## 4. Core hooks

### Hook systems

- Gateway hooks (`HOOK.yaml` + `handler.py`) ? `steal now`
- Plugin hooks (`ctx.register_hook(...)`) ? `steal now`
- Built-in `boot_md` startup hook ? `adapt later`

### Gateway hook event surfaces

- `gateway:startup` ? `adapt later`
- `session:start` ? `adapt later`
- `session:end` ? `adapt later`
- `session:reset` ? `adapt later`
- `agent:start` ? `steal now`
- `agent:step` ? `steal now`
- `agent:end` ? `steal now`
- `command:*` ? `adapt later`

### Plugin hook event surfaces

- `pre_tool_call` ? `steal now`
- `post_tool_call` ? `steal now`
- `pre_llm_call` ? `steal now`
- `post_llm_call` ? `steal now`
- `on_session_start` ? `adapt later`
- `on_session_end` ? `adapt later`
- `on_session_finalize` ? `adapt later`
- `on_session_reset` ? `adapt later`

## 5. Bundled skill families

Bundled skill families found: **20**

### `apple` ? `irrelevant`

- skill count: **4**
  - `apple-notes`
  - `apple-reminders`
  - `findmy`
  - `imessage`

### `autonomous-ai-agents` ? `adapt later`

- skill count: **4**
  - `claude-code`
  - `codex`
  - `hermes-agent`
  - `opencode`

### `creative` ? `irrelevant`

- skill count: **9**
  - `architecture-diagram`
  - `ascii-art`
  - `ascii-video`
  - `creative-ideation`
  - `excalidraw`
  - `manim-video`
  - `p5js`
  - `popular-web-designs`
  - `songwriting-and-ai-music`

### `data-science` ? `irrelevant`

- skill count: **1**
  - `jupyter-live-kernel`

### `devops` ? `adapt later`

- skill count: **1**
  - `webhook-subscriptions`

### `dogfood` ? `irrelevant`

- skill count: **1**
  - `(root)`

### `email` ? `irrelevant`

- skill count: **1**
  - `himalaya`

### `gaming` ? `irrelevant`

- skill count: **2**
  - `minecraft-modpack-server`
  - `pokemon-player`

### `github` ? `adapt later`

- skill count: **6**
  - `codebase-inspection`
  - `github-auth`
  - `github-code-review`
  - `github-issues`
  - `github-pr-workflow`
  - `github-repo-management`

### `leisure` ? `irrelevant`

- skill count: **1**
  - `find-nearby`

### `mcp` ? `adapt later`

- skill count: **2**
  - `mcporter`
  - `native-mcp`

### `media` ? `irrelevant`

- skill count: **4**
  - `gif-search`
  - `heartmula`
  - `songsee`
  - `youtube-content`

### `mlops` ? `adapt later`

- skill count: **19**
  - `cloud/modal`
  - `evaluation/lm-evaluation-harness`
  - `evaluation/weights-and-biases`
  - `huggingface-hub`
  - `inference/llama-cpp`
  - `inference/obliteratus`
  - `inference/outlines`
  - `inference/vllm`
  - `models/audiocraft`
  - `models/clip`
  - `models/segment-anything`
  - `models/stable-diffusion`
  - `models/whisper`
  - `research/dspy`
  - `training/axolotl`
  - `training/peft`
  - `training/pytorch-fsdp`
  - `training/trl-fine-tuning`
  - `training/unsloth`

### `note-taking` ? `irrelevant`

- skill count: **1**
  - `obsidian`

### `productivity` ? `adapt later`

- skill count: **6**
  - `google-workspace`
  - `linear`
  - `nano-pdf`
  - `notion`
  - `ocr-and-documents`
  - `powerpoint`

### `red-teaming` ? `reject`

- skill count: **1**
  - `godmode`

### `research` ? `adapt later`

- skill count: **5**
  - `arxiv`
  - `blogwatcher`
  - `llm-wiki`
  - `polymarket`
  - `research-paper-writing`

### `smart-home` ? `irrelevant`

- skill count: **1**
  - `openhue`

### `social-media` ? `irrelevant`

- skill count: **1**
  - `xitter`

### `software-development` ? `adapt later`

- skill count: **6**
  - `plan`
  - `requesting-code-review`
  - `subagent-driven-development`
  - `systematic-debugging`
  - `test-driven-development`
  - `writing-plans`

## 6. Optional skill families

Optional skill families found: **13**

### `autonomous-ai-agents` ? `adapt later`

- skill count: **2**
  - `blackbox`
  - `honcho`

### `blockchain` ? `irrelevant`

- skill count: **2**
  - `base`
  - `solana`

### `communication` ? `adapt later`

- skill count: **1**
  - `one-three-one-rule`

### `creative` ? `irrelevant`

- skill count: **3**
  - `blender-mcp`
  - `concept-diagrams`
  - `meme-generation`

### `devops` ? `adapt later`

- skill count: **2**
  - `cli`
  - `docker-management`

### `email` ? `irrelevant`

- skill count: **1**
  - `agentmail`

### `health` ? `irrelevant`

- skill count: **2**
  - `fitness-nutrition`
  - `neuroskill-bci`

### `mcp` ? `adapt later`

- skill count: **1**
  - `fastmcp`

### `migration` ? `adapt later`

- skill count: **1**
  - `openclaw-migration`

### `mlops` ? `adapt later`

- skill count: **19**
  - `accelerate`
  - `chroma`
  - `faiss`
  - `flash-attention`
  - `guidance`
  - `hermes-atropos-environments`
  - `huggingface-tokenizers`
  - `instructor`
  - `lambda-labs`
  - `llava`
  - `nemo-curator`
  - `pinecone`
  - `pytorch-lightning`
  - `qdrant`
  - `saelens`
  - `simpo`
  - `slime`
  - `tensorrt-llm`
  - `torchtitan`

### `productivity` ? `adapt later`

- skill count: **4**
  - `canvas`
  - `memento-flashcards`
  - `siyuan`
  - `telephony`

### `research` ? `adapt later`

- skill count: **8**
  - `bioinformatics`
  - `domain-intel`
  - `drug-discovery`
  - `duckduckgo-search`
  - `gitnexus-explorer`
  - `parallel-cli`
  - `qmd`
  - `scrapling`

### `security` ? `adapt later`

- skill count: **3**
  - `1password`
  - `oss-forensics`
  - `sherlock`

## 7. Environment / benchmark surfaces

### Benchmarks

- `environments/benchmarks/__init__.py` ? `adapt later`
- `environments/benchmarks/tblite/README.md` ? `adapt later`
- `environments/benchmarks/tblite/__init__.py` ? `adapt later`
- `environments/benchmarks/tblite/default.yaml` ? `adapt later`
- `environments/benchmarks/tblite/local.yaml` ? `adapt later`
- `environments/benchmarks/tblite/local_vllm.yaml` ? `adapt later`
- `environments/benchmarks/tblite/run_eval.sh` ? `adapt later`
- `environments/benchmarks/tblite/tblite_env.py` ? `adapt later`
- `environments/benchmarks/terminalbench_2/__init__.py` ? `adapt later`
- `environments/benchmarks/terminalbench_2/default.yaml` ? `adapt later`
- `environments/benchmarks/terminalbench_2/run_eval.sh` ? `adapt later`
- `environments/benchmarks/terminalbench_2/terminalbench2_env.py` ? `adapt later`
- `environments/benchmarks/yc_bench/README.md` ? `adapt later`
- `environments/benchmarks/yc_bench/__init__.py` ? `adapt later`
- `environments/benchmarks/yc_bench/default.yaml` ? `adapt later`
- `environments/benchmarks/yc_bench/run_eval.sh` ? `adapt later`
- `environments/benchmarks/yc_bench/yc_bench_env.py` ? `adapt later`

### Other environment surfaces

- `environments/README.md` ? `adapt later`
- `environments/__init__.py` ? `adapt later`
- `environments/agent_loop.py` ? `adapt later`
- `environments/agentic_opd_env.py` ? `adapt later`
- `environments/hermes_base_env.py` ? `adapt later`
- `environments/hermes_swe_env/__init__.py` ? `adapt later`
- `environments/hermes_swe_env/default.yaml` ? `adapt later`
- `environments/hermes_swe_env/hermes_swe_env.py` ? `adapt later`
- `environments/patches.py` ? `adapt later`
- `environments/terminal_test_env/__init__.py` ? `adapt later`
- `environments/terminal_test_env/default.yaml` ? `adapt later`
- `environments/terminal_test_env/terminal_test_env.py` ? `adapt later`
- `environments/tool_context.py` ? `adapt later`
- `environments/web_research_env.py` ? `adapt later`

### Tool-call parsers

- `environments/tool_call_parsers/__init__.py` ? `adapt later`
- `environments/tool_call_parsers/deepseek_v3_1_parser.py` ? `adapt later`
- `environments/tool_call_parsers/deepseek_v3_parser.py` ? `adapt later`
- `environments/tool_call_parsers/glm45_parser.py` ? `adapt later`
- `environments/tool_call_parsers/glm47_parser.py` ? `adapt later`
- `environments/tool_call_parsers/hermes_parser.py` ? `adapt later`
- `environments/tool_call_parsers/kimi_k2_parser.py` ? `adapt later`
- `environments/tool_call_parsers/llama_parser.py` ? `adapt later`
- `environments/tool_call_parsers/longcat_parser.py` ? `adapt later`
- `environments/tool_call_parsers/mistral_parser.py` ? `adapt later`
- `environments/tool_call_parsers/qwen3_coder_parser.py` ? `adapt later`
- `environments/tool_call_parsers/qwen_parser.py` ? `adapt later`

## 8. High-value freestyle prototype donors for current ME-ANNA problems

- bounded isolated adjudication worker from delegation
- different-model conflict adjudicator from delegation config
- execute-code-style evidence packing and hidden intermediate processing
- pre/post LLM and tool hooks for semantic trace
- session search + raw transcript storage for failure-family replay
- skills / procedural memory as controller-owned proposal substrate

## 9. Surfaces to explicitly reject as owners

- SOUL / Hermes-native identity as ME-ANNA doctrine owner
- fresh-session cron semantics as ME-ANNA cognition
- isolated child agents as ME-ANNA inner selves
- external memory providers as semantic truth owners
- plugin/provider outputs directly committing visible answer truth
- red-teaming skill families as organism-core behavior owners

## Honest boundary

This matrix is exhaustive for the **requested categories** at shipped-surface level, driven by the current Hermes repo tree plus primary docs. It is still not a semantic census of every function, every tool parameter, every plugin hook implementation path, or every bundled skill file body.

