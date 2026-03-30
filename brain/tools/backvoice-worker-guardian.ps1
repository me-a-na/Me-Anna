param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [int]$PollMilliseconds = 5000,
  [string]$TaskName = "OpenClaw Backvoice Worker (fastlane)",
  [switch]$InstallStartup,
  [switch]$RemoveStartup,
  [switch]$StartTaskNow,
  [switch]$Status,
  [switch]$Once
)

$ErrorActionPreference = "Stop"

$stateDir = Join-Path $WorkspaceRoot "brain\_state\lifecycle"
$statePath = Join-Path $stateDir "backvoice-worker-state.json"
$policyPath = Join-Path $WorkspaceRoot "brain\config\me_anna_backvoice_worker_policy.json"
$workerScriptPath = Join-Path $WorkspaceRoot "brain\tools\backvoice_worker.py"
$guardianLockPath = Join-Path $stateDir "backvoice-worker-guardian.lock"
$templatePath = Join-Path $WorkspaceRoot "brain\config\windows_task_templates\openclaw-backvoice-worker-fastlane.task.xml"
$logPath = Join-Path $stateDir "backvoice-worker-guardian.log"
$workerStdoutLogPath = Join-Path $stateDir "backvoice-worker-stdout.log"
$workerStderrLogPath = Join-Path $stateDir "backvoice-worker-stderr.log"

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
    if ($lockPid -gt 0 -and $lockPid -ne $PID -and (Get-ProcessAlive -ProcessId $lockPid)) {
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
      if ($lockPid -gt 0 -and (Get-ProcessAlive -ProcessId $lockPid)) {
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

function Get-PolicySetting {
  param(
    $Policy,
    [string]$PropertyName,
    [int]$DefaultValue
  )
  if ($null -eq $Policy) {
    return $DefaultValue
  }
  if ($Policy.PSObject.Properties.Name -contains "queue") {
    $queue = $Policy.queue
    if ($queue -and $queue.PSObject.Properties.Name -contains $PropertyName) {
      try {
        return [int]$queue.$PropertyName
      }
      catch {
        return $DefaultValue
      }
    }
  }
  return $DefaultValue
}

function Get-RunningWorkerProcesses {
  $escapedScriptPath = [regex]::Escape($workerScriptPath)
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      ($_.Name -match '^python(w)?\.exe$') -and
      ([string]$_.CommandLine -match $escapedScriptPath)
    } |
    Sort-Object CreationDate
  return @($items)
}

function Test-WorkerHealthy {
  $policy = Read-JsonFile -Path $policyPath
  $state = Read-JsonFile -Path $statePath
  $staleHeartbeatSeconds = Get-PolicySetting -Policy $policy -PropertyName "staleHeartbeatSeconds" -DefaultValue 45
  $workerPid = 0
  if ($state -and $state.PSObject.Properties.Name -contains "workerPid") {
    try {
      $workerPid = [int]$state.workerPid
    }
    catch {
      $workerPid = 0
    }
  }
  $running = $false
  if ($workerPid -gt 0) {
    $running = $null -ne (Get-Process -Id $workerPid -ErrorAction SilentlyContinue)
  }
  $workerProcesses = Get-RunningWorkerProcesses
  if (-not $running -and $workerProcesses.Count -gt 0) {
    $running = $true
    $workerPid = [int]$workerProcesses[0].ProcessId
  }
  $heartbeatAt = $null
  if ($state -and $state.PSObject.Properties.Name -contains "lastHeartbeatAt") {
    try {
      $heartbeatAt = [DateTimeOffset]::Parse([string]$state.lastHeartbeatAt)
    }
    catch {
      $heartbeatAt = $null
    }
  }
  $stale = $true
  if ($heartbeatAt) {
    $stale = (([DateTimeOffset]::UtcNow - $heartbeatAt.ToUniversalTime()).TotalSeconds -gt $staleHeartbeatSeconds)
  }
  $healthClass = if ($state -and $state.PSObject.Properties.Name -contains "workerHealthClass") { [string]$state.workerHealthClass } else { "worker_down" }
  $ready = $running -and (-not $stale) -and ($healthClass -eq "ready")
  return [ordered]@{
    available = ($null -ne $state)
    running = $running
    ready = $ready
    stale = $stale
    workerPid = $workerPid
    workerHealthClass = $healthClass
    state = $state
    runningWorkerCount = $workerProcesses.Count
  }
}

function Start-WorkerProcess {
  $existing = Get-RunningWorkerProcesses
  if ($existing.Count -gt 0) {
    $existingPid = [int]$existing[0].ProcessId
    Write-Log -Message ("Backvoice worker already running as pid {0}; skipping duplicate start." -f $existingPid)
    return $existingPid
  }
  if (-not (Test-Path -LiteralPath $workerScriptPath)) {
    throw "Backvoice worker script missing: $workerScriptPath"
  }
  $python = (Get-Command python.exe -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  if ([string]::IsNullOrWhiteSpace($python)) {
    $python = (Get-Command pythonw.exe -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  }
  if ([string]::IsNullOrWhiteSpace($python)) {
    $python = (Get-Command python -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  }
  if ([string]::IsNullOrWhiteSpace($python)) {
    throw "python was not found on PATH"
  }
  $argLine = ('"{0}" --workspace "{1}"' -f $workerScriptPath, $WorkspaceRoot)
  $proc = Start-Process -FilePath $python -ArgumentList $argLine -PassThru -WindowStyle Hidden -RedirectStandardOutput $workerStdoutLogPath -RedirectStandardError $workerStderrLogPath
  Write-Log -Message ("Started backvoice worker pid {0} via {1}" -f $proc.Id, $python)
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
  $health = Test-WorkerHealthy
  $shouldRestart = (-not $health.running) -or $health.stale
  if ($shouldRestart) {
    Start-WorkerProcess | Out-Null
    Start-Sleep -Milliseconds 1500
    $health = Test-WorkerHealthy
  }
  elseif (-not $health.ready) {
    Write-Log -Level "INFO" -Message ("Backvoice worker remains non-ready without restart because healthClass={0}" -f [string]$health.workerHealthClass)
  }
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
  $health = Test-WorkerHealthy
  Write-Output (@{
    status = "PASS"
    taskName = $TaskName
    health = $health
    statePath = $statePath
    policyPath = $policyPath
  } | ConvertTo-Json -Depth 8)
  exit 0
}

if (-not (Acquire-GuardianLock)) {
  Write-Log -Message "Backvoice worker guardian singleton already active; exiting duplicate launch." -Level "WARN"
  if ($Once) {
    $health = Test-WorkerHealthy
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
  Remove-GuardianLock
}
