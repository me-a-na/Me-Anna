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
  [switch]$Start,
  [switch]$Stop,
  [switch]$Status
)

$ErrorActionPreference = "Stop"

$workspace = (Resolve-Path -LiteralPath $WorkspaceRoot).Path
$routerPy = Join-Path $workspace "brain\tools\headvoice_direct_router.py"
$taskName = "OpenClaw Headvoice Script Waker ($Profile)"
$windowTitle = "OpenClaw Headvoice Persistent ($Profile)"
$runnerScript = Join-Path "C:\tmp\openclaw" ("headvoice-persistent-run-{0}.ps1" -f $Profile)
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

$null = New-Item -ItemType Directory -Path (Split-Path -Parent $runnerScript) -Force
$null = New-Item -ItemType Directory -Path (Split-Path -Parent $logPath) -Force

function Escape-SingleQuoted {
  param([string]$Value)
  return ($Value -replace "'", "''")
}

$workspaceSq = Escape-SingleQuoted $workspace
$pythonSq = Escape-SingleQuoted $pythonSource
$routerSq = Escape-SingleQuoted $routerPy
$profileSq = Escape-SingleQuoted $Profile
$backvoiceProfileSq = Escape-SingleQuoted $BackvoiceProfile
$policySq = Escape-SingleQuoted $policyResolved
$sessionSq = Escape-SingleQuoted $SessionId
$logSq = Escape-SingleQuoted $logPath
$windowTitleSq = Escape-SingleQuoted $windowTitle
$tickSeconds = [Math]::Max(60, $CadenceMinutes * 60)

function Write-RunnerScript {
  $runnerLines = @(
    '$ErrorActionPreference = "Continue"',
    "[Console]::Title = '$windowTitleSq'",
    "Set-Location -LiteralPath '$workspaceSq'",
    '$tickSeconds = ' + $tickSeconds,
    'while ($true) {',
    '  try {',
    "    & '$pythonSq' '$routerSq' --workspace '$workspaceSq' --main-profile '$profileSq' --backvoice-profile '$backvoiceProfileSq' --policy-path '$policySq' --session-id '$sessionSq' --idle-minutes $IdleMinutes --cooldown-minutes $CooldownMinutes --default-roundtrip-budget $DefaultRoundtripBudget --source 'persistent-window-headvoice' *>> '$logSq'",
    '  } catch {',
    "    Add-Content -LiteralPath '$logSq' -Value ('ERROR ts=' + (Get-Date).ToString('o') + ' msg=' + $_.Exception.Message)",
    '  }',
    '  Start-Sleep -Seconds $tickSeconds',
    '}'
  )

  Set-Content -LiteralPath $runnerScript -Value ($runnerLines -join "`r`n") -Encoding UTF8
}

function Get-RunnerProcesses {
  return @(
    Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" |
      Where-Object {
        $_.CommandLine -and $_.CommandLine.IndexOf($runnerScript, [System.StringComparison]::OrdinalIgnoreCase) -ge 0
      }
  )
}

function Emit-Status {
  $processes = @(Get-RunnerProcesses)
  $statusObj = [ordered]@{
    taskName = $taskName
    scriptTaskDisabled = $null
    persistentWindowTitle = $windowTitle
    runnerScript = $runnerScript
    logPath = $logPath
    cadenceMinutes = $CadenceMinutes
    mainProfile = $Profile
    backvoiceProfile = $BackvoiceProfile
    policyPath = $policyResolved
    running = ($processes.Count -gt 0)
    processCount = $processes.Count
    processIds = @($processes | Select-Object -ExpandProperty ProcessId)
  }

  $taskQuery = & schtasks /Query /TN $taskName /FO LIST /V 2>&1
  if ($LASTEXITCODE -eq 0) {
    foreach ($line in (($taskQuery | Out-String) -split "`r?`n")) {
      if ($line -match '^\s*Status:\s*(.+)$') {
        $statusObj.scriptTaskState = $Matches[1].Trim()
        $statusObj.scriptTaskDisabled = ($statusObj.scriptTaskState -match 'Disabled')
        break
      }
      elseif ($line -match '^\s*Scheduled Task State:\s*(.+)$') {
        $statusObj.scriptTaskState = $Matches[1].Trim()
        $statusObj.scriptTaskDisabled = ($statusObj.scriptTaskState -match 'Disabled')
        break
      }
    }
  }

  $statusObj | ConvertTo-Json -Depth 6
}

if ($Stop) {
  $toStop = Get-RunnerProcesses
  foreach ($proc in $toStop) {
    Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue
  }
  Start-Sleep -Seconds 1
  Emit-Status
  return
}

if ($Start) {
  Write-RunnerScript

  $null = & schtasks /Change /TN $taskName /DISABLE 2>&1

  $running = Get-RunnerProcesses
  if ($running.Count -eq 0) {
    Start-Process -FilePath "powershell.exe" -ArgumentList @(
      "-NoProfile",
      "-ExecutionPolicy", "Bypass",
      "-NoExit",
      "-File", $runnerScript
    )
    Start-Sleep -Seconds 1
  }

  Emit-Status
  return
}

if ($Status -or (-not $Start -and -not $Stop)) {
  Emit-Status
}
