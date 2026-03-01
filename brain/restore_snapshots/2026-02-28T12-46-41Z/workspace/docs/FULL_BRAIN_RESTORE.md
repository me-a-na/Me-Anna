# FULL_BRAIN_RESTORE Mode

This mode provides reproducible snapshot/restore tooling for near-complete session continuity recovery.

## Goal

Allow restoring:

- workspace runtime brain state,
- OpenClaw session/state directories,
- active learning/runtime continuity artifacts,

without requiring gateway lifecycle actions during snapshot creation.

## Tools

### Snapshot

- `brain/tools/full_brain_snapshot.py`

Creates snapshot structure:

- `<snapshot>/manifest.json`
- `<snapshot>/workspace/**`
- `<snapshot>/openclaw-state/**`

Safe defaults:

- `--include-secrets` is **off** by default.
- Secrets (`openclaw.json`, `credentials`) are excluded unless explicitly enabled.
- A redacted config copy (`openclaw.json.redacted`) is always emitted for diagnostics.

No-spam trigger defaults:

- `--mode assistant`
- snapshot only if assistant-reply counter has advanced since last snapshot state.

Manual safe snapshot example:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\full_brain_snapshot.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\Ceausexu\.openclaw-fastlane" --out-root "C:\OpenClaw Brain FastLane\workspace\brain\restore_snapshots" --label "safe"
```

Local-only full replay (includes secrets):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\full_brain_snapshot.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\Ceausexu\.openclaw-fastlane" --include-secrets --label "local-full"
```

> Security note: never commit secret-including snapshots to remote git.

### Restore

- `brain/tools/full_brain_restore.py`

Dry-run example:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\full_brain_restore.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\Ceausexu\.openclaw-fastlane" --snapshot "C:\OpenClaw Brain FastLane\workspace\brain\restore_snapshots\<snapshot-id>"
```

Apply restore:

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\full_brain_restore.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\Ceausexu\.openclaw-fastlane" --snapshot "C:\OpenClaw Brain FastLane\workspace\brain\restore_snapshots\<snapshot-id>" --apply
```

Apply restore with secrets (only if snapshot includes them):

```powershell
python "C:\OpenClaw Brain FastLane\workspace\brain\tools\full_brain_restore.py" --workspace "C:\OpenClaw Brain FastLane\workspace" --state-dir "C:\Users\Ceausexu\.openclaw-fastlane" --snapshot "..." --restore-secrets --apply
```

## Git strategy recommendation

For reproducibility without secret leakage:

1. Keep `brain/_state/*` ignored for routine ops.
2. Commit curated durable memory + docs + tooling.
3. Store safe restore snapshots under a dedicated tracked folder when needed (`brain/restore_snapshots/`) or local-only path (`_tmp/...`) for test snapshots.
4. Use secret-inclusive snapshots only for local offline backup, not remote push.

## Scheduled full snapshots (current runtime)

A no-spam cron job is installed and currently configured to include secrets/profiles:

- id: `326ea4c2-c2b1-4439-8e8f-c2976b2ed2eb`
- name: `full-brain-snapshot-full`
- cadence: every 30 minutes
- trigger mode: assistant-activity based (no-op when no new assistant replies)
- includes: `--include-secrets`
- runlog: `brain/_state/body/full-brain-snapshot-runlog.jsonl`

> Operational caution: snapshot artifacts may contain credentials/tokens when this mode is active.

## What this does not guarantee

- Reattaching arbitrary external browser tabs from non-OpenClaw processes is not fully deterministic.
- It restores OpenClaw-side state/continuity artifacts; external app session policies still apply.
