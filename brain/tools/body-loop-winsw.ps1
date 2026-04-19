param(
  [ValidateSet('status','install','start','stop','restart','uninstall','rollback','cleanup')]
  [string]$Action = 'status',
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$ServiceName = "MEAnnaBodyLoop",
  [string]$ServiceUser = "",
  [string]$ServicePassword = "",
  [string]$WinSWVersion = "v2.12.0",
  [switch]$Force
)

$ErrorActionPreference = "Stop"

$workspace = [System.IO.Path]::GetFullPath($WorkspaceRoot)
$stateDir = Join-Path $workspace "brain\_state\lifecycle"
$bodyStateDir = Join-Path $workspace "brain\_state\body"
$serviceStatePath = Join-Path $stateDir "body-loop-service-state.json"
$winswRoot = Join-Path $stateDir "winsw\body-loop"
$winswExePath = Join-Path $winswRoot "$ServiceName.exe"
$winswConfigPath = Join-Path $winswRoot "$ServiceName.xml"
$winswLogDir = Join-Path $winswRoot "logs"
$rollbackDir = Join-Path $winswRoot "rollback"
$startupCmdPath = Join-Path ([Environment]::GetFolderPath("Startup")) "openclaw-body-loop-fastlane.cmd"
$startupCmdBackupPath = Join-Path $rollbackDir "openclaw-body-loop-fastlane.cmd"
$templatePath = Join-Path $workspace "brain\config\windows_service_templates\me-anna-body-loop-winsw.xml.template"
$workerScriptPath = Join-Path $workspace "brain\tools\body_v1_tick_once.py"
$guardianScriptPath = Join-Path $workspace "brain\tools\body-loop-guardian.ps1"
$visibleWindowScriptPath = Join-Path $workspace "brain\tools\body-loop-visible-window.ps1"
$workerLockPath = Join-Path $bodyStateDir "body-v1-loop.lock"
$loopStatePath = Join-Path $bodyStateDir "body-loop-state.json"
$guardianStatePath = Join-Path $bodyStateDir "body-loop-guardian-state.json"
$guardianLockPath = Join-Path $bodyStateDir "body-loop-guardian.lock"
$taskName = "OpenClaw Body Loop (fastlane)"
$inventoryLaneId = "body_loop"

New-Item -ItemType Directory -Path $stateDir -Force | Out-Null
New-Item -ItemType Directory -Path $winswRoot -Force | Out-Null
New-Item -ItemType Directory -Path $winswLogDir -Force | Out-Null
New-Item -ItemType Directory -Path $rollbackDir -Force | Out-Null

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
  $Payload | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $serviceStatePath -Encoding UTF8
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

function Resolve-PythonPath {
  $python = (Get-Command python.exe -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  if ([string]::IsNullOrWhiteSpace($python)) {
    throw "python.exe not found on PATH"
  }
  return $python
}

function Test-IsAdmin {
  $current = [Security.Principal.WindowsIdentity]::GetCurrent()
  $principal = New-Object Security.Principal.WindowsPrincipal($current)
  return $principal.IsInRole([Security.Principal.WindowsBuiltinRole]::Administrator)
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

function Wait-ServiceRemoved {
  param([int]$TimeoutSeconds = 20)
  $deadline = (Get-Date).ToUniversalTime().AddSeconds($TimeoutSeconds)
  do {
    if (-not (Get-ServiceDetail)) {
      return $true
    }
    Start-Sleep -Seconds 1
  } while ((Get-Date).ToUniversalTime() -lt $deadline)
  return $false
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

function Get-RunningBodyWorkerProcesses {
  $workspaceNorm = $workspace.ToLower().Replace('/','\')
  $scriptNorm = $workerScriptPath.ToLower().Replace('/','\')
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      ($_.Name -match '^python(w)?\.exe$') -and
      ([string]$_.CommandLine).ToLower().Contains('body_v1_tick_once.py') -and
      ([string]$_.CommandLine).ToLower().Contains('--loop') -and
      (([string]$_.CommandLine).ToLower().Replace('/','\').Contains($scriptNorm) -or ([string]$_.CommandLine).ToLower().Replace('/','\').Contains($workspaceNorm))
    } |
    Sort-Object CreationDate
  return @($items)
}

function Get-RunningBodyGuardianProcesses {
  $workspaceNorm = $workspace.ToLower().Replace('/','\')
  $scriptNorm = $guardianScriptPath.ToLower().Replace('/','\')
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      (($_.Name -eq 'powershell.exe') -or ($_.Name -eq 'pwsh.exe')) -and
      ([string]$_.CommandLine).ToLower().Contains('body-loop-guardian.ps1') -and
      (([string]$_.CommandLine).ToLower().Replace('/','\').Contains($scriptNorm) -or ([string]$_.CommandLine).ToLower().Replace('/','\').Contains($workspaceNorm))
    } |
    Sort-Object CreationDate
  return @($items)
}

function Get-BodySnapshot {
  $python = Resolve-PythonPath
  $toolsDirLiteral = (Join-Path $workspace "brain\tools").Replace("\", "\\")
  $workspaceLiteral = $workspace.Replace("\", "\\")
  $script = "import json, pathlib, sys; sys.path.insert(0, r'$toolsDirLiteral'); import me_anna_ctl_core; p=pathlib.Path(r'$workspaceLiteral'); print(json.dumps({'bodyLoop': me_anna_ctl_core.build_body_loop_runtime(p, None), 'bodyLoopServiceState': me_anna_ctl_core.build_body_loop_service_state(p, None)}, ensure_ascii=True))"
  try {
    $raw = & $python -c $script
    $text = ($raw | Out-String).Trim()
    if ([string]::IsNullOrWhiteSpace($text)) { return @{} }
    return $text | ConvertFrom-Json
  }
  catch {
    return @{}
  }
}

function Wait-BodyHealth {
  param(
    [int]$TimeoutSeconds = 75,
    [switch]$RequireServiceRunning
  )
  $deadline = (Get-Date).ToUniversalTime().AddSeconds($TimeoutSeconds)
  do {
    $snapshot = Get-BodySnapshot
    $body = if ($snapshot -and $snapshot.bodyLoop) { $snapshot.bodyLoop } else { $null }
    $service = Get-ServiceDetail
    if (
      ((-not $RequireServiceRunning.IsPresent) -or ($service -and [bool]$service.started)) -and
      $body -and [bool]$body.running -and
      [int]($body.canonicalPid) -gt 0 -and
      [string]$body.singletonState -eq "healthy" -and
      [int]($body.lockPid) -eq [int]($body.canonicalPid) -and
      -not [bool]$body.lockStale
    ) {
      return $true
    }
    Start-Sleep -Seconds 2
  } while ((Get-Date).ToUniversalTime() -lt $deadline)
  return $false
}

function Wait-BodyStopped {
  param([int]$TimeoutSeconds = 25)
  $deadline = (Get-Date).ToUniversalTime().AddSeconds($TimeoutSeconds)
  do {
    if ((Get-RunningBodyWorkerProcesses).Count -eq 0) {
      return $true
    }
    Start-Sleep -Seconds 1
  } while ((Get-Date).ToUniversalTime() -lt $deadline)
  return $false
}

function Stop-GuardianManagedBodyLoop {
  $guardianLock = Read-JsonFile $guardianLockPath
  $workerLock = Read-JsonFile $workerLockPath
  $guardianPid = if ($guardianLock -and $guardianLock.pid) { [int]$guardianLock.pid } else { 0 }
  $workerPid = if ($workerLock -and $workerLock.pid) { [int]$workerLock.pid } else { 0 }
  if ($guardianPid -gt 0) {
    Stop-Process -Id $guardianPid -Force -ErrorAction SilentlyContinue
  }
  if ($workerPid -gt 0) {
    Stop-Process -Id $workerPid -Force -ErrorAction SilentlyContinue
  }
  foreach ($proc in @(Get-RunningBodyGuardianProcesses)) {
    try { Stop-Process -Id ([int]$proc.ProcessId) -Force -ErrorAction SilentlyContinue } catch {}
  }
  foreach ($proc in @(Get-RunningBodyWorkerProcesses)) {
    try { Stop-Process -Id ([int]$proc.ProcessId) -Force -ErrorAction SilentlyContinue } catch {}
  }
}

function Retire-LegacyStartupArtifacts {
  Disable-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue | Out-Null
  if (Test-Path -LiteralPath $startupCmdPath) {
    Move-Item -LiteralPath $startupCmdPath -Destination $startupCmdBackupPath -Force
  }
}

function Restore-LegacyStartupArtifacts {
  if (Test-Path -LiteralPath $startupCmdBackupPath) {
    Move-Item -LiteralPath $startupCmdBackupPath -Destination $startupCmdPath -Force
  }
  $task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
  if ($task) {
    Enable-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue | Out-Null
    Start-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
    return
  }
  if (Test-Path -LiteralPath $guardianScriptPath) {
    & "powershell.exe" -NoProfile -ExecutionPolicy Bypass -File $guardianScriptPath -WorkspaceRoot $workspace -TaskName $taskName -InstallStartup -StartTaskNow | Out-Null
  }
}

function Clear-BodyGuardianResidue {
  param([string]$Reason = "winsw_service_cutover")
  $service = Get-ServiceDetail
  $task = Get-ScheduledTaskDetail
  $guardianProcesses = @(Get-RunningBodyGuardianProcesses)
  if (-not ($service -and [bool]$service.started) -or [bool]($task -and $task.taskEnabled) -or (Test-Path -LiteralPath $startupCmdPath) -or $guardianProcesses.Count -gt 0) {
    return $false
  }
  if (Test-Path -LiteralPath $guardianLockPath) {
    Remove-Item -LiteralPath $guardianLockPath -Force -ErrorAction SilentlyContinue
  }
  $snapshot = Get-BodySnapshot
  $body = if ($snapshot -and $snapshot.bodyLoop) { $snapshot.bodyLoop } else { $null }
  $retiredGuardian = [ordered]@{
    status = "OK"
    updatedAt = (Get-Date).ToUniversalTime().ToString("o")
    workspace = $workspace
    startup = [ordered]@{
      mode = "winsw_service"
      scheduledTaskExists = [bool]($task -ne $null)
      scheduledTaskState = if ($task) { [string]$task.taskState } else { "" }
      startupCmdPath = $startupCmdPath
      startupCmdExists = $false
    }
    lock = [ordered]@{
      exists = $false
      path = $workerLockPath
      pid = if ($body) { [int]$body.lockPid } else { 0 }
      startedAt = if ($body) { [string]$body.lockStartedAt } else { "" }
      token = ""
      executionContext = "body_v1"
      alive = if ($body) { [bool]$body.running } else { $false }
      stale = $false
    }
    worker = [ordered]@{
      running = if ($body) { [bool]$body.running } else { $false }
      processId = if ($body) { [int]$body.workerPid } else { 0 }
      startedAt = if ($body) { [string]$body.workerStartedAt } else { "" }
      workerCount = if ($body) { [int]$body.workerCount } else { 0 }
      duplicateWorkers = $false
      workers = @()
      detectionSource = if ($body) { [string]$body.workerDetectionSource } else { "" }
      lockConsistent = $true
      duplicatePids = if ($body) { @($body.duplicatePids) } else { @() }
      canonicalSource = if ($body) { [string]$body.canonicalSource } else { "winsw_service" }
    }
    guardian = [ordered]@{
      running = $false
      pid = 0
      lockExists = $false
      lockStale = $false
      heartbeatAt = (Get-Date).ToUniversalTime().ToString("o")
      stale = $false
    }
    lastLoopSample = [ordered]@{}
    launch = [ordered]@{}
    launchSkippedReason = ""
    lastLaunchFailureReason = ""
    lockCleared = $false
    workerDetectionSource = if ($body) { [string]$body.workerDetectionSource } else { "" }
    workerAction = "supervisor_replaced_by_winsw_service"
    canonicalPid = if ($body) { [int]$body.canonicalPid } else { 0 }
    canonicalStartedAt = if ($body) { [string]$body.canonicalStartedAt } else { "" }
    canonicalSource = if ($body) { [string]$body.canonicalSource } else { "winsw_service" }
    duplicatePids = if ($body) { @($body.duplicatePids) } else { @() }
    singletonState = if ($body) { [string]$body.singletonState } else { "healthy" }
    lastSingletonDecision = "supervisor_replaced_by_winsw_service"
    lastSingletonDecisionAt = (Get-Date).ToUniversalTime().ToString("o")
    retiredReason = $Reason
    summary = "Body loop guardian is retired under WinSW supervision."
    statePath = $guardianStatePath
    logPath = Join-Path $bodyStateDir "body-loop-guardian.log"
  }
  Set-Content -LiteralPath $guardianStatePath -Value ($retiredGuardian | ConvertTo-Json -Depth 12) -Encoding UTF8
  if ($body) {
    $bodyLoopState = [ordered]@{
      available = $true
      running = [bool]$body.running
      workerPid = [int]$body.workerPid
      workerStartedAt = [string]$body.workerStartedAt
      workerCount = [int]$body.workerCount
      duplicatePids = @($body.duplicatePids)
      canonicalPid = [int]$body.canonicalPid
      canonicalStartedAt = [string]$body.canonicalStartedAt
      canonicalSource = [string]$body.canonicalSource
      singletonState = [string]$body.singletonState
      lastSingletonDecision = "supervisor_replaced_by_winsw_service"
      lastSingletonDecisionAt = (Get-Date).ToUniversalTime().ToString("o")
      summary = "Body loop running under WinSW."
      statePath = "brain\\_state\\body\\body-loop-state.json"
      lastUpdatedAt = (Get-Date).ToUniversalTime().ToString("o")
    }
    Set-Content -LiteralPath $loopStatePath -Value ($bodyLoopState | ConvertTo-Json -Depth 8) -Encoding UTF8
  }
  return $true
}

function Ensure-BodyVisibleWindowStartup {
  if (-not (Test-Path -LiteralPath $visibleWindowScriptPath)) {
    return
  }
  try {
    & "powershell.exe" -NoProfile -ExecutionPolicy Bypass -File $visibleWindowScriptPath -WorkspaceRoot $workspace -InstallStartup -StartTaskNow | Out-Null
  }
  catch {
  }
}

function Start-BodyVisibleWindow {
  if (-not (Test-Path -LiteralPath $visibleWindowScriptPath)) {
    return
  }
  try {
    & "powershell.exe" -NoProfile -ExecutionPolicy Bypass -File $visibleWindowScriptPath -WorkspaceRoot $workspace -Start | Out-Null
  }
  catch {
  }
}

function Build-State {
  $inventoryGate = Get-InventoryLaneGate
  $snapshot = Get-BodySnapshot
  $bodyState = [ordered]@{}
  if ($snapshot -and $snapshot.bodyLoop) {
    foreach ($prop in $snapshot.bodyLoop.PSObject.Properties) {
      $bodyState[$prop.Name] = $prop.Value
    }
  }
  $serviceState = [ordered]@{}
  if ($snapshot -and $snapshot.bodyLoopServiceState) {
    foreach ($prop in $snapshot.bodyLoopServiceState.PSObject.Properties) {
      $serviceState[$prop.Name] = $prop.Value
    }
  }
  $payload = [ordered]@{}
  foreach ($propName in $serviceState.Keys) {
    $payload[$propName] = $serviceState[$propName]
  }
  $payload.inventoryLaneId = [string]$inventoryGate.laneId
  $payload.inventoryStatus = [string]$inventoryGate.inventoryStatus
  $payload.inventoryCutoverAllowed = [bool]$inventoryGate.cutoverAllowed
  $payload.inventoryReplaceAllowed = [bool]$inventoryGate.replaceAllowed
  $payload.inventoryBlockingGaps = @($inventoryGate.blockingGaps)
  $payload.inventoryStatePath = [string]$inventoryGate.statePath
  $payload.bodyLoopState = $bodyState
  $payload.bodyLoopSummary = if ($bodyState.summary) { [string]$bodyState.summary } else { "" }
  $payload.bodyLoopSupervisionMode = if ($payload.manager) { [string]$payload.manager } else { "manual" }
  $payload.bodyLoopSupervisionSummary = if ($payload.summary) { [string]$payload.summary } else { "" }
  return $payload
}

function Invoke-Install {
  if (-not (Test-IsAdmin)) {
    throw "Administrator privileges are required to install the WinSW service."
  }
  Assert-InventoryReady -AllowReplace:$Force
  $effectiveUser = Current-ServiceUser
  $effectivePassword = if (-not [string]::IsNullOrWhiteSpace($ServicePassword)) { $ServicePassword } else { [string]$env:ME_ANNA_BODY_LOOP_WINSW_PASSWORD }
  if ([string]::IsNullOrWhiteSpace($effectiveUser) -or [string]::IsNullOrWhiteSpace($effectivePassword)) {
    throw "Current-user WinSW install requires -ServicePassword or ME_ANNA_BODY_LOOP_WINSW_PASSWORD."
  }
  if (-not (Test-Path -LiteralPath $workerScriptPath)) {
    throw ("Body worker script missing: {0}" -f $workerScriptPath)
  }
  $exe = Ensure-WinSWExecutable
  Render-WinSWConfig -IncludePassword -ExplicitPassword $effectivePassword | Out-Null
  if ((Get-ServiceDetail) -and -not $Force) {
    throw "WinSW service already exists. Use -Force to replace it."
  }
  if ((Get-ServiceDetail) -and $Force) {
    & $exe stop | Out-Null
    & $exe uninstall | Out-Null
    if (-not (Wait-ServiceRemoved -TimeoutSeconds 25)) {
      throw "Existing WinSW service registration did not clear before replacement."
    }
  }
  & $exe install
  Stop-GuardianManagedBodyLoop
  if (-not (Wait-BodyStopped -TimeoutSeconds 30)) {
    Invoke-Rollback | Out-Null
    throw "Guardian-managed body loop did not stop before WinSW start."
  }
  & $exe start
  if (-not (Wait-BodyHealth -TimeoutSeconds 90 -RequireServiceRunning)) {
    Invoke-Rollback | Out-Null
    throw "WinSW service started but body loop did not become healthy."
  }
  Retire-LegacyStartupArtifacts
  Clear-BodyGuardianResidue | Out-Null
  Render-WinSWConfig | Out-Null
  Ensure-BodyVisibleWindowStartup
}

function Invoke-Rollback {
  $exe = $winswExePath
  if (Test-Path -LiteralPath $exe) {
    try { & $exe stop | Out-Null } catch {}
    try { & $exe uninstall | Out-Null } catch {}
  }
  Restore-LegacyStartupArtifacts
  if (-not (Wait-BodyHealth -TimeoutSeconds 90)) {
    throw "Rollback restored startup artifacts but body loop did not become healthy."
  }
  return (Build-State)
}

switch ($Action) {
  'status' {
    Write-State (Build-State) | ConvertTo-Json -Depth 10
    break
  }
  'install' {
    Invoke-Install
    Write-State (Build-State) | ConvertTo-Json -Depth 10
    break
  }
  'start' {
    if (-not (Test-IsAdmin)) { throw "Administrator privileges are required to start the WinSW service." }
    Clear-BodyGuardianResidue | Out-Null
    & $winswExePath start
    if (-not (Wait-BodyHealth -TimeoutSeconds 90 -RequireServiceRunning)) {
      throw "Body loop did not become healthy after WinSW start."
    }
    Start-BodyVisibleWindow
    Write-State (Build-State) | ConvertTo-Json -Depth 10
    break
  }
  'stop' {
    if (-not (Test-IsAdmin)) { throw "Administrator privileges are required to stop the WinSW service." }
    & $winswExePath stop
    Write-State (Build-State) | ConvertTo-Json -Depth 10
    break
  }
  'restart' {
    if (-not (Test-IsAdmin)) { throw "Administrator privileges are required to restart the WinSW service." }
    Render-WinSWConfig | Out-Null
    try { & $winswExePath stop | Out-Null } catch {}
    Clear-BodyGuardianResidue | Out-Null
    & $winswExePath start
    if (-not (Wait-BodyHealth -TimeoutSeconds 90 -RequireServiceRunning)) {
      throw "Body loop did not become healthy after WinSW restart."
    }
    Start-BodyVisibleWindow
    Write-State (Build-State) | ConvertTo-Json -Depth 10
    break
  }
  'uninstall' {
    if (-not (Test-IsAdmin)) { throw "Administrator privileges are required to uninstall the WinSW service." }
    & $winswExePath stop | Out-Null
    & $winswExePath uninstall | Out-Null
    Write-State (Build-State) | ConvertTo-Json -Depth 10
    break
  }
  'rollback' {
    Write-State (Invoke-Rollback) | ConvertTo-Json -Depth 10
    break
  }
    'cleanup' {
      $service = Get-ServiceDetail
      if ($service -and [bool]$service.started) {
        Retire-LegacyStartupArtifacts
      }
      Clear-BodyGuardianResidue | Out-Null
      Write-State (Build-State) | ConvertTo-Json -Depth 10
      break
    }
  }
