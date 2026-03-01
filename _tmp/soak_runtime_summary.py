import json
import pathlib
import subprocess

status_path = pathlib.Path(r"C:\OpenClaw Brain FastLane\workspace\brain\_state\soak\sqlite-soak-latest.json")
status = json.loads(status_path.read_text(encoding="utf-8-sig"))

# process checks
pid = int(status.get("processId") or 0)
proc_alive = False
if pid > 0:
    out = subprocess.run(["powershell","-NoProfile","-Command",f"$p=Get-Process -Id {pid} -ErrorAction SilentlyContinue; if($p){{'alive'}}"], capture_output=True, text=True)
    proc_alive = "alive" in (out.stdout or "")

# body loop process id(s)
out2 = subprocess.run([
    "powershell",
    "-NoProfile",
    "-Command",
    "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match '\\brain\\tools\\body_v1_tick_once.py' -and $_.CommandLine -match '--loop' } | Select-Object -ExpandProperty ProcessId"
], capture_output=True, text=True)
loop_pids = [int(x.strip()) for x in (out2.stdout or "").splitlines() if x.strip().isdigit()]

print({
    "state": status.get("state"),
    "startedAt": status.get("startedAt"),
    "plannedEndAt": status.get("plannedEndAt"),
    "remainingSeconds": status.get("remainingSeconds"),
    "soakProcessId": pid,
    "soakProcessAlive": proc_alive,
    "bodyLoopPids": loop_pids,
    "statusPath": str(status_path),
    "logPath": status.get("logPath"),
})
