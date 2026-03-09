## Codex Thread Handoff (2026-03-09)

### Saved branch
- Branch: `codex/me-anna-private-save-2026-03-08`
- Commit: `2409288`

### What was just saved
- `brain/tools/me_anna_ctl.py`
- `brain/tools/me_anna_regression.ps1`
- `brain/tools/me_anna_soak_xhigh.ps1`
- `docs/ME_ANNA_CONSCIOUSNESS_CHECKPOINT_ROADMAP.md`
- tracked `commands log`
- tracked `brain/scratch/capture/395ffc5307bb.md`

### Current runtime floor
- OpenClaw fastlane runtime is on `gpt-5.4`.
- Keep reasoning at `xhigh` by default.
- Backvoice remains `codex_only`.
- Recovery was green at save time.
- Active root remained: `Is gate_snapshot a true runtime regression or a bookkeeping split?`
- The blocked operator message remained blocked/unsent.

### Continuity packet layer
- The continuity packet layer is functionally landed in `brain/tools/me_anna_ctl.py`.
- `status` and `recover` now agree on the same continuity packet and session metadata.
- Continuity packet truth is surfaced through:
  - `continuityState`
  - `latestContinuityPacket`
  - `continuityFreshness`
  - `continuitySourceLane`
  - `continuityExactTail`
  - `continuityDeltaSummary`
  - `continuityRequiredFirst`
  - `continuityFallbackUsed`
- The selector seam was fixed so `status` uses the same canonical continuity preference chain as `recover`.
- Session metadata was fixed on the packet object itself:
  - `continuitySessionKey`
  - `continuitySessionScope`

### Soak / lock / durability work already landed
- `me_anna_soak_xhigh.ps1` now writes pre-stage checkpoints before long stages start.
- Resume behavior was improved so an interrupted soak can resume from a concrete `stage_pending` checkpoint instead of leaving the active stage ambiguous.
- Idle-deliberation stale-lock work was patched:
  - stale lock classification on the runtime surface
  - clearer lock truth on status
  - recovery path for stale locks
- A real issue was discovered during soak:
  - some earlier continuity mismatches were caused by regression and soak mutating runtime in parallel
  - serial reruns reduced that noise

### Proposal usefulness work already landed
- Proposal ordering is live and explicit.
- Useful proposal fields now exist in the controller/runtime:
  - `bottleneckSignature`
  - `unblockCondition`
  - `topProposalWhyFirst`
  - `topProposalBottleneckSignature`
  - `topProposalUnblockCondition`
  - `deprioritizedProposals`
- The top proposal on the live floor was:
  - `hardware_compute_dependency_research`
- The live bottleneck signature at the time of the later probes was:
  - `runtime_throughput_constraint|continuity_memory_lag|blocked_wrapper_recurrence|long_lived_blocker_window`

### What is no longer the main bottleneck
- The continuity packet layer is no longer the active missing feature.
- The proposal-usefulness seam around `topProposalWhyFirst` was already closed on the live floor by the time of the last probes.

### What the next thread should do first
0. Read `docs/CODEX_NEW_THREAD_BOOTSTRAP_2026-03-09.md` and use it as the starting prompt.
1. Read `docs/ME_ANNA_CONSCIOUSNESS_CHECKPOINT_ROADMAP.md` tail.
2. Read this file.
3. Run `git status` in `C:\OpenClaw Brain FastLane\workspace`.
4. Probe live controller state:
   - `python brain/tools/me_anna_ctl.py status`
   - `python brain/tools/me_anna_ctl.py recover`
5. Take the next tranche from the live bottleneck, not from older roadmap guesses.

### Likely next frontier
- Throughput / repair pressure is the live frontier, not continuity truth.
- The likely next bounded areas are:
  - throughput / repair bottleneck research handoff
  - soak-driven bottleneck discovery
  - further stale-lock / second-drain truth if it still appears on the live floor

### Important roadmap discipline
- The historical `What’s next ...` block in the roadmap must remain verbatim.
- After each landed tranche:
  1. update the roadmap immediately
  2. then run gates
  3. do not rely on the Codex chat transcript as the only continuity source

### Caveat about this handoff
- This file captures the material implementation state and the main runtime conclusions from the thread.
- It does not guarantee every transient thought from the compacted Codex context.
- The authoritative truth is:
  - current code on disk
  - the saved commit `2409288`
  - the roadmap
  - direct live controller probes

### Strict mode note
- Earlier “strict mode” failures referred to PowerShell `Set-StrictMode -Version Latest` object/property strictness in the soak/runtime scripts.
- It did **not** refer to autonomy-policy strictness.
