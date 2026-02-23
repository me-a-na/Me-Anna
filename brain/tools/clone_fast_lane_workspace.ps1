param(
  [string]$SourceRoot = "C:\OpenClaw Brain",
  [string]$TargetRoot = "C:\OpenClaw Brain FastLane",
  [switch]$SeedState
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $SourceRoot)) {
  throw "Source root not found: $SourceRoot"
}

$sourceWorkspace = Join-Path $SourceRoot "workspace"
if (-not (Test-Path $sourceWorkspace)) {
  throw "Source workspace not found: $sourceWorkspace"
}

if (Test-Path $TargetRoot) {
  throw "Target root already exists (pick a new target): $TargetRoot"
}

$targetParent = Split-Path -Parent $TargetRoot
if (-not (Test-Path $targetParent)) {
  New-Item -ItemType Directory -Path $targetParent -Force | Out-Null
}
New-Item -ItemType Directory -Path $TargetRoot -Force | Out-Null

$args = @(
  $SourceRoot,
  $TargetRoot,
  "/E",
  "/COPY:DAT",
  "/DCOPY:DAT",
  "/R:2",
  "/W:2",
  "/XJ",
  "/XF",
  "NUL",
  "/MT:16"
)

if (-not $SeedState.IsPresent) {
  $args += @("/XD", "workspace\brain\_state")
}

$started = Get-Date
& robocopy @args | Out-Null
$code = $LASTEXITCODE
$ended = Get-Date

if ($code -gt 7) {
  throw "robocopy failed with exit code $code"
}

$payload = [ordered]@{
  status = "ok"
  sourceRoot = $SourceRoot
  targetRoot = $TargetRoot
  seedState = [bool]$SeedState.IsPresent
  robocopyExitCode = $code
  startedAt = $started.ToString("o")
  completedAt = $ended.ToString("o")
  durationSeconds = [int](($ended - $started).TotalSeconds)
}

$payload | ConvertTo-Json -Depth 4
