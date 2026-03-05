param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$Profile = "fastlane",
  [string]$BackvoiceProfile = "fastlane-backvoice",
  [string]$PolicyPath = "",
  [string]$SessionId = "dreamer-headvoice",
  [int]$CadenceMinutes = 5,
  [int]$IdleMinutes = 60,
  [int]$CooldownMinutes = 60,
  [int]$DefaultRoundtripBudget = 2,
  [switch]$Install,
  [switch]$Remove,
  [switch]$Status,
  [switch]$RunNow,
  [switch]$RunOnce
)

$ErrorActionPreference = "Stop"

$taskName = "OpenClaw Headvoice Script Waker ($Profile)"
$workspace = (Resolve-Path -LiteralPath $WorkspaceRoot).Path
$routerPy = Join-Path $workspace "brain\tools\headvoice_direct_router.py"
$launcherCmd = Join-Path "C:\tmp\openclaw" ("headvoice-script-waker-run-{0}.cmd" -f $Profile)
$logPath = Join-Path $workspace "brain\_state\body\headvoice\script-router-task.log"

if ([string]::IsNullOrWhiteSpace($PolicyPath)) {
  $PolicyPath = Join-Path $workspace "brain\config\headvoice_backvoice_policy.json"
}

if (-not (Test-Path -LiteralPath $routerPy)) {
  throw "Router script missing: $routerPy"
}
if (-not (Test-Path -LiteralPath $PolicyPath)) {
  throw "Backvoice deny-first policy missing: $PolicyPath"
}

$policyResolved = (Resolve-Path -LiteralPath $PolicyPath).Path

$pythonSource = (Get-Command python -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Source)
if ([string]::IsNullOrWhiteSpace($pythonSource)) {
  $pythonSource = "python"
}

$null = New-Item -ItemType Directory -Path (Split-Path -Parent $logPath) -Force
$null = New-Item -ItemType Directory -Path (Split-Path -Parent $launcherCmd) -Force

$launcherBody = "@echo off`r`n"
$launcherBody += "cd /d `"$workspace`"`r`n"
$launcherBody += "`"$pythonSource`" `"$routerPy`" --workspace `"$workspace`" --main-profile `"$Profile`" --backvoice-profile `"$BackvoiceProfile`" --policy-path `"$policyResolved`" --session-id `"$SessionId`" --idle-minutes $IdleMinutes --cooldown-minutes $CooldownMinutes --default-roundtrip-budget $DefaultRoundtripBudget --source `"task-scheduler-headvoice`" >> `"$logPath`" 2>&1`r`n"

Set-Content -LiteralPath $launcherCmd -Value $launcherBody -Encoding ASCII

function Get-TaskInfo {
  $info = [ordered]@{
    taskName = $taskName
    exists = $false
    status = "missing"
    launcher = $launcherCmd
    logPath = $logPath
    cadenceMinutes = $CadenceMinutes
    mainProfile = $Profile
    backvoiceProfile = $BackvoiceProfile
    policyPath = $policyResolved
  }

  $queryOut = ""
  try {
    $queryOut = & schtasks /Query /TN $taskName /FO LIST /V 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) {
      $info.exists = $true
      $info.status = "registered"
      foreach ($line in $queryOut -split "`r?`n") {
        if ($line -match '^\s*Status:\s*(.+)$') {
          $info.taskStatus = $Matches[1].Trim()
        }
        elseif ($line -match '^\s*Last Run Time:\s*(.+)$') {
          $info.lastRunTime = $Matches[1].Trim()
        }
        elseif ($line -match '^\s*Next Run Time:\s*(.+)$') {
          $info.nextRunTime = $Matches[1].Trim()
        }
      }
    }
  }
  catch {
    $info.queryError = [string]$_
  }

  return $info
}

if ($Install) {
  $null = & schtasks /Create /SC MINUTE /MO $CadenceMinutes /TN $taskName /TR $launcherCmd /F 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw "Failed to install task '$taskName'."
  }
}

if ($Remove) {
  $null = & schtasks /Delete /TN $taskName /F 2>&1
}

if ($RunNow) {
  $null = & schtasks /Run /TN $taskName 2>&1
}

if ($RunOnce) {
  & $pythonSource $routerPy --workspace $workspace --main-profile $Profile --backvoice-profile $BackvoiceProfile --policy-path $policyResolved --session-id $SessionId --idle-minutes $IdleMinutes --cooldown-minutes $CooldownMinutes --default-roundtrip-budget $DefaultRoundtripBudget --source "manual-headvoice-script-waker"
}

if ($Status -or (-not $Install -and -not $Remove -and -not $RunNow -and -not $RunOnce)) {
  $info = Get-TaskInfo
  $info | ConvertTo-Json -Depth 6
}
