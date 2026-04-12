param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [int]$PollMilliseconds = 5000,
  [string]$TaskName = "OpenClaw Backvoice Gateway (fastlane)",
  [switch]$InstallStartup,
  [switch]$RemoveStartup,
  [switch]$StartTaskNow,
  [switch]$Status,
  [switch]$Once
)

$ErrorActionPreference = "Stop"

$stateDir = Join-Path $WorkspaceRoot "brain\_state\lifecycle"
$statePath = Join-Path $stateDir "backvoice-gateway-state.json"
$guardianStatePath = Join-Path $stateDir "backvoice-gateway-guardian-state.json"
$guardianEventsPath = Join-Path $stateDir "backvoice-gateway-guardian-events.jsonl"
$guardianLockPath = Join-Path $stateDir "backvoice-gateway-guardian.lock"
$probeStatePath = Join-Path $stateDir "backvoice-gateway-probe-state.json"
$tokenPath = Join-Path $stateDir "backvoice-gateway-token.txt"
$policyPath = Join-Path $WorkspaceRoot "brain\config\me_anna_backvoice_worker_policy.json"
$gatewayScriptPath = Join-Path $WorkspaceRoot "brain\tools\backvoice_gateway.py"
$gatewayCmdPath = if (-not [string]::IsNullOrWhiteSpace([string]$env:ME_ANNA_BACKVOICE_GATEWAY_CMD_PATH)) {
  [string]$env:ME_ANNA_BACKVOICE_GATEWAY_CMD_PATH
} else {
  Join-Path $HOME ".openclaw-fastlane-backvoice\gateway.cmd"
}
$templatePath = Join-Path $WorkspaceRoot "brain\config\windows_task_templates\openclaw-backvoice-gateway-fastlane.task.xml"
$logPath = Join-Path $stateDir "backvoice-gateway-guardian.log"
$guardianCommonPath = Join-Path $PSScriptRoot "guardian_skeleton_common.ps1"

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
  $scriptPath = if ([string]::IsNullOrWhiteSpace($PSCommandPath)) { $MyInvocation.MyCommand.Path } else { $PSCommandPath }
  $escapedScriptPath = [regex]::Escape($scriptPath)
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
    path = "brain\\_state\\lifecycle\\backvoice-gateway-guardian.lock"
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
    [string]$LastDecision,
    [int]$CanonicalPid,
    [int]$CanonicalLauncherPid,
    $DuplicatePids
  )
  $event = [ordered]@{
    eventType = $EventType
    createdAt = (Get-Date).ToUniversalTime().ToString("o")
    guardianPid = $PID
    summary = $Summary
    lastDecision = $LastDecision
    canonicalPid = $CanonicalPid
    canonicalLauncherPid = $CanonicalLauncherPid
    duplicatePids = @($DuplicatePids)
    startupMode = Get-StartupMode
    lockState = Get-LockState
  }
  Add-Content -Path $guardianEventsPath -Value (($event | ConvertTo-Json -Depth 8 -Compress)) -Encoding UTF8
}

function Write-GuardianState {
  param(
    [bool]$GuardianRunning,
    [string]$LastDecision,
    [string]$Summary,
    $Health = $null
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
    lockState = $lockState
    startupMode = Get-StartupMode
    canonicalPid = if ($Health) { [int]($Health.canonicalPid) } else { 0 }
    canonicalLauncherPid = if ($Health) { [int]($Health.canonicalLauncherPid) } else { 0 }
    canonicalStartedAt = if ($Health) { [string]$Health.canonicalStartedAt } else { "" }
    canonicalSource = if ($Health) { [string]$Health.canonicalSource } else { "" }
    duplicatePids = if ($Health) { @($Health.duplicatePids) } else { @() }
    singletonState = if ($Health) { [string]$Health.singletonState } else { "" }
    lastSingletonDecision = $LastDecision
    lastSingletonDecisionAt = $nowIso
    summary = $Summary
    statePath = "brain\\_state\\lifecycle\\backvoice-gateway-guardian-state.json"
    eventsPath = "brain\\_state\\lifecycle\\backvoice-gateway-guardian-events.jsonl"
    lastUpdatedAt = $nowIso
  }
  Set-Content -LiteralPath $guardianStatePath -Value ($state | ConvertTo-Json -Depth 8) -Encoding UTF8
  $previousDecision = if ($previous -and $previous.PSObject.Properties.Name -contains "lastDecision") { [string]$previous.lastDecision } else { "" }
  $previousSummary = if ($previous -and $previous.PSObject.Properties.Name -contains "summary") { [string]$previous.summary } else { "" }
  if ($previousDecision -ne $LastDecision -or $previousSummary -ne $Summary) {
    Append-GuardianEvent -EventType "backvoice_gateway_guardian_state_changed" -Summary $Summary -LastDecision $LastDecision -CanonicalPid ([int]$state.canonicalPid) -CanonicalLauncherPid ([int]$state.canonicalLauncherPid) -DuplicatePids @($state.duplicatePids)
  }
  return $state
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

function Release-GuardianLock {
  param([string]$Token)
  Release-CanonicalGuardianLock -LockPath $guardianLockPath -Token $Token
}

function Write-ProbeState {
  param($Payload)
  $previous = Read-JsonFile -Path $probeStatePath
  $current = $Payload
  if ($null -eq $current -or -not ($current -is [System.Collections.IDictionary])) {
    $current = @{}
  }
  $state = [ordered]@{
    available = $true
    probePid = 0
    probeKind = "gateway_health"
    startedAt = ""
    deadlineAt = ""
    timedOut = $false
    lastExitCode = 0
    lastDurationMs = 0
    summary = ""
    lastSuccessfulProbeAt = if ($previous -and $previous.PSObject.Properties.Name -contains "lastSuccessfulProbeAt") { [string]$previous.lastSuccessfulProbeAt } else { "" }
    lastSuccessfulDurationMs = if ($previous -and $previous.PSObject.Properties.Name -contains "lastSuccessfulDurationMs") { [int]$previous.lastSuccessfulDurationMs } else { 0 }
    lastSuccessfulSummary = if ($previous -and $previous.PSObject.Properties.Name -contains "lastSuccessfulSummary") { [string]$previous.lastSuccessfulSummary } else { "" }
    statePath = "brain\\_state\\lifecycle\\backvoice-gateway-probe-state.json"
    lastUpdatedAt = (Get-Date).ToUniversalTime().ToString("o")
  }
  foreach ($key in $current.Keys) {
    $state[$key] = $current[$key]
  }
  $confirmedReady = $false
  if ($current -and $current.Keys -contains "confirmedReady") {
    $confirmedReady = [bool]$current["confirmedReady"]
  }
  $state.Remove("confirmedReady") | Out-Null
  if ($confirmedReady) {
    $state["lastSuccessfulProbeAt"] = [string]$state["lastUpdatedAt"]
    $state["lastSuccessfulDurationMs"] = [int]$state["lastDurationMs"]
    $state["lastSuccessfulSummary"] = [string]$state["summary"]
  }
  Set-Content -LiteralPath $probeStatePath -Value ($state | ConvertTo-Json -Depth 8) -Encoding UTF8
  return $state
}

function Get-GatewayConfig {
  $policy = Read-JsonFile -Path $policyPath
  $gateway = if ($policy -and $policy.PSObject.Properties.Name -contains "gateway") { $policy.gateway } else { $null }
  $auth = if ($gateway -and $gateway.PSObject.Properties.Name -contains "auth") { $gateway.auth } else { $null }
  $transport = if ($policy -and $policy.PSObject.Properties.Name -contains "transport") { $policy.transport } else { $null }
  return [ordered]@{
    host = if ($gateway -and $gateway.PSObject.Properties.Name -contains "host") { [string]$gateway.host } else { "127.0.0.1" }
    port = if ($gateway -and $gateway.PSObject.Properties.Name -contains "port") { [int]$gateway.port } else { 18789 }
    token = if ($auth -and $auth.PSObject.Properties.Name -contains "token") { [string]$auth.token } else { "" }
    clientProfile = if ($gateway -and $gateway.PSObject.Properties.Name -contains "clientProfile" -and -not [string]::IsNullOrWhiteSpace([string]$gateway.clientProfile)) { [string]$gateway.clientProfile } elseif ($transport -and $transport.PSObject.Properties.Name -contains "backvoiceProfile" -and -not [string]::IsNullOrWhiteSpace([string]$transport.backvoiceProfile)) { [string]$transport.backvoiceProfile } else { "fastlane-backvoice" }
  }
}

function Get-RunningGatewayNodes {
  $config = Get-GatewayConfig
  $port = [int]$config.port
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      ($_.Name -eq 'node.exe') -and ([string]$_.CommandLine -like "*index.js gateway --port $port*")
    } |
    Sort-Object CreationDate
  return @($items)
}

function Get-RunningGatewayLaunchers {
  $escapedGatewayCmdPath = [regex]::Escape($gatewayCmdPath)
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      ($_.Name -eq 'cmd.exe') -and ([string]$_.CommandLine -match $escapedGatewayCmdPath)
    } |
    Sort-Object CreationDate
  return @($items)
}

function Get-ProcessRowByPid {
  param([int]$ProcessId)
  if ($ProcessId -le 0) {
    return $null
  }
  return Get-CimInstance Win32_Process -Filter ("ProcessId=" + $ProcessId) -ErrorAction SilentlyContinue
}

function Get-GatewayListenerPid {
  param([int]$Port)
  try {
    $listen = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue |
      Where-Object {
        [int]$_.OwningProcess -gt 0 -and (
          $_.State -eq "Listen" -or
          ([int]($_.State.value__) -eq 2)
        )
      } |
      Select-Object -First 1
    if ($listen) {
      return [int]$listen.OwningProcess
    }
  }
  catch {
  }
  return 0
}

function Get-GatewayLauncherForProcess {
  param($ProcessRow)
  if ($null -eq $ProcessRow) {
    return $null
  }
  $escapedGatewayCmdPath = [regex]::Escape($gatewayCmdPath.ToLower())
  $visited = @{}
  $current = $ProcessRow
  while ($null -ne $current) {
    $currentPid = 0
    try { $currentPid = [int]$current.ProcessId } catch { $currentPid = 0 }
    if ($currentPid -le 0 -or $visited.ContainsKey($currentPid)) {
      break
    }
    $visited[$currentPid] = $true
    $name = ([string]$current.Name).ToLower()
    $cmd = ([string]$current.CommandLine).ToLower()
    if ($name -eq 'cmd.exe' -and $cmd -match $escapedGatewayCmdPath) {
      return $current
    }
    $parentPid = 0
    try { $parentPid = [int]$current.ParentProcessId } catch { $parentPid = 0 }
    if ($parentPid -le 0) {
      break
    }
    $current = Get-ProcessRowByPid -ProcessId $parentPid
  }
  return $null
}

function Get-ProcessStartedAtIso {
  param($Process)
  if ($null -eq $Process -or -not ($Process.PSObject.Properties.Name -contains "CreationDate")) {
    return ""
  }
  try {
    return ([System.Management.ManagementDateTimeConverter]::ToDateTime([string]$Process.CreationDate)).ToUniversalTime().ToString("o")
  }
  catch {
    return ""
  }
}

function New-GatewayInstance {
  param(
    $Launcher,
    $Node,
    [Parameter(Mandatory = $true)][string]$Source
  )
  $canonicalPid = if ($Node) { [int]$Node.ProcessId } elseif ($Launcher) { [int]$Launcher.ProcessId } else { 0 }
  $canonicalLauncherPid = if ($Launcher) { [int]$Launcher.ProcessId } else { 0 }
  $nodePid = if ($Node) { [int]$Node.ProcessId } else { 0 }
  $launcherPid = if ($Launcher) { [int]$Launcher.ProcessId } else { 0 }
  $memberPids = @()
  if ($nodePid -gt 0) {
    $memberPids += $nodePid
  }
  if ($launcherPid -gt 0 -and $launcherPid -ne $nodePid) {
    $memberPids += $launcherPid
  }
  return [pscustomobject][ordered]@{
    canonicalPid = $canonicalPid
    canonicalLauncherPid = $canonicalLauncherPid
    nodePid = $nodePid
    launcherPid = $launcherPid
    memberPids = @($memberPids)
    startedAt = if ($Node) { Get-ProcessStartedAtIso -Process $Node } elseif ($Launcher) { Get-ProcessStartedAtIso -Process $Launcher } else { "" }
    source = $Source
  }
}

function Get-GatewayInstances {
  $launchers = Get-RunningGatewayLaunchers
  $nodes = Get-RunningGatewayNodes
  $config = Get-GatewayConfig
  $launchersByPid = @{}
  foreach ($launcher in @($launchers)) {
    $launchersByPid[[int]$launcher.ProcessId] = $launcher
  }
  $usedLauncherPids = @{}
  $instances = @()
  foreach ($node in @($nodes)) {
    $parentPid = 0
    if ($node.PSObject.Properties.Name -contains "ParentProcessId") {
      try { $parentPid = [int]$node.ParentProcessId } catch { $parentPid = 0 }
    }
    $launcher = $null
    if ($parentPid -gt 0 -and $launchersByPid.ContainsKey($parentPid) -and -not $usedLauncherPids.ContainsKey($parentPid)) {
      $launcher = $launchersByPid[$parentPid]
      $usedLauncherPids[$parentPid] = $true
    }
    $instances += ,(New-GatewayInstance -Launcher $launcher -Node $node -Source $(if ($launcher) { "tree_node_child" } else { "node_only_fallback" }))
  }
  $listenerPid = Get-GatewayListenerPid -Port ([int]$config.port)
  if ($listenerPid -gt 0) {
    $alreadyRepresented = @(
      $instances |
        Where-Object {
          ([int]$_.canonicalPid -eq $listenerPid) -or
          ([int]$_.nodePid -eq $listenerPid) -or
          ([int]$_.launcherPid -eq $listenerPid)
        } |
        Select-Object -First 1
    )
    if (-not $alreadyRepresented) {
      $listenerProcess = Get-ProcessRowByPid -ProcessId $listenerPid
      $listenerLauncher = Get-GatewayLauncherForProcess -ProcessRow $listenerProcess
      if ($listenerLauncher) {
        $usedLauncherPids[[int]$listenerLauncher.ProcessId] = $true
      }
      $instances += ,(New-GatewayInstance -Launcher $listenerLauncher -Node $listenerProcess -Source "port_owner_chain")
    }
  }
  foreach ($launcher in @($launchers)) {
    $launcherPid = [int]$launcher.ProcessId
    if ($usedLauncherPids.ContainsKey($launcherPid)) {
      continue
    }
    $instances += ,(New-GatewayInstance -Launcher $launcher -Node $null -Source "launcher_only_fallback")
  }
  return @(
    $instances |
      Sort-Object @{ Expression = { [string]$_.startedAt } }, @{ Expression = { [int]$_.canonicalPid } }
  )
}

function Invoke-GatewayReadinessProbe {
  param(
    $Config,
    [string]$Token
  )
  if ([string]::IsNullOrWhiteSpace($Token)) {
    Write-ProbeState @{
      probePid = 0
      probeKind = "gateway_health"
      summary = "Backvoice gateway probe is unavailable without a token."
    } | Out-Null
    return @{ ok = $false; exitCode = 0; latencyMs = 0; stdout = ""; stderr = "missing_token"; response = $null; timedOut = $false; skipped = $true }
  }
  $existing = Read-JsonFile -Path $probeStatePath
  $existingPid = 0
  $existingDeadline = $null
  if ($existing -and $existing.PSObject.Properties.Name -contains "probePid") {
    try { $existingPid = [int]$existing.probePid } catch { $existingPid = 0 }
  }
  if ($existing -and $existing.PSObject.Properties.Name -contains "deadlineAt") {
    try { $existingDeadline = [DateTimeOffset]::Parse([string]$existing.deadlineAt) } catch { $existingDeadline = $null }
  }
  if ($existingPid -gt 0 -and (Get-ProcessAlive -ProcessId $existingPid) -and $existingDeadline -and $existingDeadline.ToUniversalTime() -gt [DateTimeOffset]::UtcNow) {
    Write-ProbeState @{
      probePid = $existingPid
      probeKind = "gateway_health"
      startedAt = if ($existing.PSObject.Properties.Name -contains "startedAt") { [string]$existing.startedAt } else { "" }
      deadlineAt = if ($existing.PSObject.Properties.Name -contains "deadlineAt") { [string]$existing.deadlineAt } else { "" }
      timedOut = $false
      lastExitCode = if ($existing.PSObject.Properties.Name -contains "lastExitCode") { [int]$existing.lastExitCode } else { 0 }
      lastDurationMs = if ($existing.PSObject.Properties.Name -contains "lastDurationMs") { [int]$existing.lastDurationMs } else { 0 }
      summary = "Backvoice gateway probe is already in flight."
    } | Out-Null
    return @{ ok = $false; exitCode = 0; latencyMs = 0; stdout = ""; stderr = "probe_in_flight"; response = $null; timedOut = $false; skipped = $true }
  }
  $openclawCmd = Join-Path $env:APPDATA 'npm\openclaw.cmd'
  if (-not (Test-Path -LiteralPath $openclawCmd)) { $openclawCmd = 'openclaw.cmd' }
  $stdoutPath = [System.IO.Path]::GetTempFileName()
  $stderrPath = [System.IO.Path]::GetTempFileName()
  $startedAt = [DateTimeOffset]::UtcNow
  $deadlineAt = $startedAt.AddSeconds(20)
  $clientProfile = [string]$Config.clientProfile
  if ([string]::IsNullOrWhiteSpace($clientProfile)) {
    $clientProfile = "fastlane-backvoice"
  }
  $proc = Start-Process -FilePath $openclawCmd -ArgumentList @('--profile',$clientProfile,'gateway','health','--url',("ws://{0}:{1}" -f $Config.host, $Config.port),'--token',$Token,'--json') -PassThru -WindowStyle Hidden -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath
  Write-ProbeState @{
    probePid = $proc.Id
    probeKind = "gateway_health"
    startedAt = $startedAt.ToString("o")
    deadlineAt = $deadlineAt.ToString("o")
    timedOut = $false
    lastExitCode = 0
    lastDurationMs = 0
    summary = "Backvoice gateway probe is running."
  } | Out-Null
  $timedOut = $false
  try {
    Wait-Process -Id $proc.Id -Timeout 20 -ErrorAction Stop
  }
  catch {
    $timedOut = $true
  }
  if ($timedOut) {
    try {
      Start-Process -FilePath "taskkill.exe" -ArgumentList @("/PID", [string]$proc.Id, "/T", "/F") -WindowStyle Hidden -Wait | Out-Null
    }
    catch {
    }
  }
  $stdout = ""
  $stderr = ""
  try { if (Test-Path -LiteralPath $stdoutPath) { $stdout = [string](Get-Content -LiteralPath $stdoutPath -Raw -Encoding UTF8) } } catch {}
  try { if (Test-Path -LiteralPath $stderrPath) { $stderr = [string](Get-Content -LiteralPath $stderrPath -Raw -Encoding UTF8) } } catch {}
  try { Remove-Item -LiteralPath $stdoutPath -Force -ErrorAction SilentlyContinue } catch {}
  try { Remove-Item -LiteralPath $stderrPath -Force -ErrorAction SilentlyContinue } catch {}
  $latencyMs = [int]([Math]::Round(([DateTimeOffset]::UtcNow - $startedAt).TotalMilliseconds))
  $exitCode = if ($timedOut) { -1 } else { try { [int]$proc.ExitCode } catch { 0 } }
  $response = $null
  if (-not $timedOut -and -not [string]::IsNullOrWhiteSpace($stdout)) {
    try { $response = $stdout | ConvertFrom-Json } catch { $response = $null }
  }
  Write-ProbeState @{
    probePid = 0
    probeKind = "gateway_health"
    startedAt = $startedAt.ToString("o")
    deadlineAt = $deadlineAt.ToString("o")
    timedOut = $timedOut
    lastExitCode = $exitCode
    lastDurationMs = $latencyMs
    confirmedReady = (-not $timedOut) -and ($response -ne $null)
    summary = if ($timedOut) { "Backvoice gateway probe timed out and was reaped." } elseif ($response) { "Backvoice gateway probe confirmed readiness." } else { "Backvoice gateway probe did not confirm readiness." }
  } | Out-Null
  return @{ ok = (-not $timedOut) -and ($response -ne $null); exitCode = $exitCode; latencyMs = $latencyMs; stdout = $stdout; stderr = $stderr; response = $response; timedOut = $timedOut; skipped = $false }
}

function Test-GatewayHealthy {
  $state = Read-JsonFile -Path $statePath
  $token = ""
  if (Test-Path -LiteralPath $tokenPath) {
    $token = [string](Get-Content -LiteralPath $tokenPath -Raw -Encoding UTF8).Trim()
  }
  $config = Get-GatewayConfig
  if ([string]::IsNullOrWhiteSpace($token)) {
    $token = [string]$config.token
  }
  $tokenAvailable = -not [string]::IsNullOrWhiteSpace($token)
  $gatewayPid = 0
  if ($state -and $state.PSObject.Properties.Name -contains "pid") {
    try { $gatewayPid = [int]$state.pid } catch { $gatewayPid = 0 }
  }
  $running = $false
  if ($gatewayPid -gt 0) {
    $running = $null -ne (Get-Process -Id $gatewayPid -ErrorAction SilentlyContinue)
  }
  $gatewayInstances = @(Get-GatewayInstances)
  if (-not $running -and $gatewayInstances.Count -gt 0) {
    $running = $true
    $gatewayPid = [int]$gatewayInstances[0].canonicalPid
  }
  $canonicalInstance = $null
  if ($gatewayInstances.Count -gt 0) {
    if ($gatewayPid -gt 0) {
      $canonicalInstance = @(
        $gatewayInstances |
          Where-Object {
            ([int]$_.canonicalPid -eq $gatewayPid) -or
            ([int]$_.canonicalLauncherPid -eq $gatewayPid)
          } |
          Select-Object -First 1
      )
      if ($canonicalInstance.Count -gt 0) {
        $canonicalInstance = $canonicalInstance[0]
      }
      else {
        $canonicalInstance = $null
      }
    }
    if ($null -eq $canonicalInstance) {
      $canonicalInstance = $gatewayInstances[0]
      $gatewayPid = [int]$canonicalInstance.canonicalPid
      $running = $true
    }
  }
  $canonicalPid = if ($canonicalInstance) { [int]$canonicalInstance.canonicalPid } else { $gatewayPid }
  $canonicalLauncherPid = if ($canonicalInstance) { [int]$canonicalInstance.canonicalLauncherPid } else { 0 }
  $canonicalStartedAt = if ($canonicalInstance) { [string]$canonicalInstance.startedAt } else { "" }
  $canonicalSource = if ($canonicalInstance) { [string]$canonicalInstance.source } elseif ($running) { "state_pid_fallback" } else { "" }
  $duplicateInstances = @(
    @($gatewayInstances) |
      Where-Object { [int]$_.canonicalPid -ne $canonicalPid } |
      ForEach-Object { $_ }
  )
  $duplicateInstancePids = @(
    $duplicateInstances |
      ForEach-Object { [int]$_.canonicalPid }
  )
  $ready = $false
  $probeStateSnapshot = $null
  $probeInFlight = $false
  $probeTimedOut = $false
  $probeMissingToken = $false
  if ($running -and $tokenAvailable) {
    $probe = Invoke-GatewayReadinessProbe -Config $config -Token $token
    $ready = [bool]($probe.ok)
    $probeStateSnapshot = Read-JsonFile -Path $probeStatePath
    $probeInFlight = [bool]($probe.skipped -and [string]$probe.stderr -eq "probe_in_flight")
    $probeTimedOut = [bool]$probe.timedOut
    $probeMissingToken = [bool]($probe.skipped -and [string]$probe.stderr -eq "missing_token")
  }
  if (-not $ready -and $running -and $state -and $tokenAvailable -and -not $probeMissingToken) {
    $stateReady = $false
    if ($state.PSObject.Properties.Name -contains "ready") {
      $stateReady = [bool]$state.ready
    }
    $heartbeatAt = if ($state.PSObject.Properties.Name -contains "heartbeatAt") { [string]$state.heartbeatAt } else { "" }
    $heartbeatFresh = $false
    if (-not [string]::IsNullOrWhiteSpace($heartbeatAt)) {
      try {
        $heartbeatFresh = (([DateTimeOffset]::UtcNow - [DateTimeOffset]::Parse($heartbeatAt).ToUniversalTime()).TotalSeconds -le 180)
      }
      catch {
        $heartbeatFresh = $false
      }
    }
    $lastSuccessfulProbeAt = if ($probeStateSnapshot -and $probeStateSnapshot.PSObject.Properties.Name -contains "lastSuccessfulProbeAt") { [string]$probeStateSnapshot.lastSuccessfulProbeAt } else { "" }
    $lastSuccessfulProbeFresh = $false
    if (-not [string]::IsNullOrWhiteSpace($lastSuccessfulProbeAt)) {
      try {
        $lastSuccessfulProbeFresh = (([DateTimeOffset]::UtcNow - [DateTimeOffset]::Parse($lastSuccessfulProbeAt).ToUniversalTime()).TotalSeconds -le 180)
      }
      catch {
        $lastSuccessfulProbeFresh = $false
      }
    }
    if ($probeInFlight -and $stateReady -and $lastSuccessfulProbeFresh) {
      $ready = $true
    }
    elseif (-not $probeTimedOut -and $stateReady -and $heartbeatFresh) {
      $ready = $true
    }
  }
  return [ordered]@{
    available = ($null -ne $state)
    running = $running
    ready = $ready
    pid = $canonicalPid
    port = [int]$config.port
    state = $state
    runningGatewayCount = if ($gatewayInstances.Count -gt 0) { $gatewayInstances.Count } elseif ($running) { 1 } else { 0 }
    canonicalPid = $canonicalPid
    canonicalLauncherPid = $canonicalLauncherPid
    canonicalStartedAt = $canonicalStartedAt
    canonicalSource = $canonicalSource
    duplicatePids = @($duplicateInstancePids)
    duplicateInstances = @($duplicateInstances)
    singletonState = if ($gatewayInstances.Count -gt 1) { "duplicate_detected" } elseif ($running) { "healthy" } else { "not_running" }
  }
}

function Stop-ExtraGatewayProcesses {
  param(
    [Parameter(Mandatory = $true)][int]$CanonicalPid,
    [Parameter(Mandatory = $true)]$DuplicateInstances
  )
  $stopped = @()
  foreach ($instance in @($DuplicateInstances)) {
    $targetCanonicalPid = if ($instance -and $instance.PSObject.Properties.Name -contains "canonicalPid") { [int]$instance.canonicalPid } else { 0 }
    $stopPids = if ($instance -and $instance.PSObject.Properties.Name -contains "memberPids") { @($instance.memberPids) } else { @($targetCanonicalPid) }
    foreach ($processPid in @($stopPids)) {
      $targetPid = [int]$processPid
      if ($targetPid -le 0 -or $targetPid -eq $CanonicalPid) {
        continue
      }
      try {
        Stop-Process -Id $targetPid -Force -ErrorAction Stop
        $stopped += $targetPid
        Write-Log -Level "WARN" -Message ("Stopped duplicate backvoice gateway process pid {0} (duplicate canonical pid={1}; canonical pid={2})" -f $targetPid, $targetCanonicalPid, $CanonicalPid)
      }
      catch {
        Write-Log -Level "WARN" -Message ("Failed to stop duplicate backvoice gateway process pid {0}: {1}" -f $targetPid, $_.Exception.Message)
      }
    }
  }
  return @($stopped)
}

function Start-GatewayProcess {
  $existingInstances = @(Get-GatewayInstances)
  if ($existingInstances.Count -gt 0) {
    $existingPid = [int]$existingInstances[0].canonicalPid
    Write-Log -Message ("Backvoice gateway already running as pid {0}; skipping duplicate start." -f $existingPid)
    return $existingPid
  }
  if (Test-Path -LiteralPath $gatewayCmdPath) {
    $proc = Start-Process -FilePath "cmd.exe" -ArgumentList @("/k", ('"{0}"' -f $gatewayCmdPath)) -PassThru
    Write-Log -Message ("Started visible backvoice gateway pid {0} via gateway.cmd" -f $proc.Id)
    return $proc.Id
  }
  if (-not (Test-Path -LiteralPath $gatewayScriptPath)) {
    throw "Backvoice gateway launcher missing: $gatewayCmdPath and script missing: $gatewayScriptPath"
  }
  $config = Get-GatewayConfig
  $python = (Get-Command python.exe -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  if ([string]::IsNullOrWhiteSpace($python)) {
    $python = (Get-Command python -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  }
  if ([string]::IsNullOrWhiteSpace($python)) {
    throw "python was not found on PATH"
  }
  $argLine = ('"{0}" --workspace "{1}" --host {2} --port {3}' -f $gatewayScriptPath, $WorkspaceRoot, [string]$config.host, [string]$config.port)
  $proc = Start-Process -FilePath $python -ArgumentList $argLine -PassThru
  Write-Log -Message ("Started visible backvoice gateway pid {0} via python fallback" -f $proc.Id)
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
  $health = Test-GatewayHealthy
  $decision = "gateway_healthy_no_restart"
  if ([int]($health.runningGatewayCount) -gt 1 -and @($health.duplicatePids).Count -gt 0 -and [int]($health.canonicalPid) -gt 0) {
    $stoppedPids = Stop-ExtraGatewayProcesses -CanonicalPid ([int]$health.canonicalPid) -DuplicateInstances @($health.duplicateInstances)
    Start-Sleep -Milliseconds 500
    $health = Test-GatewayHealthy
    if (@($stoppedPids).Count -gt 0 -and @($health.duplicatePids).Count -eq 0) {
      $decision = "duplicate_gateways_evicted"
    }
    elseif (@($health.duplicatePids).Count -gt 0) {
      $decision = "duplicate_gateways_unresolved"
    }
  }
  if (-not $health.running) {
    Start-GatewayProcess | Out-Null
    Start-Sleep -Milliseconds 1500
    $health = Test-GatewayHealthy
    $decision = "spawned_gateway"
  }
  elseif (-not $health.ready) {
    Write-Log -Level "WARN" -Message ("Backvoice gateway is running but not ready; suppressing relaunch to avoid duplicate visible windows.")
    $decision = "waiting_for_gateway_readiness"
  }
  $summary = if ($health.ready) {
    "Backvoice gateway guardian is running and gateway is ready."
  }
  elseif ($health.running) {
    "Backvoice gateway guardian is running and waiting for gateway readiness."
  }
  else {
    "Backvoice gateway guardian is attempting gateway recovery."
  }
  Write-GuardianState -GuardianRunning:$true -LastDecision $decision -Summary $summary -Health $health | Out-Null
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
  $health = Test-GatewayHealthy
  Write-GuardianState -GuardianRunning:$true -LastDecision "status_only" -Summary "Backvoice gateway guardian status snapshot." -Health $health | Out-Null
  Write-Output (@{
    status = "PASS"
    taskName = $TaskName
    health = $health
    statePath = $statePath
  } | ConvertTo-Json -Depth 8)
  exit 0
}

if ($Once) {
  $lockHandle = Acquire-GuardianLock
  if (-not [bool]$lockHandle.acquired) {
    Write-Output (@{
      status = "PASS"
      taskName = $TaskName
      skipped = $true
      reason = [string]$lockHandle.reason
      health = Test-GatewayHealthy
      statePath = $statePath
    } | ConvertTo-Json -Depth 8)
    exit 0
  }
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
    Release-GuardianLock -Token ([string]$lockHandle.token)
  }
}

 $lockHandle = Acquire-GuardianLock
 if (-not [bool]$lockHandle.acquired) {
  Write-Log -Message "Backvoice gateway guardian singleton already active; exiting duplicate launch." -Level "WARN"
  exit 0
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
  Write-GuardianState -GuardianRunning:$false -LastDecision "guardian_stopped" -Summary "Backvoice gateway guardian is not currently running." -Health (Test-GatewayHealthy) | Out-Null
  Release-GuardianLock -Token ([string]$lockHandle.token)
}
