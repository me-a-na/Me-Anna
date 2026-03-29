param(
  [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace",
  [string]$PythonCmd = "python",
  [int]$SleepMinSeconds = 10,
  [int]$SleepMaxSeconds = 300,
  [int]$IdleSleepSeconds = 120
)

$ErrorActionPreference = "Stop"

$workerScript = Join-Path $Workspace "brain\tools\body_v1_tick_once.py"
if (-not (Test-Path $workerScript)) {
  throw "Body worker script not found: $workerScript"
}

$stateDir = Join-Path $Workspace "brain\_state\body"
New-Item -ItemType Directory -Path $stateDir -Force | Out-Null

$stamp = Get-Date -Format "yyyy-MM-dd_HHmmss"
$stdoutPath = Join-Path $stateDir "body-loop-$stamp.out"
$stderrPath = Join-Path $stateDir "body-loop-$stamp.err"

$resolvedPythonCmd = if ([string]::IsNullOrWhiteSpace($PythonCmd)) { "python" } else { $PythonCmd }
try {
  $resolved = Get-Command $resolvedPythonCmd -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($resolved -and -not [string]::IsNullOrWhiteSpace([string]$resolved.Source)) {
    $resolvedPythonCmd = [string]$resolved.Source
  }
}
catch {
}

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

$proc = Start-Process -FilePath $resolvedPythonCmd -ArgumentList $args -WorkingDirectory $Workspace -PassThru -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath -WindowStyle Hidden
Start-Sleep -Seconds 2

$alive = Get-Process -Id $proc.Id -ErrorAction SilentlyContinue

$payload = [ordered]@{
  startedAt = (Get-Date).ToString("o")
  processId = $proc.Id
  isRunning = [bool]$alive
  workspace = $Workspace
  pythonCmd = $resolvedPythonCmd
  workerScript = $workerScript
  stdoutPath = $stdoutPath
  stderrPath = $stderrPath
}

$payload | ConvertTo-Json -Depth 6

if (-not $alive) {
  exit 1
}
