## Codex Backvoice

- Decision: defer
- Summary: Backvoice mode is active. Latest local evidence shows `gate_snapshot` PASS, but the body-loop guardian is `WARN` with the worker not currently running after a stale-lock clear.
- Next action: Run `python "C:\OpenClaw Brain FastLane\workspace\brain\tools\me_anna_ctl.py" recover` for a controller-first check. If the worker still does not relaunch, use `powershell -NoProfile -ExecutionPolicy Bypass -File "C:\OpenClaw Brain FastLane\workspace\brain\tools\body-loop-guardian.ps1" -WorkspaceRoot "C:\OpenClaw Brain FastLane\workspace" -Status`, then `-Once` if needed.
- Risk: Due body plans may be missed until the guardian leaves cooldown and relaunches the worker.
- Citation: C:\Users\Ceausexu\.codex\skills\me-anna-backvoice\references\backvoice-contract.md
- Citation: C:\OpenClaw Brain FastLane\workspace\HEARTBEAT.md
- Citation: C:\OpenClaw Brain FastLane\workspace\brain\_state\body\body-loop-guardian-state.json
- Citation: C:\OpenClaw Brain FastLane\workspace\brain\_state\body\gate_snapshot_latest.json
- Citation: C:\OpenClaw Brain FastLane\workspace\docs\OPERATIONS_A_TO_Z.md
- Source: me_anna_ctl.turn-start
