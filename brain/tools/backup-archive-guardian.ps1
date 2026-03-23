param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$PythonCmd = "python",
  [int]$PollSeconds = 300,
  [string]$TaskName = "OpenClaw Hard Save Rotation (fastlane)",
  [switch]$InstallStartup,
  [switch]$RemoveStartup,
  [switch]$StartTaskNow,
  [switch]$Status,
  [switch]$Once
)

$ErrorActionPreference = "Stop"

$stateDir = Join-Path $WorkspaceRoot "brain\_state\lifecycle"
$statePath = Join-Path $stateDir "backup-archive-guardian-state.json"
$lockPath = Join-Path $stateDir "backup-archive-guardian.lock"
$logPath = Join-Path $stateDir "backup-archive-guardian.log"
$rotationScriptPath = Join-Path $WorkspaceRoot "brain\tools\hard_save_rotation.py"
$ownedRepoScriptPath = Join-Path $WorkspaceRoot "brain\tools\owned_repo_watch.py"
$exactRecoveryScriptPath = Join-Path $WorkspaceRoot "brain\tools\export_exact_recovery_bundle.ps1"
$heartbeatStaleSeconds = [Math]::Max(120, $PollSeconds * 3)

New-Item -ItemType Directory -Path $stateDir -Force | Out-Null

function Write-Log {
  param([string]$Message, [string]$Level = "INFO")
  Add-Content -Path $logPath -Value ("{0} [{1}] {2}" -f (Get-Date).ToString("o"), $Level, $Message) -Encoding UTF8
}

function Convert-ObjectToHashtable {
  param($InputObject)
  $map = [ordered]@{}
  if ($null -eq $InputObject) { return $map }
  if ($InputObject -is [System.Collections.IDictionary]) {
    foreach ($key in $InputObject.Keys) { $map[$key] = $InputObject[$key] }
    return $map
  }
  foreach ($prop in $InputObject.PSObject.Properties) { $map[$prop.Name] = $prop.Value }
  return $map
}

function Read-JsonFile {
  param([string]$Path)
  if (-not (Test-Path -LiteralPath $Path)) { return $null }
  try {
    $raw = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 -ErrorAction Stop
    if ([string]::IsNullOrWhiteSpace($raw)) { return $null }
    return Convert-ObjectToHashtable -InputObject ($raw | ConvertFrom-Json)
  } catch {
    Write-Log -Level "WARN" -Message "Failed to read JSON file $Path : $($_.Exception.Message)"
    return $null
  }
}

function Write-JsonFile {
  param([string]$Path, $Object)
  $json = $Object | ConvertTo-Json -Depth 12
  Set-Content -LiteralPath $Path -Value $json -Encoding UTF8
}

function Read-State {
  $state = Read-JsonFile -Path $statePath
  if ($state -is [System.Collections.IDictionary]) { return $state }
  return [ordered]@{}
}

function Write-State {
  param($State)
  Write-JsonFile -Path $statePath -Object $State
}

function Get-ProcessAlive {
  param([int]$ProcessId)
  if ($ProcessId -le 0) { return $false }
  return [bool](Get-Process -Id $ProcessId -ErrorAction SilentlyContinue)
}

function Get-LockInfo {
  $lock = Read-JsonFile -Path $lockPath
  $payload = [ordered]@{
    exists = $false
    pid = 0
    startedAt = ""
    alive = $false
    stale = $false
  }
  if (-not ($lock -is [System.Collections.IDictionary])) { return $payload }
  $lockPid = 0
  try { $lockPid = [int]($lock.pid) } catch { $lockPid = 0 }
  $alive = Get-ProcessAlive -ProcessId $lockPid
  $payload.exists = $true
  $payload.pid = $lockPid
  $payload.startedAt = [string]($lock.startedAt)
  $payload.alive = $alive
  $payload.stale = ($lockPid -gt 0) -and (-not $alive)
  return $payload
}

function Acquire-Lock {
  $current = Get-LockInfo
  if ($current.alive -and $current.pid -ne $PID) {
    return $false
  }
  if ($current.stale -and (Test-Path -LiteralPath $lockPath)) {
    Remove-Item -LiteralPath $lockPath -Force -ErrorAction SilentlyContinue
  }
  Write-JsonFile -Path $lockPath -Object ([ordered]@{
    pid = $PID
    startedAt = (Get-Date).ToUniversalTime().ToString("o")
  })
  return $true
}

function Release-Lock {
  $current = Get-LockInfo
  if ($current.pid -eq $PID -and (Test-Path -LiteralPath $lockPath)) {
    Remove-Item -LiteralPath $lockPath -Force -ErrorAction SilentlyContinue
  }
}

function Get-StartupCmdPath {
  $startupDir = [Environment]::GetFolderPath([Environment+SpecialFolder]::Startup)
  return (Join-Path $startupDir "openclaw-hard-save-rotation-fastlane.cmd")
}

function Get-StartupStatus {
  $startupCmdPath = Get-StartupCmdPath
  $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
  $taskInfo = if ($task) { Get-ScheduledTaskInfo -TaskName $TaskName -ErrorAction SilentlyContinue } else { $null }
  return [ordered]@{
    mode = if ($task) { "scheduled_task" } elseif (Test-Path -LiteralPath $startupCmdPath) { "startup_folder" } else { "none" }
    taskName = $TaskName
    lastTaskResult = if ($taskInfo) { [string]$taskInfo.LastTaskResult } else { "0" }
    startupCmdPath = $startupCmdPath
    startupCmdExists = (Test-Path -LiteralPath $startupCmdPath)
  }
}

function Invoke-PythonJson {
  param([string]$ScriptPath, [string[]]$Arguments)
  $raw = & $PythonCmd $ScriptPath @Arguments 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw ($raw | Out-String)
  }
  $joined = ($raw | Out-String).Trim()
  if ([string]::IsNullOrWhiteSpace($joined)) {
    return [ordered]@{}
  }
  return Convert-ObjectToHashtable -InputObject ($joined | ConvertFrom-Json)
}

function Invoke-PowerShellJson {
  param([string]$ScriptPath, [string[]]$Arguments)
  $raw = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $ScriptPath @Arguments 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw ($raw | Out-String)
  }
  $joined = ($raw | Out-String).Trim()
  if ([string]::IsNullOrWhiteSpace($joined)) {
    return [ordered]@{}
  }
  return Convert-ObjectToHashtable -InputObject ($joined | ConvertFrom-Json)
}

function Build-StatusSnapshot {
  $state = Read-State
  $lock = Get-LockInfo
  $startup = Get-StartupStatus
  $heartbeatAt = [string]($state.guardianHeartbeatAt)
  $heartbeatUtc = $null
  if (-not [string]::IsNullOrWhiteSpace($heartbeatAt)) {
    try { $heartbeatUtc = [DateTimeOffset]::Parse($heartbeatAt).UtcDateTime } catch { $heartbeatUtc = $null }
  }
  $guardianStale = $false
  if ($heartbeatUtc) {
    $guardianStale = (([DateTime]::UtcNow - $heartbeatUtc).TotalSeconds -gt $heartbeatStaleSeconds)
  }
  return [ordered]@{
    status = if ($lock.alive -and -not $guardianStale) { "OK" } elseif ($state.Count -gt 0) { "WARN" } else { "NONE" }
    guardianRunning = [bool]$lock.alive
    guardianPid = [int]$lock.pid
    guardianHeartbeatAt = $heartbeatAt
    guardianStale = [bool]$guardianStale
    startup = $startup
    backupStatePath = (Join-Path $WorkspaceRoot "brain\_state\lifecycle\backup-state.json")
    ownedRepoStatePath = (Join-Path $WorkspaceRoot "brain\_state\lifecycle\owned-repo-state.json")
  }
}

function Run-Pass {
  $startup = Get-StartupStatus
  $backupResult = Invoke-PythonJson -ScriptPath $rotationScriptPath -Arguments @("--workspace", $WorkspaceRoot, "tick")
  $ownedRepoResult = Invoke-PythonJson -ScriptPath $ownedRepoScriptPath -Arguments @("--workspace", $WorkspaceRoot)
  $exactRecoveryResult = if (Test-Path -LiteralPath $exactRecoveryScriptPath) {
    try {
      Invoke-PowerShellJson -ScriptPath $exactRecoveryScriptPath -Arguments @("-Workspace", $WorkspaceRoot)
    } catch {
      [ordered]@{
        status = "FAIL"
        reason = [string]$_.Exception.Message
      }
    }
  } else {
    [ordered]@{
      status = "WARN"
      reason = "exact recovery export script missing"
    }
  }
  $state = Read-State
  $state.kind = "me_anna_backup_guardian_state_v1"
  $state.guardianHeartbeatAt = (Get-Date).ToUniversalTime().ToString("o")
  $state.guardianPid = $PID
  $state.guardian = [ordered]@{
    pid = $PID
    heartbeatAt = $state.guardianHeartbeatAt
  }
  $state.startup = $startup
  $state.lastSuccessfulPassAt = $state.guardianHeartbeatAt
  $state.lastBackupResult = $backupResult
  $state.lastOwnedRepoResult = $ownedRepoResult
  $state.lastExactRecoveryResult = $exactRecoveryResult
  $state.status = "OK"
  $state.updatedAt = $state.guardianHeartbeatAt
  Write-State -State $state
  Write-Log -Message ("Guardian pass completed: backup={0} ownedRepo={1} exactRecovery={2}" -f [string]$backupResult.status, [string]$ownedRepoResult.status, [string]$exactRecoveryResult.status)
  return [ordered]@{
    status = "PASS"
    reason = "backup guardian pass completed"
    guardianHeartbeatAt = $state.guardianHeartbeatAt
    startup = $startup
    backupResult = $backupResult
    ownedRepoResult = $ownedRepoResult
    exactRecoveryResult = $exactRecoveryResult
  }
}

function Install-StartupTask {
  $startupCmdPath = Get-StartupCmdPath
  $guardianScript = if ([string]::IsNullOrWhiteSpace($PSCommandPath)) { $MyInvocation.MyCommand.Path } else { $PSCommandPath }
  $userId = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
  $scheduledTaskInstalled = $false
  $scheduledTaskError = ""
  try {
    $action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument ('-NoProfile -ExecutionPolicy Bypass -File "{0}" -WorkspaceRoot "{1}"' -f $guardianScript, $WorkspaceRoot)
    $trigger = New-ScheduledTaskTrigger -AtLogOn -User $userId
    $principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel Limited
    Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $principal -Force | Out-Null
    $scheduledTaskInstalled = $true
    if ($StartTaskNow.IsPresent) { Start-ScheduledTask -TaskName $TaskName }
    Write-Log -Message "Startup scheduled task installed: $TaskName (startNow=$($StartTaskNow.IsPresent))"
  } catch {
    $scheduledTaskError = $_.Exception.Message
    Write-Log -Level "WARN" -Message "Scheduled task install failed, falling back to Startup folder: $scheduledTaskError"
  }
  if (-not $scheduledTaskInstalled) {
    $cmdContent = '@echo off' + [Environment]::NewLine + ('powershell.exe -NoProfile -ExecutionPolicy Bypass -File "{0}" -WorkspaceRoot "{1}"' -f $guardianScript, $WorkspaceRoot) + [Environment]::NewLine
    Set-Content -LiteralPath $startupCmdPath -Value $cmdContent -Encoding ASCII
    if ($StartTaskNow.IsPresent) {
      Start-Process -FilePath "powershell.exe" -ArgumentList @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $guardianScript, "-WorkspaceRoot", $WorkspaceRoot) -WindowStyle Hidden | Out-Null
    }
    Write-Log -Message "Startup folder fallback installed: $startupCmdPath (startNow=$($StartTaskNow.IsPresent))"
  }
  Start-Sleep -Seconds 4
  $snapshot = Build-StatusSnapshot
  return [ordered]@{
    status = if ($scheduledTaskInstalled) { "INSTALLED_SCHEDULED_TASK" } else { "INSTALLED_STARTUP_FOLDER" }
    taskName = $TaskName
    startupCmdPath = $startupCmdPath
    launchVerified = [bool](-not [string]::IsNullOrWhiteSpace([string]$snapshot.guardianHeartbeatAt))
    scheduledTaskError = $scheduledTaskError
  }
}

function Remove-StartupTask {
  $startupCmdPath = Get-StartupCmdPath
  $removedScheduledTask = $false
  $removedStartupFile = $false
  try {
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($task) {
      Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false | Out-Null
      $removedScheduledTask = $true
    }
  } catch {
    Write-Log -Level "WARN" -Message "Failed to remove scheduled task $TaskName : $($_.Exception.Message)"
  }
  if (Test-Path -LiteralPath $startupCmdPath) {
    Remove-Item -LiteralPath $startupCmdPath -Force
    $removedStartupFile = $true
  }
  return [ordered]@{
    status = if ($removedScheduledTask -or $removedStartupFile) { "REMOVED" } else { "NOT_FOUND" }
    taskName = $TaskName
    removedScheduledTask = $removedScheduledTask
    removedStartupFile = $removedStartupFile
  }
}

if ($InstallStartup.IsPresent) {
  $result = Install-StartupTask
  $result | ConvertTo-Json -Depth 10
  exit 0
}

if ($RemoveStartup.IsPresent) {
  $result = Remove-StartupTask
  $result | ConvertTo-Json -Depth 10
  exit 0
}

if ($Status.IsPresent) {
  (Build-StatusSnapshot) | ConvertTo-Json -Depth 10
  exit 0
}

if (-not (Acquire-Lock)) {
  $snapshot = Build-StatusSnapshot
  $snapshot.status = "WARN"
  $snapshot.reason = "another backup guardian instance is already running"
  $snapshot | ConvertTo-Json -Depth 10
  exit 1
}

try {
  do {
    $result = Run-Pass
    if ($Once.IsPresent) {
      $result | ConvertTo-Json -Depth 10
      break
    }
    Start-Sleep -Seconds $PollSeconds
  } while ($true)
} finally {
  Release-Lock
}
