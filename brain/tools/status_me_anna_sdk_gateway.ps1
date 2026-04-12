param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace"
)

$ErrorActionPreference = "Stop"

$configPath = Join-Path $WorkspaceRoot "brain\config\me_anna_sdk_gateway.json"
if (-not (Test-Path -LiteralPath $configPath)) { throw "SDK gateway config missing: $configPath" }
$config = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json
$port = [int]$config.port
$healthUrl = [string]$config.healthUrl
$baseUrl = [string]$config.baseUrl

$processes = @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
  ($_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe') -and
  ([string]$_.CommandLine -like '*me_anna_sdk_gateway.py*') -and
  (([string]$_.CommandLine -like "*--port $port*") -or ([string]$_.CommandLine -like "*--port `"$port`"*"))
} | ForEach-Object {
  [ordered]@{
    pid = [int]$_.ProcessId
    name = [string]$_.Name
    commandLine = [string]$_.CommandLine
  }
})

$healthy = $false
$healthStatus = ""
if ($processes.Count -gt 0) {
  try {
    $resp = Invoke-WebRequest -Uri $healthUrl -UseBasicParsing -TimeoutSec 5
    if ($resp.StatusCode -eq 200) {
      $healthy = $true
      $healthStatus = [string]$resp.Content
    }
  } catch {
    $healthStatus = $_.Exception.Message
  }
}

[ordered]@{
  status = "PASS"
  running = ($processes.Count -gt 0)
  healthy = $healthy
  processCount = $processes.Count
  pids = @($processes | ForEach-Object { [int]$_.pid })
  port = $port
  baseUrl = $baseUrl
  healthUrl = $healthUrl
  healthStatus = $healthStatus
} | ConvertTo-Json -Depth 6
