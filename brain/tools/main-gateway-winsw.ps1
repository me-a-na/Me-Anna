param(
  [ValidateSet('status','install','start','stop','restart','uninstall','rollback','cleanup')]
  [string]$Action = 'status',
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$ServiceName = "MEAnnaMainGateway",
  [string]$ServiceUser = "",
  [string]$ServicePassword = "",
  [string]$WinSWVersion = "v2.12.0",
  [switch]$Force,
  [switch]$SkipVisibleWindow
)

$ErrorActionPreference = "Stop"

$workspace = [System.IO.Path]::GetFullPath($WorkspaceRoot)
$stateDir = Join-Path $workspace "brain\_state\lifecycle"
$serviceStatePath = Join-Path $stateDir "gateway-service-state.json"
$winswRoot = Join-Path $stateDir "winsw\main-gateway"
$winswExePath = Join-Path $winswRoot "$ServiceName.exe"
$winswConfigPath = Join-Path $winswRoot "$ServiceName.xml"
$winswLogDir = Join-Path $winswRoot "logs"
$templatePath = Join-Path $workspace "brain\config\windows_service_templates\me-anna-main-gateway-winsw.xml.template"
$guardianStatePath = Join-Path $stateDir "gateway-port-guardian-state.json"
$guardianLogPath = Join-Path $stateDir "gateway-port-guardian.log"
$visibleWindowScriptPath = Join-Path $workspace "brain\tools\main-gateway-visible-window.ps1"
$openclawCliPath = Join-Path $workspace "brain\tools\openclaw-fastlane-cli.ps1"
$inventoryLaneId = "main_gateway"
$gatewayTaskName = "OpenClaw Gateway (fastlane)"
$guardianTaskName = "OpenClaw Gateway Port Guardian (fastlane)"
$guardianScriptMarker = "gateway-port-guardian.ps1"
$gatewayCmdPath = Join-Path ([System.Environment]::GetFolderPath('UserProfile')) ".openclaw-fastlane\gateway.cmd"
if (-not [string]::IsNullOrWhiteSpace([string]$env:ME_ANNA_MAIN_GATEWAY_CMD_PATH)) {
  $gatewayCmdPath = [string]$env:ME_ANNA_MAIN_GATEWAY_CMD_PATH
}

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
  param([string]$TaskName)
  $task = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
  if ($null -eq $task) { return $null }
  $taskInfo = Get-ScheduledTaskInfo -TaskName $TaskName -ErrorAction SilentlyContinue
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

function Get-GatewayLaunchContract {
  if (-not (Test-Path -LiteralPath $gatewayCmdPath)) {
    throw ("Main gateway launcher missing: {0}" -f $gatewayCmdPath)
  }
  $envMap = [ordered]@{}
  $commandLine = ""
  foreach ($line in @(Get-Content -LiteralPath $gatewayCmdPath -Encoding UTF8)) {
    $trimmed = ([string]$line).Trim()
    if ([string]::IsNullOrWhiteSpace($trimmed)) { continue }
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
    throw ("Could not resolve main gateway command from launcher: {0}" -f $gatewayCmdPath)
  }
  $exePath = ""
  $argumentsText = ""
  if ($commandLine.StartsWith('"')) {
    $closingQuote = $commandLine.IndexOf('"', 1)
    if ($closingQuote -lt 2) {
      throw ("Malformed quoted command in launcher: {0}" -f $gatewayCmdPath)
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
    CommandPath = $gatewayCmdPath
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
  $launch = Get-GatewayLaunchContract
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
  $rendered = $rendered.Replace('{{GATEWAY_EXE}}', [System.Security.SecurityElement]::Escape([string]$launch.Executable))
  $rendered = $rendered.Replace('{{GATEWAY_ARGS}}', [System.Security.SecurityElement]::Escape([string]$launch.Arguments))
  $rendered = $rendered.Replace('{{WORKSPACE_ROOT}}', $workspace)
  $rendered = $rendered.Replace('{{LOG_DIR}}', $winswLogDir)
  $rendered = $rendered.Replace('{{USERPROFILE}}', $profile)
  $rendered = $rendered.Replace('{{HOMEDRIVE}}', (Resolve-Homedrive))
  $rendered = $rendered.Replace('{{HOMEPATH}}', (Resolve-Homepath))
  $rendered = $rendered.Replace('{{MAIN_RUNTIME_ROOT}}', (Join-Path $profile ".openclaw-fastlane"))
  $rendered = $rendered.Replace('{{GATEWAY_ENV_BLOCKS}}', (Build-EnvXmlBlocks -EnvironmentMap $launch.Environment))
  Set-Content -LiteralPath $winswConfigPath -Value $rendered -Encoding UTF8
  return $winswConfigPath
}

function Get-RunningGatewayProcesses {
  $gatewayCmd = $gatewayCmdPath.ToLower().Replace('/','\')
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      (($_.Name -eq 'node.exe') -and ([string]$_.CommandLine -like "*index.js gateway --port 18790*")) -or
      (($_.Name -eq 'cmd.exe') -and ([string]$_.CommandLine).ToLower().Replace('/','\').Contains($gatewayCmd))
    } |
    Sort-Object CreationDate
  return @($items)
}

function Get-GatewayGuardianProcesses {
  $workspaceNormalized = $workspace.ToLower().Replace('/','\')
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      (($_.Name -eq 'powershell.exe') -or ($_.Name -eq 'pwsh.exe')) -and
      ([string]$_.CommandLine).ToLower().Contains($guardianScriptMarker) -and
      ([string]$_.CommandLine).ToLower().Replace('/','\').Contains($workspaceNormalized)
    } |
    Sort-Object CreationDate
  return @($items)
}

function Get-MainGatewayHealthSnapshot {
  if (-not (Test-Path -LiteralPath $openclawCliPath)) {
    return [ordered]@{ ok = $false; reason = "openclaw_fastlane_cli_missing"; payload = @{} }
  }
  try {
    $raw = & "powershell.exe" -NoProfile -ExecutionPolicy Bypass -File $openclawCliPath gateway health --json
    $text = ($raw | Out-String).Trim()
    $parsed = if ([string]::IsNullOrWhiteSpace($text)) { $null } else { $text | ConvertFrom-Json }
    return [ordered]@{
      ok = [bool]($parsed -and $parsed.ok)
      reason = if ($parsed -and $parsed.reason) { [string]$parsed.reason } else { "" }
      payload = if ($parsed -is [System.Collections.IDictionary]) { $parsed } else { @{} }
    }
  }
  catch {
    return [ordered]@{ ok = $false; reason = $_.Exception.Message; payload = @{} }
  }
}

function Wait-MainGatewayHealth {
  param([int]$TimeoutSeconds = 60)
  $deadline = (Get-Date).ToUniversalTime().AddSeconds($TimeoutSeconds)
  do {
    $gateway = Get-MainGatewayHealthSnapshot
    $service = Get-ServiceDetail
    $processes = Get-RunningGatewayProcesses
    $nodeCount = @($processes | Where-Object { [string]$_.Name -eq 'node.exe' }).Count
    $launcherCount = @($processes | Where-Object { [string]$_.Name -eq 'cmd.exe' }).Count
    if ($service -and [bool]$service.started -and [bool]$gateway.ok -and $nodeCount -eq 1 -and $launcherCount -le 1) {
      return $true
    }
    Start-Sleep -Seconds 2
  } while ((Get-Date).ToUniversalTime() -lt $deadline)
  return $false
}

function Wait-MainGatewayStopped {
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

function Stop-GuardianManagedMainGateway {
  try { Stop-ScheduledTask -TaskName $gatewayTaskName -ErrorAction SilentlyContinue | Out-Null } catch {}
  try { Stop-ScheduledTask -TaskName $guardianTaskName -ErrorAction SilentlyContinue | Out-Null } catch {}
  foreach ($proc in @(Get-GatewayGuardianProcesses)) {
    try { Stop-Process -Id ([int]$proc.ProcessId) -Force -ErrorAction SilentlyContinue } catch {}
    try { & taskkill /PID ([int]$proc.ProcessId) /T /F | Out-Null } catch {}
  }
  foreach ($proc in @(Get-RunningGatewayProcesses)) {
    try { Stop-Process -Id ([int]$proc.ProcessId) -Force -ErrorAction SilentlyContinue } catch {}
  }
}

function Stop-GatewayGuardianProcessesHard {
  $deadline = (Get-Date).ToUniversalTime().AddSeconds(12)
  do {
    $guardianProcesses = @(Get-GatewayGuardianProcesses)
    if ($guardianProcesses.Count -le 0) {
      return $true
    }
    foreach ($proc in $guardianProcesses) {
      try { Stop-Process -Id ([int]$proc.ProcessId) -Force -ErrorAction SilentlyContinue } catch {}
      try { & taskkill /PID ([int]$proc.ProcessId) /T /F | Out-Null } catch {}
    }
    Start-Sleep -Milliseconds 400
  } while ((Get-Date).ToUniversalTime() -lt $deadline)
  return (@(Get-GatewayGuardianProcesses).Count -le 0)
}

function Clear-MainGatewayGuardianResidue {
  param([string]$Reason = "winsw_service_cutover")
  $service = Get-ServiceDetail
  $task = Get-ScheduledTaskDetail -TaskName $gatewayTaskName
  $guardianTask = Get-ScheduledTaskDetail -TaskName $guardianTaskName
  $guardianProcesses = @(Get-GatewayGuardianProcesses)
  if (-not ($service -and [bool]$service.started) -or [bool]($task -and $task.taskEnabled) -or [bool]($guardianTask -and $guardianTask.taskEnabled) -or $guardianProcesses.Count -gt 0) {
    return $false
  }
  $guardianState = Read-JsonFile $guardianStatePath
  $retired = [ordered]@{
    available = $true
    guardianPid = 0
    running = $false
    stale = $false
    startupMode = "winsw_service"
    startupCmdExists = [bool](Test-Path -LiteralPath ([Environment]::GetFolderPath("Startup")))
    scheduledTaskExists = [bool]($guardianTask -ne $null)
    scheduledTaskEnabled = $false
    retiredReason = $Reason
    canonicalPid = if ($guardianState -and $guardianState.canonicalPid) { [int]$guardianState.canonicalPid } else { 0 }
    summary = "Main gateway guardian is retired under WinSW supervision."
    statePath = "brain\\_state\\lifecycle\\gateway-port-guardian-state.json"
    lastUpdatedAt = (Get-Date).ToUniversalTime().ToString("o")
  }
  $retired | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $guardianStatePath -Encoding UTF8
  return $true
}

function Start-MainGatewayVisibleWindow {
  if ($SkipVisibleWindow) {
    return
  }
  if (-not (Test-Path -LiteralPath $visibleWindowScriptPath)) {
    return
  }
  try {
    & "powershell.exe" -NoProfile -ExecutionPolicy Bypass -File $visibleWindowScriptPath -WorkspaceRoot $workspace -Start | Out-Null
  }
  catch {
  }
}

function Disable-GatewayTask { Disable-ScheduledTask -TaskName $gatewayTaskName -ErrorAction SilentlyContinue | Out-Null }
function Enable-GatewayTask { Enable-ScheduledTask -TaskName $gatewayTaskName -ErrorAction SilentlyContinue | Out-Null }
function Start-GatewayTask { Start-ScheduledTask -TaskName $gatewayTaskName -ErrorAction SilentlyContinue }
function Disable-GuardianTask { Disable-ScheduledTask -TaskName $guardianTaskName -ErrorAction SilentlyContinue | Out-Null }
function Enable-GuardianTask { Enable-ScheduledTask -TaskName $guardianTaskName -ErrorAction SilentlyContinue | Out-Null }
function Start-GuardianTask { Start-ScheduledTask -TaskName $guardianTaskName -ErrorAction SilentlyContinue }

function Retire-MainGatewayLegacyArtifacts {
  $service = Get-ServiceDetail
  if (-not ($service -and [bool]$service.started)) {
    return $false
  }
  try { Stop-ScheduledTask -TaskName $gatewayTaskName -ErrorAction SilentlyContinue | Out-Null } catch {}
  try { Stop-ScheduledTask -TaskName $guardianTaskName -ErrorAction SilentlyContinue | Out-Null } catch {}
  Disable-GatewayTask
  Disable-GuardianTask
  Stop-GatewayGuardianProcessesHard | Out-Null
  return $true
}

function Build-State {
  $inventoryGate = Get-InventoryLaneGate
  $task = Get-ScheduledTaskDetail -TaskName $gatewayTaskName
  $guardianTask = Get-ScheduledTaskDetail -TaskName $guardianTaskName
  $service = Get-ServiceDetail
  $health = Get-MainGatewayHealthSnapshot
  $processes = @(Get-RunningGatewayProcesses)
  $guardianProcesses = @(Get-GatewayGuardianProcesses)
  $serviceExists = $null -ne $service
  $taskExists = $null -ne $task
  $taskEnabled = if ($taskExists) { [bool]$task.taskEnabled } else { $false }
  $guardianTaskExists = $null -ne $guardianTask
  $guardianTaskEnabled = if ($guardianTaskExists) { [bool]$guardianTask.taskEnabled } else { $false }
  $servicePath = if ($serviceExists) { [string]$service.pathName } else { "" }
  $servicePathMatches = $false
  if ($serviceExists) {
    $servicePathMatches = ($servicePath.ToLower().Replace('/','\')).Contains($winswExePath.ToLower().Replace('/','\'))
  }
  $manager = if ($serviceExists) { 'winsw_service' } elseif ($taskExists -or $guardianTaskExists) { 'scheduled_task_guardian' } else { 'manual' }
  $expectedIdentity = Split-ServiceIdentity -Identity (Current-ServiceUser)
  $expectedStartNames = @(
    ("{0}\{1}" -f $expectedIdentity.Domain, $expectedIdentity.User).ToLower(),
    (".\{0}" -f $expectedIdentity.User).ToLower()
  ) | Select-Object -Unique
  $launch = if (Test-Path -LiteralPath $winswConfigPath) {
    try { [xml](Get-Content -LiteralPath $winswConfigPath -Raw -Encoding UTF8) } catch { $null }
  } else { $null }
  $launchExecutable = if ($launch -and $launch.service.executable) { [string]$launch.service.executable } else { "" }
  $launchArguments = if ($launch -and $launch.service.arguments) { [string]$launch.service.arguments } else { "" }
  $serviceUsesCmdWrapper = ($launchExecutable.ToLower().EndsWith("cmd.exe") -or $launchArguments.ToLower().Contains("gateway.cmd"))
  $serviceDirectLaunchConfigured = ($launchExecutable.ToLower().EndsWith("node.exe") -and $launchArguments.ToLower().Contains("index.js") -and -not $serviceUsesCmdWrapper)
  $guardianRunning = $guardianProcesses.Count -gt 0
  $warnings = New-Object System.Collections.Generic.List[string]
  if ($serviceExists -and -not $servicePathMatches) { $warnings.Add('main_gateway_service_path_mismatch') | Out-Null }
  if ($serviceExists -and -not (Test-Path -LiteralPath $winswConfigPath)) { $warnings.Add('main_gateway_service_config_missing') | Out-Null }
  if ($serviceExists -and -not (Test-Path -LiteralPath $winswExePath)) { $warnings.Add('main_gateway_service_executable_missing') | Out-Null }
  if ($serviceExists -and -not $serviceDirectLaunchConfigured) { $warnings.Add('main_gateway_service_direct_launch_missing') | Out-Null }
  if ($serviceExists -and $taskEnabled) { $warnings.Add('main_gateway_scheduled_task_still_enabled') | Out-Null }
  if ($serviceExists -and $guardianTaskEnabled) { $warnings.Add('main_gateway_guardian_task_still_enabled') | Out-Null }
  if ($serviceExists -and -not [string]::IsNullOrWhiteSpace([string]$service.startName) -and $expectedStartNames -notcontains ([string]$service.startName).ToLower()) {
    $warnings.Add('main_gateway_service_user_mismatch') | Out-Null
  }
  if ($serviceExists -and $guardianRunning) { $warnings.Add('main_gateway_guardian_still_running') | Out-Null }
  $summary = if ($manager -eq 'winsw_service') {
    if ($service.started) { "Main gateway service is installed under WinSW and running." } else { "Main gateway service is installed under WinSW but not running." }
  } elseif ($manager -eq 'scheduled_task_guardian') {
    "Main gateway is still supervised by the scheduled-task guardian."
  } else {
    "Main gateway has no installed service supervisor."
  }
  if ($warnings.Count -gt 0) {
    $summary = "{0} Active service warnings: {1}." -f $summary.TrimEnd('.'), (($warnings | Select-Object -First 3) -join ', ')
  }
  $guardianSummary = if ($guardianRunning) {
    "Main gateway guardian is running."
  } elseif ($manager -eq 'winsw_service') {
    "Main gateway guardian is retired under WinSW supervision."
  } elseif ($guardianTaskExists -or (Test-Path -LiteralPath $guardianStatePath)) {
    "Main gateway guardian startup remains installed but no live watcher is visible."
  } else {
    "Main gateway guardian is not currently visible."
  }
  return [ordered]@{
    kind = "me_anna_gateway_service_state_v1"
    available = [bool]($serviceExists -or $taskExists -or $guardianTaskExists -or (Test-Path -LiteralPath $winswExePath) -or (Test-Path -LiteralPath $winswConfigPath) -or (Test-Path -LiteralPath $gatewayCmdPath))
    manager = $manager
    serviceName = $ServiceName
    serviceExists = [bool]$serviceExists
    serviceState = if ($serviceExists) { [string]$service.state } else { "" }
    serviceStarted = if ($serviceExists) { [bool]$service.started } else { $false }
    serviceStartMode = if ($serviceExists) { [string]$service.startMode } else { "" }
    servicePath = $servicePath
    serviceUser = if ($serviceExists) { [string]$service.startName } else { "" }
    serviceLaunchExecutable = $launchExecutable
    serviceLaunchArguments = $launchArguments
    serviceUsesCmdWrapper = [bool]$serviceUsesCmdWrapper
    serviceDirectLaunchConfigured = [bool]$serviceDirectLaunchConfigured
    winswExePath = $winswExePath
    winswExeExists = [bool](Test-Path -LiteralPath $winswExePath)
    winswConfigPath = $winswConfigPath
    winswConfigExists = [bool](Test-Path -LiteralPath $winswConfigPath)
    winswLogDir = $winswLogDir
    scheduledTaskName = $gatewayTaskName
    scheduledTaskExists = [bool]$taskExists
    scheduledTaskEnabled = [bool]$taskEnabled
    scheduledTaskState = if ($taskExists) { [string]$task.taskState } else { "" }
    guardianTaskName = $guardianTaskName
    guardianTaskExists = [bool]$guardianTaskExists
    guardianTaskEnabled = [bool]$guardianTaskEnabled
    guardianTaskState = if ($guardianTaskExists) { [string]$guardianTask.taskState } else { "" }
    currentUserName = [string]$env:USERNAME
    currentUserProfile = Current-UserProfile
    launcherPath = $gatewayCmdPath
    launcherExists = [bool](Test-Path -LiteralPath $gatewayCmdPath)
    gatewayHealthy = [bool]$health.ok
    gatewayHealthReason = [string]$health.reason
    gatewayPid = if ($processes.Count -gt 0) { [int]$processes[-1].ProcessId } else { 0 }
    gatewayProcessCount = @($processes | Where-Object { [string]$_.Name -eq 'node.exe' }).Count
    guardianRunning = [bool]$guardianRunning
    guardianSummary = $guardianSummary
    inventoryLaneId = [string]$inventoryGate.laneId
    inventoryStatus = [string]$inventoryGate.inventoryStatus
    inventoryCutoverAllowed = [bool]$inventoryGate.cutoverAllowed
    inventoryReplaceAllowed = [bool]$inventoryGate.replaceAllowed
    inventoryBlockingGaps = @($inventoryGate.blockingGaps)
    inventoryStatePath = [string]$inventoryGate.statePath
    compliant = if ($manager -eq 'winsw_service') { [bool]($serviceExists -and $servicePathMatches -and (Test-Path -LiteralPath $winswConfigPath) -and (Test-Path -LiteralPath $winswExePath) -and $serviceDirectLaunchConfigured -and -not $taskEnabled -and -not $guardianTaskEnabled -and -not $guardianRunning -and [bool]$health.ok -and ($warnings.Count -eq 0)) } elseif ($manager -eq 'scheduled_task_guardian') { [bool]$taskExists -and [bool]$health.ok } else { $false }
    warnings = @($warnings)
    summary = $summary
    statePath = "brain\\_state\\lifecycle\\gateway-service-state.json"
    lastUpdatedAt = (Get-Date).ToUniversalTime().ToString("o")
  }
}

function Invoke-Install {
  if (-not (Test-IsAdmin)) {
    throw "Administrator privileges are required to install the WinSW service."
  }
  Assert-InventoryReady -AllowReplace:$Force
  $effectiveUser = Current-ServiceUser
  $effectivePassword = if (-not [string]::IsNullOrWhiteSpace($ServicePassword)) { $ServicePassword } else { [string]$env:ME_ANNA_MAIN_GATEWAY_WINSW_PASSWORD }
  if ([string]::IsNullOrWhiteSpace($effectiveUser) -or [string]::IsNullOrWhiteSpace($effectivePassword)) {
    throw "Current-user WinSW install requires -ServicePassword or ME_ANNA_MAIN_GATEWAY_WINSW_PASSWORD."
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
  Stop-GuardianManagedMainGateway
  if (-not (Wait-MainGatewayStopped -TimeoutSeconds 20)) {
    Invoke-Rollback | Out-Null
    throw "Guardian-managed main gateway did not stop before WinSW start."
  }
    & $exe start
    if (-not (Wait-MainGatewayHealth -TimeoutSeconds 75)) {
      Invoke-Rollback | Out-Null
      throw "WinSW service started but main gateway did not become healthy."
    }
    Retire-MainGatewayLegacyArtifacts | Out-Null
    Clear-MainGatewayGuardianResidue | Out-Null
    Render-WinSWConfig | Out-Null
    Start-MainGatewayVisibleWindow
  }

function Invoke-Rollback {
  $exe = $winswExePath
  if (Test-Path -LiteralPath $exe) {
    try { & $exe stop | Out-Null } catch {}
    try { & $exe uninstall | Out-Null } catch {}
  }
  Enable-GatewayTask
  Enable-GuardianTask
  Start-GatewayTask
  Start-GuardianTask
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
    Stop-GuardianManagedMainGateway
    if (-not (Wait-MainGatewayStopped -TimeoutSeconds 20)) {
      throw "Legacy main gateway owners did not stop before WinSW service start."
    }
    & $winswExePath start
    if (-not (Wait-MainGatewayHealth -TimeoutSeconds 75)) {
      throw "WinSW service started but main gateway did not become healthy."
    }
    Retire-MainGatewayLegacyArtifacts | Out-Null
    Clear-MainGatewayGuardianResidue | Out-Null
    Start-MainGatewayVisibleWindow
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
    Stop-GuardianManagedMainGateway
    if (-not (Wait-MainGatewayStopped -TimeoutSeconds 20)) {
      throw "Legacy main gateway owners did not stop before WinSW service restart."
    }
    & $winswExePath restart
    if (-not (Wait-MainGatewayHealth -TimeoutSeconds 75)) {
      throw "WinSW service restarted but main gateway did not become healthy."
    }
    Retire-MainGatewayLegacyArtifacts | Out-Null
    Clear-MainGatewayGuardianResidue | Out-Null
    Start-MainGatewayVisibleWindow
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
      Retire-MainGatewayLegacyArtifacts | Out-Null
      Clear-MainGatewayGuardianResidue | Out-Null
      Write-State (Build-State) | ConvertTo-Json -Depth 8
      break
    }
  }
