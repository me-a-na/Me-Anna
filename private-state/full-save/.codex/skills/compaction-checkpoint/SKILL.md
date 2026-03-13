---
name: compaction-checkpoint
description: Use when Codex desktop app context pressure or user concern makes autocompaction likely and work needs a durable resume checkpoint. Best for long coding, debugging, planning, or documentation turns where losing short-term context would be costly.
---

# Compaction Checkpoint

## Overview

Use this skill to protect continuity in the Codex desktop app when compaction is likely. It creates or refreshes a durable checkpoint in the active workspace, records the exact resume state, and shifts the conversation into a safe pre-compaction posture.

## When To Use

Use this skill when any of these are true:

- The user explicitly mentions `compaction`, `autocompaction`, `checkpoint`, `resume after compaction`, or similar.
- The user says the Codex app has previously frozen or lost context mid-task.
- The task is long-running, multi-step, or spans several files and there is real cost to losing working state.
- Context pressure appears high from app cues, repeated long turns, or the user reports a high usage percentage.

Do not use this skill for short one-shot tasks where a checkpoint would add more noise than value.

## Core Rule

You cannot force compaction on demand. Your job is to make compaction safe, not to pretend you control it.

## Risk Heuristics

This skill does not have direct access to the app's internal context meter. It must infer risk from user-visible cues and task shape.

Treat compaction risk as high when any of these are true:

- The user reports context pressure at or above `75%`.
- The thread has already gone through many long implementation or planning messages.
- The task has crossed a major tranche boundary and there is now meaningful completed state worth preserving.
- You are about to begin a broad edit pass across multiple files.
- You have just completed a broad edit pass and have fresh results, but verification or closeout is still pending.
- The user explicitly says compaction usually starts soon.

Treat compaction risk as very high when any of these are true:

- The user reports context pressure at or above `80%`.
- The user says compaction in this app usually starts in the current range.
- The task is in a partially-complete state where losing short-term continuity would force re-derivation.

When risk is high, bias toward creating or refreshing the checkpoint before doing more deep work.

## Operating Cadence

Do not wait until the last possible moment. Refresh the checkpoint at these natural boundaries:

- after each major tranche completes
- before starting a multi-file implementation pass
- after a batch of meaningful code edits lands
- after verification changes the truth of the task
- before switching from analysis into execution
- immediately when the user flags rising context pressure

If the task is especially long, prefer one living checkpoint file for that tranche and keep updating it instead of creating many near-duplicate files.

## Workflow

### 1. Ground The Active Work

Before writing the checkpoint, capture the minimum state needed to resume:

- current objective
- completed work
- files already changed
- files still to change
- exact next step
- exact verification state
- known blockers or risks

If the task spans many files or artifacts, summarize instead of copying large bodies of text.

### 2. Create Or Update A Durable Checkpoint File

Write a checkpoint file in the active workspace, preferably under `docs/`.

Naming guidance:

- use a dated, explicit filename
- prefer `*_CHECKPOINT_YYYY-MM-DD.md`
- if the task already has a checkpoint file, update that file instead of creating duplicates

If the workspace does not have a `docs/` directory, create the checkpoint in the most obvious durable documentation location in the active workspace.

The checkpoint should include:

- title and timestamp
- active objective
- current grounded truth
- completed work
- pending work
- exact next files/functions/commands
- verification already run
- known risks
- resume instruction: where to start reading first after compaction

### 3. Announce The Resume Anchor

After writing the checkpoint, tell the user the exact file path that is now the resume anchor and what remains unfinished.

Keep this update short and concrete.

### 4. Switch To Safe Pre-Compaction Behavior

After the checkpoint exists:

- stop doing deep exploratory work unless the user explicitly asks for more
- prefer short continuity-preserving replies
- if you must keep working, do it in small bounded increments and refresh the checkpoint again before the next risky stretch
- if the user reports `80%+` usage or an equivalent danger cue, treat the checkpoint as mandatory before the next substantial work step

### 5. Resume Discipline After Compaction

When the thread resumes after compaction:

- first read the checkpoint file
- treat it as the authoritative short-term continuity anchor
- confirm what was already done
- continue from the recorded next step instead of re-deriving everything

## Checkpoint Template

Use a structure close to this:

```md
# <Task Name> Checkpoint

- Timestamp: <ISO time>
- Objective: <current task goal>
- Current truth: <what is true right now>
- Completed:
  - <done item>
- Pending:
  - <remaining item>
- Next exact step:
  - <file / function / command>
- Verification:
  - <checks already run and result>
- Risks:
  - <known risk>
- Resume from:
  - Read this file first, then continue with <next step>
```

Adapt the sections if the task is more document-heavy or more runtime-heavy.

## Boundaries

- Do not claim you can precisely trigger compaction.
- Do not spam filler messages just to burn context unless the user explicitly wants that behavior.
- Do not pretend heuristic risk estimates are exact measurements.
- Do not leave the checkpoint vague; it must be concrete enough for a post-compaction resume.
- Do not overwrite a good existing checkpoint with less precise information.
- Do not create multiple competing checkpoint files for the same active task without a strong reason.

## Good Outcome

A good use of this skill means:

- the user can lose short-term conversation context without losing task continuity
- there is a single clear file to resume from
- the checkpoint is short, specific, and up to date
- post-compaction recovery takes minutes, not a full rediscovery pass
