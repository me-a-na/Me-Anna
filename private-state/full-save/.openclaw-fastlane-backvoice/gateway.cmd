@echo off
rem OpenClaw Backvoice Gateway (profile: fastlane-backvoice)
set "TMPDIR=C:\Users\Ceausexu\AppData\Local\Temp"
set "OPENCLAW_STATE_DIR=C:\Users\Ceausexu\.openclaw-fastlane-backvoice"
set "OPENCLAW_CONFIG_PATH=C:\Users\Ceausexu\.openclaw-fastlane-backvoice\openclaw.json"
set "OPENCLAW_PROFILE=fastlane-backvoice"
set "OPENCLAW_GATEWAY_PORT=18789"
set "OPENCLAW_MACHINE_DISPLAY_NAME=Backvoice"
set "OPENCLAW_MDNS_HOSTNAME=backvoice"
set "OPENCLAW_SYSTEMD_UNIT=openclaw-backvoice-gateway-fastlane.service"
set "OPENCLAW_WINDOWS_TASK_NAME=OpenClaw Backvoice Gateway (fastlane)"
set "OPENCLAW_SERVICE_MARKER=openclaw"
set "OPENCLAW_SERVICE_KIND=backvoice-gateway"
set "OPENCLAW_SERVICE_VERSION=2026.3.27"
"C:\Program Files\nodejs\node.exe" C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw\dist\index.js gateway --port 18789
