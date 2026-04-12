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
$loopStatePath = Join-Path $stateDir "body-loop-state.json"
$ownerLeasePath = Join-Path $WorkspaceRoot "brain\_state\lifecycle\owner-lease-state.json"
$logPath = Join-Path $stateDir "body-loop-guardian.log"
$workerLockPath = Join-Path $stateDir "body-v1-loop.lock"
$guardianLockPath = Join-Path $stateDir "body-loop-guardian.lock"
$startScriptPath = Join-Path $PSScriptRoot "start_body_v1_loop.ps1"
$workerScriptPath = Join-Path $WorkspaceRoot "brain\tools\body_v1_tick_once.py"
$guardianScriptPath = if ([string]::IsNullOrWhiteSpace($PSCommandPath)) { $MyInvocation.MyCommand.Path } else { $PSCommandPath }
$launcherScriptPath = Join-Path $PSScriptRoot "launch_hidden_powershell.vbs"
$guardianCommonPath = Join-Path $PSScriptRoot "guardian_skeleton_common.ps1"
$guardianHeartbeatStaleSeconds = [Math]::Max(30, [int][Math]::Ceiling(($PollMilliseconds / 1000.0) * 3))

New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
if (-not (Test-Path -LiteralPath $guardianCommonPath)) {
  throw "Guardian skeleton helper missing: $guardianCommonPath"
}
. $guardianCommonPath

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

function Is-DictionaryLike {
  param($InputObject)

  return ($InputObject -is [System.Collections.IDictionary])
}

function Normalize-MatchText {
  param([string]$Value)

  return ([string]($Value)).Trim().ToLowerInvariant().Replace("/", "\")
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

function Get-OwnerLeaseStatus {
  $lease = Read-JsonFile -Path $ownerLeasePath
  if (-not (Is-DictionaryLike $lease)) {
    return [ordered]@{
      available = $false
      leaseStatus = "uninitialized"
      localRoleState = "standby"
      localActivationAllowed = $true
      summary = "Owner lease is uninitialized; body-loop guardian remains permissive until bootstrap-live records an active owner."
    }
  }
  return [ordered]@{
    available = $true
    leaseStatus = [string]($lease.leaseStatus)
    localRoleState = [string]($lease.localRoleState)
    localActivationAllowed = [bool]$lease.localActivationAllowed
    summary = [string]($lease.summary)
  }
}

function Read-State {
  $state = Read-JsonFile -Path $statePath
  if (Is-DictionaryLike $state) {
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
    [Parameter(Mandatory = $true)]$State,
    [Parameter(Mandatory = $true)][string]$Key
  )

  if (-not (Is-DictionaryLike $State) -or -not $State.Contains($Key) -or [string]::IsNullOrWhiteSpace([string]$State[$Key])) {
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

function Test-LockProcessMatch {
  param(
    [int]$ProcessId,
    [string]$StartedAt
  )

  if ($ProcessId -le 0) {
    return $false
  }

  if (-not (Get-ProcessAlive -ProcessId $ProcessId)) {
    return $false
  }

  if ([string]::IsNullOrWhiteSpace($StartedAt)) {
    return $true
  }

  $processStartedAt = Get-ProcessStartedAt -ProcessId $ProcessId
  if ([string]::IsNullOrWhiteSpace($processStartedAt)) {
    return $false
  }

  try {
    $lockStarted = [DateTimeOffset]::Parse($StartedAt).UtcDateTime
    $actualStarted = [DateTimeOffset]::Parse($processStartedAt).UtcDateTime
    return [Math]::Abs((New-TimeSpan -Start $lockStarted -End $actualStarted).TotalSeconds) -le 30
  }
  catch {
    return $false
  }
}

function Get-BodyWorkerProcesses {
  $normalizedWorkspace = Normalize-MatchText -Value $WorkspaceRoot
  $normalizedWorkerScript = Normalize-MatchText -Value $workerScriptPath
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    $name = [string]$_.Name
    $cmd = Normalize-MatchText -Value ([string]$_.CommandLine)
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

  if (-not (Is-DictionaryLike $lock)) {
    return $payload
  }

  $targetPid = 0
  try {
    $targetPid = [int]($lock.pid)
  }
  catch {
    $targetPid = 0
  }

  $matchingWorker = $null
  if ($targetPid -gt 0) {
    $matchingWorker = @(Get-BodyWorkerProcesses | Where-Object { [int]$_.pid -eq $targetPid } | Select-Object -First 1)
  }
  $alive = $false
  if ($matchingWorker -and $matchingWorker.Count -gt 0) {
    $alive = $true
  }
  $payload.exists = $true
  $payload.pid = $targetPid
  $payload.startedAt = if ($alive -and $matchingWorker[0].startedAt) { [string]$matchingWorker[0].startedAt } else { [string]($lock.startedAt) }
  $payload.token = [string]($lock.token)
  $payload.executionContext = [string]($lock.executionContext)
  $payload.alive = $alive
  $payload.stale = ($targetPid -gt 0) -and (-not $alive)
  return $payload
}

function Get-GuardianLockInfo {
  $lock = Read-JsonFile -Path $guardianLockPath
  $payload = [ordered]@{
    exists = $false
    path = $guardianLockPath
    pid = 0
    startedAt = ""
    token = ""
    alive = $false
    stale = $false
  }

  if (-not (Is-DictionaryLike $lock)) {
    return $payload
  }

  $targetPid = 0
  try {
    $targetPid = [int]($lock.pid)
  }
  catch {
    $targetPid = 0
  }

  $alive = Get-ProcessAlive -ProcessId $targetPid
  $payload.exists = $true
  $payload.pid = $targetPid
  $payload.startedAt = [string]($lock.startedAt)
  $payload.token = [string]($lock.token)
  $payload.alive = $alive
  $payload.stale = ($targetPid -gt 0) -and (-not $alive)
  return $payload
}

function Clear-StaleWorkerLock {
  param([Parameter(Mandatory = $true)]$LockInfo)

  if (-not (Is-DictionaryLike $LockInfo) -or -not [bool]$LockInfo.stale) {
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

function Read-FileTailText {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [int]$MaxBytes = 16384
  )

  if (-not (Test-Path -LiteralPath $Path)) {
    return ""
  }

  $stream = $null
  $reader = $null
  try {
    $fileInfo = Get-Item -LiteralPath $Path -ErrorAction Stop
    $length = [int64]$fileInfo.Length
    $start = [Math]::Max(0, $length - [Math]::Max(1024, $MaxBytes))
    $stream = [System.IO.File]::Open($Path, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
    [void]$stream.Seek($start, [System.IO.SeekOrigin]::Begin)
    $reader = New-Object System.IO.StreamReader($stream, [System.Text.Encoding]::UTF8, $true, 1024, $true)
    $text = $reader.ReadToEnd()
    if ($start -gt 0 -and -not [string]::IsNullOrWhiteSpace($text)) {
      $parts = @($text -split "`r?`n")
      if ($parts.Count -gt 1) {
        $text = [string]::Join([Environment]::NewLine, $parts[1..($parts.Count - 1)])
      }
    }
    return $text
  }
  catch {
    Write-Log -Level "WARN" -Message "Failed to read file tail for $Path : $($_.Exception.Message)"
    return ""
  }
  finally {
    if ($reader) {
      try { $reader.Dispose() } catch {}
    }
    if ($stream) {
      try { $stream.Dispose() } catch {}
    }
  }
}

function Get-LatestLoopSample {
  $latest = Get-ChildItem -LiteralPath $stateDir -Filter "body-loop-*.out" -File -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTimeUtc -Descending |
    Select-Object -First 1
  if ($null -eq $latest) {
    return $null
  }

  $tailText = Read-FileTailText -Path $latest.FullName -MaxBytes 32768
  if ([string]::IsNullOrWhiteSpace($tailText)) {
    return [ordered]@{
      logPath = $latest.FullName
      lastWriteAt = $latest.LastWriteTimeUtc.ToString("o")
    }
  }
  $lines = @($tailText -split "`r?`n")

  $stderrPath = [System.IO.Path]::ChangeExtension($latest.FullName, ".err")
  $stderrPreview = ""
  if (Test-Path -LiteralPath $stderrPath) {
    $stderrTail = Read-FileTailText -Path $stderrPath -MaxBytes 16384
    if (-not [string]::IsNullOrWhiteSpace($stderrTail)) {
      $stderrLines = @($stderrTail -split "`r?`n")
      $nonEmpty = @($stderrLines | Where-Object { -not [string]::IsNullOrWhiteSpace([string]$_) })
      if (@($nonEmpty).Count -gt 0) {
        $stderrPreview = [string]((@($nonEmpty) | Select-Object -Last 12) -join " ")
      }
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
      stderrPath = if (Test-Path -LiteralPath $stderrPath) { $stderrPath } else { "" }
      stderrPreview = $stderrPreview
    }
  }

  $payload = Convert-ObjectToHashtable -InputObject $parsed
  $payload.logPath = $latest.FullName
  $payload.lastWriteAt = $latest.LastWriteTimeUtc.ToString("o")
  $payload.stderrPath = if (Test-Path -LiteralPath $stderrPath) { $stderrPath } else { "" }
  $payload.stderrPreview = $stderrPreview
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

function Wait-ForGuardianHeartbeat {
  param(
    [datetime]$StartedAfterUtc,
    [int]$TimeoutSeconds = 20
  )

  $deadline = (Get-Date).ToUniversalTime().AddSeconds([Math]::Max(5, $TimeoutSeconds))
  do {
    $state = Read-State
    $guardianLock = Get-GuardianLockInfo
    $guardian = if (Is-DictionaryLike $state) { $state["guardian"] } else { $null }
    $heartbeatAt = if ((Is-DictionaryLike $guardian) -and -not [string]::IsNullOrWhiteSpace([string]$guardian["heartbeatAt"])) {
      [string]$guardian["heartbeatAt"]
    } else {
      [string]($state["guardianHeartbeatAt"])
    }
    $heartbeatDt = $null
    if (-not [string]::IsNullOrWhiteSpace($heartbeatAt)) {
      try {
        $heartbeatDt = [DateTimeOffset]::Parse($heartbeatAt).UtcDateTime
      }
      catch {
        $heartbeatDt = $null
      }
    }

    if ([bool]$guardianLock.alive -and $heartbeatDt -and $heartbeatDt -ge $StartedAfterUtc) {
      return [ordered]@{
        ok = $true
        heartbeatAt = $heartbeatAt
        guardianPid = [int]$guardianLock.pid
      }
    }

    Start-Sleep -Seconds 1
  } while ((Get-Date).ToUniversalTime() -lt $deadline)

  return [ordered]@{
    ok = $false
    heartbeatAt = ""
    guardianPid = 0
  }
}

function Get-WorkerStatus {
  param(
    $LockInfo = $null,
    $LatestSample = $null
  )

  if (-not (Is-DictionaryLike $LockInfo)) {
    $LockInfo = Get-WorkerLockInfo
  }

  $workers = @(Get-BodyWorkerProcesses)
  $primaryWorker = $null
  $detectionSource = "none"
  $canonicalSource = ""
  $duplicatePids = @()

  if ([int]$LockInfo.pid -gt 0 -and [bool]$LockInfo.alive) {
    $matched = @($workers | Where-Object { [int]$_.pid -eq [int]$LockInfo.pid } | Select-Object -First 1)
    if ($matched.Count -gt 0) {
      $primaryWorker = $matched[0]
      $detectionSource = "lock_pid"
      $canonicalSource = "lock_pid"
    }
    elseif (-not [string]::IsNullOrWhiteSpace([string]$LockInfo.startedAt)) {
      $matched = @($workers | Where-Object {
        [string]$_.startedAt -eq [string]$LockInfo.startedAt
      } | Select-Object -First 1)
      if ($matched.Count -gt 0) {
        $primaryWorker = $matched[0]
        $detectionSource = "lock_started_at"
        $canonicalSource = "lock_started_at"
      }
    }
    if ($null -eq $primaryWorker) {
      $primaryWorker = [ordered]@{
        pid = [int]$LockInfo.pid
        name = "python"
        commandLine = ""
        startedAt = if ([string]::IsNullOrWhiteSpace([string]$LockInfo.startedAt)) { Get-ProcessStartedAt -ProcessId ([int]$LockInfo.pid) } else { [string]$LockInfo.startedAt }
      }
      $detectionSource = "lock_pid"
      $canonicalSource = "lock_pid"
    }
  }

  if ($null -eq $primaryWorker -and [bool]$LockInfo.stale) {
    return [ordered]@{
      running = $false
      processId = 0
      startedAt = ""
      workerCount = 0
      duplicateWorkers = $false
      workers = @()
      detectionSource = "stale_lock"
      lockConsistent = $false
      duplicatePids = @()
      canonicalSource = ""
    }
  }

  if ($null -eq $primaryWorker -and $workers.Count -gt 0) {
    $primaryWorker = $workers[0]
    $detectionSource = if ($workers.Count -gt 1) { "process_scan_duplicate" } else { "process_scan" }
    $canonicalSource = if ($workers.Count -gt 1) { "oldest_process_scan" } else { "process_scan" }
  }

  if ($null -eq $primaryWorker -and (Is-DictionaryLike $LatestSample) -and -not [string]::IsNullOrWhiteSpace([string]$LatestSample.at)) {
    $detectionSource = "sample_only"
  }

  if ($primaryWorker) {
    $duplicatePids = @(
      $workers |
        Where-Object { [int]$_.pid -ne [int]$primaryWorker.pid } |
        ForEach-Object { [int]$_.pid }
    )
  }

  return [ordered]@{
    running = [bool]($primaryWorker -ne $null)
    processId = if ($primaryWorker) { [int]$primaryWorker.pid } else { 0 }
    startedAt = if ($primaryWorker) { [string]$primaryWorker.startedAt } else { "" }
    workerCount = $workers.Count
    duplicateWorkers = ($workers.Count -gt 1)
    workers = @($workers)
    detectionSource = $detectionSource
    lockConsistent = if ($primaryWorker -and [int]$LockInfo.pid -gt 0) { [int]$LockInfo.pid -eq [int]$primaryWorker.pid } else { [bool]$LockInfo.alive -eq $false }
    duplicatePids = @($duplicatePids)
    canonicalSource = $canonicalSource
  }
}

function Write-WorkerLockForProcess {
  param(
    [Parameter(Mandatory = $true)]$Worker,
    [string]$ExecutionContext = "body_v1"
  )
  if ($null -eq $Worker -or [int]$Worker.pid -le 0) {
    return $false
  }
  $payload = [ordered]@{
    pid = [int]$Worker.pid
    token = "guardian-adopted-$([int]$Worker.pid)"
    startedAt = [string]$Worker.startedAt
    executionContext = $ExecutionContext
  }
  try {
    Set-Content -LiteralPath $workerLockPath -Value ($payload | ConvertTo-Json -Depth 6) -Encoding UTF8
    return $true
  }
  catch {
    Write-Log -Level "WARN" -Message "Failed to refresh body worker lock for pid=$([int]$Worker.pid): $($_.Exception.Message)"
    return $false
  }
}

function Stop-DuplicateWorkerProcesses {
  param(
    [Parameter(Mandatory = $true)][int]$CanonicalPid,
    [Parameter(Mandatory = $true)]$Workers
  )
  $stopped = @()
  foreach ($worker in @($Workers)) {
    $pid = [int]$worker.pid
    if ($pid -le 0 -or $pid -eq $CanonicalPid) {
      continue
    }
    try {
      Stop-Process -Id $pid -Force -ErrorAction Stop
      $stopped += $pid
      Write-Log -Level "WARN" -Message "Stopped duplicate body worker pid=$pid (canonical pid=$CanonicalPid)"
    }
    catch {
      Write-Log -Level "WARN" -Message "Failed to stop duplicate body worker pid=${pid}: $($_.Exception.Message)"
    }
  }
  return @($stopped)
}

function Build-GuardianSnapshot {
  param(
    [Parameter(Mandatory = $true)]$State,
    [Parameter(Mandatory = $true)]$LockInfo,
    [Parameter(Mandatory = $true)]$Worker,
    [Parameter(Mandatory = $true)]$Guardian,
    [Parameter(Mandatory = $true)]$Startup,
    [Parameter(Mandatory = $true)]$OwnerLease,
    $LatestSample,
    $Launch,
    [string]$LaunchSkippedReason,
    [bool]$LockCleared,
    [string]$WorkerAction = "",
    [bool]$PersistState = $true
  )

  $updatedAt = (Get-Date).ToUniversalTime().ToString("o")
  $storedHeartbeatAt = [string]($State["guardianHeartbeatAt"])
  $storedPassAt = [string]($State["lastSuccessfulPassAt"])
  $guardianHeartbeatAt = if ($PersistState) { $updatedAt } elseif (-not [string]::IsNullOrWhiteSpace($storedPassAt)) { $storedPassAt } else { $storedHeartbeatAt }
  $guardianRunning = [bool]$Guardian.alive
  $guardianHeartbeatDt = $null
  if (-not [string]::IsNullOrWhiteSpace($guardianHeartbeatAt)) {
    try {
      $guardianHeartbeatDt = [DateTimeOffset]::Parse($guardianHeartbeatAt).UtcDateTime
    }
    catch {
      $guardianHeartbeatDt = $null
    }
  }
  $guardianStale = $false
  if (-not $guardianRunning -and $guardianHeartbeatDt) {
    $guardianStale = (((Get-Date).ToUniversalTime() - $guardianHeartbeatDt).TotalSeconds -gt $guardianHeartbeatStaleSeconds)
  }
  $launchFailureReason = ""
  if ($Launch -and -not [bool]$Worker.running) {
    if (Is-DictionaryLike $LatestSample) {
      $launchFailureReason = [string]$LatestSample.stderrPreview
    }
    if ([string]::IsNullOrWhiteSpace($launchFailureReason)) {
      $launchFailureReason = [string]$State["lastLaunchRaw"]
    }
    if ([string]::IsNullOrWhiteSpace($launchFailureReason) -and (Is-DictionaryLike $Launch)) {
      $launchFailureReason = [string]$Launch.raw
    }
    $launchFailureReason = ([string]$launchFailureReason).Trim()
  }

  $summary = if (-not [bool]$OwnerLease.localActivationAllowed) {
    "body loop standby under owner lease"
  } elseif ([bool]$Worker.running -and $guardianRunning) {
    "body loop healthy"
  } elseif ([bool]$Worker.running) {
    "body loop running but guardian is missing"
  } elseif ([bool]$LockInfo.stale) {
    "body loop stopped with stale lock"
  } else {
    "body loop not running"
  }

  if ($LaunchSkippedReason) {
    $summary = "$summary; $LaunchSkippedReason"
  }
  if ($Launch -and -not [bool]$Worker.running) {
    $summary = if ([string]::IsNullOrWhiteSpace($launchFailureReason)) { "$summary; restart failed" } else { "$summary; restart failed: $launchFailureReason" }
  }
  if ($WorkerAction) {
    $summary = "$summary; $WorkerAction"
  }

  $result = [ordered]@{
    status = if ([bool]$Worker.running) { "OK" } else { "WARN" }
    updatedAt = $updatedAt
    workspace = $WorkspaceRoot
    startup = $Startup
    ownerLease = $OwnerLease
    lock = $LockInfo
    worker = $Worker
    guardian = [ordered]@{
      running = $guardianRunning
      pid = [int]$Guardian.pid
      lockExists = [bool]$Guardian.exists
      lockStale = [bool]$Guardian.stale
      heartbeatAt = $guardianHeartbeatAt
      stale = $guardianStale
    }
    lastLoopSample = if ($LatestSample) { $LatestSample } else { [ordered]@{} }
    launch = if ($Launch) { $Launch } else { [ordered]@{} }
    launchSkippedReason = $LaunchSkippedReason
    lastLaunchFailureReason = $launchFailureReason
    lockCleared = $LockCleared
    workerDetectionSource = [string]$Worker.detectionSource
    workerAction = $WorkerAction
    canonicalPid = if ([bool]$Worker.running) { [int]$Worker.processId } else { 0 }
    canonicalStartedAt = if ([bool]$Worker.running) { [string]$Worker.startedAt } else { "" }
    canonicalSource = [string]$Worker.canonicalSource
    duplicatePids = @($Worker.duplicatePids)
    singletonState = if ([bool]$Worker.running -and -not [bool]$Worker.duplicateWorkers) { "healthy" } elseif ([bool]$Worker.running -and [bool]$Worker.duplicateWorkers) { "duplicate_unresolved" } elseif ($WorkerAction -like "duplicate_*") { "duplicate_evicted" } elseif ($WorkerAction -like "adopted_*") { "adopted" } else { "not_running" }
    lastSingletonDecision = if ([string]::IsNullOrWhiteSpace($WorkerAction)) { [string]$Worker.detectionSource } else { $WorkerAction }
    lastSingletonDecisionAt = $updatedAt
    summary = $summary
    statePath = $statePath
    logPath = $logPath
  }

  if ($PersistState) {
    $State["status"] = $result.status
    $State["updatedAt"] = $updatedAt
    $State["summary"] = $summary
    $State["startup"] = $Startup
    $State["lock"] = $LockInfo
    $State["worker"] = $Worker
    $State["guardian"] = $result.guardian
    $State["guardianHeartbeatAt"] = $guardianHeartbeatAt
    $State["lastSuccessfulPassAt"] = $updatedAt
     $State["lastLoopSample"] = $result.lastLoopSample
     $State["launchSkippedReason"] = $LaunchSkippedReason
     $State["lastLaunchFailureReason"] = $launchFailureReason
     $State["lockCleared"] = $LockCleared
     $State["workerDetectionSource"] = [string]$Worker.detectionSource
     $State["workerAction"] = $WorkerAction
     $State["canonicalPid"] = $result.canonicalPid
     $State["canonicalStartedAt"] = $result.canonicalStartedAt
     $State["canonicalSource"] = $result.canonicalSource
     $State["duplicatePids"] = $result.duplicatePids
     $State["singletonState"] = $result.singletonState
     $State["lastSingletonDecision"] = $result.lastSingletonDecision
     $State["lastSingletonDecisionAt"] = $result.lastSingletonDecisionAt
    Write-State -State $State
    Set-Content -LiteralPath $loopStatePath -Value (([ordered]@{
      available = $true
      running = [bool]$Worker.running
      workerPid = [int]$result.canonicalPid
      workerStartedAt = [string]$result.canonicalStartedAt
      workerCount = [int]$Worker.workerCount
      duplicatePids = @($result.duplicatePids)
      canonicalPid = [int]$result.canonicalPid
      canonicalStartedAt = [string]$result.canonicalStartedAt
      canonicalSource = [string]$result.canonicalSource
      singletonState = [string]$result.singletonState
      lastSingletonDecision = [string]$result.lastSingletonDecision
      lastSingletonDecisionAt = [string]$result.lastSingletonDecisionAt
      summary = $summary
      statePath = "brain\\_state\\body\\body-loop-state.json"
      lastUpdatedAt = $updatedAt
    } | ConvertTo-Json -Depth 8)) -Encoding UTF8
  }

  return $result
}

function Get-GuardianSnapshot {
  param($State)

  if ($null -eq $State) {
    $State = [ordered]@{}
  }

  $lockInfo = Get-WorkerLockInfo
  $latestSample = Get-LatestLoopSample
  $worker = Get-WorkerStatus -LockInfo $lockInfo -LatestSample $latestSample
  $guardian = Get-GuardianLockInfo
  $startup = Get-StartupStatus
  $ownerLease = Get-OwnerLeaseStatus

  return Build-GuardianSnapshot `
    -State $State `
    -LockInfo $lockInfo `
    -Worker $worker `
    -Guardian $guardian `
    -Startup $startup `
    -OwnerLease $ownerLease `
    -LatestSample $latestSample `
    -Launch $null `
    -LaunchSkippedReason "" `
    -LockCleared $false `
    -WorkerAction "" `
    -PersistState $false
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
    parsed = if (Is-DictionaryLike $parsed) { $parsed } else { [ordered]@{} }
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
  $launchVerified = $false
  $launchVerification = [ordered]@{}

  try {
    Import-Module ScheduledTasks -ErrorAction Stop
    $argLine = "`"$launcherScriptPath`" `"$guardianScriptPath`" -WorkspaceRoot `"$WorkspaceRoot`" -TaskName `"$TaskName`""
    $action = New-ScheduledTaskAction -Execute "wscript.exe" -Argument $argLine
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
      $launchRequestedAt = (Get-Date).ToUniversalTime()
      Start-ScheduledTask -TaskName $TaskName
      $launchVerification = Wait-ForGuardianHeartbeat -StartedAfterUtc $launchRequestedAt
      $launchVerified = [bool]$launchVerification.ok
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
      "start `"`" /min wscript.exe `"$launcherScriptPath`" `"$guardianScriptPath`" -WorkspaceRoot `"$WorkspaceRoot`" -TaskName `"$TaskName`""
    ) -join [Environment]::NewLine
    Set-Content -LiteralPath $startupCmdPath -Value $cmdContent -Encoding ASCII
    if ($StartTaskNow.IsPresent) {
      $launchRequestedAt = (Get-Date).ToUniversalTime()
      $launchArgs = @(
        $launcherScriptPath,
        $guardianScriptPath,
        "-WorkspaceRoot", $WorkspaceRoot,
        "-TaskName", $TaskName
      )
      Start-Process -FilePath "wscript.exe" -ArgumentList $launchArgs -WindowStyle Hidden | Out-Null
      $launchVerification = Wait-ForGuardianHeartbeat -StartedAfterUtc $launchRequestedAt
      $launchVerified = [bool]$launchVerification.ok
    }
    Write-Log -Message "Startup folder fallback installed: $startupCmdPath (startNow=$($StartTaskNow.IsPresent))"
  }

  return [ordered]@{
    status = if ($scheduledTaskInstalled) { "INSTALLED_SCHEDULED_TASK" } else { "INSTALLED_STARTUP_FOLDER" }
    taskName = $TaskName
    startupCmdPath = $startupCmdPath
    cleanupResult = $cleanupResult
    scheduledTaskError = $scheduledTaskError
    launchVerified = $launchVerified
    launchVerification = $launchVerification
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
  return Acquire-CanonicalGuardianLock -LockPath $guardianLockPath -WorkspaceRoot $WorkspaceRoot -TaskName $TaskName -CurrentPid $PID -IsPidAlive {
    param($ProcessId)
    if ($ProcessId -le 0) {
      return $false
    }
    return Get-ProcessAlive -ProcessId $ProcessId
  }
}

function Release-GuardianLock {
  param([string]$Token)
  Release-CanonicalGuardianLock -LockPath $guardianLockPath -Token $Token
}

function Invoke-GuardianPass {
  param($State)

  if ($null -eq $State) {
    $State = [ordered]@{}
  }

  $lockInfo = Get-WorkerLockInfo
  $latestSample = Get-LatestLoopSample
  $worker = Get-WorkerStatus -LockInfo $lockInfo -LatestSample $latestSample
  $ownerLease = Get-OwnerLeaseStatus
  $launch = $null
  $launchSkippedReason = ""
  $lockCleared = $false
  $workerAction = ""

  if (-not [bool]$ownerLease.localActivationAllowed) {
    $guardian = Get-GuardianLockInfo
    $latestSample = Get-LatestLoopSample
    $startup = Get-StartupStatus
    $launchSkippedReason = "owner_lease_standby"
    return Build-GuardianSnapshot `
      -State $State `
      -LockInfo $lockInfo `
      -Worker $worker `
      -Guardian $guardian `
      -Startup $startup `
      -OwnerLease $ownerLease `
      -LatestSample $latestSample `
      -Launch $null `
      -LaunchSkippedReason $launchSkippedReason `
      -LockCleared $false `
      -WorkerAction "standby_no_relaunch" `
      -PersistState $true
  }

  if (-not [bool]$worker.running) {
    if ([bool]$lockInfo.stale) {
      $lockCleared = Clear-StaleWorkerLock -LockInfo $lockInfo
      $lockInfo = Get-WorkerLockInfo
      $latestSample = Get-LatestLoopSample
      $worker = Get-WorkerStatus -LockInfo $lockInfo -LatestSample $latestSample
      if ($lockCleared) {
        $workerAction = "cleared_stale_lock"
      }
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
          $State["lastLaunchFailureReason"] = ""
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
          $State["lastLaunchFailureReason"] = [string]$_.Exception.Message
        }

        Start-Sleep -Seconds 2
        $lockInfo = Get-WorkerLockInfo
        $latestSample = Get-LatestLoopSample
        $worker = Get-WorkerStatus -LockInfo $lockInfo -LatestSample $latestSample
        if ([bool]$worker.running) {
          $workerAction = "relaunched_worker"
          $State["lastLaunchSucceeded"] = $true
          $State["lastLaunchFailureReason"] = ""
        }
        else {
          $State["lastLaunchSucceeded"] = $false
        }
      }
    }
  }
  elseif ($worker.detectionSource -eq "lock_pid") {
    $workerAction = "adopted_lock_pid"
  }
  elseif ($worker.detectionSource -like "process_scan*") {
    $workerAction = "adopted_process_scan"
  }

  if ([bool]$worker.running -and [int]$worker.processId -gt 0) {
    $lockRefreshed = $false
    if (-not [bool]$worker.lockConsistent) {
      $lockRefreshed = Write-WorkerLockForProcess -Worker ([ordered]@{ pid = [int]$worker.processId; startedAt = [string]$worker.startedAt })
      if ($lockRefreshed -and [string]::IsNullOrWhiteSpace($workerAction)) {
        $workerAction = "adopted_process_scan"
      }
    }
    if ([bool]$worker.duplicateWorkers) {
      $stoppedPids = Stop-DuplicateWorkerProcesses -CanonicalPid ([int]$worker.processId) -Workers $worker.workers
      Start-Sleep -Seconds 1
      $lockInfo = Get-WorkerLockInfo
      $latestSample = Get-LatestLoopSample
      $worker = Get-WorkerStatus -LockInfo $lockInfo -LatestSample $latestSample
      if (@($stoppedPids).Count -gt 0 -and -not [bool]$worker.duplicateWorkers) {
        $workerAction = "duplicate_workers_evicted"
      }
      elseif ([bool]$worker.duplicateWorkers) {
        $workerAction = "duplicate_workers_unresolved"
      }
    }
  }

  $guardian = Get-GuardianLockInfo
  $latestSample = Get-LatestLoopSample
  $startup = Get-StartupStatus
  return Build-GuardianSnapshot `
    -State $State `
    -LockInfo $lockInfo `
    -Worker $worker `
    -Guardian $guardian `
    -Startup $startup `
    -OwnerLease $ownerLease `
    -LatestSample $latestSample `
    -Launch $launch `
    -LaunchSkippedReason $launchSkippedReason `
    -LockCleared $lockCleared `
    -WorkerAction $workerAction `
    -PersistState $true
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
