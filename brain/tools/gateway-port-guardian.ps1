param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$Profile = "fastlane",
  [int]$Port = 18790,
  [string]$Bind = "loopback",
  [int]$PollMilliseconds = 1000,
  [int]$RetryDelayMs = 250,
  [int]$LaunchCooldownSeconds = 20,
  [int]$HealthCheckIntervalSeconds = 30,
  [int]$HealthFailureThreshold = 2,
  [int]$PostLaunchHealthGraceSeconds = 90,
  [int]$ConfirmFailureDelayMilliseconds = 1500,
  [string]$TaskName = "OpenClaw Gateway Port Guardian (fastlane)",
  [switch]$InstallStartup,
  [switch]$RemoveStartup,
  [switch]$StartTaskNow,
  [switch]$Status,
  [switch]$Once
)

$ErrorActionPreference = "Stop"

$workspace = [System.IO.Path]::GetFullPath($WorkspaceRoot)
$stateDir = Join-Path $workspace "brain\_state\lifecycle"
$statePath = Join-Path $stateDir "gateway-port-guardian-state.json"
$logPath = Join-Path $stateDir "gateway-port-guardian.log"
$winswHelperPath = Join-Path $workspace "brain\tools\main-gateway-winsw.ps1"

New-Item -ItemType Directory -Path $stateDir -Force | Out-Null

function Write-Log {
  param(
    [Parameter(Mandatory = $true)][string]$Message,
    [string]$Level = "INFO"
  )
  $line = "{0} [{1}] {2}" -f (Get-Date).ToString("o"), $Level, $Message
  Add-Content -Path $logPath -Value $line -Encoding UTF8
}

function Read-JsonFile {
  param([Parameter(Mandatory = $true)][string]$Path)
  if (-not (Test-Path -LiteralPath $Path)) {
    return $null
  }
  try {
    $raw = Get-Content -LiteralPath $Path -Raw -Encoding UTF8
    if ([string]::IsNullOrWhiteSpace($raw)) {
      return $null
    }
    return $raw | ConvertFrom-Json
  }
  catch {
    return $null
  }
}

function Write-JsonFile {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)]$Object
  )
  $json = $Object | ConvertTo-Json -Depth 12
  Set-Content -LiteralPath $Path -Value $json -Encoding UTF8
}

function Disable-GuardianTaskBestEffort {
  param([Parameter(Mandatory = $true)][string]$TaskLabel)
  $task = $null
  try {
    Import-Module ScheduledTasks -ErrorAction SilentlyContinue | Out-Null
    $task = Get-ScheduledTask -TaskName $TaskLabel -ErrorAction SilentlyContinue
    if ($null -ne $task) {
      try { Stop-ScheduledTask -TaskName $TaskLabel -ErrorAction SilentlyContinue | Out-Null } catch {}
      try { Disable-ScheduledTask -TaskName $TaskLabel -ErrorAction SilentlyContinue | Out-Null } catch {}
      $task = Get-ScheduledTask -TaskName $TaskLabel -ErrorAction SilentlyContinue
    }
  }
  catch {}
  [ordered]@{
    taskExists = [bool]($task -ne $null)
    taskEnabled = if ($task) { [bool]$task.Settings.Enabled } else { $false }
    taskState = if ($task) { [string]$task.State } else { "" }
  }
}

function Invoke-WinSWCleanupBestEffort {
  if (-not (Test-Path -LiteralPath $winswHelperPath)) {
    return [ordered]@{
      helperFound = $false
      ok = $false
      stdout = ""
      stderr = "main-gateway-winsw helper missing"
    }
  }
  try {
    $raw = & "powershell.exe" -NoProfile -ExecutionPolicy Bypass -File $winswHelperPath -Action cleanup -WorkspaceRoot $workspace 2>&1
    $text = ($raw | Out-String).Trim()
    return [ordered]@{
      helperFound = $true
      ok = $true
      stdout = $text
      stderr = ""
    }
  }
  catch {
    return [ordered]@{
      helperFound = $true
      ok = $false
      stdout = ""
      stderr = $_.Exception.Message
    }
  }
}

function Build-RetiredState {
  param(
    [Parameter(Mandatory = $true)][string]$Reason,
    [Parameter(Mandatory = $true)][hashtable]$TaskState,
    [Parameter(Mandatory = $true)][hashtable]$CleanupResult,
    [Parameter(Mandatory = $true)][string]$InvocationMode
  )
  $existing = Read-JsonFile -Path $statePath
  return [ordered]@{
    available = $true
    guardianPid = 0
    running = $false
    stale = $false
    startupMode = "winsw_service"
    startupCmdExists = $false
    scheduledTaskExists = [bool]$TaskState.taskExists
    scheduledTaskEnabled = [bool]$TaskState.taskEnabled
    retiredReason = $Reason
    canonicalPid = if ($existing -and $existing.canonicalPid) { [int]$existing.canonicalPid } else { 0 }
    summary = "Main gateway guardian is retired under WinSW supervision."
    helperPath = $winswHelperPath
    helperCleanupOk = [bool]$CleanupResult.ok
    helperCleanupError = [string]$CleanupResult.stderr
    helperCleanupSummary = if ([string]::IsNullOrWhiteSpace([string]$CleanupResult.stdout)) { "" } else { [string]$CleanupResult.stdout }
    shimInvocationMode = $InvocationMode
    shimRetiredAt = (Get-Date).ToUniversalTime().ToString("o")
    statePath = "brain\\_state\\lifecycle\\gateway-port-guardian-state.json"
    lastUpdatedAt = (Get-Date).ToUniversalTime().ToString("o")
  }
}

function Emit-RetiredSurface {
  param(
    [Parameter(Mandatory = $true)][string]$InvocationMode,
    [Parameter(Mandatory = $true)][string]$Reason
  )
  $taskState = Disable-GuardianTaskBestEffort -TaskLabel $TaskName
  $cleanup = Invoke-WinSWCleanupBestEffort
  $taskState = Disable-GuardianTaskBestEffort -TaskLabel $TaskName
  $retired = Build-RetiredState -Reason $Reason -TaskState $taskState -CleanupResult $cleanup -InvocationMode $InvocationMode
  Write-JsonFile -Path $statePath -Object $retired
  Write-Log -Message ("Retired shim handled gateway guardian invocation mode={0} taskEnabled={1} helperOk={2}" -f $InvocationMode, [bool]$taskState.taskEnabled, [bool]$cleanup.ok)
  [ordered]@{
    status = "RETIRED"
    mode = $InvocationMode
    reason = $Reason
    taskName = $TaskName
    taskExists = [bool]$taskState.taskExists
    taskEnabled = [bool]$taskState.taskEnabled
    taskState = [string]$taskState.taskState
    winswHelper = $winswHelperPath
    winswCleanupOk = [bool]$cleanup.ok
    winswCleanupError = [string]$cleanup.stderr
    summary = "Main gateway guardian is retired under WinSW supervision."
    at = (Get-Date).ToUniversalTime().ToString("o")
  } | ConvertTo-Json -Depth 12
}

$invocationMode = if ($InstallStartup.IsPresent) {
  "install_startup"
} elseif ($RemoveStartup.IsPresent) {
  "remove_startup"
} elseif ($StartTaskNow.IsPresent) {
  "start_task_now"
} elseif ($Status.IsPresent) {
  "status"
} elseif ($Once.IsPresent) {
  "once"
} else {
  "watch_loop"
}

$reason = "winsw_service_retired_guardian_shim"
if ($Profile -ne "fastlane") {
  $reason = "guardian_shim_fastlane_only"
}

Emit-RetiredSurface -InvocationMode $invocationMode -Reason $reason
