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
    [string]$Summary
  )
  $lockState = Get-LockState
  $nowIso = (Get-Date).ToUniversalTime().ToString("o")
  $previous = Read-JsonFile -Path $guardianStatePath
  $state = [ordered]@{
    available = $true
    guardianPid = $PID
    guardianRunning = $GuardianRunning
    lastPassAt = $nowIso
    lastDecision = $LastDecision
    lastSpawnedDaemonPid = $LastSpawnedDaemonPid
    lockState = $lockState
    startupMode = Get-StartupMode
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
  if (-not (Test-Path -LiteralPath $guardianLockPath)) {
    return
  }
  try {
    $lockState = Read-JsonFile -Path $guardianLockPath
    $lockPid = 0
    if ($lockState -and $lockState.PSObject.Properties.Name -contains "pid") {
      try { $lockPid = [int]$lockState.pid } catch { $lockPid = 0 }
    }
    if ($lockPid -gt 0 -and $lockPid -ne $PID -and (Get-GuardianProcessAlive -ProcessId $lockPid)) {
      return
    }
    Remove-Item -LiteralPath $guardianLockPath -Force -ErrorAction Stop
  }
  catch {
    return
  }
}

function Acquire-GuardianLock {
  $payload = [ordered]@{
    pid = $PID
    acquiredAt = (Get-Date).ToUniversalTime().ToString("o")
    workspace = $WorkspaceRoot
    taskName = $TaskName
  }
  $json = $payload | ConvertTo-Json -Depth 6
  $encoding = [System.Text.Encoding]::UTF8
  for ($attempt = 0; $attempt -lt 2; $attempt++) {
    try {
      $parent = Split-Path -Parent $guardianLockPath
      if (-not [string]::IsNullOrWhiteSpace($parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
      }
      $stream = [System.IO.File]::Open($guardianLockPath, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
      try {
        $bytes = $encoding.GetBytes($json)
        $stream.Write($bytes, 0, $bytes.Length)
      }
      finally {
        $stream.Dispose()
      }
      return $true
    }
    catch [System.IO.IOException] {
      $lockState = Read-JsonFile -Path $guardianLockPath
      $lockPid = 0
      if ($lockState -and $lockState.PSObject.Properties.Name -contains "pid") {
        try { $lockPid = [int]$lockState.pid } catch { $lockPid = 0 }
      }
      if ($lockPid -gt 0 -and (Get-GuardianProcessAlive -ProcessId $lockPid)) {
        return $false
      }
      Remove-GuardianLock
      Start-Sleep -Milliseconds 150
    }
    catch {
      return $false
    }
  }
  return $false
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
  $daemonProcesses = Get-RunningDaemonProcesses
  if (-not $running -and $daemonProcesses.Count -gt 0) {
    $running = $true
    $daemonPid = [int]$daemonProcesses[0].ProcessId
  }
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
  }
}

function Get-RunningDaemonProcesses {
  $escapedScriptPath = [regex]::Escape($daemonScriptPath)
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      ($_.Name -match '^python(w)?\.exe$') -and
      ($_.CommandLine -match $escapedScriptPath)
    } |
    Sort-Object CreationDate
  return @($items)
}

function Start-DaemonProcess {
  $existing = Get-RunningDaemonProcesses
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
  Write-GuardianState -GuardianRunning:$true -LastDecision $decision -LastSpawnedDaemonPid $spawnedPid -Summary $summary | Out-Null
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

if (-not (Acquire-GuardianLock)) {
  Write-Log -Message "Controller guardian singleton already active; exiting duplicate launch." -Level "WARN"
  if ($Once) {
    $health = Test-DaemonHealthy
    Write-Output (@{
      status = "PASS"
      taskName = $TaskName
      health = $health
      skipped = $true
      reason = "guardian_singleton_already_active"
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
    Remove-GuardianLock
  }
}

try {
  Write-GuardianState -GuardianRunning:$true -LastDecision "guardian_started" -LastSpawnedDaemonPid 0 -Summary "Controller daemon guardian is running." | Out-Null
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
  Write-GuardianState -GuardianRunning:$false -LastDecision "guardian_stopped" -LastSpawnedDaemonPid 0 -Summary "Controller daemon guardian is not currently running." | Out-Null
  Remove-GuardianLock
}
