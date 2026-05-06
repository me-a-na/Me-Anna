# ME-ANNA OpenClaw/Hermes/Claw Workbench Grounding

Date: 2026-05-06

## Purpose

Make the workbench rule explicit: OpenClaw first.

ME-ANNA already runs inside OpenClaw/FastLane. Do not assume that a new sidecar is required. If OpenClaw can provide the needed bounded code-task workbench capability, use or extend OpenClaw under ME-ANNA controller law. If OpenClaw cannot provide the capability cleanly, then adapt or import Hermes/Claw open-source machinery as bounded hands/tools only.

This document is a decision record, not an implementation.

## Current Truth

- ME-ANNA already runs inside OpenClaw/FastLane.
- OpenClaw is the current runtime body: gateway, sessions, model/tool/browser/delivery/service substrate.
- ME-ANNA controller remains identity, truth, speaker, and commit authority.
- OpenClaw capability must be audited before assuming Hermes, Claw Code, or any other system should be added.
- Existing ME-ANNA phase work remains valid as authority/proof/evidence infrastructure, not as a complete self-code workbench.

## Correction

- Do not assume a sidecar is needed.
- Workbench means a bounded code-task interface:
  - inspect files;
  - edit in a sandbox or worktree;
  - run tests;
  - produce a diff/proof bundle;
  - receive verifier feedback;
  - preserve rollback boundaries.
- Sidecar only as fallback: a sidecar is a deployment shape used only when OpenClaw cannot provide or safely host the required workbench interface.
- A workbench is not ME-ANNA's self. It is a bounded tool body under controller law.
- A proposal schema is not a workbench. SE-002 and SE-003 proved safety gates, not self-code readiness.

## Decision Tree

1. Audit OpenClaw's existing workbench capabilities first.
2. If OpenClaw already has the capability, wire it through ME-ANNA controller law.
3. If OpenClaw has partial capability, extend it locally inside the OpenClaw/ME-ANNA integration boundary.
4. If OpenClaw lacks or blocks the capability, adapt or import Hermes/Claw components.
5. If Hermes/Claw components are imported, they are hands/tools only. They never become ME-ANNA's self, speaker, truth owner, memory-law owner, due-content authority, or commit authority.

## Hermes/Claw Use

- Hermes provides the self-improvement/workflow pattern: agent loop, memory/session search, skills as procedural memory, cron mechanics, gateways, trajectories, and environments/evaluation.
- Claw Code provides the coding workbench pattern: CLI/tool loop, permissions, file/bash/edit/grep tools, sessions, skills/subagents/MCP surfaces, doctor/status checks, and parity harnesses.
- Both are reference/source candidates, not automatic replacements for OpenClaw or ME-ANNA.
- Any import requires build, license, runtime, security, and authority-boundary fit audit first.
- Any imported code or sidecar must emit proof artifacts that ME-ANNA controller can validate before live behavior changes.

## Boundaries

- No `no_agent`, script-only, direct stdout, or canned operator-facing due delivery.
- No bypass of P24-005: operator-facing timed tasks must wake ME-ANNA/Main/CTL and transport may send only after a committed ME-ANNA answer exists.
- No DreamerV3 activation.
- No P25 neural CfC activation.
- No more bespoke self-code prompt lanes as the primary strategy.
- No import before build/license/runtime fit audit.
- No sidecar, tool, cron job, gateway, Temporal task, dream/curiosity/imaginarium organ, or helper script may become speaker, truth owner, or direct due-content owner.

## Next Practical Road

1. OpenClaw-first fit audit:
   - inventory existing OpenClaw/FastLane tool, file, terminal, session, browser, delivery, permission, and proof surfaces;
   - identify what already supports a bounded code-task workbench;
   - identify what is missing or unsafe.
2. Hermes/Claw fit audit:
   - verify install/build/runtime viability;
   - verify license/copying status;
   - map reusable components to ME-ANNA controller law.
3. Workbench adapter design:
   - controller creates task dossier, law set, read/write scope, rollback boundary, and proof matrix;
   - workbench performs inspect/edit/test/diff only inside bounded scope;
   - verifier checks tests, doctrine, contamination, and rollback;
   - controller commits or rejects;
   - ME-ANNA speaks only from committed controller truth.
4. Trajectory bridge:
   - store clean task/action/observation/test/reward/proof trajectories;
   - feed P24/P25 readiness only from clean, filtered trajectories.

## Non-Goals

- This document does not install Hermes.
- This document does not import Claw Code.
- This document does not change OpenClaw runtime configuration.
- This document does not remove `obvious_timed_outbound`.
- This document does not implement the early structured Main/CTL timed-action contract.
- This document does not alter P24/P25 readiness or model activation.

## Verification Boundary

Documentation-only.

No service restart, no live model call, no Telegram proof, no runtime code mutation, and no new lexical semantic checks are required or allowed for this record.
