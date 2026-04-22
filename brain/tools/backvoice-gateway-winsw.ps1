param(
  [ValidateSet('status','install','start','stop','restart','uninstall','rollback','cleanup')]
  [string]$Action = 'status',
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$ServiceName = "MEAnnaBackvoiceGateway",
  [string]$ServiceUser = "",
  [string]$ServicePassword = "",
  [string]$WinSWVersion = "v2.12.0",
  [switch]$Force
)

$ErrorActionPreference = "Stop"

$workspace = [System.IO.Path]::GetFullPath($WorkspaceRoot)
$stateDir = Join-Path $workspace "brain\_state\lifecycle"
$serviceStatePath = Join-Path $stateDir "backvoice-gateway-service-state.json"
$winswRoot = Join-Path $stateDir "winsw\backvoice-gateway"
$winswExePath = Join-Path $winswRoot "$ServiceName.exe"
$winswConfigPath = Join-Path $winswRoot "$ServiceName.xml"
$winswLogDir = Join-Path $winswRoot "logs"
$templatePath = Join-Path $workspace "brain\config\windows_service_templates\me-anna-backvoice-gateway-winsw.xml.template"
$gatewayStatePath = Join-Path $stateDir "backvoice-gateway-state.json"
$guardianStatePath = Join-Path $stateDir "backvoice-gateway-guardian-state.json"
$guardianEventsPath = Join-Path $stateDir "backvoice-gateway-guardian-events.jsonl"
$guardianLockPath = Join-Path $stateDir "backvoice-gateway-guardian.lock"
$probeStatePath = Join-Path $stateDir "backvoice-gateway-probe-state.json"
$policyPath = Join-Path $workspace "brain\config\me_anna_backvoice_worker_policy.json"
$inventoryLaneId = "backvoice_gateway"
$visibleWindowScriptPath = Join-Path $workspace "brain\tools\backvoice-gateway-visible-window.ps1"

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

function Load-WorkerPolicy {
  $policy = Read-JsonFile $policyPath
  if ($policy -isnot [System.Collections.IDictionary]) {
    return @{}
  }
  return $policy
}

function Gateway-TaskName {
  $policy = Load-WorkerPolicy
  $gateway = if ($policy -and $policy.gateway -is [System.Collections.IDictionary]) { $policy.gateway } else { $null }
  $name = if ($gateway -and $gateway.taskName) { [string]$gateway.taskName } else { "" }
  if ([string]::IsNullOrWhiteSpace($name)) {
    return "OpenClaw Backvoice Gateway (fastlane)"
  }
  return $name
}

function Backvoice-RuntimeRoot {
  $policy = Load-WorkerPolicy
  $transport = if ($policy -and $policy.transport -is [System.Collections.IDictionary]) { $policy.transport } else { $null }
  $root = if ($transport -and $transport.runtimeRoot) { [string]$transport.runtimeRoot } else { "" }
  if ([string]::IsNullOrWhiteSpace($root)) {
    return (Join-Path (Current-UserProfile) ".openclaw-fastlane-backvoice")
  }
  return $root
}

function Gateway-CmdPath {
  if (-not [string]::IsNullOrWhiteSpace([string]$env:ME_ANNA_BACKVOICE_GATEWAY_CMD_PATH)) {
    return [string]$env:ME_ANNA_BACKVOICE_GATEWAY_CMD_PATH
  }
  return (Join-Path (Backvoice-RuntimeRoot) "gateway.cmd")
}

function Gateway-Port {
  $policy = Load-WorkerPolicy
  $gateway = if ($policy -and $policy.gateway -is [System.Collections.IDictionary]) { $policy.gateway } else { $null }
  try {
    if ($gateway -and $gateway.port) {
      return [int]$gateway.port
    }
  } catch {}
  return 18789
}

function Get-ScheduledTaskDetail {
  $taskName = Gateway-TaskName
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

function Get-GatewayLaunchContract {
  $cmdPath = Gateway-CmdPath
  if (-not (Test-Path -LiteralPath $cmdPath)) {
    throw ("Backvoice gateway launcher missing: {0}" -f $cmdPath)
  }
  $envMap = [ordered]@{}
  $commandLine = ""
  foreach ($line in @(Get-Content -LiteralPath $cmdPath -Encoding UTF8)) {
    $trimmed = ([string]$line).Trim()
    if ([string]::IsNullOrWhiteSpace($trimmed)) {
      continue
    }
    if ($trimmed.StartsWith("@echo", [System.StringComparison]::OrdinalIgnoreCase) -or $trimmed.StartsWith("rem ", [System.StringComparison]::OrdinalIgnoreCase) -or $trimmed.StartsWith("::")) {
      continue
    }
    $quotedMatch = [regex]::Match($trimmed, '^set\s+"([^=]+)=(.*)"$', [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
    if ($quotedMatch.Success) {
      $envMap[[string]$quotedMatch.Groups[1].Value] = [string]$quotedMatch.Groups[2].Value
      continue
    }
    $plainMatch = [regex]::Match($trimmed, '^set\s+([^=]+)=(.*)$', [System.Text.RegularExpressions.RegexOptions]::IgnoreCase)
    if ($plainMatch.Success) {
      $envMap[[string]$plainMatch.Groups[1].Value.Trim()] = [string]$plainMatch.Groups[2].Value.Trim()
      continue
    }
    $commandLine = $trimmed
  }
  if ([string]::IsNullOrWhiteSpace($commandLine)) {
    throw ("Could not resolve backvoice gateway command from launcher: {0}" -f $cmdPath)
  }
  $exePath = ""
  $argumentsText = ""
  if ($commandLine.StartsWith('"')) {
    $closingQuote = $commandLine.IndexOf('"', 1)
    if ($closingQuote -lt 2) {
      throw ("Malformed quoted command in launcher: {0}" -f $cmdPath)
    }
    $exePath = $commandLine.Substring(1, $closingQuote - 1)
    $argumentsText = $commandLine.Substring($closingQuote + 1).Trim()
  }
  else {
    $parts = $commandLine -split '\s+', 2
    $exePath = [string]$parts[0]
    $argumentsText = if ($parts.Count -gt 1) { [string]$parts[1] } else { "" }
  }
  return [ordered]@{
    CommandPath = $cmdPath
    Executable = $exePath
    Arguments = $argumentsText
    Environment = $envMap
  }
}

function Build-EnvXmlBlocks {
  param($EnvironmentMap)
  if ($EnvironmentMap -isnot [System.Collections.IDictionary]) {
    return ""
  }
  $skip = @(
    "USERPROFILE",
    "HOME",
    "HOMEDRIVE",
    "HOMEPATH",
    "OPENCLAW_HOME",
    "OPENCLAW_WINDOWS_TASK_NAME",
    "OPENCLAW_SERVICE_MARKER",
    "OPENCLAW_SYSTEMD_UNIT",
    "LAUNCH_JOB_LABEL",
    "LAUNCH_JOB_NAME",
    "XPC_SERVICE_NAME",
    "OPENCLAW_LAUNCHD_LABEL",
    "INVOCATION_ID",
    "SYSTEMD_EXEC_PID",
    "JOURNAL_STREAM"
  )
  $blocks = New-Object System.Collections.Generic.List[string]
  foreach ($key in @($EnvironmentMap.Keys | Sort-Object)) {
    $name = [string]$key
    $nameUpper = $name.ToUpperInvariant()
    if ([string]::IsNullOrWhiteSpace($name) -or $skip -contains $nameUpper) {
      continue
    }
    $value = [string]$EnvironmentMap[$key]
    $blocks.Add(('  <env name="{0}" value="{1}" />' -f [System.Security.SecurityElement]::Escape($name), [System.Security.SecurityElement]::Escape($value))) | Out-Null
  }
  return [string]::Join([Environment]::NewLine, $blocks)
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
  $launch = Get-GatewayLaunchContract
  $rendered = $rendered.Replace('{{SERVICE_ID}}', $ServiceName)
  $rendered = $rendered.Replace('{{SERVICE_NAME}}', $ServiceName)
  $rendered = $rendered.Replace('{{SERVICE_DOMAIN}}', [System.Security.SecurityElement]::Escape([string]$identity.Domain))
  $rendered = $rendered.Replace('{{SERVICE_USER}}', [System.Security.SecurityElement]::Escape([string]$identity.User))
  $rendered = $rendered.Replace('{{SERVICE_PASSWORD_BLOCK}}', $passwordBlock)
  $rendered = $rendered.Replace('{{GATEWAY_EXE}}', [System.Security.SecurityElement]::Escape([string]$launch.Executable))
  $rendered = $rendered.Replace('{{GATEWAY_ARGS}}', [System.Security.SecurityElement]::Escape([string]$launch.Arguments))
  $rendered = $rendered.Replace('{{WORKSPACE_ROOT}}', $workspace)
  $rendered = $rendered.Replace('{{LOG_DIR}}', $winswLogDir)
  $rendered = $rendered.Replace('{{USERPROFILE}}', $profile)
  $rendered = $rendered.Replace('{{HOMEDRIVE}}', (Resolve-Homedrive))
  $rendered = $rendered.Replace('{{HOMEPATH}}', (Resolve-Homepath))
  $rendered = $rendered.Replace('{{BACKVOICE_RUNTIME_ROOT}}', (Backvoice-RuntimeRoot))
  $rendered = $rendered.Replace('{{GATEWAY_ENV_BLOCKS}}', (Build-EnvXmlBlocks -EnvironmentMap $launch.Environment))
  Set-Content -LiteralPath $winswConfigPath -Value $rendered -Encoding UTF8
  return $winswConfigPath
}

function Get-RunningGatewayProcesses {
  $port = Gateway-Port
  $gatewayCmd = (Gateway-CmdPath).ToLower().Replace('/','\')
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      (($_.Name -eq 'node.exe') -and ([string]$_.CommandLine -like "*index.js gateway --port $port*")) -or
      (($_.Name -eq 'cmd.exe') -and ([string]$_.CommandLine).ToLower().Replace('/','\').Contains($gatewayCmd))
    } |
    Sort-Object CreationDate
  return @($items)
}

function Get-GatewayServiceWrapperProcesses {
  $winswExe = $winswExePath.ToLower().Replace('/','\')
  $wrapperName = ([System.IO.Path]::GetFileName($winswExePath)).ToLower()
  $probeNames = @('powershell.exe','pwsh.exe','cmd.exe','conhost.exe')
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      $name = ([string]$_.Name).ToLower()
      $cmd = ([string]$_.CommandLine).ToLower().Replace('/','\')
      ($name -eq $wrapperName) -or (($winswExe -and $cmd.Contains($winswExe)) -and ($probeNames -notcontains $name))
    } |
    Sort-Object CreationDate
  return @($items)
}

function Stop-OrphanedBackvoiceGatewayOwners {
  $gatewayProcesses = @(Get-RunningGatewayProcesses)
  $launcherPids = @(
    $gatewayProcesses |
      Where-Object { [string]$_.Name -eq 'cmd.exe' } |
      ForEach-Object { [int]$_.ProcessId } |
      Where-Object { $_ -gt 0 }
  )
  foreach ($launcherPid in $launcherPids) {
    try { & taskkill /PID $launcherPid /T /F | Out-Null } catch {}
    try { Stop-Process -Id $launcherPid -Force -ErrorAction SilentlyContinue } catch {}
  }
  if ($launcherPids.Count -gt 0) {
    Start-Sleep -Milliseconds 400
  }
  $wrapperPids = @(
    Get-GatewayServiceWrapperProcesses |
      ForEach-Object { [int]$_.ProcessId } |
      Where-Object { $_ -gt 0 }
  )
  if ($wrapperPids.Count -le 0) {
    return
  }
  $orphanNodes = @(
    Get-RunningGatewayProcesses |
      Where-Object {
        ([string]$_.Name -eq 'node.exe') -and ($wrapperPids -notcontains [int]$_.ParentProcessId)
      }
  )
  foreach ($proc in $orphanNodes) {
    try { Stop-Process -Id ([int]$proc.ProcessId) -Force -ErrorAction SilentlyContinue } catch {}
  }
}

function Get-GatewayHealthSnapshot {
  $python = Resolve-PythonPath
  $toolsDirLiteral = (Join-Path $workspace "brain\tools").Replace("\", "\\")
  $workspaceLiteral = $workspace.Replace("\", "\\")
  $script = "import json, pathlib, sys; sys.path.insert(0, r'$toolsDirLiteral'); import backvoice_gateway; print(json.dumps(backvoice_gateway.build_runtime_state(pathlib.Path(r'$workspaceLiteral')), ensure_ascii=True))"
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

function Wait-BackvoiceGatewayHealth {
  param([int]$TimeoutSeconds = 60)
  $deadline = (Get-Date).ToUniversalTime().AddSeconds($TimeoutSeconds)
  do {
    $gateway = Get-GatewayHealthSnapshot
    $service = Get-ServiceDetail
    $processes = @($gateway.processes)
    $nodeCount = @($processes | Where-Object { [string]$_.name -eq 'node.exe' }).Count
    $launcherCount = @($processes | Where-Object { [string]$_.name -eq 'cmd.exe' }).Count
    if ($service -and [bool]$service.started -and [bool]$gateway.ready -and $nodeCount -eq 1 -and $launcherCount -le 1) {
      return $true
    }
    Start-Sleep -Seconds 2
  } while ((Get-Date).ToUniversalTime() -lt $deadline)
  return $false
}

function Wait-BackvoiceGatewayStopped {
  param([int]$TimeoutSeconds = 20)
  $deadline = (Get-Date).ToUniversalTime().AddSeconds($TimeoutSeconds)
  do {
    if ((Get-RunningGatewayProcesses).Count -eq 0) {
      return $true
    }
    Start-Sleep -Seconds 1
  } while ((Get-Date).ToUniversalTime() -lt $deadline)
  return $false
}

function Stop-GuardianManagedBackvoiceGateway {
  $lockPayload = Read-JsonFile $guardianLockPath
  $guardianState = Read-JsonFile $guardianStatePath
  $guardianPid = 0
  $canonicalPid = 0
  if ($lockPayload -and $lockPayload.pid) { $guardianPid = [int]$lockPayload.pid }
  if ($guardianState -and $guardianState.canonicalPid) { $canonicalPid = [int]$guardianState.canonicalPid }
  if ($guardianPid -gt 0) {
    Stop-Process -Id $guardianPid -Force -ErrorAction SilentlyContinue
  }
  if ($canonicalPid -gt 0) {
    Stop-Process -Id $canonicalPid -Force -ErrorAction SilentlyContinue
  }
  foreach ($proc in (Get-RunningGatewayProcesses)) {
    try { Stop-Process -Id ([int]$proc.ProcessId) -Force -ErrorAction SilentlyContinue } catch {}
  }
}

function Append-GuardianEvent {
  param(
    [string]$EventType,
    [string]$Reason,
    [object]$LockPayload
  )
  $payload = [ordered]@{
    eventType = $EventType
    reason = $Reason
    createdAt = (Get-Date).ToUniversalTime().ToString("o")
    guardianPid = if ($LockPayload -and $LockPayload.pid) { [int]$LockPayload.pid } else { 0 }
    serviceName = $ServiceName
  }
  Add-Content -LiteralPath $guardianEventsPath -Value (($payload | ConvertTo-Json -Compress) + [Environment]::NewLine) -Encoding UTF8
}

function Clear-BackvoiceGatewayGuardianResidue {
  param([string]$Reason = "winsw_service_cutover")
  $service = Get-ServiceDetail
  $task = Get-ScheduledTaskDetail
  $serviceStarted = [bool]($service -and $service.started)
  $taskEnabled = [bool]($task -and $task.taskEnabled)
  $lockPayload = Read-JsonFile $guardianLockPath
  $guardianPid = if ($lockPayload -and $lockPayload.pid) { [int]$lockPayload.pid } else { 0 }
  $guardianRunning = $guardianPid -gt 0 -and $null -ne (Get-Process -Id $guardianPid -ErrorAction SilentlyContinue)
  if (-not $serviceStarted -or $taskEnabled -or $guardianRunning) {
    return $false
  }
  if ($lockPayload) {
    Append-GuardianEvent -EventType "supervision_handoff" -Reason $Reason -LockPayload $lockPayload
  }
  if (Test-Path -LiteralPath $guardianLockPath) {
    Remove-Item -LiteralPath $guardianLockPath -Force -ErrorAction SilentlyContinue
  }
  $guardianState = Read-JsonFile $guardianStatePath
  $retired = [ordered]@{
    available = $true
    guardianPid = 0
    guardianRunning = $false
    lastPassAt = (Get-Date).ToUniversalTime().ToString("o")
    lastDecision = "supervisor_replaced_by_winsw_service"
    startupMode = "winsw_service"
    lockState = [ordered]@{
      path = "brain\\_state\\lifecycle\\backvoice-gateway-guardian.lock"
      lockPid = 0
      active = $false
      stale = $false
      acquiredAt = ""
    }
    canonicalPid = if ($guardianState -and $guardianState.canonicalPid) { [int]$guardianState.canonicalPid } else { 0 }
    canonicalLauncherPid = if ($guardianState -and $guardianState.canonicalLauncherPid) { [int]$guardianState.canonicalLauncherPid } else { 0 }
    canonicalStartedAt = if ($guardianState -and $guardianState.canonicalStartedAt) { [string]$guardianState.canonicalStartedAt } else { "" }
    canonicalSource = if ($guardianState -and $guardianState.canonicalSource) { [string]$guardianState.canonicalSource } else { "winsw_service" }
    duplicatePids = @()
    singletonState = "retired"
    lastSingletonDecision = "supervisor_replaced_by_winsw_service"
    lastSingletonDecisionAt = (Get-Date).ToUniversalTime().ToString("o")
    retiredReason = $Reason
    summary = "Backvoice gateway guardian is retired under WinSW supervision."
    statePath = "brain\\_state\\lifecycle\\backvoice-gateway-guardian-state.json"
    eventsPath = "brain\\_state\\lifecycle\\backvoice-gateway-guardian-events.jsonl"
    lastUpdatedAt = (Get-Date).ToUniversalTime().ToString("o")
  }
  $retired | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $guardianStatePath -Encoding UTF8
  return $true
}

function Start-BackvoiceGatewayVisibleWindow {
  if (-not (Test-Path -LiteralPath $visibleWindowScriptPath)) {
    return
  }
  try {
    & "powershell.exe" -NoProfile -ExecutionPolicy Bypass -File $visibleWindowScriptPath -WorkspaceRoot $workspace -Start | Out-Null
  }
  catch {
  }
}

function Stop-BackvoiceGatewayVisibleWindow {
  if (-not (Test-Path -LiteralPath $visibleWindowScriptPath)) {
    return
  }
  try {
    & "powershell.exe" -NoProfile -ExecutionPolicy Bypass -File $visibleWindowScriptPath -WorkspaceRoot $workspace -Stop | Out-Null
  }
  catch {
  }
}

function Disable-GatewayTask {
  Disable-ScheduledTask -TaskName (Gateway-TaskName) -ErrorAction SilentlyContinue | Out-Null
}

function Enable-GatewayTask {
  Enable-ScheduledTask -TaskName (Gateway-TaskName) -ErrorAction SilentlyContinue | Out-Null
}

function Start-GatewayTask {
  Start-ScheduledTask -TaskName (Gateway-TaskName) -ErrorAction SilentlyContinue
}

function Retire-GatewayLegacyArtifacts {
  param([switch]$RetireOrphansWithoutService)
  $service = Get-ServiceDetail
  $serviceStarted = [bool]($service -and [bool]$service.started)
  if (-not $serviceStarted -and -not $RetireOrphansWithoutService) {
    return $false
  }
  Disable-GatewayTask
  Stop-BackvoiceGatewayVisibleWindow
  $lockPayload = Read-JsonFile $guardianLockPath
  $guardianPid = if ($lockPayload -and $lockPayload.pid) { [int]$lockPayload.pid } else { 0 }
  if ($guardianPid -gt 0) {
    try { Stop-Process -Id $guardianPid -Force -ErrorAction SilentlyContinue } catch {}
  }
  Stop-OrphanedBackvoiceGatewayOwners
  return $true
}

function Build-State {
  $inventoryGate = Get-InventoryLaneGate
  $task = Get-ScheduledTaskDetail
  $service = Get-ServiceDetail
  $gateway = Get-GatewayHealthSnapshot
  $guardianState = Read-JsonFile $guardianStatePath
  $probeState = Read-JsonFile $probeStatePath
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
  $lockPayload = Read-JsonFile $guardianLockPath
  $guardianPid = if ($lockPayload -and $lockPayload.pid) { [int]$lockPayload.pid } else { 0 }
  $guardianRunning = $guardianPid -gt 0 -and $null -ne (Get-Process -Id $guardianPid -ErrorAction SilentlyContinue)
  $guardianLockStale = $guardianPid -gt 0 -and -not $guardianRunning
  $warnings = New-Object System.Collections.Generic.List[string]
  if ($serviceExists -and -not $servicePathMatches) { $warnings.Add('backvoice_gateway_service_path_mismatch') | Out-Null }
  if ($serviceExists -and -not (Test-Path -LiteralPath $winswConfigPath)) { $warnings.Add('backvoice_gateway_service_config_missing') | Out-Null }
  if ($serviceExists -and -not (Test-Path -LiteralPath $winswExePath)) { $warnings.Add('backvoice_gateway_service_executable_missing') | Out-Null }
  if ($serviceExists -and $taskExists -and $taskEnabled) { $warnings.Add('backvoice_gateway_scheduled_task_still_enabled') | Out-Null }
  if ($serviceExists -and -not [string]::IsNullOrWhiteSpace([string]$service.startName) -and $expectedStartNames -notcontains ([string]$service.startName).ToLower()) {
    $warnings.Add('backvoice_gateway_service_user_mismatch') | Out-Null
  }
  if ($serviceExists -and $guardianRunning) { $warnings.Add('backvoice_gateway_guardian_still_running') | Out-Null }
  if (-not $serviceExists -and -not $taskExists) { $warnings.Add('backvoice_gateway_service_not_installed') | Out-Null }
  $summary = if ($manager -eq 'winsw_service') {
    if ($service.started) { "Backvoice gateway service is installed under WinSW and running." } else { "Backvoice gateway service is installed under WinSW but not running." }
  } elseif ($manager -eq 'scheduled_task_guardian') {
    "Backvoice gateway is still supervised by the scheduled-task guardian."
  } else {
    "Backvoice gateway has no installed service supervisor."
  }
  if ($warnings.Count -gt 0) {
    $summary = "{0} Active service warnings: {1}." -f $summary.TrimEnd('.'), (($warnings | Select-Object -First 3) -join ', ')
  }
  $guardianSummary = if ($guardianRunning) {
    "Backvoice gateway guardian is running."
  } elseif ($manager -eq 'winsw_service') {
    "Backvoice gateway guardian is retired under WinSW supervision."
  } elseif ($guardianLockStale) {
    "Backvoice gateway guardian lock is stale."
  } else {
    "Backvoice gateway guardian is not currently visible."
  }
  return [ordered]@{
    kind = "me_anna_backvoice_gateway_service_state_v1"
    available = [bool]($serviceExists -or $taskExists -or (Test-Path -LiteralPath $winswExePath) -or (Test-Path -LiteralPath $winswConfigPath) -or (Test-Path -LiteralPath $guardianLockPath))
    manager = $manager
    serviceName = $ServiceName
    serviceExists = [bool]$serviceExists
    serviceState = if ($serviceExists) { [string]$service.state } else { "" }
    serviceStarted = if ($serviceExists) { [bool]$service.started } else { $false }
    serviceStartMode = if ($serviceExists) { [string]$service.startMode } else { "" }
    servicePath = $servicePath
    serviceUser = if ($serviceExists) { [string]$service.startName } else { "" }
    winswExePath = $winswExePath
    winswExeExists = [bool](Test-Path -LiteralPath $winswExePath)
    winswConfigPath = $winswConfigPath
    winswConfigExists = [bool](Test-Path -LiteralPath $winswConfigPath)
    winswLogDir = $winswLogDir
    scheduledTaskName = Gateway-TaskName
    scheduledTaskExists = [bool]$taskExists
    scheduledTaskEnabled = [bool]$taskEnabled
    scheduledTaskState = if ($taskExists) { [string]$task.taskState } else { "" }
    currentUserName = [string]$env:USERNAME
    currentUserProfile = Current-UserProfile
    gatewayCmdPath = Gateway-CmdPath
    gatewayCmdExists = [bool](Test-Path -LiteralPath (Gateway-CmdPath))
    inventoryLaneId = [string]$inventoryGate.laneId
    inventoryStatus = [string]$inventoryGate.inventoryStatus
    inventoryCutoverAllowed = [bool]$inventoryGate.cutoverAllowed
    inventoryReplaceAllowed = [bool]$inventoryGate.replaceAllowed
    inventoryBlockingGaps = @($inventoryGate.blockingGaps)
    inventoryStatePath = [string]$inventoryGate.statePath
    guardianLockState = [ordered]@{
      path = "brain\\_state\\lifecycle\\backvoice-gateway-guardian.lock"
      lockPid = $guardianPid
      active = [bool]$guardianRunning
      stale = [bool]$guardianLockStale
      acquiredAt = if ($lockPayload -and $lockPayload.acquiredAt) { [string]$lockPayload.acquiredAt } else { "" }
    }
    guardianRunning = [bool]$guardianRunning
    guardianSummary = $guardianSummary
    gatewayReady = [bool]$gateway.ready
    gatewaySummary = if ($gateway -and $gateway.summary) { [string]$gateway.summary } else { "" }
    probeSummary = if ($probeState -and $probeState.summary) { [string]$probeState.summary } else { "" }
    compliant = if ($manager -eq 'winsw_service') { [bool]($serviceExists -and $servicePathMatches -and (Test-Path -LiteralPath $winswConfigPath) -and (Test-Path -LiteralPath $winswExePath) -and -not ($taskExists -and $taskEnabled) -and -not $guardianRunning -and [bool]$gateway.ready -and ($warnings.Count -eq 0)) } elseif ($manager -eq 'scheduled_task_guardian') { [bool]$taskExists } else { $false }
    warnings = @($warnings)
    summary = $summary
    statePath = "brain\\_state\\lifecycle\\backvoice-gateway-service-state.json"
    lastUpdatedAt = (Get-Date).ToUniversalTime().ToString("o")
  }
}

function Invoke-Install {
  if (-not (Test-IsAdmin)) {
    throw "Administrator privileges are required to install the WinSW service."
  }
  Assert-InventoryReady -AllowReplace:$Force
  $effectiveUser = Current-ServiceUser
  $effectivePassword = if (-not [string]::IsNullOrWhiteSpace($ServicePassword)) { $ServicePassword } else { [string]$env:ME_ANNA_BACKVOICE_GATEWAY_WINSW_PASSWORD }
  if ([string]::IsNullOrWhiteSpace($effectiveUser) -or [string]::IsNullOrWhiteSpace($effectivePassword)) {
    throw "Current-user WinSW install requires -ServicePassword or ME_ANNA_BACKVOICE_GATEWAY_WINSW_PASSWORD."
  }
  Get-GatewayLaunchContract | Out-Null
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
  Stop-GuardianManagedBackvoiceGateway
  Retire-GatewayLegacyArtifacts -RetireOrphansWithoutService | Out-Null
  if (-not (Wait-BackvoiceGatewayStopped -TimeoutSeconds 20)) {
    Invoke-Rollback | Out-Null
    throw "Guardian-managed backvoice gateway did not stop before WinSW start."
  }
    & $exe start
    if (-not (Wait-BackvoiceGatewayHealth -TimeoutSeconds 75)) {
      Invoke-Rollback | Out-Null
      throw "WinSW service started but backvoice gateway did not become healthy."
    }
    Retire-GatewayLegacyArtifacts | Out-Null
    Clear-BackvoiceGatewayGuardianResidue | Out-Null
    Render-WinSWConfig | Out-Null
  }

function Invoke-Rollback {
  $exe = $winswExePath
  if (Test-Path -LiteralPath $exe) {
    try { & $exe stop | Out-Null } catch {}
    try { & $exe uninstall | Out-Null } catch {}
  }
  Enable-GatewayTask
  Start-GatewayTask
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
    Retire-GatewayLegacyArtifacts -RetireOrphansWithoutService | Out-Null
    & $winswExePath start
    Retire-GatewayLegacyArtifacts | Out-Null
    Clear-BackvoiceGatewayGuardianResidue | Out-Null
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
    Retire-GatewayLegacyArtifacts -RetireOrphansWithoutService | Out-Null
    & $winswExePath restart
    Retire-GatewayLegacyArtifacts | Out-Null
    Clear-BackvoiceGatewayGuardianResidue | Out-Null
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
    Retire-GatewayLegacyArtifacts -RetireOrphansWithoutService | Out-Null
    Clear-BackvoiceGatewayGuardianResidue | Out-Null
    Write-State (Build-State) | ConvertTo-Json -Depth 8
    break
  }
  }
