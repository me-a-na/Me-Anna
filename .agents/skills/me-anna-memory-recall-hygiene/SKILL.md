---
name: me-anna-memory-recall-hygiene
description: Investigate durable semantic capture and recall quality in ME-ANNA. Use when the system stores the wrong thing, recalls question echoes instead of answer-bearing facts, or needs write-policy/ranking fixes for self-memory and durable semantics. Do not use for generic database administration.
---

# ME-ANNA Memory and Recall Hygiene

## Use this skill when

- a memory route is correct but the recalled content is poor
- question echoes outrank answer-bearing facts
- durable semantic recall misses despite prior answers existing
- memory policy, consolidation, supersede, or contradiction rules need adjustment
- restore/rollback-safe memory semantics are in scope

## Do not use this skill when

- the main failure is route-family classification
- the problem is only runtime process health
- the task is a broad memory-system rewrite without evidence

## Workflow

1. Separate routing failure from memory-quality failure.
2. Inspect the write path:
   - what was captured
   - what should have been captured
   - what should have been excluded
3. Inspect the read path:
   - retrieval scope
   - ranking
   - binder obedience
   - controller truth vs advisory memory
4. Prefer the smallest fix:
   - write gating
   - question-echo quarantine
   - answer-bearing promotion
   - ranking tweak
   - contradiction/supersede rule
5. Re-test with the exact family that failed.

## Rules

- Do not broaden into a giant memory rewrite unless the evidence truly demands it.
- Durable memory should preserve answer-bearing truth, not merely repeat the user's question.
- Canonical selfhood should not be rewritten from reflection residue without policy and proof.
- Restore/rollback paths must not silently resurrect stale action-driving memory.

## Output contract

Return:
- routing vs memory diagnosis
- bad capture pattern
- smallest fix
- retrieval/ranking effect
- proof prompts or queries
- remaining risk
