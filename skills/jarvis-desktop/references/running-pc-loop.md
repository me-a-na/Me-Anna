# Running-PC Loop (Decision Discipline)

Use this checklist each loop to avoid overcomplication.

## 1) Goal Lock

Write a one-line goal before acting.
Example: "Open Romeo chat and send hotfix8 APK."

If an action does not directly move this goal, do not do it.

## 2) Clue Card (from screenshot)

Extract only these fields:

- **Target**: what exact UI element should be interacted with now?
- **State**: what state is the app currently in?
- **Progress**: what changed since last screenshot?
- **Blocker**: what is preventing next direct step?

## 3) Next Action Rule

Choose the smallest action that resolves blocker or advances target.

Examples:
- Target row visible → click row center.
- Chat open but no attachment → paste file.
- Attachment preview visible → click send.

## 4) Anti-Overcomplication Guards

Do NOT:
- use Ctrl+A in app UIs unless explicitly needed,
- invoke global search if target is already visible,
- switch strategy without visual evidence,
- run multiple speculative actions in one loop.

## 5) Verification Rule

After each action, screenshot and answer:
- Did expected state appear? (yes/no)
- If no, what single blocker is visible now?

## 6) Escalation

If 3 loops in a row show no expected progress:
- stop,
- report blocker in one sentence,
- ask the user for one clarification or permission.
