param(
  [ValidateSet('status','install','start','stop','restart','uninstall','rollback','cleanup')]
  [string]$Action = 'status',
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$ServiceName = "MEAnnaControllerDaemon",
  [string]$ServiceUser = "",
  [string]$ServicePassword = "",
  [string]$WinSWVersion = "v2.12.0",
  [switch]$Force
)

$ErrorActionPreference = "Stop"

$workspace = [System.IO.Path]::GetFullPath($WorkspaceRoot)
$stateDir = Join-Path $workspace "brain\_state\lifecycle"
$serviceStatePath = Join-Path $stateDir "controller-service-state.json"
$winswRoot = Join-Path $stateDir "winsw\controller-daemon"
$winswExePath = Join-Path $winswRoot "$ServiceName.exe"
$winswConfigPath = Join-Path $winswRoot "$ServiceName.xml"
$winswLogDir = Join-Path $winswRoot "logs"
$templatePath = Join-Path $workspace "brain\config\windows_service_templates\me-anna-controller-daemon-winsw.xml.template"
$daemonStatePath = Join-Path $stateDir "controller-daemon-state.json"
$guardianStatePath = Join-Path $stateDir "controller-daemon-guardian-state.json"
$guardianEventsPath = Join-Path $stateDir "controller-daemon-guardian-events.jsonl"
$guardianLockPath = Join-Path $stateDir "controller-daemon-guardian.lock"
$tokenPath = Join-Path $stateDir "controller-daemon-token.txt"
$taskName = "OpenClaw Controller Daemon (fastlane)"
$inventoryLaneId = "controller_daemon"

New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
New-Item -ItemType Directory -Path $winswRoot -Force | Out-Null
New-Item -ItemType Directory -Path $winswLogDir -Force | Out-Null

function Read-JsonFile {
  param([string]$Path)
  if (-not (Test-Path -LiteralPath $Path)) {
    return $null
  }
  try {
    $raw = Get-Content -LiteralPath $Path -Raw -Encoding UTF8
    if ([string]::IsNullOrWhiteSpace($raw)) { return $null }
    return $raw | ConvertFrom-Json
  }
  catch {
    return $null
  }
}

function Write-State {
  param($Payload)
  $Payload | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $serviceStatePath -Encoding UTF8
  return $Payload
}

function Current-ServiceUser {
  if (-not [string]::IsNullOrWhiteSpace($ServiceUser)) {
    return $ServiceUser
  }
  $userName = [string]$env:USERNAME
  if ([string]::IsNullOrWhiteSpace($userName)) {
    return ""
  }
  return "{0}\{1}" -f $env:COMPUTERNAME, $userName
}

function Split-ServiceIdentity {
  param([string]$Identity)
  $text = [string]$Identity
  if ([string]::IsNullOrWhiteSpace($text)) {
    return [ordered]@{ Domain = [string]$env:COMPUTERNAME; User = [string]$env:USERNAME }
  }
  if ($text.Contains('\')) {
    $parts = $text.Split('\', 2)
    return [ordered]@{
      Domain = if ([string]::IsNullOrWhiteSpace($parts[0])) { '.' } else { [string]$parts[0] }
      User = [string]$parts[1]
    }
  }
  return [ordered]@{ Domain = [string]$env:COMPUTERNAME; User = $text }
}

function Current-UserProfile {
  return [string]([System.Environment]::GetFolderPath('UserProfile'))
}

function Resolve-Homedrive {
  $profile = Current-UserProfile
  if ([string]::IsNullOrWhiteSpace($profile)) { return "" }
  return [System.IO.Path]::GetPathRoot($profile).TrimEnd('\')
}

function Resolve-Homepath {
  $profile = Current-UserProfile
  if ([string]::IsNullOrWhiteSpace($profile)) { return "" }
  $root = [System.IO.Path]::GetPathRoot($profile)
  if (-not $root) { return "" }
  $tail = $profile.Substring($root.Length)
  return "\" + $tail.TrimStart('\')
}

function Get-ScheduledTaskDetail {
  $task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
  if ($null -eq $task) { return $null }
  $taskInfo = Get-ScheduledTaskInfo -TaskName $taskName -ErrorAction SilentlyContinue
  $action = $task.Actions | Select-Object -First 1
  return [ordered]@{
    taskName = $task.TaskName
    taskState = if ($taskInfo) { [string]$taskInfo.State } else { [string]$task.State }
    taskEnabled = [bool]$task.Settings.Enabled
    execute = if ($action) { [string]$action.Execute } else { "" }
    arguments = if ($action) { [string]$action.Arguments } else { "" }
    workingDirectory = if ($action) { [string]$action.WorkingDirectory } else { "" }
  }
}

function Get-ServiceDetail {
  $service = Get-CimInstance Win32_Service -Filter ("Name='" + $ServiceName + "'") -ErrorAction SilentlyContinue
  if ($null -eq $service) { return $null }
  return [ordered]@{
    serviceName = [string]$service.Name
    displayName = [string]$service.DisplayName
    state = [string]$service.State
    started = [bool]$service.Started
    startMode = [string]$service.StartMode
    pathName = [string]$service.PathName
    startName = [string]$service.StartName
  }
}

function Test-IsAdmin {
  $current = [Security.Principal.WindowsIdentity]::GetCurrent()
  $principal = New-Object Security.Principal.WindowsPrincipal($current)
  return $principal.IsInRole([Security.Principal.WindowsBuiltinRole]::Administrator)
}

function Resolve-PythonPath {
  $python = (Get-Command python.exe -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  if ([string]::IsNullOrWhiteSpace($python)) {
    throw "python.exe not found on PATH"
  }
  return $python
}

function Get-InventoryLaneGate {
  $ctlScriptPath = Join-Path $workspace "brain\tools\me_anna_ctl.py"
  if (-not (Test-Path -LiteralPath $ctlScriptPath)) {
    return [ordered]@{
      laneId = $inventoryLaneId
      inventoryStatus = "incomplete"
      cutoverAllowed = $false
      replaceAllowed = $false
      blockingGaps = @("winsw_inventory_review_missing")
      statePath = "brain\\_state\\lifecycle\\winsw-inventory-state.json"
    }
  }
  try {
    $raw = & (Resolve-PythonPath) $ctlScriptPath --workspace $workspace winsw-inventory-review --lane $inventoryLaneId
    $text = ($raw | Out-String).Trim()
    $parsed = if ([string]::IsNullOrWhiteSpace($text)) { $null } else { $text | ConvertFrom-Json }
  }
  catch {
    $parsed = $null
  }
  $lane = if ($parsed -and $parsed.lane) { $parsed.lane } else { $null }
  return [ordered]@{
    laneId = $inventoryLaneId
    inventoryStatus = if ($lane -and $lane.inventoryStatus) { [string]$lane.inventoryStatus } else { "incomplete" }
    cutoverAllowed = [bool]($lane -and $lane.cutoverAllowed)
    replaceAllowed = [bool]($lane -and $lane.replaceAllowed)
    blockingGaps = if ($null -ne $lane) { @($lane.blockingGaps) } else { @("winsw_inventory_review_unavailable") }
    statePath = if ($parsed -and $parsed.winswInventoryStatePath) { [string]$parsed.winswInventoryStatePath } else { "brain\\_state\\lifecycle\\winsw-inventory-state.json" }
  }
}

function Assert-InventoryReady {
  param([switch]$AllowReplace)
  $gate = Get-InventoryLaneGate
  $allowed = [bool]$gate.cutoverAllowed -or ($AllowReplace -and [bool]$gate.replaceAllowed)
  if (-not $allowed) {
    $blocking = if ($gate.blockingGaps) { [string]($gate.blockingGaps -join ", ") } else { "winsw_inventory_gate_blocked" }
    throw ("WinSW inventory gate blocked for {0}: {1}" -f $inventoryLaneId, $blocking)
  }
}

function Ensure-WinSWExecutable {
  if (Test-Path -LiteralPath $winswExePath) {
    return $winswExePath
  }
  $downloadUrl = "https://github.com/winsw/winsw/releases/download/$WinSWVersion/WinSW-x64.exe"
  Invoke-WebRequest -Uri $downloadUrl -OutFile $winswExePath -UseBasicParsing
  return $winswExePath
}

function Render-WinSWConfig {
  param(
    [switch]$IncludePassword,
    [string]$ExplicitPassword = ""
  )
  if (-not (Test-Path -LiteralPath $templatePath)) {
    throw "WinSW template missing: $templatePath"
  }
  $template = Get-Content -LiteralPath $templatePath -Raw -Encoding UTF8
  $profile = Current-UserProfile
  $identity = Split-ServiceIdentity -Identity (Current-ServiceUser)
  $passwordText = if ($IncludePassword) { [string]$ExplicitPassword } else { "" }
  $passwordBlock = if ($IncludePassword -and -not [string]::IsNullOrWhiteSpace($passwordText)) {
    "<password>{0}</password>" -f [System.Security.SecurityElement]::Escape($passwordText)
  }
  else {
    "<!-- password scrubbed after install -->"
  }
  $rendered = $template
  $rendered = $rendered.Replace('{{SERVICE_ID}}', $ServiceName)
  $rendered = $rendered.Replace('{{SERVICE_NAME}}', $ServiceName)
  $rendered = $rendered.Replace('{{SERVICE_DOMAIN}}', [System.Security.SecurityElement]::Escape([string]$identity.Domain))
  $rendered = $rendered.Replace('{{SERVICE_USER}}', [System.Security.SecurityElement]::Escape([string]$identity.User))
  $rendered = $rendered.Replace('{{SERVICE_PASSWORD_BLOCK}}', $passwordBlock)
  $rendered = $rendered.Replace('{{PYTHON_EXE}}', (Resolve-PythonPath))
  $rendered = $rendered.Replace('{{WORKSPACE_ROOT}}', $workspace)
  $rendered = $rendered.Replace('{{LOG_DIR}}', $winswLogDir)
  $rendered = $rendered.Replace('{{USERPROFILE}}', $profile)
  $rendered = $rendered.Replace('{{HOMEDRIVE}}', (Resolve-Homedrive))
  $rendered = $rendered.Replace('{{HOMEPATH}}', (Resolve-Homepath))
  $rendered = $rendered.Replace('{{OPENCLAW_HOME}}', (Join-Path $profile ".openclaw-fastlane"))
  Set-Content -LiteralPath $winswConfigPath -Value $rendered -Encoding UTF8
  return $winswConfigPath
}

function Wait-ControllerHealth {
  param([int]$TimeoutSeconds = 45)
  $token = ""
  if (Test-Path -LiteralPath $tokenPath) {
    $token = ((Get-Content -LiteralPath $tokenPath -Raw -Encoding UTF8) | Out-String).Trim()
  }
  $deadline = (Get-Date).ToUniversalTime().AddSeconds($TimeoutSeconds)
  do {
    $daemonState = Read-JsonFile $daemonStatePath
    $port = 0
    if ($daemonState -and $daemonState.port) { $port = [int]$daemonState.port }
    if ($port -gt 0) {
      try {
        $headers = @{}
        if (-not [string]::IsNullOrWhiteSpace($token)) {
          $headers.Authorization = "Bearer $token"
        }
        $resp = Invoke-RestMethod -Uri ("http://127.0.0.1:{0}/health" -f $port) -Headers $headers -Method Get -TimeoutSec 2
        if ($resp -and $resp.controllerDaemonReady) {
          return $true
        }
      }
      catch {
      }
    }
    Start-Sleep -Seconds 2
  } while ((Get-Date).ToUniversalTime() -lt $deadline)
  return $false
}

function Wait-ControllerDaemonStopped {
  param([int]$TimeoutSeconds = 20)
  $deadline = (Get-Date).ToUniversalTime().AddSeconds($TimeoutSeconds)
  do {
    $daemonState = Read-JsonFile $daemonStatePath
    $daemonPid = 0
    if ($daemonState -and $daemonState.pid) { $daemonPid = [int]$daemonState.pid }
    if ($daemonPid -le 0) {
      return $true
    }
    $alive = Get-Process -Id $daemonPid -ErrorAction SilentlyContinue
    if ($null -eq $alive) {
      return $true
    }
    Start-Sleep -Seconds 1
  } while ((Get-Date).ToUniversalTime() -lt $deadline)
  return $false
}

function Stop-GuardianManagedController {
  $guardianState = Read-JsonFile $guardianStatePath
  $daemonState = Read-JsonFile $daemonStatePath
  $guardianPid = 0
  $daemonPid = 0
  if ($guardianState -and $guardianState.guardianPid) { $guardianPid = [int]$guardianState.guardianPid }
  if ($daemonState -and $daemonState.pid) { $daemonPid = [int]$daemonState.pid }
  if ($guardianPid -gt 0) {
    Stop-Process -Id $guardianPid -Force -ErrorAction SilentlyContinue
  }
  if ($daemonPid -gt 0) {
    Stop-Process -Id $daemonPid -Force -ErrorAction SilentlyContinue
  }
}

function Get-ControllerDaemonProcessRows {
  $scriptPath = (Join-Path $workspace "brain\tools\me_anna_ctl_daemon.py").ToLower().Replace('/','\')
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object {
    (($_.Name -eq 'python.exe') -or ($_.Name -eq 'pythonw.exe')) -and
    ([string]$_.CommandLine).ToLower().Replace('/','\').Contains($scriptPath)
  } | Sort-Object CreationDate -Descending | Select-Object ProcessId,ParentProcessId,Name,CommandLine,CreationDate
  return @($items)
}

function Test-WinSWOwnedControllerDaemon {
  param([Parameter(Mandatory = $true)]$ProcessRow)
  $name = [string]$ProcessRow.Name
  $commandLine = [string]$ProcessRow.CommandLine
  $normalizedCommand = $commandLine.ToLower().Replace('/','\')
  if ($normalizedCommand.Contains('--port 0') -or $normalizedCommand.Contains('--port=0')) {
    return $true
  }
  if (($name -eq 'python.exe') -and $normalizedCommand.Contains('me_anna_ctl_daemon.py') -and $normalizedCommand.Contains('--heartbeat-seconds')) {
    return $true
  }
  return $false
}

function Clear-RogueLocalControllerDaemons {
  param([int]$KeepPid = 0)
  $service = Get-ServiceDetail
  if (-not ($service -and [bool]$service.started)) {
    return @()
  }
  $killed = New-Object System.Collections.Generic.List[int]
  foreach ($proc in (Get-ControllerDaemonProcessRows)) {
    $procId = [int]$proc.ProcessId
    if ($procId -le 0 -or $procId -eq $KeepPid) {
      continue
    }
    if (Test-WinSWOwnedControllerDaemon -ProcessRow $proc) {
      continue
    }
    try {
      Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
      $null = $killed.Add($procId)
    }
    catch {
    }
  }
  return @($killed)
}

function Append-GuardianEvent {
  param(
    [string]$EventType,
    [string]$Reason,
    [object]$GuardianState,
    [object]$LockPayload
  )
  $payload = [ordered]@{
    eventType = $EventType
    reason = $Reason
    createdAt = (Get-Date).ToUniversalTime().ToString("o")
    guardianPid = if ($GuardianState -and $GuardianState.guardianPid) { [int]$GuardianState.guardianPid } else { 0 }
    lockPid = if ($LockPayload -and $LockPayload.pid) { [int]$LockPayload.pid } else { 0 }
    serviceName = $ServiceName
  }
  Add-Content -LiteralPath $guardianEventsPath -Value (($payload | ConvertTo-Json -Compress) + [Environment]::NewLine) -Encoding UTF8
}

function Clear-ControllerGuardianResidue {
  param([string]$Reason = "winsw_service_cutover")
  $service = Get-ServiceDetail
  $task = Get-ScheduledTaskDetail
  $serviceStarted = [bool]($service -and $service.started)
  $taskEnabled = [bool]($task -and $task.taskEnabled)
  $guardianState = Read-JsonFile $guardianStatePath
  $lockPayload = Read-JsonFile $guardianLockPath
  $guardianPid = 0
  if ($guardianState -and $guardianState.guardianPid) {
    $guardianPid = [int]$guardianState.guardianPid
  }
  elseif ($lockPayload -and $lockPayload.pid) {
    $guardianPid = [int]$lockPayload.pid
  }
  $guardianRunning = $guardianPid -gt 0 -and $null -ne (Get-Process -Id $guardianPid -ErrorAction SilentlyContinue)
  if (-not $serviceStarted -or $taskEnabled -or $guardianRunning) {
    return $false
  }
  if ($guardianState -or $lockPayload) {
    Append-GuardianEvent -EventType "supervision_handoff" -Reason $Reason -GuardianState $guardianState -LockPayload $lockPayload
  }
  if (Test-Path -LiteralPath $guardianLockPath) {
    Remove-Item -LiteralPath $guardianLockPath -Force -ErrorAction SilentlyContinue
  }
  $lockAcquiredAt = if ($lockPayload -and $lockPayload.acquiredAt) { [string]$lockPayload.acquiredAt } else { "" }
  $lastPassAt = if ($guardianState -and $guardianState.lastPassAt) { [string]$guardianState.lastPassAt } elseif ($guardianState -and $guardianState.lastUpdatedAt) { [string]$guardianState.lastUpdatedAt } else { $lockAcquiredAt }
  $updatedAt = (Get-Date).ToUniversalTime().ToString("o")
  $retiredState = [ordered]@{
    available = [bool]($guardianState -or $lockPayload)
    guardianPid = $guardianPid
    guardianRunning = $false
    lastPassAt = $lastPassAt
    lastDecision = "supervisor_replaced_by_winsw_service"
    lastSpawnedDaemonPid = 0
    lockState = [ordered]@{
      path = "brain\\_state\\lifecycle\\controller-daemon-guardian.lock"
      lockPid = 0
      active = $false
      stale = $false
      acquiredAt = $lockAcquiredAt
    }
    startupMode = "winsw_service"
    canonicalPid = 0
    canonicalStartedAt = ""
    canonicalSource = "winsw_service_cutover"
    duplicatePids = @()
    singletonState = "retired"
    lastSingletonDecision = "supervisor_replaced_by_winsw_service"
    lastSingletonDecisionAt = $updatedAt
    summary = "Controller daemon guardian is retired under WinSW supervision."
    statePath = "brain\\_state\\lifecycle\\controller-daemon-guardian-state.json"
    eventsPath = "brain\\_state\\lifecycle\\controller-daemon-guardian-events.jsonl"
    retiredAt = $updatedAt
    retiredReason = $Reason
    lastUpdatedAt = $updatedAt
  }
  $retiredState | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $guardianStatePath -Encoding UTF8
  return $true
}

function Disable-ControllerTask {
  Disable-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue | Out-Null
}

function Enable-ControllerTask {
  Enable-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue | Out-Null
}

function Start-ControllerTask {
  Start-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
}

function Retire-ControllerLegacyArtifacts {
  $service = Get-ServiceDetail
  if (-not ($service -and [bool]$service.started)) {
    return $false
  }
  Disable-ControllerTask
  $guardianState = Read-JsonFile $guardianStatePath
  $lockPayload = Read-JsonFile $guardianLockPath
  $guardianPid = 0
  if ($guardianState -and $guardianState.guardianPid) {
    $guardianPid = [int]$guardianState.guardianPid
  }
  elseif ($lockPayload -and $lockPayload.pid) {
    $guardianPid = [int]$lockPayload.pid
  }
  if ($guardianPid -gt 0) {
    try { Stop-Process -Id $guardianPid -Force -ErrorAction SilentlyContinue } catch {}
  }
  Clear-RogueLocalControllerDaemons | Out-Null
  return $true
}

function Build-State {
  $inventoryGate = Get-InventoryLaneGate
  $task = Get-ScheduledTaskDetail
  $service = Get-ServiceDetail
  $serviceExists = $null -ne $service
  $taskExists = $null -ne $task
  $taskEnabled = if ($taskExists) { [bool]$task.taskEnabled } else { $false }
  $servicePath = if ($serviceExists) { [string]$service.pathName } else { "" }
  $servicePathMatches = $false
  if ($serviceExists) {
    $servicePathMatches = ($servicePath.ToLower().Replace('/','\')).Contains($winswExePath.ToLower().Replace('/','\'))
  }
  $manager = if ($serviceExists) { 'winsw_service' } elseif ($taskExists) { 'scheduled_task_guardian' } else { 'manual' }
  $expectedIdentity = Split-ServiceIdentity -Identity (Current-ServiceUser)
  $expectedStartNames = @(
    ("{0}\{1}" -f $expectedIdentity.Domain, $expectedIdentity.User).ToLower(),
    (".\{0}" -f $expectedIdentity.User).ToLower()
  ) | Select-Object -Unique
  $guardianState = Read-JsonFile $guardianStatePath
  $guardianRunning = $false
  if ($guardianState -and $guardianState.guardianPid) {
    $guardianRunning = $null -ne (Get-Process -Id ([int]$guardianState.guardianPid) -ErrorAction SilentlyContinue)
  }
  $daemonRows = Get-ControllerDaemonProcessRows
  $winswDaemonPid = 0
  $rogueDaemonPids = @()
  foreach ($proc in $daemonRows) {
    $procId = [int]$proc.ProcessId
    if ($procId -le 0) { continue }
    if ((Test-WinSWOwnedControllerDaemon -ProcessRow $proc) -and $winswDaemonPid -le 0) {
      $winswDaemonPid = $procId
      continue
    }
    if (-not (Test-WinSWOwnedControllerDaemon -ProcessRow $proc)) {
      $rogueDaemonPids += $procId
    }
  }
  $warnings = New-Object System.Collections.Generic.List[string]
  if ($serviceExists -and -not $servicePathMatches) { $warnings.Add('controller_service_path_mismatch') | Out-Null }
  if ($serviceExists -and -not (Test-Path -LiteralPath $winswConfigPath)) { $warnings.Add('controller_service_config_missing') | Out-Null }
  if ($serviceExists -and -not (Test-Path -LiteralPath $winswExePath)) { $warnings.Add('controller_service_executable_missing') | Out-Null }
  if ($serviceExists -and $taskExists -and $taskEnabled) { $warnings.Add('controller_scheduled_task_still_enabled') | Out-Null }
  if ($serviceExists -and -not [string]::IsNullOrWhiteSpace([string]$service.startName) -and $expectedStartNames -notcontains ([string]$service.startName).ToLower()) { $warnings.Add('controller_service_user_mismatch') | Out-Null }
  if ($serviceExists -and $guardianRunning) { $warnings.Add('controller_guardian_still_running') | Out-Null }
  if ($serviceExists -and $rogueDaemonPids.Count -gt 0) { $warnings.Add('controller_rogue_daemon_running') | Out-Null }
  if (-not $serviceExists -and -not $taskExists) { $warnings.Add('controller_service_not_installed') | Out-Null }
  $summary = if ($manager -eq 'winsw_service') {
    if ($service.started) { "Controller daemon service is installed under WinSW and running." } else { "Controller daemon service is installed under WinSW but not running." }
  } elseif ($manager -eq 'scheduled_task_guardian') {
    "Controller daemon is still supervised by the scheduled-task guardian."
  } else {
    "Controller daemon has no installed service supervisor."
  }
  if ($warnings.Count -gt 0) {
    $summary = "{0} Active service warnings: {1}." -f $summary.TrimEnd('.'), (($warnings | Select-Object -First 3) -join ', ')
  }
  return [ordered]@{
    kind = "me_anna_controller_service_state_v1"
    available = [bool]($serviceExists -or $taskExists -or (Test-Path -LiteralPath $winswExePath) -or (Test-Path -LiteralPath $winswConfigPath))
    manager = $manager
    serviceName = $ServiceName
    serviceExists = [bool]$serviceExists
    serviceState = if ($serviceExists) { [string]$service.state } else { "" }
    serviceStarted = if ($serviceExists) { [bool]$service.started } else { $false }
    serviceStartMode = if ($serviceExists) { [string]$service.startMode } else { "" }
    servicePath = $servicePath
    serviceUser = if ($serviceExists) { [string]$service.startName } else { "" }
    canonicalDaemonPid = $winswDaemonPid
    rogueDaemonPids = @($rogueDaemonPids)
    winswExePath = $winswExePath
    winswExeExists = [bool](Test-Path -LiteralPath $winswExePath)
    winswConfigPath = $winswConfigPath
    winswConfigExists = [bool](Test-Path -LiteralPath $winswConfigPath)
    winswLogDir = $winswLogDir
    scheduledTaskName = $taskName
    scheduledTaskExists = [bool]$taskExists
    scheduledTaskEnabled = [bool]$taskEnabled
    scheduledTaskState = if ($taskExists) { [string]$task.taskState } else { "" }
    currentUserName = [string]$env:USERNAME
    currentUserProfile = Current-UserProfile
    inventoryLaneId = [string]$inventoryGate.laneId
    inventoryStatus = [string]$inventoryGate.inventoryStatus
    inventoryCutoverAllowed = [bool]$inventoryGate.cutoverAllowed
    inventoryReplaceAllowed = [bool]$inventoryGate.replaceAllowed
    inventoryBlockingGaps = @($inventoryGate.blockingGaps)
    inventoryStatePath = [string]$inventoryGate.statePath
    compliant = if ($manager -eq 'winsw_service') { [bool]($serviceExists -and $servicePathMatches -and (Test-Path -LiteralPath $winswConfigPath) -and (Test-Path -LiteralPath $winswExePath) -and -not ($taskExists -and $taskEnabled) -and ($warnings.Count -eq 0)) } elseif ($manager -eq 'scheduled_task_guardian') { [bool]$taskExists } else { $false }
    warnings = @($warnings)
    summary = $summary
    statePath = "brain\\_state\\lifecycle\\controller-service-state.json"
    lastUpdatedAt = (Get-Date).ToUniversalTime().ToString("o")
  }
}

function Invoke-Install {
  if (-not (Test-IsAdmin)) {
    throw "Administrator privileges are required to install the WinSW service."
  }
  Assert-InventoryReady -AllowReplace:$Force
  $effectiveUser = Current-ServiceUser
  $effectivePassword = if (-not [string]::IsNullOrWhiteSpace($ServicePassword)) { $ServicePassword } else { [string]$env:ME_ANNA_CONTROLLER_WINSW_PASSWORD }
  if ([string]::IsNullOrWhiteSpace($effectiveUser) -or [string]::IsNullOrWhiteSpace($effectivePassword)) {
    throw "Current-user WinSW install requires -ServicePassword or ME_ANNA_CONTROLLER_WINSW_PASSWORD."
  }
  $exe = Ensure-WinSWExecutable
  Render-WinSWConfig -IncludePassword -ExplicitPassword $effectivePassword | Out-Null
  if ((Get-ServiceDetail) -and -not $Force) {
    throw "WinSW service already exists. Use -Force to replace it."
  }
  if ((Get-ServiceDetail) -and $Force) {
    & $exe stop | Out-Null
    & $exe uninstall | Out-Null
  }
  & $exe install
  Stop-GuardianManagedController
  if (-not (Wait-ControllerDaemonStopped -TimeoutSeconds 20)) {
    Invoke-Rollback | Out-Null
    throw "Guardian-managed controller daemon did not stop before WinSW start."
  }
    & $exe start
    if (-not (Wait-ControllerHealth -TimeoutSeconds 60)) {
      Invoke-Rollback | Out-Null
      throw "WinSW service started but controller daemon did not become healthy."
    }
    Retire-ControllerLegacyArtifacts | Out-Null
    Clear-ControllerGuardianResidue | Out-Null
    Render-WinSWConfig | Out-Null
  }

function Invoke-Rollback {
  $exe = $winswExePath
  if (Test-Path -LiteralPath $exe) {
    try { & $exe stop | Out-Null } catch {}
    try { & $exe uninstall | Out-Null } catch {}
  }
  Enable-ControllerTask
  Start-ControllerTask
  Start-Sleep -Seconds 5
  return (Build-State)
}

switch ($Action) {
  'status' {
    Write-State (Build-State) | ConvertTo-Json -Depth 8
    break
  }
  'install' {
    Invoke-Install
    Write-State (Build-State) | ConvertTo-Json -Depth 8
    break
  }
  'start' {
    if (-not (Test-IsAdmin)) { throw "Administrator privileges are required to start the WinSW service." }
    & $winswExePath start
    Clear-ControllerGuardianResidue | Out-Null
    Write-State (Build-State) | ConvertTo-Json -Depth 8
    break
  }
  'stop' {
    if (-not (Test-IsAdmin)) { throw "Administrator privileges are required to stop the WinSW service." }
    & $winswExePath stop
    Write-State (Build-State) | ConvertTo-Json -Depth 8
    break
  }
  'restart' {
    if (-not (Test-IsAdmin)) { throw "Administrator privileges are required to restart the WinSW service." }
    Render-WinSWConfig | Out-Null
    & $winswExePath restart
    Clear-ControllerGuardianResidue | Out-Null
    Write-State (Build-State) | ConvertTo-Json -Depth 8
    break
  }
  'uninstall' {
    if (-not (Test-IsAdmin)) { throw "Administrator privileges are required to uninstall the WinSW service." }
    & $winswExePath stop | Out-Null
    & $winswExePath uninstall | Out-Null
    Write-State (Build-State) | ConvertTo-Json -Depth 8
    break
  }
  'rollback' {
    Write-State (Invoke-Rollback) | ConvertTo-Json -Depth 8
    break
  }
    'cleanup' {
      Retire-ControllerLegacyArtifacts | Out-Null
      Clear-ControllerGuardianResidue | Out-Null
      Clear-RogueLocalControllerDaemons | Out-Null
      Write-State (Build-State) | ConvertTo-Json -Depth 8
      break
    }
  }
