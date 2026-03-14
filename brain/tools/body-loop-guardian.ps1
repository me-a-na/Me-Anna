param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$PythonCmd = "python",
  [int]$SleepMinSeconds = 10,
  [int]$SleepMaxSeconds = 300,
  [int]$IdleSleepSeconds = 120,
  [int]$PollMilliseconds = 5000,
  [int]$LaunchCooldownSeconds = 20,
  [string]$TaskName = "OpenClaw Body Loop (fastlane)",
  [switch]$InstallStartup,
  [switch]$RemoveStartup,
  [switch]$StartTaskNow,
  [switch]$Status,
  [switch]$Once
)

$ErrorActionPreference = "Stop"

$stateDir = Join-Path $WorkspaceRoot "brain\_state\body"
$statePath = Join-Path $stateDir "body-loop-guardian-state.json"
$logPath = Join-Path $stateDir "body-loop-guardian.log"
$workerLockPath = Join-Path $stateDir "body-v1-loop.lock"
$guardianLockPath = Join-Path $stateDir "body-loop-guardian.lock"
$startScriptPath = Join-Path $PSScriptRoot "start_body_v1_loop.ps1"
$workerScriptPath = Join-Path $WorkspaceRoot "brain\tools\body_v1_tick_once.py"
$guardianScriptPath = if ([string]::IsNullOrWhiteSpace($PSCommandPath)) { $MyInvocation.MyCommand.Path } else { $PSCommandPath }

New-Item -ItemType Directory -Path $stateDir -Force | Out-Null

function Write-Log {
  param(
    [Parameter(Mandatory = $true)][string]$Message,
    [string]$Level = "INFO"
  )

  $line = "{0} [{1}] {2}" -f (Get-Date).ToString("o"), $Level, $Message
  Add-Content -Path $logPath -Value $line -Encoding UTF8
}

function Convert-ObjectToHashtable {
  param($InputObject)

  $map = [ordered]@{}
  if ($null -eq $InputObject) {
    return $map
  }

  if ($InputObject -is [System.Collections.IDictionary]) {
    foreach ($key in $InputObject.Keys) {
      $map[$key] = $InputObject[$key]
    }
    return $map
  }

  foreach ($prop in $InputObject.PSObject.Properties) {
    $map[$prop.Name] = $prop.Value
  }
  return $map
}

function Read-JsonFile {
  param([Parameter(Mandatory = $true)][string]$Path)

  if (-not (Test-Path -LiteralPath $Path)) {
    return $null
  }

  try {
    $raw = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 -ErrorAction Stop
    if ([string]::IsNullOrWhiteSpace($raw)) {
      return $null
    }

    return Convert-ObjectToHashtable -InputObject ($raw | ConvertFrom-Json)
  }
  catch {
    Write-Log -Level "WARN" -Message "Failed to read JSON file $Path : $($_.Exception.Message)"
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

function Read-State {
  $state = Read-JsonFile -Path $statePath
  if ($state -is [hashtable]) {
    return $state
  }
  return [ordered]@{}
}

function Write-State {
  param([Parameter(Mandatory = $true)]$State)
  Write-JsonFile -Path $statePath -Object $State
}

function Get-StateDateTimeUtc {
  param(
    [Parameter(Mandatory = $true)][hashtable]$State,
    [Parameter(Mandatory = $true)][string]$Key
  )

  if (-not $State.Contains($Key) -or [string]::IsNullOrWhiteSpace([string]$State[$Key])) {
    return $null
  }

  try {
    return [DateTimeOffset]::Parse([string]$State[$Key]).UtcDateTime
  }
  catch {
    return $null
  }
}

function Get-ProcessAlive {
  param([int]$ProcessId)

  if ($ProcessId -le 0) {
    return $false
  }

  return [bool](Get-Process -Id $ProcessId -ErrorAction SilentlyContinue)
}

function Get-ProcessStartedAt {
  param([int]$ProcessId)

  $proc = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
  if ($null -eq $proc) {
    return ""
  }
  try {
    return $proc.StartTime.ToUniversalTime().ToString("o")
  }
  catch {
    return ""
  }
}

function Get-BodyWorkerProcesses {
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    $name = [string]$_.Name
    $cmd = [string]$_.CommandLine
    ($name -like "python*") -and
    ($cmd -like "*body_v1_tick_once.py*") -and
    ($cmd -like "*--loop*") -and
    ($cmd -like "*$WorkspaceRoot*")
  }

  $rows = @()
  foreach ($item in @($items)) {
    $rows += [ordered]@{
      pid = [int]$item.ProcessId
      name = [string]$item.Name
      commandLine = [string]$item.CommandLine
      startedAt = Get-ProcessStartedAt -ProcessId ([int]$item.ProcessId)
    }
  }

  return @($rows | Sort-Object @{ Expression = { [string]$_.startedAt } })
}

function Get-WorkerLockInfo {
  $lock = Read-JsonFile -Path $workerLockPath
  $payload = [ordered]@{
    exists = $false
    path = $workerLockPath
    pid = 0
    startedAt = ""
    token = ""
    executionContext = ""
    alive = $false
    stale = $false
  }

  if ($lock -isnot [hashtable]) {
    return $payload
  }

  $pid = 0
  try {
    $pid = [int]($lock.pid)
  }
  catch {
    $pid = 0
  }

  $alive = Get-ProcessAlive -ProcessId $pid
  $payload.exists = $true
  $payload.pid = $pid
  $payload.startedAt = [string]($lock.startedAt)
  $payload.token = [string]($lock.token)
  $payload.executionContext = [string]($lock.executionContext)
  $payload.alive = $alive
  $payload.stale = ($pid -gt 0) -and (-not $alive)
  return $payload
}

function Clear-StaleWorkerLock {
  param([Parameter(Mandatory = $true)][hashtable]$LockInfo)

  if (-not [bool]$LockInfo.stale) {
    return $false
  }

  try {
    Remove-Item -LiteralPath $workerLockPath -Force -ErrorAction Stop
    Write-Log -Level "WARN" -Message "Removed stale body loop lock for dead pid=$($LockInfo.pid)"
    return $true
  }
  catch {
    Write-Log -Level "WARN" -Message "Failed to remove stale body loop lock: $($_.Exception.Message)"
    return $false
  }
}

function Get-LatestLoopSample {
  $latest = Get-ChildItem -LiteralPath $stateDir -Filter "body-loop-*.out" -File -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTimeUtc -Descending |
    Select-Object -First 1
  if ($null -eq $latest) {
    return $null
  }

  try {
    $lines = Get-Content -LiteralPath $latest.FullName -Tail 80 -Encoding UTF8 -ErrorAction Stop
  }
  catch {
    return [ordered]@{
      logPath = $latest.FullName
      lastWriteAt = $latest.LastWriteTimeUtc.ToString("o")
    }
  }

  $parsed = $null
  $tailLines = @($lines)
  [array]::Reverse($tailLines)
  foreach ($line in $tailLines) {
    $text = [string]$line
    if ([string]::IsNullOrWhiteSpace($text)) {
      continue
    }

    try {
      $parsed = $text | ConvertFrom-Json
      break
    }
    catch {
      continue
    }
  }

  if ($null -eq $parsed) {
    return [ordered]@{
      logPath = $latest.FullName
      lastWriteAt = $latest.LastWriteTimeUtc.ToString("o")
    }
  }

  $payload = Convert-ObjectToHashtable -InputObject $parsed
  $payload.logPath = $latest.FullName
  $payload.lastWriteAt = $latest.LastWriteTimeUtc.ToString("o")
  return $payload
}

function Get-StartupCmdPath {
  $startupDir = [Environment]::GetFolderPath([Environment+SpecialFolder]::Startup)
  return (Join-Path $startupDir "openclaw-body-loop-fastlane.cmd")
}

function Get-StartupStatus {
  $startupCmdPath = Get-StartupCmdPath
  Import-Module ScheduledTasks -ErrorAction SilentlyContinue | Out-Null
  $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
  $taskInfo = if ($task) { Get-ScheduledTaskInfo -TaskName $TaskName -ErrorAction SilentlyContinue } else { $null }

  return [ordered]@{
    mode = if ($task) { "scheduled_task" } elseif (Test-Path -LiteralPath $startupCmdPath) { "startup_folder" } else { "none" }
    scheduledTaskExists = [bool]($task -ne $null)
    scheduledTaskState = if ($taskInfo) { [string]$taskInfo.State } else { "" }
    startupCmdPath = $startupCmdPath
    startupCmdExists = (Test-Path -LiteralPath $startupCmdPath)
  }
}

function Get-WorkerStatus {
  $lockInfo = Get-WorkerLockInfo
  $workers = @(Get-BodyWorkerProcesses)
  $primaryWorker = $null

  if ([int]$lockInfo.pid -gt 0) {
    $primaryWorker = $workers | Where-Object { [int]$_.pid -eq [int]$lockInfo.pid } | Select-Object -First 1
  }

  if ($null -eq $primaryWorker -and $workers.Count -gt 0) {
    $primaryWorker = $workers[-1]
  }

  return [ordered]@{
    running = [bool]($primaryWorker -ne $null)
    processId = if ($primaryWorker) { [int]$primaryWorker.pid } else { 0 }
    startedAt = if ($primaryWorker) { [string]$primaryWorker.startedAt } else { "" }
    workerCount = $workers.Count
    duplicateWorkers = ($workers.Count -gt 1)
    workers = @($workers)
    lockConsistent = if ($primaryWorker -and [int]$lockInfo.pid -gt 0) { [int]$lockInfo.pid -eq [int]$primaryWorker.pid } else { [bool]$lockInfo.alive -eq $false }
  }
}

function Build-GuardianSnapshot {
  param(
    [Parameter(Mandatory = $true)][hashtable]$State,
    [Parameter(Mandatory = $true)][hashtable]$LockInfo,
    [Parameter(Mandatory = $true)][hashtable]$Worker,
    [Parameter(Mandatory = $true)][hashtable]$Startup,
    $LatestSample,
    $Launch,
    [string]$LaunchSkippedReason,
    [bool]$LockCleared
  )

  $updatedAt = (Get-Date).ToUniversalTime().ToString("o")
  $summary = if ([bool]$Worker.running) {
    "body loop healthy"
  } elseif ([bool]$LockInfo.stale) {
    "body loop stopped with stale lock"
  } else {
    "body loop not running"
  }

  if ($LaunchSkippedReason) {
    $summary = "$summary; $LaunchSkippedReason"
  }
  if ($Launch -and -not [bool]$Worker.running) {
    $summary = "$summary; restart failed"
  }

  $result = [ordered]@{
    status = if ([bool]$Worker.running) { "OK" } else { "WARN" }
    updatedAt = $updatedAt
    workspace = $WorkspaceRoot
    startup = $Startup
    lock = $LockInfo
    worker = $Worker
    lastLoopSample = if ($LatestSample) { $LatestSample } else { [ordered]@{} }
    launch = if ($Launch) { $Launch } else { [ordered]@{} }
    launchSkippedReason = $LaunchSkippedReason
    lockCleared = $LockCleared
    summary = $summary
    statePath = $statePath
    logPath = $logPath
  }

  $State["status"] = $result.status
  $State["updatedAt"] = $updatedAt
  $State["summary"] = $summary
  $State["startup"] = $Startup
  $State["lock"] = $LockInfo
  $State["worker"] = $Worker
  $State["lastLoopSample"] = $result.lastLoopSample
  $State["launchSkippedReason"] = $LaunchSkippedReason
  $State["lockCleared"] = $LockCleared
  Write-State -State $State

  return $result
}

function Get-GuardianSnapshot {
  param([hashtable]$State)

  if ($null -eq $State) {
    $State = [ordered]@{}
  }

  $lockInfo = Get-WorkerLockInfo
  $worker = Get-WorkerStatus
  $startup = Get-StartupStatus
  $latestSample = Get-LatestLoopSample

  return Build-GuardianSnapshot `
    -State $State `
    -LockInfo $lockInfo `
    -Worker $worker `
    -Startup $startup `
    -LatestSample $latestSample `
    -Launch $null `
    -LaunchSkippedReason "" `
    -LockCleared $false
}

function Invoke-StartWorker {
  if (-not (Test-Path -LiteralPath $startScriptPath)) {
    throw "Missing spawn helper: $startScriptPath"
  }
  if (-not (Test-Path -LiteralPath $workerScriptPath)) {
    throw "Missing worker script: $workerScriptPath"
  }

  $args = @(
    "-NoProfile",
    "-ExecutionPolicy", "Bypass",
    "-File", $startScriptPath,
    "-Workspace", $WorkspaceRoot,
    "-PythonCmd", $PythonCmd,
    "-SleepMinSeconds", "$SleepMinSeconds",
    "-SleepMaxSeconds", "$SleepMaxSeconds",
    "-IdleSleepSeconds", "$IdleSleepSeconds"
  )

  $raw = (& powershell.exe @args 2>&1 | Out-String).Trim()
  $exitCode = $LASTEXITCODE
  $parsed = $null

  if (-not [string]::IsNullOrWhiteSpace($raw)) {
    try {
      $parsed = Convert-ObjectToHashtable -InputObject ($raw | ConvertFrom-Json)
    }
    catch {
      $parsed = $null
    }
  }

  return [ordered]@{
    exitCode = [int]$exitCode
    raw = $raw
    parsed = if ($parsed -is [hashtable]) { $parsed } else { [ordered]@{} }
  }
}

function Remove-LegacyTempProbeTask {
  Import-Module ScheduledTasks -ErrorAction SilentlyContinue | Out-Null
  $legacy = Get-ScheduledTask -TaskName "OpenClaw Temp Probe" -ErrorAction SilentlyContinue
  if ($legacy) {
    try {
      Unregister-ScheduledTask -TaskName "OpenClaw Temp Probe" -Confirm:$false | Out-Null
      Write-Log -Message "Removed legacy scheduled task: OpenClaw Temp Probe"
      return "removed"
    }
    catch {
      try {
        Disable-ScheduledTask -TaskName "OpenClaw Temp Probe" | Out-Null
        Write-Log -Level "WARN" -Message "Disabled legacy scheduled task after unregister failed: OpenClaw Temp Probe"
        return "disabled"
      }
      catch {
        Write-Log -Level "WARN" -Message "Failed to clean legacy scheduled task OpenClaw Temp Probe: $($_.Exception.Message)"
        return "failed"
      }
    }
  }

  return "not_found"
}

function Install-StartupTask {
  $startupCmdPath = Get-StartupCmdPath
  $cleanupResult = Remove-LegacyTempProbeTask
  $scheduledTaskInstalled = $false
  $scheduledTaskError = $null

  try {
    Import-Module ScheduledTasks -ErrorAction Stop
    $argLine = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$guardianScriptPath`" -WorkspaceRoot `"$WorkspaceRoot`" -PythonCmd `"$PythonCmd`" -SleepMinSeconds $SleepMinSeconds -SleepMaxSeconds $SleepMaxSeconds -IdleSleepSeconds $IdleSleepSeconds -PollMilliseconds $PollMilliseconds -LaunchCooldownSeconds $LaunchCooldownSeconds"
    $action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $argLine
    $trigger = New-ScheduledTaskTrigger -AtLogOn
    $settings = New-ScheduledTaskSettingsSet `
      -AllowStartIfOnBatteries `
      -DontStopIfGoingOnBatteries `
      -MultipleInstances IgnoreNew `
      -StartWhenAvailable
    $userId = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    $principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel Limited

    Register-ScheduledTask `
      -TaskName $TaskName `
      -Action $action `
      -Trigger $trigger `
      -Settings $settings `
      -Principal $principal `
      -Force | Out-Null

    if ($StartTaskNow.IsPresent) {
      Start-ScheduledTask -TaskName $TaskName
    }

    $scheduledTaskInstalled = $true
    Write-Log -Message "Startup scheduled task installed: $TaskName (startNow=$($StartTaskNow.IsPresent))"
  }
  catch {
    $scheduledTaskError = $_.Exception.Message
    Write-Log -Level "WARN" -Message "Scheduled task install failed, falling back to Startup folder: $scheduledTaskError"
  }

  if (-not $scheduledTaskInstalled) {
    $cmdContent = @(
      "@echo off",
      "start `"`" /min powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$guardianScriptPath`" -WorkspaceRoot `"$WorkspaceRoot`" -PythonCmd `"$PythonCmd`" -SleepMinSeconds $SleepMinSeconds -SleepMaxSeconds $SleepMaxSeconds -IdleSleepSeconds $IdleSleepSeconds -PollMilliseconds $PollMilliseconds -LaunchCooldownSeconds $LaunchCooldownSeconds"
    ) -join [Environment]::NewLine
    Set-Content -LiteralPath $startupCmdPath -Value $cmdContent -Encoding ASCII
    if ($StartTaskNow.IsPresent) {
      $launchArgs = @(
        "-NoProfile",
        "-ExecutionPolicy", "Bypass",
        "-WindowStyle", "Hidden",
        "-File", $guardianScriptPath,
        "-WorkspaceRoot", $WorkspaceRoot,
        "-PythonCmd", $PythonCmd,
        "-SleepMinSeconds", "$SleepMinSeconds",
        "-SleepMaxSeconds", "$SleepMaxSeconds",
        "-IdleSleepSeconds", "$IdleSleepSeconds",
        "-PollMilliseconds", "$PollMilliseconds",
        "-LaunchCooldownSeconds", "$LaunchCooldownSeconds"
      )
      Start-Process -FilePath "powershell.exe" -ArgumentList $launchArgs -WindowStyle Hidden | Out-Null
    }
    Write-Log -Message "Startup folder fallback installed: $startupCmdPath (startNow=$($StartTaskNow.IsPresent))"
  }

  return [ordered]@{
    status = if ($scheduledTaskInstalled) { "INSTALLED_SCHEDULED_TASK" } else { "INSTALLED_STARTUP_FOLDER" }
    taskName = $TaskName
    startupCmdPath = $startupCmdPath
    cleanupResult = $cleanupResult
    scheduledTaskError = $scheduledTaskError
  }
}

function Remove-StartupTask {
  $removedScheduledTask = $false
  $removedStartupFile = $false
  $startupCmdPath = Get-StartupCmdPath

  try {
    Import-Module ScheduledTasks -ErrorAction Stop
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($task) {
      Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false | Out-Null
      $removedScheduledTask = $true
      Write-Log -Message "Startup scheduled task removed: $TaskName"
    }
  }
  catch {
    Write-Log -Level "WARN" -Message "Failed to remove scheduled task $TaskName : $($_.Exception.Message)"
  }

  if (Test-Path -LiteralPath $startupCmdPath) {
    Remove-Item -LiteralPath $startupCmdPath -Force
    $removedStartupFile = $true
    Write-Log -Message "Startup folder file removed: $startupCmdPath"
  }

  return [ordered]@{
    status = if ($removedScheduledTask -or $removedStartupFile) { "REMOVED" } else { "NOT_FOUND" }
    removedScheduledTask = $removedScheduledTask
    removedStartupFile = $removedStartupFile
    startupCmdPath = $startupCmdPath
  }
}

function Acquire-GuardianLock {
  if (Test-Path -LiteralPath $guardianLockPath) {
    $existing = Read-JsonFile -Path $guardianLockPath
    if ($existing -is [hashtable]) {
      $existingPid = 0
      try {
        $existingPid = [int]($existing.pid)
      }
      catch {
        $existingPid = 0
      }
      if ($existingPid -gt 0 -and (Get-ProcessAlive -ProcessId $existingPid)) {
        return [ordered]@{
          acquired = $false
          reason = "guardian lock active pid=$existingPid"
          token = ""
        }
      }
    }

    try {
      Remove-Item -LiteralPath $guardianLockPath -Force -ErrorAction SilentlyContinue
    }
    catch {
      Write-Log -Level "WARN" -Message "Failed to remove stale guardian lock: $($_.Exception.Message)"
    }
  }

  $token = [guid]::NewGuid().ToString()
  $payload = [ordered]@{
    pid = $PID
    token = $token
    startedAt = (Get-Date).ToUniversalTime().ToString("o")
  }
  Write-JsonFile -Path $guardianLockPath -Object $payload
  return [ordered]@{
    acquired = $true
    reason = ""
    token = $token
  }
}

function Release-GuardianLock {
  param([string]$Token)

  if (-not (Test-Path -LiteralPath $guardianLockPath)) {
    return
  }

  $current = Read-JsonFile -Path $guardianLockPath
  if ($current -is [hashtable] -and [string]$current.token -eq [string]$Token) {
    Remove-Item -LiteralPath $guardianLockPath -Force -ErrorAction SilentlyContinue
  }
}

function Invoke-GuardianPass {
  param([hashtable]$State)

  if ($null -eq $State) {
    $State = [ordered]@{}
  }

  $lockInfo = Get-WorkerLockInfo
  $worker = Get-WorkerStatus
  $launch = $null
  $launchSkippedReason = ""
  $lockCleared = $false

  if (-not [bool]$worker.running) {
    if ([bool]$lockInfo.stale) {
      $lockCleared = Clear-StaleWorkerLock -LockInfo $lockInfo
      $lockInfo = Get-WorkerLockInfo
      $worker = Get-WorkerStatus
    }

    if (-not [bool]$worker.running) {
      $lastLaunchAt = Get-StateDateTimeUtc -State $State -Key "lastLaunchAt"
      $cooldownActive = $false
      if ($lastLaunchAt) {
        $elapsed = ((Get-Date).ToUniversalTime() - $lastLaunchAt).TotalSeconds
        $cooldownActive = $elapsed -lt [double]$LaunchCooldownSeconds
      }

      if ($cooldownActive) {
        $launchSkippedReason = "launch_cooldown_active"
      }
      elseif ([int]$worker.workerCount -gt 1) {
        $launchSkippedReason = "duplicate_workers_detected"
      }
      else {
        try {
          $launch = Invoke-StartWorker
          $State["lastLaunchAt"] = (Get-Date).ToUniversalTime().ToString("o")
          $State["lastLaunchExitCode"] = [int]$launch.exitCode
          $State["lastLaunchRaw"] = [string]$launch.raw
          $State["lastLaunchSucceeded"] = ([int]$launch.exitCode -eq 0) -and [bool]($launch.parsed.isRunning)
        }
        catch {
          $launch = [ordered]@{
            exitCode = 1
            raw = $_.Exception.Message
            parsed = [ordered]@{}
          }
          $State["lastLaunchAt"] = (Get-Date).ToUniversalTime().ToString("o")
          $State["lastLaunchExitCode"] = 1
          $State["lastLaunchRaw"] = [string]$_.Exception.Message
          $State["lastLaunchSucceeded"] = $false
        }

        Start-Sleep -Seconds 2
        $lockInfo = Get-WorkerLockInfo
        $worker = Get-WorkerStatus
      }
    }
  }

  $latestSample = Get-LatestLoopSample
  $startup = Get-StartupStatus
  return Build-GuardianSnapshot `
    -State $State `
    -LockInfo $lockInfo `
    -Worker $worker `
    -Startup $startup `
    -LatestSample $latestSample `
    -Launch $launch `
    -LaunchSkippedReason $launchSkippedReason `
    -LockCleared $lockCleared
}

if ($InstallStartup.IsPresent) {
  $result = Install-StartupTask
  $result | ConvertTo-Json -Depth 8
  exit 0
}

if ($RemoveStartup.IsPresent) {
  $result = Remove-StartupTask
  $result | ConvertTo-Json -Depth 8
  exit 0
}

if ($Status.IsPresent) {
  $snapshot = Get-GuardianSnapshot -State (Read-State)
  $snapshot | ConvertTo-Json -Depth 10
  exit 0
}

$lockHandle = Acquire-GuardianLock
if (-not [bool]$lockHandle.acquired) {
  $snapshot = Get-GuardianSnapshot -State (Read-State)
  $snapshot.status = "WARN"
  $snapshot.summary = $lockHandle.reason
  $snapshot | ConvertTo-Json -Depth 10
  exit 0
}

try {
  do {
    $snapshot = Invoke-GuardianPass -State (Read-State)
    if ($Once.IsPresent) {
      $snapshot | ConvertTo-Json -Depth 10
      break
    }

    Start-Sleep -Milliseconds ([Math]::Max(1000, $PollMilliseconds))
  } while ($true)
}
finally {
  Release-GuardianLock -Token ([string]$lockHandle.token)
}
