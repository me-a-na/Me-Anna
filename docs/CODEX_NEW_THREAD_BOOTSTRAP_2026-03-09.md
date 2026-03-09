## New Codex Thread Bootstrap Prompt

Paste the block below into the new Codex thread.

```text
Use `me-anna-backvoice` for this controller-first runtime pass.

Continue from branch `codex/me-anna-private-save-2026-03-08` at commit `2409288`.

Do not start by reading the entire roadmap. Bootstrap in this exact order:

1. Read:
- `C:\OpenClaw Brain FastLane\workspace\docs\CODEX_THREAD_HANDOFF_2026-03-09.md`
- `C:\OpenClaw Brain FastLane\workspace\docs\ME_ANNA_CONSCIOUSNESS_CHECKPOINT_ROADMAP.md`

2. From the roadmap, read only these sections first:
- `## Current Floor`
- `## Immediate Next Work`
- read `## Preserved Frontier Note` only if needed for historical context

3. Then probe live controller truth:
- `python C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py status`
- `python C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py recover`

4. Then run:
- `git -C "C:\OpenClaw Brain FastLane\workspace" status --short`

Important assumptions to keep:
- OpenClaw fastlane runtime is on `gpt-5.4`
- reasoning should stay `xhigh` by default
- backvoice remains `codex_only`
- continuity packet layer is already functionally landed
- `status` and `recover` continuity selector mismatch was already fixed
- proposal-usefulness seam around `topProposalWhyFirst` was already closed
- continuity is no longer the active missing feature unless live probes now contradict that

Current known floor to verify, not re-invent:
- active root should still be: `Is gate_snapshot a true runtime regression or a bookkeeping split?`
- blocked operator message should still be blocked/unsent
- continuity packet state should be fresh and required-first
- current frontier should be throughput / repair pressure, stale-lock/soak behavior, or another live bottleneck exposed by probes

Do not re-fix old closed issues unless the live probes show regression.

Before any new code changes:
- restate the current live floor
- restate what is already implemented
- identify the single next bounded bottleneck
- update the roadmap immediately after any landed tranche, before running long gates

Also note:
- the repo still contains many untracked scratch/runtime artifacts under `brain/scratch/...` and `brain/nodes/me-anna/...`
- do not treat untracked scratch as committed truth by default
- use code on disk + roadmap + live controller probes as authority, not old chat history

If “strict mode” comes up:
- it refers to PowerShell `Set-StrictMode -Version Latest` object/property strictness in runtime/soak scripts
- not autonomy-policy strictness

Your first output in the new thread should be:
1. the confirmed current live floor
2. what is already implemented and should not be reworked
3. the next single bounded tranche to do
```

### Intent
- This bootstrap is optimized for minimal context waste.
- It gives the new thread implemented-state truth first, then current-floor truth, then live probes.
- It avoids rereading the full roadmap until the thread actually needs historical detail.
