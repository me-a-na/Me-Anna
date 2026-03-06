@echo off
rem OpenClaw Gateway (profile: fastlane-backvoice, v2026.2.6-3)
set PATH=C:\Python313\Scripts\;C:\Python313\;C:\WINDOWS\system32;C:\WINDOWS;C:\WINDOWS\System32\Wbem;C:\WINDOWS\System32\WindowsPowerShell\v1.0\;C:\WINDOWS\System32\OpenSSH\;C:\Program Files\NVIDIA Corporation\NVIDIA NvDLISR;C:\Program Files (x86)\NVIDIA Corporation\PhysX\Common;C:\ProgramData\chocolatey\bin;C:\Java\jdk-17\bin;C:\Program Files\Git\cmd;C:\Program Files (x86)\cloudflared\;C:\Program Files\Tailscale\;C:\Program Files\nodejs\;C:\Program Files\GitHub CLI\;C:\Users\Ceausexu\AppData\Local\Microsoft\WindowsApps;C:\Program Files\nodejs;C:\Users\Ceausexu\AppData\Local\Programs\cursor\resources\app\bin;C:\Users\Ceausexu\AppData\Local\Programs\Microsoft VS Code\bin;C:\Users\Ceausexu\AppData\Local\Microsoft\WinGet\Links;C:\Users\Ceausexu\AppData\Roaming\npm
set OPENCLAW_PROFILE=fastlane-backvoice
set OPENCLAW_STATE_DIR=C:\Users\Ceausexu\.openclaw-fastlane-backvoice
set OPENCLAW_CONFIG_PATH=C:\Users\Ceausexu\.openclaw-fastlane-backvoice\openclaw.json
set OPENCLAW_GATEWAY_PORT=18789
set OPENCLAW_GATEWAY_TOKEN=zs8tuexeactq1FSwJf-wJt1KWn5MXxLc
set OPENCLAW_SYSTEMD_UNIT=openclaw-gateway-fastlane-backvoice.service
set OPENCLAW_SERVICE_MARKER=openclaw
set OPENCLAW_SERVICE_KIND=gateway
set OPENCLAW_SERVICE_VERSION=2026.2.6-3
"C:\Program Files\nodejs\node.exe" C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw\dist\index.js gateway --port 18789
