# ME-ANNA Repo Git Maintenance

## Why this exists

The workspace repo can grow very large without ordinary source history being the main problem.
The most likely culprit is local Git LFS media cache under:

- `workspace/.git/lfs`

In the real April 1, 2026 cleanup, `.git/lfs` was about `68 GB` while normal git objects were about `2 GB`.

## Rule

Never delete `.git` directly.

When repo size spikes:

1. inspect `workspace/.git/lfs` first
2. run the repo maintenance script in report mode
3. only then run the apply mode if the report confirms reclaimable LFS cache

## Script

Path:

- `brain/tools/repo_git_maintenance.ps1`

Report only:

```powershell
powershell -ExecutionPolicy Bypass -File .\brain\tools\repo_git_maintenance.ps1
```

Apply cleanup:

```powershell
powershell -ExecutionPolicy Bypass -File .\brain\tools\repo_git_maintenance.ps1 -Apply
```

JSON output:

```powershell
powershell -ExecutionPolicy Bypass -File .\brain\tools\repo_git_maintenance.ps1 -Json
```

## What the script does

Report mode:

- measures `.git`, `.git/lfs`, `.git/objects`, and `.git/worktrees`
- runs `git count-objects -vH`
- runs `git lfs prune --dry-run`
- changes nothing

Apply mode:

- runs `git lfs prune`
- runs `git worktree prune --expire now`
- runs `git gc --prune=now`
- prints before/after sizes and recovered space

## When to use it

Use it after:

- large LFS fetches
- large clone/import phases
- handoff/archive work that touched the repo a lot
- any time `.git` size looks abnormal

## What not to do

- do not delete `.git`
- do not delete `.git/lfs` manually
- do not package `.git` into handoff archives unless explicitly required
- do not assume repo growth is normal source history before checking LFS

## Open-source guidance

This follows the standard Git and Git LFS maintenance shape:

- `git gc` cleans unnecessary files and optimizes the local repository:
  - [git-gc documentation](https://git-scm.com/docs/git-gc)
- `git lfs prune` is the first safe reclaim step when LFS media cache is the thing that exploded

## Current boundary

This is manual maintenance, not an automatic runtime task.
Do not wire it into ME-ANNA hot paths or runtime guardians.
