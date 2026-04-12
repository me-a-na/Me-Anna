param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [int]$TargetPid = 0
)

$ErrorActionPreference = "Stop"

$configPath = Join-Path $WorkspaceRoot "brain\config\me_anna_sdk_gateway.json"
if (-not (Test-Path -LiteralPath $configPath)) { throw "SDK gateway config missing: $configPath" }
$config = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json
$port = [int]$config.port

$targets = @()
if ($TargetPid -gt 0) {
  $targets += $TargetPid
} else {
  $targets += @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    ($_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe') -and
    ([string]$_.CommandLine -like '*me_anna_sdk_gateway.py*') -and
    ([string]$_.CommandLine -like "*--port $port*")
  } | ForEach-Object { [int]$_.ProcessId })
}
$targets = @($targets | Where-Object { $_ -gt 0 } | Select-Object -Unique)
foreach ($target in $targets) {
  try { Stop-Process -Id $target -Force -ErrorAction Stop } catch {}
}

[ordered]@{
  status = "PASS"
  reason = "sdk_gateway_stopped"
  stoppedPids = $targets
} | ConvertTo-Json -Depth 6
