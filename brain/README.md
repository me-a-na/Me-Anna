# Brain Store - Upgraded Lane Architecture

This directory is the lane-local knowledge and operations surface for the upgraded OpenClaw system.

## Structure

- `brain/nodes/` durable markdown memory nodes
- `brain/scratch/` short-lived working notes
- `brain/tools/` operational scripts and validators
- `brain/_state/` runtime state and evidence artifacts (not tracked in git)
- `brain/_backups/` local backup artifacts (not tracked in git)

## Important Distinction

This lane no longer represents the old JSON-only prototype model.
Current operation is evidence-driven and script-backed, with lane-isolated runtime state.

## What Belongs in Git

- deterministic tooling
- runbooks and policy docs
- curated durable memory nodes

## What Must Stay Out of Git

- live DB files
- soak logs, run logs, state snapshots
- local backup zips
- machine-local config outside repository root

## Node Guidance

- Use `brain/nodes/**` for durable decisions/facts/procedures.
- Use `brain/scratch/**` for temporary notes and promote only proven durable insights.
- Prefer small, focused nodes with clear titles and updated timestamps.
