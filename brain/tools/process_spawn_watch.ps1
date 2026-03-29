param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [int]$DurationSeconds = 300,
  [int]$PollMilliseconds = 200
)

$ErrorActionPreference = "Stop"

$stateDir = Join-Path $WorkspaceRoot "brain\_state\lifecycle"
$logPath = Join-Path $stateDir "process-spawn-watch.jsonl"
$statePath = Join-Path $stateDir "process-spawn-watch-state.json"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null

function Write-JsonLine {
  param([Parameter(Mandatory = $true)]$Object)
  Add-Content -Path $logPath -Value (($Object | ConvertTo-Json -Depth 8 -Compress)) -Encoding UTF8
}

function Normalize-Text {
  param([string]$Value)
  return ([string]($Value)).Trim()
}

$startedAt = (Get-Date).ToUniversalTime()
$deadline = $startedAt.AddSeconds([Math]::Max(10, $DurationSeconds))
$seen = @{}

$state = [ordered]@{
  kind = "me_anna_process_spawn_watch_v1"
  startedAt = $startedAt.ToString("o")
  durationSeconds = [int]$DurationSeconds
  pollMilliseconds = [int]$PollMilliseconds
  active = $true
  logPath = $logPath
  lastUpdatedAt = $startedAt.ToString("o")
}
$state | ConvertTo-Json -Depth 6 | Set-Content -Path $statePath -Encoding UTF8

while ((Get-Date).ToUniversalTime() -lt $deadline) {
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    $name = Normalize-Text ([string]$_.Name)
    $cmd = Normalize-Text ([string]$_.CommandLine)
    $name -match '^(cmd|conhost|powershell|pwsh|python|pythonw|wscript|cscript|node)' -or
    $cmd -match 'gateway\.cmd|me_anna_ctl|body_v1_tick_once\.py|backvoice_worker\.py|body-loop-guardian\.ps1|gateway-port-guardian\.ps1|me_anna_ctl_daemon_guardian\.ps1|backvoice-worker-guardian\.ps1|launch_hidden_powershell\.vbs'
  }

  foreach ($item in @($items)) {
    $pid = [int]$item.ProcessId
    if ($pid -le 0) { continue }
    if ($seen.ContainsKey($pid)) { continue }
    $seen[$pid] = $true
    Write-JsonLine ([ordered]@{
      eventType = "process_seen"
      seenAt = (Get-Date).ToUniversalTime().ToString("o")
      processId = $pid
      parentProcessId = [int]$item.ParentProcessId
      name = Normalize-Text ([string]$item.Name)
      commandLine = Normalize-Text ([string]$item.CommandLine)
      creationDate = Normalize-Text ([string]$item.CreationDate)
    })
  }

  $state.lastUpdatedAt = (Get-Date).ToUniversalTime().ToString("o")
  $state | ConvertTo-Json -Depth 6 | Set-Content -Path $statePath -Encoding UTF8
  Start-Sleep -Milliseconds ([Math]::Max(50, $PollMilliseconds))
}

$state.active = $false
$state.completedAt = (Get-Date).ToUniversalTime().ToString("o")
$state | ConvertTo-Json -Depth 6 | Set-Content -Path $statePath -Encoding UTF8
