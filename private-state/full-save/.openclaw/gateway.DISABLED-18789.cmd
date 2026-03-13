@echo off
rem OpenClaw Gateway (v2026.2.6-3)
set PATH=C:\Python313\Scripts\;C:\Python313\;C:\WINDOWS\system32;C:\WINDOWS;C:\WINDOWS\System32\Wbem;C:\WINDOWS\System32\WindowsPowerShell\v1.0\;C:\WINDOWS\System32\OpenSSH\;C:\Program Files\NVIDIA Corporation\NVIDIA NvDLISR;C:\Program Files (x86)\NVIDIA Corporation\PhysX\Common;C:\Program Files\nodejs\;C:\ProgramData\chocolatey\bin;C:\Java\jdk-17\bin;C:\Program Files\Git\cmd;C:\Program Files (x86)\cloudflared\;C:\Program Files\Tailscale\;C:\Users\Ceausexu\AppData\Local\Microsoft\WindowsApps;C:\Users\Ceausexu\AppData\Roaming\npm;C:\Users\Ceausexu\AppData\Local\Programs\cursor\resources\app\bin;C:\Users\Ceausexu\AppData\Local\Programs\Microsoft VS Code\bin
set OPENCLAW_GATEWAY_PORT=18789
set OPENCLAW_SYSTEMD_UNIT=openclaw-gateway.service
set OPENCLAW_SERVICE_MARKER=openclaw
set OPENCLAW_SERVICE_KIND=gateway
set OPENCLAW_SERVICE_VERSION=2026.2.6-3
"C:\Program Files\nodejs\node.exe" C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw\dist\index.js gateway --port 18789
