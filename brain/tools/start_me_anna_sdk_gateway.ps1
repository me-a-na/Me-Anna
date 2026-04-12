param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace"
)

$ErrorActionPreference = "Stop"

$configPath = Join-Path $WorkspaceRoot "brain\config\me_anna_sdk_gateway.json"
$scriptPath = Join-Path $WorkspaceRoot "brain\tools\me_anna_sdk_gateway.py"
if (-not (Test-Path -LiteralPath $configPath)) { throw "SDK gateway config missing: $configPath" }
if (-not (Test-Path -LiteralPath $scriptPath)) { throw "SDK gateway script missing: $scriptPath" }
$config = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json
if ([string]$config.gatewayMode -ne "custom") { throw "SDK gateway config is not in custom mode." }
$gatewayHost = [string]$config.host
$port = [int]$config.port
$baseUrl = [string]$config.baseUrl

$existing = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
  ($_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe') -and
  ([string]$_.CommandLine -like '*me_anna_sdk_gateway.py*') -and
  ([string]$_.CommandLine -like "*--port $port*")
} | Select-Object -First 1

if ($null -ne $existing) {
  [ordered]@{
    status = "PASS"
    reason = "sdk_gateway_already_running"
    gatewayMode = "custom"
    host = $gatewayHost
    port = $port
    baseUrl = $baseUrl
    pid = [int]$existing.ProcessId
  } | ConvertTo-Json -Depth 6
  return
}

$python = (Get-Command pythonw.exe -ErrorAction SilentlyContinue | Select-Object -First 1)
if ($null -eq $python) {
  $python = (Get-Command python.exe -ErrorAction SilentlyContinue | Select-Object -First 1)
}
if ($null -eq $python) { throw "python executable not found on PATH" }

$argumentLine = "`"$scriptPath`" --workspace `"$WorkspaceRoot`" --host $gatewayHost --port $port"

$proc = Start-Process -FilePath $python.Source `
  -ArgumentList $argumentLine `
  -PassThru `
  -WorkingDirectory $WorkspaceRoot `
  -WindowStyle Hidden

$deadline = (Get-Date).AddSeconds(20)
$healthy = $false
while ((Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds 500
  try {
    $healthUrl = [string]$config.healthUrl
    if ([string]::IsNullOrWhiteSpace($healthUrl)) { $healthUrl = "http://$gatewayHost`:$port/health" }
    $resp = Invoke-WebRequest -Uri $healthUrl -UseBasicParsing -TimeoutSec 3
    if ($resp.StatusCode -eq 200) { $healthy = $true; break }
  } catch {}
}

$pythonUpdate = @"
import pathlib, sys
sys.path.insert(0, r"$WorkspaceRoot\brain\tools")
import me_anna_sdk_registry as reg
workspace = pathlib.Path(r"$WorkspaceRoot")
state = reg.load_sdk_runtime_state(workspace)
state.update({
    "gatewayConfigured": True,
    "gatewayMode": "custom",
    "gatewayBaseUrl": r"$baseUrl",
})
reg.write_sdk_runtime_state(workspace, state)
"@
$pythonUpdate | python - | Out-Null

[ordered]@{
  status = if ($healthy) { "PASS" } else { "FAIL" }
  reason = if ($healthy) { "sdk_gateway_started" } else { "sdk_gateway_health_timeout" }
  gatewayMode = "custom"
  host = $gatewayHost
  port = $port
  baseUrl = $baseUrl
  pid = [int]$proc.Id
} | ConvertTo-Json -Depth 6
