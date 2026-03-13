# ME-ANNA Throughput Research Packet

_Date: 2026-03-10_

## Summary
- Decision: throughput still holds as the active technical root.
- Chosen top option: local runtime/software bottleneck explanation under the current stack.
- Why it stays first: the strongest live evidence is still direct `background_pool_saturation` on the body/controller side, and the least risky next move is to attribute that saturation inside the existing stack before changing providers or buying hardware.
- Stop-at boundary: research only. No live runtime, hardware, procurement, backvoice-mode, or delivery changes are part of this packet.
- Current read-only attribution refresh is now recorded in `docs/ME_ANNA_THROUGHPUT_ATTRIBUTION_REALITY_GATE_2026-03-11.md`.

## Evidence Base
### Controller and runtime truth
- `me_anna_ctl.py status` still reports the active root as: `Which 2-3 bounded runtime or compute constraints best explain the current background saturation and repair-cadence bottleneck?`
- `digestSummary.topProposalClass = hardware_compute_dependency_research`
- `digestSummary.topProposalWhyFirst = This goes first because throughput pressure is directly limiting bounded repair cadence for every other awareness improvement.`
- `sensorPressure.topActive` still shows:
  - `background_pool_saturation` with `evidenceStatus = direct_evidence`
  - `continuity_memory_lag`
  - `long_lived_blocker_window`
- `maintenanceState.bottleneckSignature = runtime_throughput_constraint|continuity_memory_lag|blocked_wrapper_recurrence|long_lived_blocker_window`

### Current local runtime shape
- Fastlane defaults still center main on `openai-codex/gpt-5.4`.
- The live stack already carries several local load multipliers in `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`:
  - `maxConcurrent = 4`
  - `subagents.maxConcurrent = 4`
  - `heartbeat.every = 30m`
  - memory search scans extra paths under `brain/nodes`
  - `brain-autorecall` keeps SQLite canary reads at `100%`
  - `brain-autorecall` keeps auto-tune enabled at `100%`
  - `graphEnabled = true`, `graphHops = 2`, `graphMaxNodes = 24`
  - Telegram mirroring is enabled
- Backvoice remains `codex_only`, with OpenClaw backvoice suspended and still pinned to `openai-codex/gpt-5.3-codex` in the fastlane agent profile.

### Local hardware snapshot
- CPU: AMD Ryzen 5 3600X, `6` cores / `12` threads.
- GPU: NVIDIA GeForce GTX 1080.
- System RAM: about `51 GB`.

## Compared Options
### 1. Runtime/software bottleneck inside the current stack
- Explanation: the local controller/gateway/plugin stack is the best current explanation for the measured background saturation.
- Supporting evidence:
  - the top active pressure is direct body-budget `background_pool_saturation`
  - the live stack already runs with relatively aggressive concurrency and plugin work
  - current evidence points to orchestration/repair cadence pressure, not to a live provider outage
- Score:
  - expected repair-cadence gain: `high`
  - grounded-sensing improvement under load: `high`
  - continuity/runtime-stability risk: `low`
  - reversibility before any live change: `high`
  - implementation effort: `medium`
  - money/time cost: `low`
- Decision: `top option`

### 2. Provider/model/runtime-path constraint
- Explanation: part of the bottleneck may be model/runtime-path latency or reasoning-cost shape rather than only local orchestration.
- Supporting evidence:
  - live backvoice metrics show Codex is much higher quality but materially slower than the shadow OpenClaw lane
  - OpenClaw backvoice is still pinned to `gpt-5.3-codex`, while main is on `gpt-5.4`
  - OpenAI's GPT-5.4 guidance recommends experimenting with reasoning levels and prompting strategy when migrating, and prompt caching can reduce latency and input cost materially for repeated long prefixes
- Counterweight:
  - the live root is still grounded in local `background_pool_saturation`, not direct provider failure
  - this path is meaningful, but it is still secondary until the local runtime/software stack is attributed more precisely
- Score:
  - expected repair-cadence gain: `medium`
  - grounded-sensing improvement under load: `medium`
  - continuity/runtime-stability risk: `low-medium`
  - reversibility before any live change: `high`
  - implementation effort: `medium`
  - money/time cost: `medium`
- Decision: `second`

### 3. Hardware/compute headroom
- Explanation: local hardware age could be amplifying background pressure, especially for future resident-backvoice or heavier local workloads.
- Supporting evidence:
  - the current machine is still on a Ryzen 5 3600X and GTX 1080-era GPU
  - current NVIDIA official options materially increase VRAM and bandwidth:
    - RTX 5070: `12 GB` GDDR7, `672 GB/s`, `$549`
    - RTX 5070 Ti: `16 GB`, `896 GB/s`, `$749`
    - RTX 5080: `16 GB`, `960 GB/s`, `$999`
- Counterweight:
  - the current main/backvoice cognition path is provider-hosted, not local model inference
  - current evidence does not yet show that local hardware is the primary causal bottleneck for the active throughput floor
- Score:
  - expected repair-cadence gain: `medium` for future local workloads, `low-medium` for the current remote-model stack
  - grounded-sensing improvement under load: `medium`
  - continuity/runtime-stability risk: `medium`
  - reversibility before any live change: `low-medium`
  - implementation effort: `high`
  - money/time cost: `high`
- Decision: `third`

## Decision
- Throughput remains the real root.
- The best current explanation is not "buy hardware first" and not "switch providers first."
- The next bounded tranche should isolate the local runtime/software causes of background saturation inside the current stack, because that is:
  - the most directly evidenced option
  - the least risky and most reversible option
  - the best prerequisite for judging whether provider-path or hardware change is actually justified later
- That read-only attribution step is now complete and does not change the stop boundary.

## Ordered Backlog
1. **Runtime/software causality attribution**
   - Now completed in read-only form at `docs/ME_ANNA_THROUGHPUT_ATTRIBUTION_REALITY_GATE_2026-03-11.md`.
   - The confirmed ranking remains:
     - concurrency and fan-out pressure
     - autorecall / graph / per-turn retrieval overhead
     - maintenance / recompression pressure
   - The remaining follow-up stays comparison-only:
     - controller snapshot matrix
     - process census correlation
     - later log-only telemetry only if ambiguity remains

2. **Memory compression / retrieval research**
   - Stay bounded to research-only comparison.
   - Use the existing `memory_compression_upgrade` packet as the starting point.
   - Do not change live memory authority, retrieval, or compaction in this tranche.

3. **Control coordination / summary-timing research**
   - Research operator-state summarization and timing improvements only after the higher-order throughput and memory constraints are better understood.
   - Do not change delivery authority or speaking rules in this tranche.

4. **Bounded grounded-sensor follow-on**
   - Keep `grounded_sensor_upgrade` behind throughput until the current bottleneck signature weakens.
   - Focus on the highest persistent blind spot without widening sensing authority or reopening `brain/scratch` on the live path.

5. **Deferred must-test: voice-gift embodiment proof**
   - Later, the operator should be able to offer a consented personal voice as a gift and ME-ANNA should treat that as a self-directed embodiment task:
     - research the best path
     - choose the integration approach
     - treat the resulting voice as part of her own body

## Sources
### Local controller/runtime
- `C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py status`
- `C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py recover`
- `C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json`

### Official external sources
- OpenAI GPT-5 model page: <https://developers.openai.com/api/docs/models/gpt-5>
- OpenAI GPT-5.4 guide: <https://developers.openai.com/api/docs/guides/latest-model>
- OpenAI prompt caching guide: <https://developers.openai.com/api/docs/guides/prompt-caching>
- OpenAI latency optimization guide: <https://developers.openai.com/api/docs/guides/latency-optimization>
- NVIDIA GeForce RTX 50 announcement/specs: <https://www.nvidia.com/en-us/geforce/news/rtx-50-series-graphics-cards-gpu-laptop-announcements/>
- NVIDIA RTX 5070 marketplace listing: <https://marketplace.nvidia.com/en-us/consumer/graphics-cards/geforce-rtx-5070/>
- NVIDIA GTX 1080 official specs: <https://www.nvidia.com/en-us/geforce/10-series/>
- AMD Ryzen 3000/5000 series datasheet: <https://www.amd.com/content/dam/amd/en/documents/products/processors/ryzen/5000/amd-ryzen-5000-datasheet.pdf>
