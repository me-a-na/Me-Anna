---
name: backvoice-pretask-gate
description: "Enforce mandatory backvoice consultation before planning, coding, implementation, refactoring, architecture, debugging strategy, or brain-body/future-plan/scheduler mutations. Use when main is about to design or execute a technical task: run headvoice_direct_query first, capture advisory output, then proceed with explicit accept/reject/defer."
---

# Backvoice Pretask Gate

## 1) Require gate on these task classes

Apply this gate before any action in these classes:
- planning or multi-step strategy design
- coding, file edits, refactors, bugfix implementation
- architecture, migration, or rollout planning
- scheduler/cron/runtime-policy mutation
- brain-body access or future-plan changes

If uncertain, treat the task as gated.

## 2) Run preflight checkpoint

State:
- objective
- one bounded next action
- pass criteria

Do not execute implementation yet.

## 3) Query backvoice first

Run:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\headvoice_direct_query.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --question "<objective + constraints + request for concise plan/risk advice>" --source "skill-backvoice-pretask-gate"
```

Keep the question short and concrete.

## 4) Capture advisory evidence

After query returns, read:
- `brain/_state/body/headvoice/dreamer_text_latest.txt` (latest advisory)
- `brain/_state/body/headvoice/conversation_clean.md` (dispatch context)

Record `queryId`/`dispatchId` when available.

## 5) Apply decision contract

Explicitly decide one:
- **accept** advisory and execute
- **reject** advisory and execute alternative with reason
- **defer** execution and request one bounded follow-up

Main remains final execution authority.

## 6) Enforce timeout/failure behavior

If consultation fails or times out:
- mark status **BLOCKED** or **BYPASS** with explicit reason
- if urgency forces bypass, run only the minimum safe action
- schedule/perform post-hoc consult at first safe point

Never silently skip the gate.

## 7) Report in every gated turn

Include:
- one-line backvoice advisory summary
- one-line decision (`accept`/`reject`/`defer`) and why
- next bounded action
