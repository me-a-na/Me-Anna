param(
  [double]$DurationHours = 4,
  [int]$CadenceSeconds = 120,
  [int]$ProcessTimeoutSeconds = 35,
  [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace",
  [string]$OpenclawCmd = "openclaw.cmd",
  [string]$Profile = "fastlane"
)

$ErrorActionPreference = "Stop"

$workerScript = Join-Path $Workspace "brain\tools\run_sqlite_soak.py"
if (-not (Test-Path $workerScript)) {
  throw "Worker script not found: $workerScript"
}

$soakDir = Join-Path $Workspace "brain\_state\soak"
New-Item -ItemType Directory -Path $soakDir -Force | Out-Null

$stamp = Get-Date -Format "yyyy-MM-dd_HHmmss"
$launcherStdout = Join-Path $soakDir "launcher-$stamp.out"
$launcherStderr = Join-Path $soakDir "launcher-$stamp.err"

$proc = Start-Process -FilePath "python" -ArgumentList @(
  ('"' + $workerScript + '"'),
  "--duration-hours",
  "$DurationHours",
  "--cadence-seconds",
  "$CadenceSeconds",
  "--process-timeout-seconds",
  "$ProcessTimeoutSeconds",
  "--workspace",
  ('"' + $Workspace + '"'),
  "--openclaw-cmd",
  ('"' + $OpenclawCmd + '"'),
  "--profile",
  ('"' + $Profile + '"')
) -WorkingDirectory $Workspace -PassThru -RedirectStandardOutput $launcherStdout -RedirectStandardError $launcherStderr

Start-Sleep -Seconds 3

$alive = Get-Process -Id $proc.Id -ErrorAction SilentlyContinue
$stderrPreview = ""
if (-not $alive -and (Test-Path $launcherStderr)) {
  $stderrPreview = [string](Get-Content -Path $launcherStderr -Raw -ErrorAction SilentlyContinue)
  if ($stderrPreview.Length -gt 500) {
    $stderrPreview = $stderrPreview.Substring(0, 500)
  }
}

$payload = [ordered]@{
  startedAt = (Get-Date).ToString("o")
  processId = $proc.Id
  isRunning = [bool]$alive
  workspace = $Workspace
  workerScript = $workerScript
  launcherStdout = $launcherStdout
  launcherStderr = $launcherStderr
  stderrPreview = $stderrPreview
  statusFile = (Join-Path $Workspace "brain\_state\soak\sqlite-soak-latest.json")
}

$payload | ConvertTo-Json -Depth 6

if (-not $alive) {
  exit 1
}
