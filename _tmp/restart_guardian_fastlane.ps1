$ErrorActionPreference = 'Stop'
$scriptPath = 'C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-port-guardian.ps1'
$workspace = 'C:\OpenClaw Brain FastLane\workspace'
$profile = 'fastlane'
$port = 18790
$taskName = 'OpenClaw Gateway Port Guardian (fastlane)'

$profileRx = ('-Profile\s+"?{0}"?' -f [regex]::Escape($profile))
$portRx = ('-Port\s+{0}' -f $port)
$matches = Get-CimInstance Win32_Process |
  Where-Object {
    $cmd = $_.CommandLine
    $cmd -and $cmd -match 'gateway-port-guardian\.ps1' -and $cmd -match $profileRx -and $cmd -match $portRx
  }

$killed = @()
foreach ($m in $matches) {
  $pid = [int]$m.ProcessId
  try {
    & taskkill /PID $pid /F | Out-Null
    $killed += $pid
  } catch {}
}

$argList = @(
  '-NoProfile',
  '-ExecutionPolicy', 'Bypass',
  '-WindowStyle', 'Hidden',
  '-File', $scriptPath,
  '-WorkspaceRoot', $workspace,
  '-Profile', $profile,
  '-Port', "$port",
  '-Bind', 'loopback',
  '-TaskName', $taskName
)
$proc = Start-Process -FilePath 'powershell.exe' -ArgumentList $argList -PassThru -WindowStyle Hidden
Start-Sleep -Milliseconds 600

[ordered]@{
  restarted = $true
  killedPids = $killed
  startedPid = [int]$proc.Id
  at = (Get-Date).ToString('o')
} | ConvertTo-Json -Depth 6
