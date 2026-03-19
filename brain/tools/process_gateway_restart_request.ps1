param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$Profile = "fastlane",
  [int]$HealthTimeoutSeconds = 120,
  [int]$PollMilliseconds = 750,
  [int]$OwnerGraceMilliseconds = 350,
  [int]$PortFreeTimeoutMilliseconds = 2000,
  [switch]$Watch
)

$ErrorActionPreference = "Stop"
if ($PSVersionTable.PSVersion.Major -ge 7) {
  $PSNativeCommandUseErrorActionPreference = $false
}

$lifecycleDir = Join-Path $WorkspaceRoot "brain\_state\lifecycle"
$requestPath = Join-Path $lifecycleDir "gateway-restart-request.json"
$inProgressPath = Join-Path $lifecycleDir "gateway-restart-in-progress.json"
$completedPath = Join-Path $lifecycleDir "gateway-restart-completed.json"
$failedPath = Join-Path $lifecycleDir "gateway-restart-failed.json"
$eventsPath = Join-Path $lifecycleDir "gateway-lifecycle-events.jsonl"
$fastlaneCliScriptPath = Join-Path $PSScriptRoot "openclaw-fastlane-cli.ps1"
$gatewayHealthCommonPath = Join-Path $PSScriptRoot "gateway-health-common.ps1"

New-Item -ItemType Directory -Path $lifecycleDir -Force | Out-Null

if (-not (Test-Path -LiteralPath $gatewayHealthCommonPath)) {
  throw "Gateway health helper missing: $gatewayHealthCommonPath"
}
. $gatewayHealthCommonPath

function Assert-FastlaneProfileName {
  param([Parameter(Mandatory = $true)][string]$ProfileName)

  if ($ProfileName -ne "fastlane") {
    throw "process_gateway_restart_request.ps1 is fastlane-only for ME-ANNA runtime; profile '$ProfileName' is not supported in this path."
  }
}

function Get-FastlaneCliScriptPath {
  if (-not (Test-Path -LiteralPath $fastlaneCliScriptPath)) {
    throw "Fastlane CLI wrapper missing: $fastlaneCliScriptPath"
  }

  return $fastlaneCliScriptPath
}

function Get-FastlaneGatewayLauncherPath {
  param([Parameter(Mandatory = $true)][string]$ProfileName)

  Assert-FastlaneProfileName -ProfileName $ProfileName
  $launcherPath = Join-Path $env:USERPROFILE ".openclaw-fastlane\gateway.cmd"
  if (-not (Test-Path -LiteralPath $launcherPath)) {
    throw "Fastlane gateway launcher missing: $launcherPath"
  }

  return $launcherPath
}

function Get-FastlaneCliProcessArgumentList {
  param([Parameter(Mandatory = $true)][string[]]$OpenClawArguments)

  return @(
    "-NoProfile",
    "-ExecutionPolicy", "Bypass",
    "-File", ('"{0}"' -f (Get-FastlaneCliScriptPath))
  ) + $OpenClawArguments
}

function Invoke-FastlaneCli {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][string[]]$OpenClawArguments
  )

  Assert-FastlaneProfileName -ProfileName $ProfileName

  $stdoutPath = [System.IO.Path]::GetTempFileName()
  $stderrPath = [System.IO.Path]::GetTempFileName()
  try {
    $proc = Start-Process -FilePath "powershell.exe" `
      -ArgumentList (Get-FastlaneCliProcessArgumentList -OpenClawArguments $OpenClawArguments) `
      -PassThru `
      -Wait `
      -WindowStyle Hidden `
      -RedirectStandardOutput $stdoutPath `
      -RedirectStandardError $stderrPath

    $stdout = if (Test-Path $stdoutPath) { Get-Content -Path $stdoutPath -Raw -ErrorAction SilentlyContinue } else { "" }
    $stderr = if (Test-Path $stderrPath) { Get-Content -Path $stderrPath -Raw -ErrorAction SilentlyContinue } else { "" }
    $raw = (@($stdout, $stderr) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }) -join [Environment]::NewLine
    $exitCode = [int]$proc.ExitCode
  }
  finally {
    Remove-Item -Path $stdoutPath -Force -ErrorAction SilentlyContinue
    Remove-Item -Path $stderrPath -Force -ErrorAction SilentlyContinue
  }

  return [ordered]@{
    raw = $raw
    exitCode = $exitCode
  }
}

function Start-FastlaneCliProcess {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][string[]]$OpenClawArguments
  )

  Assert-FastlaneProfileName -ProfileName $ProfileName

  return Start-Process -FilePath "powershell.exe" -ArgumentList (Get-FastlaneCliProcessArgumentList -OpenClawArguments $OpenClawArguments) -PassThru -WindowStyle Hidden
}

function Start-FastlaneGatewayLauncher {
  param([Parameter(Mandatory = $true)][string]$ProfileName)

  $launcherPath = Get-FastlaneGatewayLauncherPath -ProfileName $ProfileName
  return Start-Process -FilePath $launcherPath -WorkingDirectory (Split-Path -Path $launcherPath -Parent) -PassThru
}

function Write-JsonFile {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)]$Object
  )

  $json = $Object | ConvertTo-Json -Depth 12
  Set-Content -Path $Path -Value $json -Encoding UTF8
}

function Try-ParseJsonAny {
  param([Parameter(Mandatory = $true)][string]$RawText)

  try {
    return [ordered]@{ ok = $true; value = ($RawText | ConvertFrom-Json) }
  }
  catch {
    $trim = $RawText.Trim()
    $start = $trim.IndexOf("{")
    $end = $trim.LastIndexOf("}")
    if ($start -ge 0 -and $end -gt $start) {
      $slice = $trim.Substring($start, $end - $start + 1)
      try {
        return [ordered]@{ ok = $true; value = ($slice | ConvertFrom-Json) }
      }
      catch {
        return [ordered]@{ ok = $false; value = $null }
      }
    }

    return [ordered]@{ ok = $false; value = $null }
  }
}

function Append-JsonLine {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)]$Object
  )

  $json = $Object | ConvertTo-Json -Depth 12 -Compress
  Add-Content -Path $Path -Value $json -Encoding UTF8
}

function Read-JsonFile {
  param([Parameter(Mandatory = $true)][string]$Path)

  if (-not (Test-Path $Path)) {
    return $null
  }

  $raw = Get-Content -Path $Path -Raw -ErrorAction Stop
  if ([string]::IsNullOrWhiteSpace($raw)) {
    return $null
  }

  return $raw | ConvertFrom-Json
}

function Get-ArtifactRequestId {
  param([Parameter(Mandatory = $true)][string]$Path)

  try {
    $obj = Read-JsonFile -Path $Path
    if ($null -eq $obj) {
      return ""
    }
    return [string]$obj.requestId
  }
  catch {
    return ""
  }
}

function Remove-TerminalArtifactIfMatches {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][string]$RequestId
  )

  if ([string]::IsNullOrWhiteSpace($RequestId) -or -not (Test-Path -LiteralPath $Path)) {
    return
  }

  if ((Get-ArtifactRequestId -Path $Path) -eq $RequestId) {
    Remove-Item -Path $Path -Force -ErrorAction SilentlyContinue
  }
}

function Get-LegacyRestartWatchProcesses {
  param([int]$ExcludePid = 0)

  return @(
    Get-CimInstance Win32_Process |
      Where-Object {
        $cmd = [string]$_.CommandLine
        if ([string]::IsNullOrWhiteSpace($cmd)) {
          return $false
        }
        if ($ExcludePid -gt 0 -and [int]$_.ProcessId -eq $ExcludePid) {
          return $false
        }
        return ($cmd -match 'process_gateway_restart_request\.ps1' -and $cmd -match '(?:^|\s)-Watch(?:\s|$)')
      }
  )
}

function Stop-LegacyRestartWatchProcesses {
  param([int]$ExcludePid = 0)

  $stopped = @()
  foreach ($proc in @(Get-LegacyRestartWatchProcesses -ExcludePid $ExcludePid)) {
    try {
      & taskkill /PID ([int]$proc.ProcessId) /T /F | Out-Null
      $stopped += [int]$proc.ProcessId
    }
    catch {
      # best effort only
    }
  }

  return ($stopped | Sort-Object -Unique)
}

function Get-ControllerRestartContext {
  param([Parameter(Mandatory = $true)][string]$WorkspacePath)

  $controllerScriptPath = Join-Path $WorkspacePath "brain\tools\me_anna_ctl.py"
  if (-not (Test-Path -LiteralPath $controllerScriptPath)) {
    return [ordered]@{
      activeRoot = ""
      continuitySessionKey = ""
    }
  }

  try {
    $raw = & python $controllerScriptPath status 2>$null
    $rawText = ($raw | Out-String)
    if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace($rawText)) {
      return [ordered]@{
        activeRoot = ""
        continuitySessionKey = ""
      }
    }
    $status = $rawText | ConvertFrom-Json
    $packet = $null
    if ($status.latestContinuityPacket) {
      $packet = $status.latestContinuityPacket
    }
    elseif ($status.recovery -and $status.recovery.latestContinuityPacket) {
      $packet = $status.recovery.latestContinuityPacket
    }

    $verifiedSnapshot = if ($packet -and $packet.verifiedSnapshot) { $packet.verifiedSnapshot } else { $null }
    $activeRoot = ""
    if ($verifiedSnapshot -and $verifiedSnapshot.activeRoot -and $verifiedSnapshot.activeRoot.rootText) {
      $activeRoot = [string]$verifiedSnapshot.activeRoot.rootText
    }

    $continuitySessionKey = ""
    if ($status.continuitySessionKey) {
      $continuitySessionKey = [string]$status.continuitySessionKey
    }
    elseif ($status.recovery -and $status.recovery.continuitySessionKey) {
      $continuitySessionKey = [string]$status.recovery.continuitySessionKey
    }
    elseif ($packet -and $packet.continuitySessionKey) {
      $continuitySessionKey = [string]$packet.continuitySessionKey
    }
    elseif ($packet -and $packet.sessionKey) {
      $continuitySessionKey = [string]$packet.sessionKey
    }

    return [ordered]@{
      activeRoot = $activeRoot
      continuitySessionKey = $continuitySessionKey
    }
  }
  catch {
    return [ordered]@{
      activeRoot = ""
      continuitySessionKey = ""
    }
  }
}

function Write-LifecycleEvent {
  param(
    [Parameter(Mandatory = $true)][string]$EventType,
    [Parameter(Mandatory = $true)]$Request,
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber,
    $OldOwner = $null,
    $NewOwner = $null,
    [string]$HealthState = "",
    [string]$Result = "",
    [string]$Summary = "",
    [string]$Reason = ""
  )

  $oldPid = 0
  $oldStartedAt = ""
  if ($null -ne $OldOwner) {
    $oldPid = [int]($OldOwner.processId | ForEach-Object { $_ })
    $oldStartedAt = [string]$OldOwner.processStart
  }
  elseif ($request.PSObject.Properties.Name -contains "oldPid") {
    $oldPid = [int]$request.oldPid
    $oldStartedAt = [string]$request.oldStartedAt
  }

  $newPid = 0
  $newStartedAt = ""
  if ($null -ne $NewOwner) {
    $newPid = [int]($NewOwner.processId | ForEach-Object { $_ })
    $newStartedAt = [string]$NewOwner.processStart
  }

  $event = [ordered]@{
    eventType = $EventType
    createdAt = (Get-Date).ToString("o")
    requestId = if ($request.PSObject.Properties.Name -contains "requestId") { [string]$request.requestId } else { "" }
    triggerSource = if ($request.PSObject.Properties.Name -contains "requestedBy" -and -not [string]::IsNullOrWhiteSpace([string]$request.requestedBy)) {
      [string]$request.requestedBy
    } elseif ($request.PSObject.Properties.Name -contains "source") {
      [string]$request.source
    } else {
      "executor"
    }
    profile = $ProfileName
    port = $PortNumber
    oldPid = $oldPid
    oldStartedAt = $oldStartedAt
    newPid = $newPid
    newStartedAt = $newStartedAt
    healthState = $HealthState
    result = $Result
    summary = $Summary
    reason = $Reason
  }

  Append-JsonLine -Path $eventsPath -Object $event
}

function Test-GatewayHealthy {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber,
    [string]$BindMode = "loopback"
  )

  $probe = Invoke-CompositeGatewayHealthProbe `
    -ProfileName $ProfileName `
    -PortNumber $PortNumber `
    -BindMode $BindMode `
    -CliStatusInvoker {
      param($InnerProfile)
      Invoke-FastlaneCli -ProfileName $InnerProfile -OpenClawArguments @("status", "--json")
    }
  return [bool]$probe.healthy
}

function Wait-ForGatewayHealth {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber,
    [string]$BindMode = "loopback",
    [Parameter(Mandatory = $true)][int]$TimeoutSeconds,
    [Parameter(Mandatory = $true)][int]$PollMilliseconds
  )

  $result = Wait-ForCompositeGatewayHealth `
    -ProfileName $ProfileName `
    -PortNumber $PortNumber `
    -BindMode $BindMode `
    -TimeoutSeconds $TimeoutSeconds `
    -PollMilliseconds $PollMilliseconds `
    -CliStatusInvoker {
      param($InnerProfile)
      Invoke-FastlaneCli -ProfileName $InnerProfile -OpenClawArguments @("status", "--json")
    }

  return [bool]$result.healthy
}

function Wait-ForGatewayHealthGrace {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber,
    [string]$BindMode = "loopback",
    [Parameter(Mandatory = $true)][int]$PollMilliseconds
  )

  return (Wait-ForGatewayHealth -ProfileName $ProfileName -PortNumber $PortNumber -BindMode $BindMode -TimeoutSeconds 30 -PollMilliseconds $PollMilliseconds)
}

function Wait-ForPortToBeFree {
  param(
    [Parameter(Mandatory = $true)][int]$PortNumber,
    [Parameter(Mandatory = $true)][int]$TimeoutMilliseconds,
    [int]$PollMilliseconds = 100
  )

  $deadline = (Get-Date).AddMilliseconds($TimeoutMilliseconds)
  while ((Get-Date) -lt $deadline) {
    $owner = Get-GatewayPortOwnerSnapshot -PortNumber $PortNumber
    if (-not [bool]$owner.listening) {
      return [ordered]@{
        free = $true
        owner = $owner
      }
    }
    Start-Sleep -Milliseconds $PollMilliseconds
  }

  return [ordered]@{
    free = $false
    owner = Get-GatewayPortOwnerSnapshot -PortNumber $PortNumber
  }
}

function Wait-ForGatewayRecovery {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber,
    [Parameter(Mandatory = $true)]$BeforeOwner,
    [Parameter(Mandatory = $true)]$Request,
    [Parameter(Mandatory = $true)][int]$TimeoutSeconds,
    [Parameter(Mandatory = $true)][int]$PollMilliseconds
  )

  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  $latestOwner = Get-GatewayPortOwnerSnapshot -PortNumber $PortNumber
  $latestProbe = Invoke-CompositeGatewayHealthProbe `
    -ProfileName $ProfileName `
    -PortNumber $PortNumber `
    -BindMode $reqBind `
    -CliStatusInvoker {
      param($InnerProfile)
      Invoke-FastlaneCli -ProfileName $InnerProfile -OpenClawArguments @("status", "--json")
    }
  $ownerRotated = Test-GatewayOwnerRotated -BeforeOwner $BeforeOwner -AfterOwner $latestOwner
  $startedEventWritten = $false
  while ((Get-Date) -lt $deadline) {
    $latestOwner = Get-GatewayPortOwnerSnapshot -PortNumber $PortNumber
    $latestProbe = Invoke-CompositeGatewayHealthProbe `
      -ProfileName $ProfileName `
      -PortNumber $PortNumber `
      -BindMode $reqBind `
      -CliStatusInvoker {
        param($InnerProfile)
        Invoke-FastlaneCli -ProfileName $InnerProfile -OpenClawArguments @("status", "--json")
      }
    $ownerRotated = Test-GatewayOwnerRotated -BeforeOwner $BeforeOwner -AfterOwner $latestOwner
    if ($ownerRotated -and [bool]$latestOwner.listening -and (-not $startedEventWritten)) {
      $null = Write-LifecycleEvent `
        -EventType "gateway_started" `
        -Request $Request `
        -ProfileName $ProfileName `
        -PortNumber $PortNumber `
        -OldOwner $BeforeOwner `
        -NewOwner $latestOwner `
        -HealthState "starting" `
        -Result "observed" `
        -Summary ("New gateway owner detected on port {0} (pid={1})." -f $PortNumber, [int]$latestOwner.processId) `
        -Reason "owner_rotated"
      $startedEventWritten = $true
    }

    if ($ownerRotated -and [bool]$latestProbe.healthy) {
      return [ordered]@{
        healthy = $true
        owner = $latestOwner
        ownerRotated = $ownerRotated
        startedEventWritten = $startedEventWritten
        probe = $latestProbe
      }
    }

    Start-Sleep -Milliseconds $PollMilliseconds
  }

  return [ordered]@{
    healthy = $false
    owner = $latestOwner
    ownerRotated = $ownerRotated
    startedEventWritten = $startedEventWritten
    probe = $latestProbe
  }
}

function Get-GatewayPortOwnerSnapshot {
  param([Parameter(Mandatory = $true)][int]$PortNumber)

  $conn = Get-NetTCPConnection -LocalPort $PortNumber -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($null -eq $conn) {
    return [ordered]@{
      listening = $false
      port = $PortNumber
      processId = 0
      processName = ""
      processStart = ""
    }
  }

  $ownerProcessId = [int]$conn.OwningProcess
  $proc = Get-Process -Id $ownerProcessId -ErrorAction SilentlyContinue
  return [ordered]@{
    listening = $true
    port = $PortNumber
    processId = $ownerProcessId
    processName = if ($proc) { [string]$proc.ProcessName } else { "" }
    processStart = if ($proc) { $proc.StartTime.ToString("o") } else { "" }
  }
}

function Test-GatewayOwnerRotated {
  param(
    [Parameter(Mandatory = $true)]$BeforeOwner,
    [Parameter(Mandatory = $true)]$AfterOwner
  )

  if ($null -eq $BeforeOwner -or -not [bool]$BeforeOwner.listening -or [int]$BeforeOwner.processId -le 0) {
    return $true
  }
  if ($null -eq $AfterOwner -or -not [bool]$AfterOwner.listening -or [int]$AfterOwner.processId -le 0) {
    return $false
  }
  if ([int]$BeforeOwner.processId -ne [int]$AfterOwner.processId) {
    return $true
  }

  return ([string]$BeforeOwner.processStart -ne [string]$AfterOwner.processStart)
}

function Get-GatewayRunProcessSnapshot {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber,
    [Parameter(Mandatory = $true)][string]$BindMode
  )

  $profileRx = "--profile\s+$([regex]::Escape($ProfileName))"
  $portRx = "--port\s+$PortNumber"
  $gatewayRx = "gateway(\s+run)?\s+"
  $launcherRx = "\\.openclaw-fastlane\\gateway\.cmd"

  Get-CimInstance Win32_Process |
    Where-Object {
      $cmd = $_.CommandLine
      if (-not $cmd) {
        return $false
      }

      $matchesProfiledRun = (
        $cmd -match $gatewayRx -and
        $cmd -match $profileRx -and
        $cmd -match $portRx -and
        $cmd -match "openclaw(\\.cmd)?|openclaw\\.mjs"
      )
      $matchesCanonicalNode = (
        $cmd -match "dist\\index\.js" -and
        $cmd -match $gatewayRx -and
        $cmd -match $portRx
      )
      $matchesGatewayWrapper = ($cmd -match $launcherRx)

      return ($matchesProfiledRun -or $matchesCanonicalNode -or $matchesGatewayWrapper)
    } |
    Select-Object ProcessId, ParentProcessId, Name, CreationDate, CommandLine
}

function Get-RootPidsFromSnapshot {
  param([Parameter(Mandatory = $true)]$Snapshot)

  $pidSet = @{}
  foreach ($proc in $Snapshot) {
    $pidSet[[int]$proc.ProcessId] = $true
  }

  $roots = New-Object System.Collections.Generic.List[int]
  foreach ($proc in $Snapshot) {
    $procId = [int]$proc.ProcessId
    $parentId = [int]$proc.ParentProcessId
    if (-not $pidSet.ContainsKey($parentId)) {
      $roots.Add($procId)
    }
  }

  if ($roots.Count -eq 0) {
    foreach ($proc in $Snapshot) {
      $roots.Add([int]$proc.ProcessId)
    }
  }

  return $roots | Sort-Object -Unique
}

function Invoke-RestartRequest {
  if (-not (Test-Path $requestPath)) {
    return [ordered]@{
      status = "NO_REQUEST"
      requestPath = $requestPath
      at = (Get-Date).ToString("o")
    }
  }

  $request = Read-JsonFile -Path $requestPath
  if ($null -eq $request) {
    return [ordered]@{
      status = "INVALID_REQUEST"
      requestPath = $requestPath
      at = (Get-Date).ToString("o")
    }
  }

  $reqProfile = if ($request.profile) { [string]$request.profile } else { $Profile }
  $reqPort = if ($request.port) { [int]$request.port } else { 18790 }
  $reqBind = if ($request.bind) { [string]$request.bind } else { "loopback" }
  $resumeCommand = if ($request.resumeCommand) { [string]$request.resumeCommand } else { "" }
  $requestedBy = if ($request.requestedBy) { [string]$request.requestedBy } elseif ($request.source) { [string]$request.source } else { "executor" }
  $controllerContext = Get-ControllerRestartContext -WorkspacePath $WorkspaceRoot
  if ((-not $request.activeRoot) -and -not [string]::IsNullOrWhiteSpace([string]$controllerContext.activeRoot)) {
    $request | Add-Member -NotePropertyName "activeRoot" -NotePropertyValue ([string]$controllerContext.activeRoot) -Force
  }
  if ((-not $request.continuitySessionKey) -and -not [string]::IsNullOrWhiteSpace([string]$controllerContext.continuitySessionKey)) {
    $request | Add-Member -NotePropertyName "continuitySessionKey" -NotePropertyValue ([string]$controllerContext.continuitySessionKey) -Force
  }
  Assert-FastlaneProfileName -ProfileName $reqProfile

  $startedAt = (Get-Date).ToString("o")
  $inProgress = [ordered]@{
    status = "IN_PROGRESS"
    requestId = $request.requestId
    requestedAt = if ($request.requestedAt) { [string]$request.requestedAt } else { $startedAt }
    requestedBy = $requestedBy
    startedAt = $startedAt
    profile = $reqProfile
    port = $reqPort
    bind = $reqBind
    reason = $request.reason
    activeRoot = if ($request.activeRoot) { [string]$request.activeRoot } else { "" }
    continuitySessionKey = if ($request.continuitySessionKey) { [string]$request.continuitySessionKey } else { "" }
  }
  Write-JsonFile -Path $inProgressPath -Object $inProgress

  try {
    $legacyWatchersStopped = @(Stop-LegacyRestartWatchProcesses -ExcludePid $PID)
    $beforeSnapshot = @(Get-GatewayRunProcessSnapshot -ProfileName $reqProfile -PortNumber $reqPort -BindMode $reqBind)
    $oldRootPids = @()
    if ($beforeSnapshot.Count -gt 0) {
      $oldRootPids = @(Get-RootPidsFromSnapshot -Snapshot $beforeSnapshot)
    }
    $oldPortOwner = Get-GatewayPortOwnerSnapshot -PortNumber $reqPort

    if ((-not [bool]$oldPortOwner.listening) -and $beforeSnapshot.Count -eq 0) {
      $null = Write-LifecycleEvent `
        -EventType "gateway_down" `
        -Request $request `
        -ProfileName $reqProfile `
        -PortNumber $reqPort `
        -OldOwner $oldPortOwner `
        -HealthState "down" `
        -Result "observed" `
        -Summary ("Gateway was already down on port {0} before restart request." -f $reqPort) `
        -Reason "no_listener_before_request"
    }

    $null = Write-LifecycleEvent `
      -EventType "restart_requested" `
      -Request $request `
      -ProfileName $reqProfile `
      -PortNumber $reqPort `
      -OldOwner $oldPortOwner `
      -HealthState "restart_requested" `
      -Result "requested" `
      -Summary ("Gateway restart requested by {0}." -f $requestedBy) `
      -Reason ([string]$request.reason)

    $primaryRestart = [ordered]@{
      raw = ""
      exitCode = $null
      launcherPid = 0
    }
    $primaryRestartRaw = ""
    $killedTargetPids = @()
    $killedPortOwnerPids = @()
    $forcedRecoveryUsed = $false
    $restartEffectReason = ""
    $preemptiveEvictionUsed = $false

    if ([bool]$oldPortOwner.listening) {
      $forcedRecoveryUsed = $true
      $preemptiveEvictionUsed = $true
      $null = Write-LifecycleEvent `
        -EventType "stale_owner_survived" `
        -Request $request `
        -ProfileName $reqProfile `
        -PortNumber $reqPort `
        -OldOwner $oldPortOwner `
        -NewOwner $oldPortOwner `
        -HealthState "stale_owner_present" `
        -Result "preemptive_eviction" `
        -Summary ("Old gateway owner already held port {0}; forcing eviction before relaunch." -f $reqPort) `
        -Reason "stale_owner_present_before_restart"

      foreach ($rootPid in $oldRootPids) {
        if (Get-Process -Id $rootPid -ErrorAction SilentlyContinue) {
          & taskkill /PID $rootPid /T /F | Out-Null
          $killedTargetPids += $rootPid
        }
      }

      $oldPortOwnerPid = [int]$oldPortOwner.processId
      if ($oldPortOwnerPid -gt 0 -and -not ($killedTargetPids -contains $oldPortOwnerPid)) {
        if (Get-Process -Id $oldPortOwnerPid -ErrorAction SilentlyContinue) {
          & taskkill /PID $oldPortOwnerPid /T /F | Out-Null
          $killedPortOwnerPids += $oldPortOwnerPid
        }
      }

      if ($killedTargetPids.Count -gt 0 -or $killedPortOwnerPids.Count -gt 0) {
        $null = Write-LifecycleEvent `
          -EventType "stale_owner_killed" `
          -Request $request `
          -ProfileName $reqProfile `
          -PortNumber $reqPort `
          -OldOwner $oldPortOwner `
          -HealthState "port_freeing" `
          -Result "forced_eviction" `
          -Summary ("Forced eviction removed stale gateway owner from port {0} before relaunch." -f $reqPort) `
          -Reason "stale_owner_killed"
      }

      $portFree = Wait-ForPortToBeFree -PortNumber $reqPort -TimeoutMilliseconds $PortFreeTimeoutMilliseconds
      if (-not [bool]$portFree.free) {
        $restartEffectReason = "port_not_free_after_stale_owner_kill"
      }
    }

    if ([string]::IsNullOrWhiteSpace($restartEffectReason)) {
      $primaryLaunch = Start-FastlaneGatewayLauncher -ProfileName $reqProfile
      $primaryRestart = [ordered]@{
        raw = ("Started fastlane gateway launcher at {0} (pid={1})." -f (Get-FastlaneGatewayLauncherPath -ProfileName $reqProfile), [int]$primaryLaunch.Id)
        exitCode = 0
        launcherPid = [int]$primaryLaunch.Id
      }
      $primaryRestartRaw = (($primaryRestart.raw | Out-String).Trim())
    }

    $recoveryResult = Wait-ForGatewayRecovery `
      -ProfileName $reqProfile `
      -PortNumber $reqPort `
      -BeforeOwner $oldPortOwner `
      -Request $request `
      -TimeoutSeconds $HealthTimeoutSeconds `
      -PollMilliseconds $PollMilliseconds
    $healthy = [bool]$recoveryResult.healthy
    $ownerRotated = [bool]$recoveryResult.ownerRotated
    $finalPortOwner = $recoveryResult.owner
    $healthProbe = $recoveryResult.probe

    if (-not $healthy -and $ownerRotated -and [bool](($finalPortOwner).listening)) {
      $graceResult = Wait-ForCompositeGatewayHealth `
        -ProfileName $reqProfile `
        -PortNumber $reqPort `
        -BindMode $reqBind `
        -TimeoutSeconds 30 `
        -PollMilliseconds $PollMilliseconds `
        -CliStatusInvoker {
          param($InnerProfile)
          Invoke-FastlaneCli -ProfileName $InnerProfile -OpenClawArguments @("status", "--json")
        }
      $healthy = [bool]$graceResult.healthy
      $healthProbe = $graceResult.probe
      if ($healthy) {
        $finalPortOwner = Get-GatewayPortOwnerSnapshot -PortNumber $reqPort
      }
    }

    if (-not $healthy) {
      if ($ownerRotated -and [bool](($finalPortOwner).listening)) {
        $restartEffectReason = "new_owner_unhealthy_before_timeout"
      }
      elseif ([string]::IsNullOrWhiteSpace($restartEffectReason)) {
        $restartEffectReason = "gateway_health_timeout"
      }
      $null = Write-LifecycleEvent `
        -EventType "restart_failed" `
        -Request $request `
        -ProfileName $reqProfile `
        -PortNumber $reqPort `
        -OldOwner $oldPortOwner `
        -NewOwner $finalPortOwner `
        -HealthState "unhealthy" `
        -Result "failed" `
        -Summary ("Gateway restart failed to recover on port {0}." -f $reqPort) `
        -Reason $restartEffectReason
      $failPayload = [ordered]@{
        status = "FAIL"
        requestId = $request.requestId
        failedAt = (Get-Date).ToString("o")
        requestedAt = if ($request.requestedAt) { [string]$request.requestedAt } else { $startedAt }
        requestedBy = $requestedBy
        reason = $restartEffectReason
        profile = $reqProfile
        port = $reqPort
        bind = $reqBind
        forcedRecoveryUsed = $forcedRecoveryUsed
        activeRoot = if ($request.activeRoot) { [string]$request.activeRoot } else { "" }
        continuitySessionKey = if ($request.continuitySessionKey) { [string]$request.continuitySessionKey } else { "" }
        oldPortOwner = $oldPortOwner
        killedTargetPids = $killedTargetPids
        killedPortOwnerPids = $killedPortOwnerPids
        ownerRotated = $ownerRotated
        finalPortOwner = $finalPortOwner
        healthProbe = $healthProbe
        primaryRestartExitCode = $primaryRestart.exitCode
        primaryRestartRaw = $primaryRestartRaw
        fallbackRestartExitCode = $null
        fallbackRestartRaw = ""
        legacyWatchersStopped = $legacyWatchersStopped
        eventsPath = $eventsPath
      }
      Remove-TerminalArtifactIfMatches -Path $completedPath -RequestId ([string]$request.requestId)
      Write-JsonFile -Path $failedPath -Object $failPayload
      Remove-Item -Path $requestPath -Force -ErrorAction SilentlyContinue
      Remove-Item -Path $inProgressPath -Force -ErrorAction SilentlyContinue
      return $failPayload
    }

    $resumeResult = ""
    if (-not [string]::IsNullOrWhiteSpace($resumeCommand)) {
      try {
        $resumeOutput = & powershell -NoProfile -ExecutionPolicy Bypass -Command $resumeCommand 2>&1
        $resumeResult = ($resumeOutput | Out-String).Trim()
      }
      catch {
        $resumeResult = "resume command error: $($_.Exception.Message)"
      }
    }

    $null = Write-LifecycleEvent `
      -EventType "gateway_recovered" `
      -Request $request `
      -ProfileName $reqProfile `
      -PortNumber $reqPort `
      -OldOwner $oldPortOwner `
      -NewOwner $finalPortOwner `
      -HealthState "healthy" `
      -Result "pass" `
      -Summary ("Gateway recovered on port {0} with pid {1}." -f $reqPort, [int]$finalPortOwner.processId) `
      -Reason "composite_health_verified"

    $passPayload = [ordered]@{
      status = "PASS"
      requestId = $request.requestId
      completedAt = (Get-Date).ToString("o")
      requestedAt = if ($request.requestedAt) { [string]$request.requestedAt } else { $startedAt }
      requestedBy = $requestedBy
      profile = $reqProfile
      port = $reqPort
      bind = $reqBind
      forcedRecoveryUsed = $forcedRecoveryUsed
      activeRoot = if ($request.activeRoot) { [string]$request.activeRoot } else { "" }
      continuitySessionKey = if ($request.continuitySessionKey) { [string]$request.continuitySessionKey } else { "" }
      oldPortOwner = $oldPortOwner
      killedTargetPids = $killedTargetPids
      killedPortOwnerPids = $killedPortOwnerPids
      ownerRotated = $ownerRotated
      finalPortOwner = $finalPortOwner
      healthProbe = $healthProbe
      primaryRestartExitCode = $primaryRestart.exitCode
      primaryRestartRaw = $primaryRestartRaw
      fallbackRestartExitCode = $null
      fallbackRestartRaw = ""
      resumeCommand = $resumeCommand
      resumeResult = $resumeResult
      legacyWatchersStopped = $legacyWatchersStopped
      eventsPath = $eventsPath
    }

    Remove-TerminalArtifactIfMatches -Path $failedPath -RequestId ([string]$request.requestId)
    Write-JsonFile -Path $completedPath -Object $passPayload

    Remove-Item -Path $requestPath -Force -ErrorAction SilentlyContinue
    Remove-Item -Path $inProgressPath -Force -ErrorAction SilentlyContinue

    return $passPayload
  }
  catch {
    try {
      $null = Write-LifecycleEvent `
        -EventType "restart_failed" `
        -Request $request `
        -ProfileName $reqProfile `
        -PortNumber $reqPort `
        -HealthState "exception" `
        -Result "failed" `
        -Summary ("Gateway restart request threw an exception on port {0}." -f $reqPort) `
        -Reason $_.Exception.Message
    }
    catch {
      # best effort only
    }
    $failPayload = [ordered]@{
      status = "FAIL"
      requestId = $request.requestId
      failedAt = (Get-Date).ToString("o")
      reason = $_.Exception.Message
      eventsPath = $eventsPath
    }
    Write-JsonFile -Path $failedPath -Object $failPayload
    Remove-Item -Path $requestPath -Force -ErrorAction SilentlyContinue
    Remove-Item -Path $inProgressPath -Force -ErrorAction SilentlyContinue
    return $failPayload
  }
}

if ($Watch.IsPresent) {
  Write-Warning "process_gateway_restart_request.ps1 -Watch is deprecated; running once and exiting."
}

$result = Invoke-RestartRequest
($result | ConvertTo-Json -Depth 12)
