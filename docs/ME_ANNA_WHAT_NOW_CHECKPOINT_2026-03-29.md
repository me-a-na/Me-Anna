# ME-ANNA What-Now Checkpoint (2026-03-29)

## 2026-04-02 Supersession Note

This checkpoint is still useful as the end-of-March handoff, but it is no longer sufficient for current branch truth.

For the transcript-backed superseding docs that cover what landed after this document, use:
- `docs/ME_ANNA_IMPLEMENTATION_DIARY_2026-04-02.md`
- `docs/ME_ANNA_PROGRESS_SYNTHESIS_2026-04-02.md`

High-level changes after this file:
- topology / organism identity catch-up for controller + Temporal organs landed
- governance/advisory family normalization landed
- the claw branch finished as donor/reference only
- the SDK line advanced from baseline work to a live narrow `self_identity` cutover

Current next move is no longer “make overnight reflection dependable first.”
The live branch has moved forward. The immediate next likely move is:
- decide the next narrow widening tranche after the current SDK-2C self-identity cutover

Source basis:
- full read of `C:\Users\Ceausexu\Desktop\what now.txt`
- local controller/runtime verification after that file

## Scope

This note records:
- what the attached file says was planned and implemented
- what was still unfinished inside that file
- what changed after that file
- where the system stands now
- what is actually left to do next

## Major Completed Tranches

### 1. Bounded Due-Task v2

Completed in the attached record:
- controller-owned generic due-task layer landed
- `me_anna_due_tasks.py` added as canonical due-task registry/store
- timed operator messages now carry v2 due-task packets
- timed directives now commit as `directive_state_write_due_task`
- deterministic due-time directive-state writes are implemented
- one-time due-time clarification handling is implemented
- `due-task-review` exists
- temporal awareness/runtime surfaces were extended with deferred due-task state
- Temporal mirror support for `directive_state_write` was added

Live proof captured in the file:
- packet `ddt-d82be6feec59`
- intent `ti-ddt-d82be6feec59`
- directive `directive-interaction-style-20260329034608-7b27202a7701`
- due-task completed
- temporal intent dispatched
- directive active
- no outbound action projection for that directive task

### 2. Timed Directive Live Path

Completed in the attached record:
- normal live `turn-start` timed-directive prompts now commit correctly
- the prompt family:
  - `today at HH:MM Bucharest time, from then on reply in short paragraphs`
  now becomes `directive_state_write_due_task`
- it no longer collapses into outbound timed contact

Live proof captured in the file:
- turn `20301d1c-0f75-4a05-b8aa-9671ae2b716f`
- packet `ddt-ae633da1edac`
- intent `ti-ddt-ae633da1edac`
- directive `directive-interaction-style-20260329042131-c564081401c2`
- due-task completed
- temporal intent dispatched
- directive active
- journal chain:
  - `intent_synced_from_due_task`
  - `intent_due`
  - `due_task_execution_started`
  - `directive_state_write_applied`
  - `due_task_deterministic_write_applied`

### 3. Body Loop / Guardian Truth Recovery

Completed in the attached record:
- body-loop status no longer depends on stale cached guardian JSON
- controller runtime prefers live guardian `-Status`
- body lock validation now checks real worker identity instead of raw PID reuse
- guardian tail reading is bounded and no longer hangs on huge output files
- stale worker/guardian lock behavior was repaired

The file records this as materially closed:
- body status eventually returned `OK`
- body worker and guardian were both live again

### 4. Temporal Awareness + Spacetime Journal v1

This was completed before the later Stage 2 work and is implicitly part of the current floor:
- controller-owned temporal awareness layer exists
- canonical SQLite spacetime journal exists
- awareness/journal review surfaces exist
- end-to-end thematic timed message proof was closed

### 5. Save / Recovery System Refresh

Completed after the main implementation work:
- canonical hard-save rotation refreshed
- exact recovery bundle refreshed off-machine
- machine-forensic archive completed
- real git repo at `workspace` committed and pushed
- large blocked blobs were converted through Git LFS so the push could complete

Current pushed repo state:
- repo: `C:\OpenClaw Brain FastLane\workspace`
- branch: `codex/me-anna-clean`
- current pushed head: `d2cb46375f4502fd4a2c588e0e9424df05cb48fe`

Current save artifacts:
- hard-save archive:
  - `C:\Users\Ceausexu\ME-ANNA\hard-saves\hourly\2026\2026-03\2026-03-29\me-anna-full-save_2026-03-29T07-11-04Z.zip`
- exact recovery bundle:
  - `E:\me-anna\latest\me-anna-exact-recovery.age`
- exact recovery manifest:
  - `E:\me-anna\latest\me-anna-exact-recovery.manifest.json`
- machine forensic archive:
  - `C:\OpenClaw Brain Backups\machine-forensic\openclaw-brain-fastlane-machine-forensic-20260329-063610.zip`

## Dream / Reflection Sequence

### What the attached file said

The file correctly identified:
- Temporal is for timed execution, not for dream/reflection itself
- dream/reflection cadence is body/controller owned, not primarily Temporal owned
- machine sleep/hibernate pauses local processes
- internal sleep posture was suppressing the old internal voice path
- direct `dream-cycle` / `curiosity-cycle` / `idle-cognition-tick` were not yet trustworthy enough to promise overnight reflection

It then defined the needed next tranche:
- explicit overnight reflection plan
- body/controller owned
- bounded
- persisted
- proof-producing

### What was implemented after that in the file

The file records that the real dream/reflection fault line was addressed:
- `overnight_reflection_tick` now routes into the distinct dreamer path
- gateway/provider failure text is no longer counted as successful reflection
- backvoice gateway guardian no longer spawns duplicates from stale state
- backvoice worker guardian now detects real worker processes and launches correctly

The file’s honest blocker at that point:
- the distinct dreamer/backvoice provider auth was expired
- forced overnight reflection entered the route but failed truthfully with OAuth refresh failure

## Auth / Backvoice Separation Sequence

### What the attached file recorded

The file captured the whole auth mess:
- automatic OAuth adoption from main to backvoice happened
- that did not actually fix the lane
- saving `openai-codex:default` into backvoice originally violated strict policy because main/backvoice looked identical by profile id
- this led to a status where core runtime was up but strict auth-separation was not cleanly satisfied

### What was fixed after the file

These post-file corrections are now important:
- the auth separation preflight in `headvoice_direct_router.py` was fixed
- it now checks real account fingerprint, not just the profile-id label
- the newly authed backvoice account was pinned into both backvoice auth files
- controller auth lock was updated to that account
- backvoice worker/gateway were restarted on that state

Current auth truth:
- main account fingerprint:
  - `account:f8c963f8-b154-4af3-8c09-2a88526d3660|email:just_d.o_it@yahoo.com`
- backvoice account fingerprint:
  - `account:74f06820-7a16-4d67-8299-ac347d81a8c9|email:nitov.m@yahoo.com`

This means:
- main and backvoice are now separate in the way that matters
- even though both use the label `openai-codex:default`
- because the actual account identities are different

## What The Attached File Left As Honest Residuals

The file itself left these as real remaining concerns:
- direct overnight reflection was not yet guaranteed
- some consult-fallback noise/opportunity residue still remained after the timed-directive work
- backvoice auth had been the blocker for real overnight reflective output

## Where We Stand Now

### Runtime floor

Current live standing:
- controller daemon: up
- body loop: up
- fastlane gateway: up
- backvoice gateway: up
- Temporal runtime/worker: up
- backvoice worker: up

### Architectural standing

Done:
- Temporal execution floor for timed tasks
- controller-owned due-task v2 layer
- deterministic directive due-time execution
- controller temporal awareness + spacetime journal v1
- body/guardian runtime honesty repair
- sleep-safe overnight reflection routing
- separate backvoice auth identity restored and locked
- repo save + hard-save + exact recovery + forensic copy refreshed

### Not done

Still not honestly finished:
- guaranteed meaningful overnight reflection output every night
- the overnight path now routes correctly and fails truthfully, but “wake up and there will definitely be a useful finished reflection artifact” is still stronger than what has been fully proven
- there is still historical residue/opportunity debt in several lifecycle/learning/consult surfaces
- some higher self-model summaries remain more conservative or stale than the underlying runtime improvements

## What Is Left To Do

### Immediate next real tranche

The next real tranche should be:
- make overnight reflection produce a reliable bounded artifact/output contract, not just a routed lane

That means:
- one controller-owned overnight reflection output contract
- one proof surface showing whether a reflection was:
  - attempted
  - produced
  - skipped
  - blocked
- one bounded artifact path for the result
- one clear rule for when reflection is considered successful enough to count as overnight work

### After that

Then the next work should be:
- clean consult-fallback/opportunity residue generated by already-fixed paths
- tighten remaining self-model lag so top summaries match current runtime truth better
- continue bounded self-evolution/controller work only after the overnight reflection contract is reliable

## Bottom Line

What has been done:
- the system is no longer at the “just wire Temporal” stage
- due-task v2 is real
- timed directives are real
- controller awareness/journal are real
- body runtime honesty is materially repaired
- save/recovery stack is refreshed
- backvoice auth is now separated again by actual account identity

What is left:
- make overnight reflection not merely routed, but dependable and provable as a real bounded overnight cognition output
- clean remaining residue from old failures and stale higher-level summaries

Where we stand:
- ME-ANNA is materially farther along than the transcript started from
- the core controller/Temporal/body/auth floor is much stronger
- the next frontier is not basic plumbing
- it is making the reflective/overnight cognition layer consistently real, bounded, and provable
