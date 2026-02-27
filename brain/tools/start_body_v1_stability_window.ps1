param(
  [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace",
  [string]$PythonCmd = "python",
  [int]$DurationHours = 72,
  [int]$SleepMinSeconds = 10,
  [int]$SleepMaxSeconds = 300,
  [int]$IdleSleepSeconds = 120
)

$ErrorActionPreference = "Stop"

$stateDir = Join-Path $Workspace "brain\_state\body"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null

$lockPath = Join-Path $stateDir "body-v1-loop.lock"
$workerScript = Join-Path $Workspace "brain\tools\body_v1_tick_once.py"
if (-not (Test-Path $workerScript)) {
  throw "Body worker script not found: $workerScript"
}

$loopPid = $null
$loopStartedAt = $null
$startedNewLoop = $false

if (Test-Path $lockPath) {
  try {
    $lock = Get-Content -Raw -Path $lockPath | ConvertFrom-Json
    if ($lock.pid) {
      $existing = Get-Process -Id ([int]$lock.pid) -ErrorAction SilentlyContinue
      if ($existing) {
        $loopPid = [int]$lock.pid
        $loopStartedAt = $lock.startedAt
      }
    }
  } catch {
    # Ignore malformed lock and attempt to start a fresh loop.
  }
}

if (-not $loopPid) {
  $args = @(
    ('"' + $workerScript + '"'),
    "--workspace",
    ('"' + $Workspace + '"'),
    "--loop",
    "--sleep-min-seconds",
    "$SleepMinSeconds",
    "--sleep-max-seconds",
    "$SleepMaxSeconds",
    "--idle-sleep-seconds",
    "$IdleSleepSeconds"
  )

  $stamp = Get-Date -Format "yyyy-MM-dd_HHmmss"
  $stdoutPath = Join-Path $stateDir "body-loop-$stamp.out"
  $stderrPath = Join-Path $stateDir "body-loop-$stamp.err"

  $proc = Start-Process -FilePath $PythonCmd -ArgumentList $args -WorkingDirectory $Workspace -PassThru -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath
  Start-Sleep -Seconds 2

  $alive = Get-Process -Id $proc.Id -ErrorAction SilentlyContinue
  if (-not $alive) {
    throw "Failed to start body loop process."
  }

  $loopPid = $proc.Id
  $loopStartedAt = (Get-Date).ToUniversalTime().ToString("o")
  $startedNewLoop = $true
}

$windowStartedAtUtc = (Get-Date).ToUniversalTime()
$windowEndsAtUtc = $windowStartedAtUtc.AddHours($DurationHours)

$window = [ordered]@{
  kind = "body_v1_stability_window"
  status = "active"
  startedAt = $windowStartedAtUtc.ToString("o")
  endsAt = $windowEndsAtUtc.ToString("o")
  durationHours = $DurationHours
  workspace = $Workspace
  loop = [ordered]@{
    pid = $loopPid
    startedAt = $loopStartedAt
    startedNewLoop = $startedNewLoop
  }
  constraints = [ordered]@{
    bodyOnly = $true
    rollbackFirst = $true
    verifierRequired = $true
    noSafetyFloorLowering = $true
  }
}

$windowPath = Join-Path $stateDir "body-v1-stability-window-active.json"
$window | ConvertTo-Json -Depth 6 | Set-Content -Path $windowPath -Encoding UTF8

$window
