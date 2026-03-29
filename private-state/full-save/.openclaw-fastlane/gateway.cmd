@echo off
rem OpenClaw Gateway (profile: fastlane, v2026.3.23-2)
set "TMPDIR=C:\Users\Ceausexu\AppData\Local\Temp"
set "OPENCLAW_STATE_DIR=C:\Users\Ceausexu\.openclaw-fastlane"
set "OPENCLAW_CONFIG_PATH=C:\Users\Ceausexu\.openclaw-fastlane\openclaw.json"
set "OPENCLAW_PROFILE=fastlane"
set "OPENCLAW_GATEWAY_PORT=18790"
set "OPENCLAW_SYSTEMD_UNIT=openclaw-gateway-fastlane.service"
set "OPENCLAW_WINDOWS_TASK_NAME=OpenClaw Gateway (fastlane)"
set "OPENCLAW_SERVICE_MARKER=openclaw"
set "OPENCLAW_SERVICE_KIND=gateway"
set "OPENCLAW_SERVICE_VERSION=2026.3.23-2"
"C:\Program Files\nodejs\node.exe" C:\Users\Ceausexu\AppData\Roaming\npm\node_modules\openclaw\dist\index.js gateway --port 18790
