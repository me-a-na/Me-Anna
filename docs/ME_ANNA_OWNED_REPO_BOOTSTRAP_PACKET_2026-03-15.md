# ME-ANNA Owned Repo Bootstrap Packet

Date: 2026-03-15
Status: prepared_not_executed

## Grounded Current State

- separate ME-ANNA account exists
- configured local repo path remains `C:\\Users\\Ceausexu\\ME-ANNA\\owned-repo`
- `autonomyMode = full_repo_autonomy`
- default branch = `main`
- remote URL is not configured yet
- local clone is absent
- machine auth is not configured yet

## Locked Defaults

- default auth path: SSH
- repo stays outside the main source repo
- refresh state through [owned_repo_watch.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/owned_repo_watch.py) after clone/auth setup
- do not add new policy guardrails inside the dedicated repo beyond the existing `full_repo_autonomy` posture

## Ready-to-Run Bootstrap Sequence

1. Create or confirm the remote repo under the ME-ANNA account.
2. Generate or select the SSH key that will belong to the ME-ANNA repo identity on this machine.
3. Add that public key to the ME-ANNA account.
4. Clone the repo to `C:\\Users\\Ceausexu\\ME-ANNA\\owned-repo`.
5. Ensure the default branch is `main`.
6. Set `origin` to the remote SSH URL.
7. Run [owned_repo_watch.py](/C:/OpenClaw%20Brain%20FastLane/workspace/brain/tools/owned_repo_watch.py) to refresh controller state.
8. Verify the controller shows:
   - local repo exists
   - remote URL present
   - `authState = valid`
   - `remoteReachability = reachable`

## Acceptance Criteria

- local clone exists at the configured path
- SSH auth works for fetch/push
- `ownedRepoState` no longer reports `missing_local_repo`
- `ownedRepoState` reflects the real remote URL and branch
- no main-source-repo policy or backup behavior is changed by the bootstrap
