param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [int]$PollMilliseconds = 5000,
  [string]$TaskName = "OpenClaw Controller Daemon (fastlane)",
  [switch]$InstallStartup,
  [switch]$RemoveStartup,
  [switch]$StartTaskNow,
  [switch]$Status,
  [switch]$Once
)

$ErrorActionPreference = "Stop"

$stateDir = Join-Path $WorkspaceRoot "brain\_state\lifecycle"
$statePath = Join-Path $stateDir "controller-daemon-state.json"
$tokenPath = Join-Path $stateDir "controller-daemon-token.txt"
$guardianLockPath = Join-Path $stateDir "controller-daemon-guardian.lock"
$guardianStatePath = Join-Path $stateDir "controller-daemon-guardian-state.json"
$guardianEventsPath = Join-Path $stateDir "controller-daemon-guardian-events.jsonl"
$daemonScriptPath = Join-Path $WorkspaceRoot "brain\tools\me_anna_ctl_daemon.py"
$guardianScriptPath = Join-Path $WorkspaceRoot "brain\tools\me_anna_ctl_daemon_guardian.ps1"
$templatePath = Join-Path $WorkspaceRoot "brain\config\windows_task_templates\openclaw-controller-daemon-fastlane.task.xml"
$logPath = Join-Path $stateDir "controller-daemon-guardian.log"
$guardianCommonPath = Join-Path $PSScriptRoot "guardian_skeleton_common.ps1"
$controllerPortStart = 18791
$controllerPortEnd = 18810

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

function Get-ProcessAlive {
  param([int]$ProcessId)
  if ($ProcessId -le 0) {
    return $false
  }
  return [bool](Get-Process -Id $ProcessId -ErrorAction SilentlyContinue)
}

function Get-GuardianProcesses {
  $escapedScriptPath = [regex]::Escape($guardianScriptPath)
  $escapedWorkspace = [regex]::Escape($WorkspaceRoot)
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      (($_.Name -eq 'powershell.exe') -or ($_.Name -eq 'pwsh.exe')) -and
      ([string]$_.CommandLine -match $escapedScriptPath) -and
      ([string]$_.CommandLine -match $escapedWorkspace)
    } |
    Sort-Object CreationDate
  return @($items)
}

function Get-GuardianProcessAlive {
  param([int]$ProcessId)
  if ($ProcessId -le 0) {
    return $false
  }
  $items = Get-GuardianProcesses
  return [bool]($items | Where-Object { [int]$_.ProcessId -eq $ProcessId } | Select-Object -First 1)
}

function Add-DaemonCandidate {
  param(
    [Parameter(Mandatory = $true)]$Candidates,
    [Parameter(Mandatory = $true)]$Seen,
    [Parameter(Mandatory = $true)]$Process,
    [int]$MatchedPort = 0,
    [string]$Source = ""
  )
  $processIdValue = 0
  try { $processIdValue = [int]$Process.ProcessId } catch { $processIdValue = 0 }
  if ($processIdValue -le 0 -or $Seen.ContainsKey($processIdValue)) {
    return
  }
  $Seen[$processIdValue] = $true
  $Candidates.Add([pscustomobject]@{
      ProcessId = $processIdValue
      CreationDate = $Process.CreationDate
      CommandLine = [string]$Process.CommandLine
      MatchedPort = $MatchedPort
      Source = $Source
    }) | Out-Null
}

function Test-ControllerHealthPort {
  param(
    [int]$Port,
    [string]$Token
  )
  if ($Port -lt $controllerPortStart -or $Port -gt $controllerPortEnd) {
    return $false
  }
  if ([string]::IsNullOrWhiteSpace($Token)) {
    return $true
  }
  try {
    $headers = @{ Authorization = "Bearer $Token" }
    $response = Invoke-RestMethod -Uri ("http://127.0.0.1:{0}/health" -f $Port) -Headers $headers -Method Get -TimeoutSec 2
    return [bool]($response -and $response.controllerDaemonReady)
  }
  catch {
    return $false
  }
}

function Get-RunningDaemonCandidates {
  param([string]$Token = "")
  $candidates = New-Object 'System.Collections.Generic.List[object]'
  $seen = @{}
  foreach ($process in @(Get-RunningDaemonProcesses)) {
    Add-DaemonCandidate -Candidates $candidates -Seen $seen -Process $process -Source "command_line_match"
  }
  $state = Read-JsonFile -Path $statePath
  $statePid = 0
  $statePort = 0
  if ($state -and $state.PSObject.Properties.Name -contains "pid") {
    try { $statePid = [int]$state.pid } catch { $statePid = 0 }
  }
  if ($state -and $state.PSObject.Properties.Name -contains "port") {
    try { $statePort = [int]$state.port } catch { $statePort = 0 }
  }
  if ($statePid -gt 0) {
    $stateProcess = Get-CimInstance Win32_Process -Filter ("ProcessId={0}" -f $statePid) -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($stateProcess) {
      Add-DaemonCandidate -Candidates $candidates -Seen $seen -Process $stateProcess -MatchedPort $statePort -Source "state_pid"
    }
  }
  $pythonProcesses = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object { ($_.Name -match '^python(w)?\.exe$') -and ([int]$_.ProcessId -gt 0) } |
    Sort-Object CreationDate
  foreach ($process in @($pythonProcesses)) {
    $processIdValue = 0
    try { $processIdValue = [int]$process.ProcessId } catch { $processIdValue = 0 }
    if ($processIdValue -le 0 -or $seen.ContainsKey($processIdValue)) {
      continue
    }
    $ports = @(
      Get-NetTCPConnection -State Listen -OwningProcess $processIdValue -ErrorAction SilentlyContinue |
        Where-Object { ([int]$_.LocalPort -ge $controllerPortStart) -and ([int]$_.LocalPort -le $controllerPortEnd) } |
        Sort-Object LocalPort
    )
    foreach ($portBinding in $ports) {
      $port = 0
      try { $port = [int]$portBinding.LocalPort } catch { $port = 0 }
      if ($port -le 0) {
        continue
      }
      if (Test-ControllerHealthPort -Port $port -Token $Token) {
        Add-DaemonCandidate -Candidates $candidates -Seen $seen -Process $process -MatchedPort $port -Source "health_port"
        break
      }
    }
  }
  return @($candidates | Sort-Object CreationDate, ProcessId)
}

function Get-StartupMode {
  try {
    $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    if ($null -ne $task) {
      return "scheduled_task"
    }
  }
  catch {
  }
  return "manual"
}

function Get-LockState {
  $lockState = Read-JsonFile -Path $guardianLockPath
  $lockPid = 0
  if ($lockState -and $lockState.PSObject.Properties.Name -contains "pid") {
    try { $lockPid = [int]$lockState.pid } catch { $lockPid = 0 }
  }
  $lockActive = $false
  if ($lockPid -gt 0) {
    $lockActive = Get-GuardianProcessAlive -ProcessId $lockPid
  }
  return [ordered]@{
    path = "brain\\_state\\lifecycle\\controller-daemon-guardian.lock"
    lockPid = $lockPid
    active = $lockActive
    stale = ($lockPid -gt 0 -and -not $lockActive)
    acquiredAt = if ($lockState -and $lockState.PSObject.Properties.Name -contains "acquiredAt") { [string]$lockState.acquiredAt } else { "" }
  }
}

function Append-GuardianEvent {
  param(
    [string]$EventType,
    [string]$Summary,
    [string]$Decision,
    [int]$SpawnedDaemonPid,
    $LockState
  )
  $event = [ordered]@{
    eventType = $EventType
    createdAt = (Get-Date).ToUniversalTime().ToString("o")
    guardianPid = $PID
    summary = $Summary
    lastDecision = $Decision
    lastSpawnedDaemonPid = $SpawnedDaemonPid
    lockState = if ($LockState) { $LockState } else { @{} }
    startupMode = Get-StartupMode
  }
  Add-Content -Path $guardianEventsPath -Value (($event | ConvertTo-Json -Depth 8 -Compress)) -Encoding UTF8
}

function Write-GuardianState {
  param(
    [bool]$GuardianRunning,
    [string]$LastDecision,
    [int]$LastSpawnedDaemonPid,
    [string]$Summary,
    $Health = $null
  )
  $lockState = Get-LockState
  $nowIso = (Get-Date).ToUniversalTime().ToString("o")
  $previous = Read-JsonFile -Path $guardianStatePath
  $canonicalPid = if ($Health -and $Health.PSObject.Properties.Name -contains "canonicalPid") { [int]$Health.canonicalPid } else { 0 }
  $canonicalStartedAt = if ($Health -and $Health.PSObject.Properties.Name -contains "canonicalStartedAt") { [string]$Health.canonicalStartedAt } else { "" }
  $canonicalSource = if ($Health -and $Health.PSObject.Properties.Name -contains "canonicalSource") { [string]$Health.canonicalSource } else { "" }
  $duplicatePids = if ($Health -and $Health.PSObject.Properties.Name -contains "duplicatePids") { @($Health.duplicatePids) } else { @() }
  $singletonState = if ($Health -and $Health.PSObject.Properties.Name -contains "singletonState") { [string]$Health.singletonState } else { "" }
  $state = [ordered]@{
    available = $true
    guardianPid = $PID
    guardianRunning = $GuardianRunning
    lastPassAt = $nowIso
    lastDecision = $LastDecision
    lastSpawnedDaemonPid = $LastSpawnedDaemonPid
    lockState = $lockState
    startupMode = Get-StartupMode
    canonicalPid = $canonicalPid
    canonicalStartedAt = $canonicalStartedAt
    canonicalSource = $canonicalSource
    duplicatePids = @($duplicatePids)
    singletonState = $singletonState
    lastSingletonDecision = $LastDecision
    lastSingletonDecisionAt = $nowIso
    summary = $Summary
    statePath = "brain\\_state\\lifecycle\\controller-daemon-guardian-state.json"
    eventsPath = "brain\\_state\\lifecycle\\controller-daemon-guardian-events.jsonl"
    lastUpdatedAt = $nowIso
  }
  Set-Content -LiteralPath $guardianStatePath -Value ($state | ConvertTo-Json -Depth 8) -Encoding UTF8
  $previousDecision = if ($previous -and $previous.PSObject.Properties.Name -contains "lastDecision") { [string]$previous.lastDecision } else { "" }
  $previousRunning = if ($previous -and $previous.PSObject.Properties.Name -contains "guardianRunning") { [bool]$previous.guardianRunning } else { $false }
  $previousSummary = if ($previous -and $previous.PSObject.Properties.Name -contains "summary") { [string]$previous.summary } else { "" }
  $previousSpawnedPid = if ($previous -and $previous.PSObject.Properties.Name -contains "lastSpawnedDaemonPid") { try { [int]$previous.lastSpawnedDaemonPid } catch { 0 } } else { 0 }
  if ($previousDecision -ne $LastDecision -or $previousRunning -ne $GuardianRunning -or $previousSummary -ne $Summary -or $previousSpawnedPid -ne $LastSpawnedDaemonPid) {
    Append-GuardianEvent -EventType "controller_daemon_guardian_state_changed" -Summary $Summary -Decision $LastDecision -SpawnedDaemonPid $LastSpawnedDaemonPid -LockState $lockState
  }
  return $state
}

function Remove-GuardianLock {
  [void](Remove-CanonicalGuardianLock -LockPath $guardianLockPath -CurrentPid $PID -IsPidAlive {
      param($ProcessId)
      if ($ProcessId -le 0) {
        return $false
      }
      return Get-GuardianProcessAlive -ProcessId $ProcessId
    })
}

function Acquire-GuardianLock {
  return Acquire-CanonicalGuardianLock -LockPath $guardianLockPath -WorkspaceRoot $WorkspaceRoot -TaskName $TaskName -CurrentPid $PID -IsPidAlive {
    param($ProcessId)
    if ($ProcessId -le 0) {
      return $false
    }
    return Get-GuardianProcessAlive -ProcessId $ProcessId
  }
}

function Test-DaemonHealthy {
  $state = Read-JsonFile -Path $statePath
  $token = ""
  if (Test-Path -LiteralPath $tokenPath) {
    $token = [string](Get-Content -LiteralPath $tokenPath -Raw -Encoding UTF8).Trim()
  }
  $daemonPid = 0
  if ($state -and $state.PSObject.Properties.Name -contains "pid") {
    try { $daemonPid = [int]$state.pid } catch { $daemonPid = 0 }
  }
  $port = 0
  if ($state -and $state.PSObject.Properties.Name -contains "port") {
    try { $port = [int]$state.port } catch { $port = 0 }
  }
  $running = $false
  if ($daemonPid -gt 0) {
    $running = $null -ne (Get-Process -Id $daemonPid -ErrorAction SilentlyContinue)
  }
  $daemonProcesses = Get-RunningDaemonCandidates -Token $token
  $canonical = $null
  if ($daemonProcesses.Count -gt 0) {
    if ($daemonPid -gt 0) {
      $canonical = @($daemonProcesses | Where-Object { [int]$_.ProcessId -eq $daemonPid } | Select-Object -First 1)
      if ($canonical.Count -gt 0) {
        $canonical = $canonical[0]
      }
      else {
        $canonical = $null
      }
    }
    if ($null -eq $canonical) {
      $canonical = $daemonProcesses[0]
    }
    $running = $true
    $daemonPid = [int]$canonical.ProcessId
    if ([int]$canonical.MatchedPort -gt 0) {
      $port = [int]$canonical.MatchedPort
    }
  }
  $duplicatePids = @(
    $daemonProcesses |
      Where-Object { [int]$_.ProcessId -ne $daemonPid } |
      ForEach-Object { [int]$_.ProcessId }
  )
  $ready = $false
  if ($running -and $port -gt 0 -and -not [string]::IsNullOrWhiteSpace($token)) {
    try {
      $headers = @{ Authorization = "Bearer $token" }
      $response = Invoke-RestMethod -Uri ("http://127.0.0.1:{0}/health" -f $port) -Headers $headers -Method Get -TimeoutSec 5
      if ($response -and $response.controllerDaemonReady) {
        $ready = $true
      }
    }
    catch {
      $ready = $false
    }
  }
  return [ordered]@{
    available = ($null -ne $state)
    running = $running
    ready = $ready
    pid = $daemonPid
    port = $port
    state = $state
    runningDaemonCount = $daemonProcesses.Count
    canonicalPid = $daemonPid
    canonicalStartedAt = if ($canonical) { try { ([System.Management.ManagementDateTimeConverter]::ToDateTime([string]$canonical.CreationDate)).ToUniversalTime().ToString("o") } catch { "" } } else { "" }
    canonicalSource = if ($canonical) { [string]$canonical.Source } else { "" }
    duplicatePids = @($duplicatePids)
    singletonState = if ($daemonProcesses.Count -gt 1) { "duplicate_detected" } elseif ($running) { "healthy" } else { "not_running" }
  }
}

function Stop-ExtraDaemonProcesses {
  param(
    [Parameter(Mandatory = $true)][int]$CanonicalPid,
    [Parameter(Mandatory = $true)]$DuplicatePids
  )
  $stopped = @()
  foreach ($duplicatePid in @($DuplicatePids)) {
    $targetPid = [int]$duplicatePid
    if ($targetPid -le 0 -or $targetPid -eq $CanonicalPid) {
      continue
    }
    try {
      Stop-Process -Id $targetPid -Force -ErrorAction Stop
      $stopped += $targetPid
      Write-Log -Level "WARN" -Message ("Stopped duplicate controller daemon pid {0} (canonical pid={1})" -f $targetPid, $CanonicalPid)
    }
    catch {
      $stoppedByCim = $false
      try {
        $result = Get-CimInstance Win32_Process -Filter ("ProcessId={0}" -f $targetPid) -ErrorAction Stop | Invoke-CimMethod -MethodName Terminate -ErrorAction Stop
        if ($result -and $result.PSObject.Properties.Name -contains "ReturnValue" -and [int]$result.ReturnValue -eq 0) {
          $stoppedByCim = $true
          $stopped += $targetPid
          Write-Log -Level "WARN" -Message ("Stopped duplicate controller daemon pid {0} via Win32_Process.Terminate (canonical pid={1})" -f $targetPid, $CanonicalPid)
        }
      }
      catch {
      }
      if (-not $stoppedByCim) {
        Write-Log -Level "WARN" -Message ("Failed to stop duplicate controller daemon pid {0}: {1}" -f $targetPid, $_.Exception.Message)
      }
    }
  }
  return @($stopped)
}

function Get-RunningDaemonProcesses {
  $escapedScriptPath = [regex]::Escape($daemonScriptPath)
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      ($_.Name -match '^python(w)?\.exe$') -and
      ([string]$_.CommandLine -match $escapedScriptPath)
    } |
    Sort-Object CreationDate
  return @($items)
}

function Start-DaemonProcess {
  $token = ""
  if (Test-Path -LiteralPath $tokenPath) {
    $token = [string](Get-Content -LiteralPath $tokenPath -Raw -Encoding UTF8).Trim()
  }
  $existing = Get-RunningDaemonCandidates -Token $token
  if ($existing.Count -gt 0) {
    $existingPid = [int]$existing[0].ProcessId
    Write-Log -Message ("Controller daemon already running as pid {0}; skipping duplicate start." -f $existingPid)
    return $existingPid
  }
  if (-not (Test-Path -LiteralPath $daemonScriptPath)) {
    throw "Controller daemon script missing: $daemonScriptPath"
  }
  $python = (Get-Command pythonw.exe -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  if ([string]::IsNullOrWhiteSpace($python)) {
    $python = (Get-Command python.exe -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  }
  if ([string]::IsNullOrWhiteSpace($python)) {
    $python = (Get-Command python -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  }
  if ([string]::IsNullOrWhiteSpace($python)) {
    throw "python was not found on PATH"
  }
  $argLine = ('"{0}" --workspace "{1}"' -f $daemonScriptPath, $WorkspaceRoot)
  $proc = Start-Process -FilePath $python -ArgumentList $argLine -PassThru -WindowStyle Hidden
  Write-Log -Message ("Started controller daemon pid {0}" -f $proc.Id)
  return $proc.Id
}

function Register-TaskFromTemplate {
  if (-not (Test-Path -LiteralPath $templatePath)) {
    throw "Task template missing: $templatePath"
  }
  $identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
  $xml = Get-Content -LiteralPath $templatePath -Raw -Encoding UTF8
  $xml = $xml.Replace("{{AUTHOR_NAME}}", [string]$identity.Name)
  $xml = $xml.Replace("{{USER_SID}}", [string]$identity.User.Value)
  $xml = $xml.Replace("{{WORKSPACE_ROOT}}", $WorkspaceRoot)
  Register-ScheduledTask -TaskName $TaskName -Xml $xml -Force | Out-Null
  Enable-ScheduledTask -TaskName $TaskName | Out-Null
}

function Invoke-GuardianPass {
  $health = Test-DaemonHealthy
  $decision = "daemon_healthy_no_restart"
  $spawnedPid = 0
  if ([int]($health.runningDaemonCount) -gt 1 -and [int]($health.canonicalPid) -gt 0) {
    $stoppedPids = Stop-ExtraDaemonProcesses -CanonicalPid ([int]$health.canonicalPid) -DuplicatePids @($health.duplicatePids)
    Start-Sleep -Milliseconds 500
    $health = Test-DaemonHealthy
    if (@($stoppedPids).Count -gt 0 -and [int]($health.runningDaemonCount) -le 1) {
      $decision = "duplicate_daemons_evicted"
    }
    elseif ([int]($health.runningDaemonCount) -gt 1) {
      $decision = "duplicate_daemons_unresolved"
    }
  }
  if (-not $health.running) {
    $spawnedPid = [int](Start-DaemonProcess)
    $decision = "spawned_daemon"
    Start-Sleep -Milliseconds 1500
    $health = Test-DaemonHealthy
  }
  elseif (-not $health.ready -and [int]($health.runningDaemonCount) -gt 0) {
    $decision = "waiting_for_daemon_readiness"
    Write-Log -Message ("Controller daemon pid {0} is already running; waiting for readiness before any restart." -f [int]$health.pid)
  }
  $summary = if ($health.ready) {
    "Controller daemon guardian is running and daemon is ready."
  }
  elseif ($health.running) {
    "Controller daemon guardian is running and waiting for daemon readiness."
  }
  else {
    "Controller daemon guardian is attempting daemon recovery."
  }
  Write-GuardianState -GuardianRunning:$true -LastDecision $decision -LastSpawnedDaemonPid $spawnedPid -Summary $summary -Health $health | Out-Null
  return $health
}

if ($InstallStartup) {
  Register-TaskFromTemplate
  Write-Output (@{
    status = "PASS"
    taskName = $TaskName
    templatePath = $templatePath
  } | ConvertTo-Json -Depth 6)
  exit 0
}

if ($RemoveStartup) {
  Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
  Write-Output (@{
    status = "PASS"
    taskName = $TaskName
    removed = $true
  } | ConvertTo-Json -Depth 6)
  exit 0
}

if ($StartTaskNow) {
  Start-ScheduledTask -TaskName $TaskName | Out-Null
  Write-Output (@{
    status = "PASS"
    taskName = $TaskName
    started = $true
  } | ConvertTo-Json -Depth 6)
  exit 0
}

if ($Status) {
  $health = Test-DaemonHealthy
  Write-Output (@{
    status = "PASS"
    taskName = $TaskName
    health = $health
    statePath = $statePath
  } | ConvertTo-Json -Depth 8)
  exit 0
}

$lockHandle = Acquire-GuardianLock
if (-not [bool]$lockHandle.acquired) {
  Write-Log -Message "Controller guardian singleton already active; exiting duplicate launch." -Level "WARN"
  if ($Once) {
    $health = Test-DaemonHealthy
    Write-Output (@{
      status = "PASS"
      taskName = $TaskName
      health = $health
      skipped = $true
      reason = [string]$lockHandle.reason
      statePath = $statePath
    } | ConvertTo-Json -Depth 8)
  }
  exit 0
}

if ($Once) {
  try {
    $health = Invoke-GuardianPass
    Write-Output (@{
      status = "PASS"
      taskName = $TaskName
      health = $health
      statePath = $statePath
    } | ConvertTo-Json -Depth 8)
    exit 0
  }
  finally {
    Release-CanonicalGuardianLock -LockPath $guardianLockPath -Token ([string]$lockHandle.token)
  }
}

try {
  Write-GuardianState -GuardianRunning:$true -LastDecision "guardian_started" -LastSpawnedDaemonPid 0 -Summary "Controller daemon guardian is running." -Health (Test-DaemonHealthy) | Out-Null
  while ($true) {
    try {
      Invoke-GuardianPass | Out-Null
    }
    catch {
      Write-Log -Level "WARN" -Message $_.Exception.Message
    }
    Start-Sleep -Milliseconds ([Math]::Max(500, $PollMilliseconds))
  }
}
finally {
  Write-GuardianState -GuardianRunning:$false -LastDecision "guardian_stopped" -LastSpawnedDaemonPid 0 -Summary "Controller daemon guardian is not currently running." -Health (Test-DaemonHealthy) | Out-Null
  Release-CanonicalGuardianLock -LockPath $guardianLockPath -Token ([string]$lockHandle.token)
}
