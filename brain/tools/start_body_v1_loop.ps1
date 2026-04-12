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

function Get-BodyWorkerProcesses {
  $normalizedWorkspace = ([string]$Workspace).Trim().ToLowerInvariant().Replace("/", "\")
  $normalizedWorkerScript = ([string]$workerScript).Trim().ToLowerInvariant().Replace("/", "\")
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    $name = [string]$_.Name
    $cmd = ([string]$_.CommandLine).Trim().ToLowerInvariant().Replace("/", "\")
    ($name -like "python*") -and
    ($cmd -like "*body_v1_tick_once.py*") -and
    ($cmd -like "*--loop*") -and
    (
      ($normalizedWorkerScript -and $cmd.Contains($normalizedWorkerScript)) -or
      ($normalizedWorkspace -and $cmd.Contains($normalizedWorkspace))
    )
  }

  $rows = @()
  foreach ($item in @($items)) {
    $startedAt = ""
    try {
      $startedAt = ([System.Management.ManagementDateTimeConverter]::ToDateTime([string]$item.CreationDate)).ToUniversalTime().ToString("o")
    }
    catch {
      $startedAt = ""
    }
    $rows += [ordered]@{
      processId = [int]$item.ProcessId
      commandLine = [string]$item.CommandLine
      startedAt = $startedAt
    }
  }
  return @($rows | Sort-Object @{ Expression = { [string]$_.startedAt } }, @{ Expression = { [int]$_.processId } })
}

$existingWorkers = @(Get-BodyWorkerProcesses)
if ($existingWorkers.Count -gt 0) {
  $canonicalWorker = $existingWorkers[0]
  $duplicatePids = @(
    $existingWorkers |
      Where-Object { [int]$_.processId -ne [int]$canonicalWorker.processId } |
      ForEach-Object { [int]$_.processId }
  )
  $payload = [ordered]@{
    startedAt = (Get-Date).ToString("o")
    processId = [int]$canonicalWorker.processId
    isRunning = $true
    workspace = $Workspace
    pythonCmd = $resolvedPythonCmd
    workerScript = $workerScript
    stdoutPath = ""
    stderrPath = ""
    canonicalSource = "existing_process"
    singletonState = if ($duplicatePids.Count -gt 0) { "duplicate_detected_existing" } else { "adopted_existing" }
    duplicatePids = @($duplicatePids)
  }
  $payload | ConvertTo-Json -Depth 6
  exit 0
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
