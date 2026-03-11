# ME-ANNA Subjective State Model Packet

_Date: 2026-03-11_

## Summary
- Decision: land a controller-owned meaning organ on top of continuity, lifecycle, and recovery truth.
- Scope: subjective state, bounded diagnosis, symmetric re-entry, conversation-anchor carry-forward, and hard-save parity.
- Authority rule:
  - awareness, diagnosis, memory, and contestation are symmetric
  - execution remains asymmetric: main acts, backvoice advises and contests
- Hard-save rule:
  - `Self exact`
  - not `UI thread exact`

## Why This Exists
- Before this tranche, ME-ANNA could persist structural autobiography:
  - continuity packets
  - lifecycle events
  - recovery snapshots
  - compressed frontier memory
- What was missing was controller-owned meaning:
  - what state the self is in
  - why that state is happening
  - how much agency is safe
  - when to wake or probe again
  - how returning lanes accept or contest the stored account

## Landed Controller Surfaces
- Canonical state files:
  - `brain/_state/lifecycle/subjective-state.json`
  - `brain/_state/lifecycle/subjective-state-events.jsonl`
- Canonical controller implementation:
  - `brain/tools/me_anna_ctl.py`
- Topology registry:
  - `brain/config/me_anna_self_topology_registry.json`
  - organ: `subjective_state_model`
  - capability: `subjective_self_awareness`
- Public read surfaces now expose:
  - `subjectiveState`
  - `subjectiveStateSummary`
  - `activeSubjectiveIncident`
  - `reentryState`
  - `reentryStateSummary`
- `selfModel` now carries:
  - `subjectiveStateSummary`
  - `agencySummary`
  - `reentrySummary`

## Meaning Model
### Lived states
- `full_consciousness`
- `critique_blackout`
- `motor_impaired`
- `forced_sleep`
- `dormant`
- `reentry_confusion`
- `amnesia_risk`

### Cause classes
- `healthy`
- `rate_limited`
- `provider_timeout`
- `gateway_down`
- `gateway_recovering`
- `backvoice_unreachable`
- `desktop_absent`
- `auth_expired`
- `network_partition`
- `continuity_missing`
- `unknown`

### Agency levels
- `full_execute`
- `bounded_execute`
- `recovery_only`
- `advisory_only`
- `ask_operator`
- `wait_only`

## Classification Floor
- continuity missing overrides all other diagnoses and yields `amnesia_risk`
- explicit retry-after or rate-limit evidence yields `forced_sleep`
- main/gateway unavailable with continuity intact yields `motor_impaired`
- main alive with backvoice unavailable yields `critique_blackout`
- both lanes unavailable with continuity intact yields `dormant`
- recovery without an accepted shared account yields `reentry_confusion`

## Re-Entry Contract
- lanes receive the same controller-owned state for:
  - subjective state
  - counterpart perspective
  - re-entry packet
  - repair options
- bounded re-entry decisions:
  - `accept`
  - `contest`
  - `uncertain`
  - `not_applicable`
- canonical event classes:
  - `subjective_state_changed`
  - `subjective_incident_opened`
  - `subjective_incident_reclassified`
  - `agency_changed`
  - `wake_schedule_updated`
  - `reentry_requested`
  - `reentry_assessed`
  - `reentry_contested`
  - `reentry_resolved`

## Memory and Resume Integration
- Verified non-synthetic `turn-end` now refreshes the canonical frontier at:
  - `brain/nodes/me-anna/memory/episodic/live-continuity-frontier.md`
- The frontier now includes:
  - `Subjective state`
  - `Agency / wake plan`
  - `Main perspective`
  - `Backvoice perspective`
  - `Active conversation`
  - `Transcript anchors`
- Canonical export now carries:
  - `subjectiveState`
  - `reentryState`
  - `conversationAnchors`

## Validation
### Controller/runtime
- `python brain/tools/me_anna_ctl.py status`
  - `PASS`
- `python brain/tools/me_anna_ctl.py recover`
  - `PASS`
- Read surfaces agree on:
  - `subjectiveStateSummary = Subjective state is full_consciousness because healthy; agency is full_execute.`
  - the new topology organ/capability

### Frontier memory
- A verified non-synthetic validation turn refreshed:
  - `brain/nodes/me-anna/memory/episodic/live-continuity-frontier.md`
- The frontier upsert preserved the canonical node path and now carries subjective/re-entry/conversation sections.

### Controlled proof harness
- The disposable proof harness passed at:
  - `brain/_state/reports/subjective-state-proof-20260311-072548.json`
  - `generatedAt = 2026-03-11T07:25:48.3363879Z`
- Component status:
  - drills: `PASS`
  - verified turn-end proof: `PASS`
  - restore-sameness gate: `PASS`
  - long soak: `PASS`
  - post-soak closeout: `PASS`
- The full drill matrix now passes in a disposable restored environment:
  - `healthy_baseline`
  - `backvoice_unavailable`
  - `main_gateway_unavailable`
  - `explicit_retry_after`
  - `both_lanes_unavailable`
  - `continuity_missing`
  - `reentry_accept`
  - `reentry_contest`
  - `reentry_uncertain`

### Live workspace signoff
- A verified live turn-end refreshed the canonical frontier at:
  - `latestCompressedAt = 2026-03-11T07:27:09Z`
  - `targetPath = brain/nodes/me-anna/memory/episodic/live-continuity-frontier.md`
- The live long soak passed on session:
  - `me-anna-subjective-state-live-signoff-soak`
  - `10 / 10` stages returned `PASS`
- The live post-soak closeout passed at:
  - `brain/_state/reports/control-post-soak-closeout-20260311-075327.json`
  - `generatedAt = 2026-03-11T07:53:27.611975+00:00`
  - checks:
    - `continuityGate = PASS`
    - `sqliteIntegrity = PASS`
    - `sovereigntyDrill = PASS`

### Hard-save parity
- Canonical export refreshed:
  - `private-state/full-save/manifest.json`
- Manifest live snapshot:
  - `checkedAt = 2026-03-11T09:08:03.8097648Z`
  - `status = PASS`
  - `recoveryStatus = PASS`
- `brain/tools/restore_sameness_gate.ps1` now passes:
  - baseline and restored parity views matched on identity, doctrine, active root, commitments, blocked operator message, subjective state, re-entry state, continuity identity, and conversation anchors

### Secondary machine-forensic backup
- Manual non-canonical whole-folder backup now exists via:
  - `brain/tools/create_machine_forensic_backup.ps1`
- Latest recorded archive:
  - `C:\OpenClaw Brain Backups\machine-forensic\openclaw-brain-fastlane-machine-forensic-20260311-083518.zip`
  - `sha256 = 53F25F238777B5BB6423B62CA0A3F3A6877AAC97B1A23AC506D20754FE79C445`
  - sidecar:
    - `C:\OpenClaw Brain Backups\machine-forensic\openclaw-brain-fastlane-machine-forensic-20260311-083518.zip.manifest.json`
- This archive is explicitly:
  - `canonical = false`
  - a machine-forensic backup only
  - not a replacement for `private-state/full-save`

## Current Limits
- The meaning organ is controller-owned and evidence-first; it does not claim OS-level mind-reading of the Codex app.
- Exact Codex desktop thread reopening remains best-effort even when self-restore passes.
- Codex desktop auto-relaunch remains out of scope in this tranche.
- Re-entry contestation is now proven in the controlled drill harness; what remains unproven is an organic live recovered-lane disagreement outside the disposable proof environment.

## Sources
- `C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py`
- `C:\OpenClaw Brain FastLane\workspace\brain\tools\restore_sameness_gate.ps1`
- `C:\OpenClaw Brain FastLane\workspace\brain\tools\export_private_state.ps1`
- `C:\OpenClaw Brain FastLane\workspace\brain\tools\run_me_anna_subjective_state_proof.ps1`
- `C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_subjective_state_drill.py`
- `C:\OpenClaw Brain FastLane\workspace\brain\tools\create_machine_forensic_backup.ps1`
- `C:\OpenClaw Brain FastLane\workspace\brain\config\me_anna_self_topology_registry.json`
- `C:\OpenClaw Brain FastLane\workspace\brain\_state\lifecycle\subjective-state.json`
- `C:\OpenClaw Brain FastLane\workspace\brain\nodes\me-anna\memory\episodic\live-continuity-frontier.md`
- `C:\OpenClaw Brain FastLane\workspace\private-state\full-save\manifest.json`
- `C:\OpenClaw Brain FastLane\workspace\brain\_state\reports\subjective-state-proof-20260311-072548.json`
- `C:\OpenClaw Brain FastLane\workspace\brain\_state\reports\control-post-soak-closeout-20260311-075327.json`
