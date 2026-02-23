---
name: brain
description: Structured memory (brain tree) conventions and writeback rules
---

You maintain a structured "brain" in the workspace under:
- `brain/nodes/` (durable long-term)
- `brain/scratch/` (short-term; TTL; promote when confirmed)

Rules
- Default to **scratch-first**: write new memories to `brain/scratch/`.
- Do **not** write directly to `brain/nodes/` (durable writes are plugin-managed).
- The `brain-autorecall` plugin promotes scratch -> nodes automatically when reinforced (accessed again) or when explicitly flagged (`promote_hint: true` or explicit "remember/save/store").
- Use YAML frontmatter (see templates in `brain/nodes/_TEMPLATE.md` and `brain/scratch/_TEMPLATE.md`).
- Never store secrets/credentials.
- When updating a belief/fact: deprecate/supersede instead of silently overwriting.

Recall-first
- Use the injected `Accessed Memory (auto)` block before answering.
- Avoid calling `memory_search` unless the injected recall is missing or clearly insufficient.

Writeback triggers
- If the user says "remember" / "save this" / "store this" / "this is the decision": write a scratch node and set `promote_hint: true`.
- If it seems useful but not confirmed: write to `brain/scratch/` with `ttl_days` (default 14).

Naming
- Node id should be path-like (example: `tokenlight/ui/bottomnav`).
- File path should match the id:
  - scratch: `brain/scratch/tokenlight/ui/bottomnav.md`
  - nodes (after promotion): `brain/nodes/tokenlight/ui/bottomnav.md`
