param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$Profile = "fastlane",
  [int]$Port = 18790,
  [string]$Bind = "loopback",
  [int]$PollMilliseconds = 1000,
  [int]$RetryDelayMs = 250,
  [int]$LaunchCooldownSeconds = 20,
  [int]$HealthCheckIntervalSeconds = 30,
  [int]$HealthFailureThreshold = 2,
  [int]$PostLaunchHealthGraceSeconds = 90,
  [int]$ConfirmFailureDelayMilliseconds = 1500,
  [string]$TaskName = "OpenClaw Gateway Port Guardian (fastlane)",
  [switch]$InstallStartup,
  [switch]$RemoveStartup,
  [switch]$StartTaskNow,
  [switch]$Status,
  [switch]$Once
)

$ErrorActionPreference = "Stop"

$stateDir = Join-Path $WorkspaceRoot "brain\_state\lifecycle"
$statePath = Join-Path $stateDir "gateway-port-guardian-state.json"
$ownerLeasePath = Join-Path $WorkspaceRoot "brain\_state\lifecycle\owner-lease-state.json"
$logPath = Join-Path $stateDir "gateway-port-guardian.log"
$resumeRequestPath = Join-Path $stateDir "gateway-resume-request.json"
$restartRequestPath = Join-Path $stateDir "gateway-restart-request.json"
$restartInProgressPath = Join-Path $stateDir "gateway-restart-in-progress.json"
$restartCompletedPath = Join-Path $stateDir "gateway-restart-completed.json"
$restartFailedPath = Join-Path $stateDir "gateway-restart-failed.json"
$resumeDispatchPath = Join-Path $stateDir "gateway-resume-dispatch-last.json"
$restartProcessorScriptPath = Join-Path $PSScriptRoot "process_gateway_restart_request.ps1"
$fastlaneCliScriptPath = Join-Path $PSScriptRoot "openclaw-fastlane-cli.ps1"
$gatewayHealthCommonPath = Join-Path $PSScriptRoot "gateway-health-common.ps1"
$launcherScriptPath = Join-Path $PSScriptRoot "launch_hidden_powershell.vbs"

New-Item -ItemType Directory -Path $stateDir -Force | Out-Null

if (-not (Test-Path -LiteralPath $gatewayHealthCommonPath)) {
  throw "Gateway health helper missing: $gatewayHealthCommonPath"
}
. $gatewayHealthCommonPath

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

function Read-State {
  if (-not (Test-Path $statePath)) {
    return [ordered]@{}
  }

  try {
    $raw = Get-Content -Path $statePath -Raw -ErrorAction Stop
    if ([string]::IsNullOrWhiteSpace($raw)) {
      return [ordered]@{}
    }
    return Convert-ObjectToHashtable -InputObject ($raw | ConvertFrom-Json)
  }
  catch {
    Write-Log -Level "WARN" -Message "Failed to read state file: $($_.Exception.Message)"
    return [ordered]@{}
  }
}

function Write-State {
  param([Parameter(Mandatory = $true)]$State)

  $json = $State | ConvertTo-Json -Depth 12
  Set-Content -Path $statePath -Value $json -Encoding UTF8
}

function Get-StateDateTimeUtc {
  param(
    [Parameter(Mandatory = $true)][hashtable]$State,
    [Parameter(Mandatory = $true)][string]$Key
  )

  if (-not $State.Contains($Key) -or [string]::IsNullOrWhiteSpace([string]$State[$Key])) {
    return $null
  }

  try {
    return [DateTimeOffset]::Parse([string]$State[$Key]).UtcDateTime
  }
  catch {
    return $null
  }
}

function Read-JsonFile {
  param([Parameter(Mandatory = $true)][string]$Path)

  if (-not (Test-Path $Path)) {
    return $null
  }

  try {
    $raw = Get-Content -Path $Path -Raw -Encoding UTF8 -ErrorAction Stop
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
  Set-Content -Path $Path -Value $json -Encoding UTF8
}

function Get-OwnerLeaseStatus {
  $lease = Read-JsonFile -Path $ownerLeasePath
  if ($null -eq $lease) {
    return [ordered]@{
      available = $false
      leaseStatus = "uninitialized"
      localRoleState = "standby"
      localActivationAllowed = $true
      summary = "Owner lease is uninitialized; gateway guardian remains permissive until bootstrap-live records an active owner."
    }
  }
  return [ordered]@{
    available = $true
    leaseStatus = if ($lease.Contains("leaseStatus")) { [string]$lease.leaseStatus } else { "" }
    localRoleState = if ($lease.Contains("localRoleState")) { [string]$lease.localRoleState } else { "" }
    localActivationAllowed = if ($lease.Contains("localActivationAllowed")) { [bool]$lease.localActivationAllowed } else { $true }
    summary = if ($lease.Contains("summary")) { [string]$lease.summary } else { "" }
  }
}

function Write-RestartRequest {
  param([Parameter(Mandatory = $true)]$Request)
  Write-JsonFile -Path $restartRequestPath -Object $Request
}

function Read-ResumeRequest {
  return Read-JsonFile -Path $resumeRequestPath
}

function Write-ResumeRequest {
  param([Parameter(Mandatory = $true)]$Request)
  Write-JsonFile -Path $resumeRequestPath -Object $Request
}

function Remove-ResumeRequest {
  if (Test-Path $resumeRequestPath) {
    Remove-Item -Path $resumeRequestPath -Force
  }
}

function Write-ResumeDispatchArtifact {
  param([Parameter(Mandatory = $true)]$Object)
  Write-JsonFile -Path $resumeDispatchPath -Object $Object
}

function Get-FastlaneCliScriptPath {
  if (-not (Test-Path -LiteralPath $fastlaneCliScriptPath)) {
    throw "Fastlane CLI wrapper missing: $fastlaneCliScriptPath"
  }

  return $fastlaneCliScriptPath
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
  param([Parameter(Mandatory = $true)][string[]]$OpenClawArguments)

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
  param([Parameter(Mandatory = $true)][string[]]$OpenClawArguments)

  return Start-Process -FilePath "powershell.exe" -ArgumentList (Get-FastlaneCliProcessArgumentList -OpenClawArguments $OpenClawArguments) -PassThru -WindowStyle Hidden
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

function Invoke-GatewayHealthProbe {
  param([Parameter(Mandatory = $true)][string]$ProfileName)

  $stopwatch = [System.Diagnostics.Stopwatch]::StartNew()
  try {
    $probe = Invoke-CompositeGatewayHealthProbe `
      -ProfileName $ProfileName `
      -PortNumber $Port `
      -BindMode $Bind
    $stopwatch.Stop()

    $advisory = $probe.advisoryCli
    return [ordered]@{
      healthy = [bool]$probe.healthy
      reason = [string]$probe.reason
      exitCode = if ($null -ne $advisory.exitCode) { [int]$advisory.exitCode } else { 0 }
      durationMs = [int]$stopwatch.ElapsedMilliseconds
      error = if (-not [string]::IsNullOrWhiteSpace([string]$probe.localHttp.error)) { [string]$probe.localHttp.error } else { [string]$advisory.error }
      advisoryWarning = [string]$advisory.warning
      advisoryReachable = $advisory.reachable
      localHttpStatusCode = if ($null -ne $probe.localHttp.statusCode) { [int]$probe.localHttp.statusCode } else { 0 }
    }
  }
  catch {
    $stopwatch.Stop()
    return [ordered]@{
      healthy = $false
      reason = "exception"
      exitCode = -1
      durationMs = [int]$stopwatch.ElapsedMilliseconds
      error = $_.Exception.Message
      advisoryWarning = ""
      advisoryReachable = $null
      localHttpStatusCode = 0
    }
  }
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

function Get-LatestAssistantMessageInfo {
  param([Parameter(Mandatory = $true)][string]$SessionFilePath)

  $latestEpochMs = 0
  $latestTs = ""
  $latestText = ""

  if ([string]::IsNullOrWhiteSpace($SessionFilePath) -or -not (Test-Path $SessionFilePath)) {
    return [ordered]@{
      epochMs = $latestEpochMs
      timestamp = $latestTs
      text = $latestText
    }
  }

  try {
    Get-Content -Path $SessionFilePath -Encoding UTF8 | ForEach-Object {
      $line = $_
      if ([string]::IsNullOrWhiteSpace($line)) {
        return
      }

      $obj = $null
      try {
        $obj = $line | ConvertFrom-Json
      }
      catch {
        return
      }

      if ($obj.type -ne "message") {
        return
      }
      if ($null -eq $obj.message -or $obj.message.role -ne "assistant") {
        return
      }

      $hasText = $false
      $textValue = ""
      if ($obj.message.content -is [System.Collections.IEnumerable]) {
        foreach ($part in $obj.message.content) {
          if ($part.type -eq "text" -and -not [string]::IsNullOrWhiteSpace([string]$part.text)) {
            $hasText = $true
            $textValue = [string]$part.text
            break
          }
        }
      }

      if (-not $hasText) {
        return
      }

      try {
        $epoch = [int64]([DateTimeOffset]::Parse([string]$obj.timestamp).ToUnixTimeMilliseconds())
      }
      catch {
        return
      }

      if ($epoch -gt $latestEpochMs) {
        $latestEpochMs = $epoch
        $latestTs = [string]$obj.timestamp
        $latestText = $textValue
      }
    }
  }
  catch {
    # ignore read failures and keep zero baseline
  }

  return [ordered]@{
    epochMs = $latestEpochMs
    timestamp = $latestTs
    text = $latestText
  }
}

function Test-IsMeaningfulAssistantResumeText {
  param([string]$Text)

  if ([string]::IsNullOrWhiteSpace($Text)) {
    return $false
  }

  $trimmed = $Text.Trim()
  $nonMeaningfulPatterns = @(
    '(?is)^Current\s+thinking\s+level:\s*(?:off|minimal|low|medium|high|xhigh)\.\s*Options:\s*off,\s*minimal,\s*low,\s*medium,\s*high,\s*xhigh\.?\s*$',
    '(?is)^(?:\[\[reply_to_current\]\]\s*)?(?:done|ok(?:ay)?|ack(?:nowledged)?|confirmed|understood)?\s*[—:\-]?\s*thinking\s+is\s+on\s*\*{0,2}(?:off|minimal|low|medium|high|xhigh)\*{0,2}\.?\s*$',
    '(?is)^(?:\[\[reply_to_current\]\]\s*)?(?:done|ok(?:ay)?|ack(?:nowledged)?|confirmed|understood)?\s*[—:\-]?\s*(?:thinking\s+level\s+)?set\s+to\s*\*{0,2}(?:off|minimal|low|medium|high|xhigh)\*{0,2}\.?\s*$'
  )

  foreach ($rx in $nonMeaningfulPatterns) {
    if ($trimmed -match $rx) {
      return $false
    }
  }

  return $true
}

function Test-ResumeObservedAfterBaseline {
  param(
    [string]$SessionFilePath,
    [int64]$BaselineEpochMs,
    [int64]$NotBeforeEpochMs = 0
  )

  $effectiveFloorEpochMs = [Math]::Max([int64]$BaselineEpochMs, [int64]$NotBeforeEpochMs)
  $latest = Get-LatestAssistantMessageInfo -SessionFilePath $SessionFilePath
  $isNewTurn = ([int64]$latest.epochMs -gt $effectiveFloorEpochMs)
  $latestIsMeaningful = $false
  if ($isNewTurn) {
    $latestIsMeaningful = Test-IsMeaningfulAssistantResumeText -Text ([string]$latest.text)
  }

  return [ordered]@{
    observed = ($isNewTurn -and $latestIsMeaningful)
    isNewTurn = $isNewTurn
    latestIsMeaningful = $latestIsMeaningful
    effectiveFloorEpochMs = $effectiveFloorEpochMs
    latest = $latest
  }
}

function Invoke-ResumeAgentCommand {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][string]$SessionId,
    [Parameter(Mandatory = $true)][string]$Message,
    [int]$AgentTimeoutSeconds = 120,
    [int]$HardTimeoutSeconds = 180
  )

  $result = [ordered]@{
    ok = $false
    started = $false
    sessionId = $SessionId
    processId = 0
    completed = $false
    timedOut = $false
    killed = $false
    exitCode = $null
    agentTimeoutSeconds = $AgentTimeoutSeconds
    hardTimeoutSeconds = $HardTimeoutSeconds
    stdoutPath = ""
    stderrPath = ""
    raw = ""
    parsed = $null
    parsedOk = $false
    reason = "not-run"
  }

  $suffix = (Get-Date).ToString("yyyyMMdd-HHmmss-fff")
  $stdoutPath = Join-Path $stateDir ("gateway-resume-dispatch-{0}.out.log" -f $suffix)
  $stderrPath = Join-Path $stateDir ("gateway-resume-dispatch-{0}.err.log" -f $suffix)
  $result.stdoutPath = $stdoutPath
  $result.stderrPath = $stderrPath

  $proc = $null
  try {
    $proc = Start-Process -FilePath "powershell.exe" -ArgumentList (Get-FastlaneCliProcessArgumentList -OpenClawArguments @(
        "agent",
        "--session-id", $SessionId,
        "--message", $Message,
        "--timeout", "$AgentTimeoutSeconds",
        "--json"
      )) -PassThru -WindowStyle Hidden -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath
  }
  catch {
    $result.reason = "start-failed"
    $result.raw = [string]$_.Exception.Message
    return $result
  }

  $result.started = $true
  $result.processId = [int]$proc.Id

  $deadline = (Get-Date).AddSeconds($HardTimeoutSeconds)
  while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 300
    try { $proc.Refresh() } catch {}
    if ($proc.HasExited) {
      $result.completed = $true
      break
    }
  }

  if (-not $result.completed) {
    $result.timedOut = $true
    try {
      & taskkill /PID $proc.Id /T /F | Out-Null
      $result.killed = $true
    }
    catch {
      # ignore kill failures
    }

    Start-Sleep -Milliseconds 200
    try { $proc.Refresh() } catch {}
    if ($proc.HasExited) {
      $result.completed = $true
    }
  }

  if ($proc.HasExited) {
    $result.exitCode = [int]$proc.ExitCode
  }

  $stdoutText = ""
  $stderrText = ""
  if (Test-Path $stdoutPath) {
    try { $stdoutText = Get-Content -Path $stdoutPath -Raw -Encoding UTF8 } catch {}
  }
  if (Test-Path $stderrPath) {
    try { $stderrText = Get-Content -Path $stderrPath -Raw -Encoding UTF8 } catch {}
  }

  $chunks = @()
  if (-not [string]::IsNullOrWhiteSpace($stdoutText)) { $chunks += $stdoutText.Trim() }
  if (-not [string]::IsNullOrWhiteSpace($stderrText)) { $chunks += $stderrText.Trim() }

  $combined = ($chunks -join "`n")
  if ($combined.Length -gt 8000) {
    $combined = $combined.Substring(0, 8000)
  }
  $result.raw = $combined

  if (-not [string]::IsNullOrWhiteSpace($combined)) {
    $parsed = Try-ParseJsonAny -RawText $combined
    $result.parsed = $parsed.value
    $result.parsedOk = $parsed.ok
  }

  $rawNormalized = if ([string]::IsNullOrWhiteSpace($result.raw)) { "" } else { $result.raw.Trim() }
  $rawLooksError = $false
  if (-not [string]::IsNullOrWhiteSpace($rawNormalized)) {
    $rawLooksError = ($rawNormalized -match '(?is)(^error:|\bFailoverError\b|session file locked|gateway timeout|lane task error|\bETIMEDOUT\b|embedded run timeout|No reply from agent)')
  }

  $parsedIndicatesFailure = $false
  $parsedAborted = $false
  if ($result.parsedOk -and $null -ne $result.parsed) {
    $parsedProps = $result.parsed.PSObject.Properties.Name
    if ($parsedProps -contains 'ok') {
      $parsedIndicatesFailure = (-not [bool]$result.parsed.ok)
    }
    if ($parsedProps -contains 'status') {
      $statusValue = [string]$result.parsed.status
      if ((-not [string]::IsNullOrWhiteSpace($statusValue)) -and ($statusValue -ne 'ok')) {
        $parsedIndicatesFailure = $true
      }
    }

    if ($parsedProps -contains 'result' -and $null -ne $result.parsed.result) {
      $parsedResultProps = $result.parsed.result.PSObject.Properties.Name
      if ($parsedResultProps -contains 'meta' -and $null -ne $result.parsed.result.meta) {
        $metaProps = $result.parsed.result.meta.PSObject.Properties.Name
        if ($metaProps -contains 'aborted') {
          try {
            $parsedAborted = [bool]$result.parsed.result.meta.aborted
          }
          catch {
            $parsedAborted = $false
          }
        }
      }
    }
  }

  $result.ok = ($result.completed -and (-not $result.timedOut) -and (-not $result.killed) -and ($null -ne $result.exitCode) -and ([int]$result.exitCode -eq 0) -and (-not $rawLooksError) -and (-not $parsedIndicatesFailure) -and (-not $parsedAborted))

  if ($result.ok) {
    $result.reason = "completed"
  }
  elseif ($result.timedOut -or $result.killed) {
    $result.reason = "hard-timeout-killed"
  }
  elseif ($parsedAborted) {
    $result.reason = "completed-aborted-run"
  }
  elseif ($rawLooksError -or $parsedIndicatesFailure) {
    $result.reason = "completed-error-output"
  }
  elseif ($result.completed) {
    $result.reason = "completed-nonzero-exit"
  }
  else {
    $result.reason = "unknown"
  }

  return $result
}

function Escape-SingleQuoted {
  param([Parameter(Mandatory = $true)][string]$Value)
  return ($Value -replace "'", "''")
}

function Get-GatewayProcessSnapshot {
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

function Test-PortListening {
  param([Parameter(Mandatory = $true)][int]$PortNumber)

  try {
    $listeners = Get-NetTCPConnection -State Listen -LocalPort $PortNumber -ErrorAction Stop
    foreach ($entry in $listeners) {
      if ($entry.LocalAddress -in @("127.0.0.1", "::1", "0.0.0.0", "::")) {
        return $true
      }
    }
    return ($listeners.Count -gt 0)
  }
  catch {
    # Fallback for systems where Get-NetTCPConnection can transiently fail.
    try {
      $netstat = netstat -ano | Select-String -Pattern (":$PortNumber\s+.*LISTENING")
      return ($netstat.Count -gt 0)
    }
    catch {
      Write-Log -Level "WARN" -Message "Port check fallback failed: $($_.Exception.Message)"
      return $false
    }
  }
}

function Resolve-LauncherAlive {
  param([hashtable]$State)

  if (-not $State.Contains("restartProcessorPid") -and -not $State.Contains("launcherWindowPid")) {
    return $false
  }

  $launcherPid = 0
  try {
    if ($State.Contains("restartProcessorPid") -and $null -ne $State.restartProcessorPid) {
      $launcherPid = [int]$State.restartProcessorPid
    }
    else {
      $launcherPid = [int]$State.launcherWindowPid
    }
  }
  catch {
    return $false
  }

  if ($launcherPid -le 0) {
    return $false
  }

  return [bool](Get-Process -Id $launcherPid -ErrorAction SilentlyContinue)
}

function Start-GatewayLauncherProcess {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber,
    [Parameter(Mandatory = $true)][string]$BindMode,
    [Parameter(Mandatory = $true)][string]$Reason
  )

  if (-not (Test-Path -LiteralPath $restartProcessorScriptPath)) {
    throw "Restart processor missing: $restartProcessorScriptPath"
  }

  $oldOwner = Get-GatewayPortOwnerSnapshot -PortNumber $PortNumber
  $restartRequest = [ordered]@{
    requestId = [guid]::NewGuid().ToString()
    requestedAt = (Get-Date).ToString("o")
    requestedBy = "guardian"
    source = "gateway-port-guardian"
    reason = $Reason
    profile = $ProfileName
    port = $PortNumber
    bind = $BindMode
    oldPid = if ([bool]$oldOwner.listening) { [int]$oldOwner.processId } else { 0 }
    oldStartedAt = if ([bool]$oldOwner.listening) { [string]$oldOwner.processStart } else { "" }
    activeRoot = ""
    continuitySessionKey = ""
  }

  Write-RestartRequest -Request $restartRequest
  $proc = Start-Process -FilePath "powershell.exe" -ArgumentList @(
    "-NoProfile",
    "-ExecutionPolicy", "Bypass",
    "-File", ('"{0}"' -f $restartProcessorScriptPath),
    "-WorkspaceRoot", ('"{0}"' -f $WorkspaceRoot),
    "-Profile", $ProfileName
  ) -PassThru -WindowStyle Hidden
  Start-Sleep -Milliseconds 250
  $liveProc = Get-Process -Id $proc.Id -ErrorAction SilentlyContinue
  if ($null -eq $liveProc) {
    $proc.Refresh()
    if ($proc.HasExited -and $proc.ExitCode -ne 0) {
      throw "Failed to request gateway restart (exitCode=$($proc.ExitCode))."
    }
  }

  return [ordered]@{
    launcherPid = [int]$proc.Id
    requestId = [string]$restartRequest.requestId
    reason = $Reason
  }
}

function Get-GuardianRunnerArgLine {
  param(
    [Parameter(Mandatory = $true)][string]$ScriptPath,
    [Parameter(Mandatory = $true)][string]$TaskLabel
  )

  $escapedScriptPath = '"' + $ScriptPath + '"'
  $escapedWorkspace = '"' + $WorkspaceRoot + '"'
  $escapedProfile = '"' + $Profile + '"'
  $escapedBind = '"' + $Bind + '"'
  $escapedTaskName = '"' + $TaskLabel + '"'

  $escapedLauncherPath = '"' + $launcherScriptPath + '"'
  return (@(
      $escapedLauncherPath,
      $escapedScriptPath,
      "-WorkspaceRoot $escapedWorkspace",
      "-Profile $escapedProfile",
      "-Port $Port",
      "-Bind $escapedBind",
      "-PollMilliseconds $PollMilliseconds",
      "-RetryDelayMs $RetryDelayMs",
      "-LaunchCooldownSeconds $LaunchCooldownSeconds",
      "-HealthCheckIntervalSeconds $HealthCheckIntervalSeconds",
      "-HealthFailureThreshold $HealthFailureThreshold",
      "-PostLaunchHealthGraceSeconds $PostLaunchHealthGraceSeconds",
      "-ConfirmFailureDelayMilliseconds $ConfirmFailureDelayMilliseconds",
      "-TaskName $escapedTaskName"
    ) -join " ")
}

function Get-StartupCmdPath {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber
  )

  $safeProfile = ($ProfileName -replace "[^A-Za-z0-9_-]", "_")
  $startupDir = [Environment]::GetFolderPath([Environment+SpecialFolder]::Startup)
  return (Join-Path $startupDir "openclaw-gateway-port-guardian-$safeProfile-$PortNumber.cmd")
}

function Invoke-SchtasksXmlInstall {
  param(
    [Parameter(Mandatory = $true)][string]$TaskLabel,
    [Parameter(Mandatory = $true)][string]$ArgLine
  )

  $sid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
  $author = "$env:USERDOMAIN\$env:USERNAME"
  $escapedAuthor = [System.Security.SecurityElement]::Escape($author)
  $escapedTaskLabel = [System.Security.SecurityElement]::Escape($TaskLabel)
  $escapedArgs = [System.Security.SecurityElement]::Escape($ArgLine)
  $startBoundary = (Get-Date).Date.ToString("s")
  $xml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Date>$(Get-Date -Format s)</Date>
    <Author>$escapedAuthor</Author>
    <URI>\$escapedTaskLabel</URI>
    <Description>Keeps OpenClaw fastlane gateway alive by requesting a hidden fastlane gateway restart when needed</Description>
  </RegistrationInfo>
  <Principals>
    <Principal id="Author">
      <UserId>$sid</UserId>
      <LogonType>InteractiveToken</LogonType>
    </Principal>
  </Principals>
  <Settings>
    <DisallowStartIfOnBatteries>true</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>true</StopIfGoingOnBatteries>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <StartWhenAvailable>true</StartWhenAvailable>
    <IdleSettings>
      <Duration>PT10M</Duration>
      <WaitTimeout>PT1H</WaitTimeout>
      <StopOnIdleEnd>true</StopOnIdleEnd>
      <RestartOnIdle>false</RestartOnIdle>
    </IdleSettings>
  </Settings>
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>$startBoundary</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByDay>
        <DaysInterval>1</DaysInterval>
      </ScheduleByDay>
      <Repetition>
        <Interval>PT5M</Interval>
        <Duration>P1D</Duration>
      </Repetition>
    </CalendarTrigger>
  </Triggers>
  <Actions Context="Author">
    <Exec>
      <Command>wscript.exe</Command>
      <Arguments>$escapedArgs</Arguments>
    </Exec>
  </Actions>
</Task>
"@

  $xmlPath = [System.IO.Path]::ChangeExtension([System.IO.Path]::GetTempFileName(), ".xml")
  try {
    Set-Content -Path $xmlPath -Value $xml -Encoding Unicode
    $output = & schtasks.exe /Create /TN $TaskLabel /XML $xmlPath /F 2>&1 | Out-String
    $exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
    return [ordered]@{
      ok = ($exitCode -eq 0)
      exitCode = $exitCode
      stdout = $output
      stderr = ""
    }
  }
  finally {
    Remove-Item -Path $xmlPath -Force -ErrorAction SilentlyContinue
  }
}

function Install-StartupTask {
  param(
    [Parameter(Mandatory = $true)][string]$ScriptPath,
    [Parameter(Mandatory = $true)][string]$TaskLabel,
    [Parameter(Mandatory = $true)][switch]$StartNow
  )

  $argLine = Get-GuardianRunnerArgLine -ScriptPath $ScriptPath -TaskLabel $TaskLabel
  $startupCmdPath = Get-StartupCmdPath -ProfileName $Profile -PortNumber $Port

  $scheduledTaskInstalled = $false
  $scheduledTaskError = $null

  try {
    Import-Module ScheduledTasks -ErrorAction Stop

    $action = New-ScheduledTaskAction -Execute "wscript.exe" -Argument $argLine
    $trigger = New-ScheduledTaskTrigger -AtLogOn
    $settings = New-ScheduledTaskSettingsSet `
      -AllowStartIfOnBatteries `
      -DontStopIfGoingOnBatteries `
      -MultipleInstances IgnoreNew

    $userId = "$env:USERDOMAIN\$env:USERNAME"
    $principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel Limited

    Register-ScheduledTask `
      -TaskName $TaskLabel `
      -Description "Keeps OpenClaw fastlane gateway alive by requesting a hidden fastlane gateway restart when needed" `
      -Action $action `
      -Trigger $trigger `
      -Settings $settings `
      -Principal $principal `
      -Force | Out-Null

    if ($StartNow.IsPresent) {
      Start-ScheduledTask -TaskName $TaskLabel
    }

    $scheduledTaskInstalled = $true
    Write-Log -Message "Startup scheduled task installed: $TaskLabel (startNow=$($StartNow.IsPresent))"
  }
  catch {
    $scheduledTaskError = $_.Exception.Message
    Write-Log -Level "WARN" -Message "Scheduled task module install failed; trying schtasks XML fallback: $scheduledTaskError"
  }

  if (-not $scheduledTaskInstalled) {
    $schtasksResult = Invoke-SchtasksXmlInstall -TaskLabel $TaskLabel -ArgLine $argLine
    if ($schtasksResult.ok) {
      if ($StartNow.IsPresent) {
        try {
          Start-ScheduledTask -TaskName $TaskLabel -ErrorAction Stop
        }
        catch {
          Start-Process -FilePath "schtasks.exe" -ArgumentList @("/Run", "/TN", $TaskLabel) -WindowStyle Hidden | Out-Null
        }
      }
      $scheduledTaskInstalled = $true
      $scheduledTaskError = $null
      Write-Log -Message "Startup scheduled task installed via schtasks XML fallback: $TaskLabel (startNow=$($StartNow.IsPresent))"
    }
    else {
      $scheduledTaskError = "schtasks xml install failed (exitCode=$($schtasksResult.exitCode)): $([string]$schtasksResult.stderr) $([string]$schtasksResult.stdout)".Trim()
      Write-Log -Level "ERROR" -Message $scheduledTaskError
    }
  }

  if ($scheduledTaskInstalled) {
    if (Test-Path $startupCmdPath) {
      Remove-Item -Path $startupCmdPath -Force -ErrorAction SilentlyContinue
      Write-Log -Message "Removed obsolete startup-folder fallback: $startupCmdPath"
    }
    return ([ordered]@{
      status = "INSTALLED_SCHEDULED_TASK"
      taskName = $TaskLabel
      startNow = [bool]$StartNow.IsPresent
      startupCmdPath = $startupCmdPath
      at = (Get-Date).ToString("o")
    } | ConvertTo-Json -Depth 10)
  }

  return ([ordered]@{
    status = "FAIL"
    taskName = $TaskLabel
    startNow = [bool]$StartNow.IsPresent
    startupCmdPath = $startupCmdPath
    scheduledTaskError = $scheduledTaskError
    at = (Get-Date).ToString("o")
  } | ConvertTo-Json -Depth 10)
}

function Remove-StartupTask {
  param([Parameter(Mandatory = $true)][string]$TaskLabel)

  $removedScheduledTask = $false
  $removedStartupFile = $false
  $startupCmdPath = Get-StartupCmdPath -ProfileName $Profile -PortNumber $Port

  try {
    Import-Module ScheduledTasks -ErrorAction Stop
    $task = Get-ScheduledTask -TaskName $TaskLabel -ErrorAction SilentlyContinue
    if ($null -ne $task) {
      Unregister-ScheduledTask -TaskName $TaskLabel -Confirm:$false
      $removedScheduledTask = $true
      Write-Log -Message "Startup scheduled task removed: $TaskLabel"
    }
  }
  catch {
    Write-Log -Level "WARN" -Message "Could not remove scheduled task (continuing): $($_.Exception.Message)"
  }

  if (Test-Path $startupCmdPath) {
    Remove-Item -Path $startupCmdPath -Force
    $removedStartupFile = $true
    Write-Log -Message "Startup folder file removed: $startupCmdPath"
  }

  [ordered]@{
    status = if ($removedScheduledTask -or $removedStartupFile) { "REMOVED" } else { "NOT_FOUND" }
    taskName = $TaskLabel
    removedScheduledTask = $removedScheduledTask
    removedStartupFile = $removedStartupFile
    startupCmdPath = $startupCmdPath
    at = (Get-Date).ToString("o")
  } | ConvertTo-Json -Depth 10
}

function Show-Status {
  param([Parameter(Mandatory = $true)][string]$TaskLabel)

  Import-Module ScheduledTasks -ErrorAction SilentlyContinue | Out-Null

  $state = Read-State
  $ownerLease = Get-OwnerLeaseStatus
  $task = Get-ScheduledTask -TaskName $TaskLabel -ErrorAction SilentlyContinue
  $taskInfo = if ($task) { Get-ScheduledTaskInfo -TaskName $TaskLabel -ErrorAction SilentlyContinue } else { $null }
  $startupCmdPath = Get-StartupCmdPath -ProfileName $Profile -PortNumber $Port

  $gatewayProcs = @(Get-GatewayProcessSnapshot -ProfileName $Profile -PortNumber $Port -BindMode $Bind)
  $portListening = Test-PortListening -PortNumber $Port
  $launcherAlive = Resolve-LauncherAlive -State $state
  $restartRequestPending = [bool](Test-Path $restartRequestPath)
  $restartInProgress = [bool](Test-Path $restartInProgressPath)
  $resumeRequestStatusValue = ""
  $resumeRequestPending = [bool](Test-Path $resumeRequestPath)
  if ($resumeRequestPending) {
    $resumeStatusProbe = Read-ResumeRequest
    if ($null -ne $resumeStatusProbe -and $resumeStatusProbe.Contains("status") -and -not [string]::IsNullOrWhiteSpace([string]$resumeStatusProbe.status)) {
      $resumeRequestStatusValue = ([string]$resumeStatusProbe.status).Trim().ToLowerInvariant()
      if ($resumeRequestStatusValue -notin @("pending", "retrying")) {
        $resumeRequestPending = $false
      }
    }
  }

  [ordered]@{
    status = "OK"
    profile = $Profile
    port = $Port
    bind = $Bind
    startup = [ordered]@{
      mode = if ($task) { "scheduled_task" } elseif (Test-Path $startupCmdPath) { "startup_folder" } else { "none" }
      scheduledTaskExists = [bool]($task -ne $null)
      scheduledTaskState = if ($taskInfo) { $taskInfo.State.ToString() } else { $null }
      lastRunTime = if ($taskInfo) { $taskInfo.LastRunTime } else { $null }
      nextRunTime = if ($taskInfo) { $taskInfo.NextRunTime } else { $null }
      startupCmdPath = $startupCmdPath
      startupCmdExists = (Test-Path $startupCmdPath)
    }
    runtime = [ordered]@{
      gatewayProcessCount = $gatewayProcs.Count
      portListening = $portListening
      launcherAlive = $launcherAlive
      resumeRequestPending = $resumeRequestPending
      resumeRequestStatus = $resumeRequestStatusValue
      resumeRequestPath = $resumeRequestPath
      restartRequestPending = $restartRequestPending
      restartInProgress = $restartInProgress
      restartRequestPath = $restartRequestPath
      restartInProgressPath = $restartInProgressPath
      restartCompletedPath = $restartCompletedPath
      restartFailedPath = $restartFailedPath
      resumeDispatchPath = $resumeDispatchPath
      lastResumeRequestId = if ($state.Contains("lastResumeRequestId")) { $state.lastResumeRequestId } else { $null }
      lastResumeDispatchAt = if ($state.Contains("lastResumeDispatchAt")) { $state.lastResumeDispatchAt } else { $null }
      lastResumeDispatchOk = if ($state.Contains("lastResumeDispatchOk")) { $state.lastResumeDispatchOk } else { $null }
      statePath = $statePath
      logPath = $logPath
    }
    ownerLease = $ownerLease
    at = (Get-Date).ToString("o")
  } | ConvertTo-Json -Depth 12
}

if ($InstallStartup.IsPresent) {
  Install-StartupTask -ScriptPath $MyInvocation.MyCommand.Path -TaskLabel $TaskName -StartNow:$StartTaskNow
  return
}

if ($RemoveStartup.IsPresent) {
  Remove-StartupTask -TaskLabel $TaskName
  return
}

if ($Status.IsPresent) {
  Show-Status -TaskLabel $TaskName
  return
}

$mutexName = "Local\OpenClawGatewayPortGuardian-$Profile-$Port"
$createdNew = $false
$mutex = New-Object System.Threading.Mutex($false, $mutexName, [ref]$createdNew)
$lockTaken = $false

try {
  $lockTaken = $mutex.WaitOne(0)
  if (-not $lockTaken) {
    Write-Log -Level "INFO" -Message "Another guardian instance is already active for profile=$Profile port=$Port"
    [ordered]@{
      status = "ALREADY_RUNNING"
      profile = $Profile
      port = $Port
      bind = $Bind
      at = (Get-Date).ToString("o")
    } | ConvertTo-Json -Depth 10
    return
  }

  Write-Log -Message "Guardian loop started (profile=$Profile, port=$Port, bind=$Bind, pollMs=$PollMilliseconds, cooldownSec=$LaunchCooldownSeconds, healthIntervalSec=$HealthCheckIntervalSeconds, healthFailureThreshold=$HealthFailureThreshold, postLaunchGraceSec=$PostLaunchHealthGraceSeconds)"

  while ($true) {
    $state = Read-State
    $ownerLease = Get-OwnerLeaseStatus
    $gatewayProcs = @(Get-GatewayProcessSnapshot -ProfileName $Profile -PortNumber $Port -BindMode $Bind)
    $portListening = Test-PortListening -PortNumber $Port
    $launcherAlive = Resolve-LauncherAlive -State $state
    $restartRequestPending = [bool](Test-Path $restartRequestPath)
    $restartInProgress = [bool](Test-Path $restartInProgressPath)
    $gatewayHealthy = $false
    $healthCheckMode = if ($portListening) { "port-listening" } else { "port-missing" }
    $healthProbeReason = ""
    $healthProbeError = ""
    $healthProbeExitCode = $null
    $healthProbeDurationMs = $null
    $hardHealthFailure = $false

    if (-not [bool]$ownerLease.localActivationAllowed) {
      $state["lastCheckAt"] = (Get-Date).ToString("o")
      $state["gatewayProcessCount"] = $gatewayProcs.Count
      $state["portListening"] = $portListening
      $state["gatewayHealthy"] = $false
      $state["launcherAlive"] = $false
      $state["ownerLease"] = $ownerLease
      $state["summary"] = "Gateway guardian standby under owner lease."
      $state["standbyReason"] = [string]$ownerLease.summary
      Write-State -State $state
      if ($Once.IsPresent) {
        [ordered]@{
          status = "STANDBY"
          profile = $Profile
          port = $Port
          bind = $Bind
          ownerLease = $ownerLease
          at = (Get-Date).ToString("o")
        } | ConvertTo-Json -Depth 12
        return
      }
      Start-Sleep -Milliseconds $PollMilliseconds
      continue
    }

    if (-not $launcherAlive -and $state.Contains("launcherWindowPid")) {
      $state["launcherWindowPid"] = $null
    }
    if (-not $launcherAlive -and $state.Contains("restartProcessorPid")) {
      $state["restartProcessorPid"] = $null
    }

    $lastLaunchAt = Get-StateDateTimeUtc -State $state -Key "lastLaunchAt"
    $lastHealthProbeAt = Get-StateDateTimeUtc -State $state -Key "lastHealthProbeAt"

    $cooldownReady = $true
    if ($null -ne $lastLaunchAt) {
      $elapsedSec = ((Get-Date).ToUniversalTime() - $lastLaunchAt).TotalSeconds
      $cooldownReady = ($elapsedSec -ge $LaunchCooldownSeconds)
    }

    $consecutiveHealthFailures = 0
    if ($state.Contains("consecutiveHealthFailures") -and $null -ne $state.consecutiveHealthFailures) {
      try {
        $consecutiveHealthFailures = [int]$state.consecutiveHealthFailures
      }
      catch {
        $consecutiveHealthFailures = 0
      }
    }

    $gatewayHealthy = $portListening
    if (-not $portListening) {
      $consecutiveHealthFailures = 0
      $healthCheckMode = "port-missing"
    }
    else {
      $withinLaunchGrace = $false
      if ($null -ne $lastLaunchAt) {
        $secondsSinceLaunch = ((Get-Date).ToUniversalTime() - $lastLaunchAt).TotalSeconds
        $withinLaunchGrace = ($secondsSinceLaunch -lt $PostLaunchHealthGraceSeconds)
      }

      if ($withinLaunchGrace) {
        $consecutiveHealthFailures = 0
        $gatewayHealthy = $true
        $healthCheckMode = "launch-grace"
      }
      else {
        $probeDue = ($null -eq $lastHealthProbeAt) -or ((((Get-Date).ToUniversalTime()) - $lastHealthProbeAt).TotalSeconds -ge $HealthCheckIntervalSeconds)
        if ($probeDue) {
          $healthProbe = Invoke-GatewayHealthProbe -ProfileName $Profile
          $state["lastHealthProbeAt"] = (Get-Date).ToString("o")
          $state["lastHealthProbeReason"] = [string]$healthProbe.reason
          $state["lastHealthProbeError"] = [string]$healthProbe.error
          $state["lastHealthProbeExitCode"] = [int]$healthProbe.exitCode
          $state["lastHealthProbeDurationMs"] = [int]$healthProbe.durationMs
          $healthProbeReason = [string]$healthProbe.reason
          $healthProbeError = [string]$healthProbe.error
          $healthProbeExitCode = [int]$healthProbe.exitCode
          $healthProbeDurationMs = [int]$healthProbe.durationMs

          if ([bool]$healthProbe.healthy) {
            $consecutiveHealthFailures = 0
            $gatewayHealthy = $true
            $healthCheckMode = "probed-healthy"
            $state["lastHealthyAt"] = (Get-Date).ToString("o")
          }
          else {
            $consecutiveHealthFailures += 1
            $gatewayHealthy = $true
            $healthCheckMode = "probed-failed"
            Write-Log -Level "WARN" -Message "Gateway health probe failed without immediate restart (reason=$healthProbeReason exitCode=$healthProbeExitCode durationMs=$healthProbeDurationMs consecutiveFailures=$consecutiveHealthFailures/$HealthFailureThreshold error=$healthProbeError)."

            if ($consecutiveHealthFailures -ge $HealthFailureThreshold) {
              Start-Sleep -Milliseconds $ConfirmFailureDelayMilliseconds
              $confirmProbe = Invoke-GatewayHealthProbe -ProfileName $Profile
              $state["lastHealthProbeAt"] = (Get-Date).ToString("o")
              $state["lastHealthProbeReason"] = [string]$confirmProbe.reason
              $state["lastHealthProbeError"] = [string]$confirmProbe.error
              $state["lastHealthProbeExitCode"] = [int]$confirmProbe.exitCode
              $state["lastHealthProbeDurationMs"] = [int]$confirmProbe.durationMs
              $healthProbeReason = [string]$confirmProbe.reason
              $healthProbeError = [string]$confirmProbe.error
              $healthProbeExitCode = [int]$confirmProbe.exitCode
              $healthProbeDurationMs = [int]$confirmProbe.durationMs

              if ([bool]$confirmProbe.healthy) {
                $consecutiveHealthFailures = 0
                $gatewayHealthy = $true
                $healthCheckMode = "confirm-recovered"
                $state["lastHealthyAt"] = (Get-Date).ToString("o")
                Write-Log -Message "Gateway confirm probe recovered after prior failure; suppressing restart (durationMs=$healthProbeDurationMs)."
              }
              else {
                $gatewayHealthy = $false
                $hardHealthFailure = $true
                $healthCheckMode = "confirm-failed"
                Write-Log -Level "ERROR" -Message "Gateway health confirm probe stayed unhealthy; restart will be requested (reason=$healthProbeReason exitCode=$healthProbeExitCode durationMs=$healthProbeDurationMs consecutiveFailures=$consecutiveHealthFailures error=$healthProbeError)."
              }
            }
          }
        }
        else {
          $gatewayHealthy = $true
          $healthCheckMode = "probe-cached"
        }
      }
    }

    $missingGateway = (-not $portListening)
    $shouldLaunch = (
      ($missingGateway -or $hardHealthFailure) -and
      (-not $launcherAlive) -and
      (-not $restartRequestPending) -and
      (-not $restartInProgress) -and
      $cooldownReady
    )

    if ($shouldLaunch) {
      try {
        $launchReason = if ($hardHealthFailure) {
          "guardian_detected_unhealthy_live_gateway"
        }
        else {
          "guardian_detected_missing_gateway"
        }
        $restartRequest = Start-GatewayLauncherProcess -ProfileName $Profile -PortNumber $Port -BindMode $Bind -Reason $launchReason
        $launchCount = 0
        if ($state.Contains("launchCount") -and $null -ne $state.launchCount) {
          $launchCount = [int]$state.launchCount
        }

        $state["restartProcessorPid"] = [int]$restartRequest.launcherPid
        $state["launcherWindowPid"] = $null
        $state["lastLaunchAt"] = (Get-Date).ToString("o")
        $state["launchCount"] = ($launchCount + 1)
        $state["restartRequestPending"] = $true
        $state["restartRequestStatus"] = "requested"
        $state["restartRequestId"] = [string]$restartRequest.requestId
        $state["lastRestartRequestId"] = [string]$restartRequest.requestId

        Write-Log -Message "Requested hidden gateway restart launcherPid=$($restartRequest.launcherPid) requestId=$($restartRequest.requestId) reason=$launchReason (profile=$Profile port=$Port bind=$Bind)"
      }
      catch {
        Write-Log -Level "ERROR" -Message "Gateway restart request failed: $($_.Exception.Message)"
      }
    }

    $resumeRequest = Read-ResumeRequest
    if ($null -ne $resumeRequest) {
      $resumeStatus = if ($resumeRequest.Contains("status") -and -not [string]::IsNullOrWhiteSpace([string]$resumeRequest.status)) { ([string]$resumeRequest.status).Trim().ToLowerInvariant() } else { "pending" }
      $requestProfile = if ($resumeRequest.Contains("profile")) { [string]$resumeRequest.profile } else { "" }
      $requestPort = if ($resumeRequest.Contains("port")) { [int]$resumeRequest.port } else { 0 }
      $profileMatches = ([string]::IsNullOrWhiteSpace($requestProfile) -or ($requestProfile -eq $Profile))
      $portMatches = ($requestPort -eq 0 -or $requestPort -eq $Port)

      $requestId = if ($resumeRequest.Contains("requestId") -and -not [string]::IsNullOrWhiteSpace([string]$resumeRequest.requestId)) { [string]$resumeRequest.requestId } else { "" }

      if ($resumeStatus -notin @("pending", "retrying")) {
        Write-Log -Message "Ignoring terminal resume request state and clearing file (requestId=$requestId status=$resumeStatus)."
        Remove-ResumeRequest

        $state["resumeRequestPending"] = $false
        $state["resumeRequestStatus"] = "$resumeStatus-cleared"
        $state["resumeRequestId"] = $null
        $state["lastResumeRequestId"] = $requestId
      }
      elseif ($profileMatches -and $portMatches) {
        $attemptCount = if ($resumeRequest.Contains("attemptCount")) { [int]$resumeRequest.attemptCount } else { 0 }
        $requestedMaxAttempts = if ($resumeRequest.Contains("maxAttempts") -and [int]$resumeRequest.maxAttempts -gt 0) { [int]$resumeRequest.maxAttempts } else { 3 }
        $maxAttempts = [Math]::Min([Math]::Max($requestedMaxAttempts, 1), 3)
        $requestedRetryDelaySeconds = if ($resumeRequest.Contains("retryDelaySeconds") -and [int]$resumeRequest.retryDelaySeconds -gt 0) { [int]$resumeRequest.retryDelaySeconds } else { 10 }
        $retryDelaySeconds = [Math]::Min([Math]::Max($requestedRetryDelaySeconds, 5), 60)

        $resumeSessionFilePath = if ($resumeRequest.Contains("mainSessionFilePath") -and -not [string]::IsNullOrWhiteSpace([string]$resumeRequest.mainSessionFilePath)) { [string]$resumeRequest.mainSessionFilePath } else { "" }
        $baselineAssistantEpochMs = if ($resumeRequest.Contains("baselineAssistantEpochMs")) { [int64]$resumeRequest.baselineAssistantEpochMs } else { 0 }
        $observeNotBeforeEpochMs = if ($resumeRequest.Contains("observeNotBeforeEpochMs")) { [int64]$resumeRequest.observeNotBeforeEpochMs } else { 0 }
        $resumeObservedPreDispatch = Test-ResumeObservedAfterBaseline -SessionFilePath $resumeSessionFilePath -BaselineEpochMs $baselineAssistantEpochMs -NotBeforeEpochMs $observeNotBeforeEpochMs

        $nextAttemptReady = $true
        if ($resumeRequest.Contains("nextAttemptAt") -and -not [string]::IsNullOrWhiteSpace([string]$resumeRequest.nextAttemptAt)) {
          try {
            $nextAttemptUtc = [DateTimeOffset]::Parse([string]$resumeRequest.nextAttemptAt).UtcDateTime
            $nextAttemptReady = ((Get-Date).ToUniversalTime() -ge $nextAttemptUtc)
          }
          catch {
            $nextAttemptReady = $true
          }
        }

        if ($resumeObservedPreDispatch.observed) {
          Write-Log -Message "Resume request already satisfied by existing meaningful assistant turn; clearing request (requestId=$requestId baselineEpochMs=$baselineAssistantEpochMs latestEpochMs=$($resumeObservedPreDispatch.latest.epochMs))."
          Remove-ResumeRequest

          $state["resumeRequestPending"] = $false
          $state["resumeRequestStatus"] = "already-observed-cleared"
          $state["resumeRequestId"] = $null
          $state["lastResumeRequestId"] = $requestId
          $state["lastResumeDispatchOk"] = $true
          $state["lastResumeDispatchReason"] = "already-observed-before-dispatch"
        }
        elseif ($attemptCount -ge $maxAttempts) {
          Write-Log -Level "WARN" -Message "Resume request reached max attempts and is being cleared (requestId=$requestId attempts=$attemptCount/$maxAttempts requestedMaxAttempts=$requestedMaxAttempts)."
          Remove-ResumeRequest

          $state["resumeRequestPending"] = $false
          $state["resumeRequestStatus"] = "max-attempts-reached-cleared"
          $state["resumeRequestId"] = $null
          $state["lastResumeRequestId"] = $requestId
        }
        else {
          if ($gatewayHealthy -and $nextAttemptReady) {
            $sessionId = if ($resumeRequest.Contains("sessionId") -and -not [string]::IsNullOrWhiteSpace([string]$resumeRequest.sessionId)) { [string]$resumeRequest.sessionId } else { "agent:main:main" }
            $resumeText = if ($resumeRequest.Contains("resumeText") -and -not [string]::IsNullOrWhiteSpace([string]$resumeRequest.resumeText)) { [string]$resumeRequest.resumeText } else { "Gateway restart complete. Resume pending task." }
            $agentTimeoutSeconds = if ($resumeRequest.Contains("agentTimeoutSeconds") -and [int]$resumeRequest.agentTimeoutSeconds -gt 0) { [int]$resumeRequest.agentTimeoutSeconds } else { 120 }
            $hardTimeoutSeconds = if ($resumeRequest.Contains("hardTimeoutSeconds") -and [int]$resumeRequest.hardTimeoutSeconds -gt 0) { [int]$resumeRequest.hardTimeoutSeconds } else { 180 }

            $forceThinkingLevel = ""
            if ($resumeRequest.Contains("forceThinkingLevel") -and -not [string]::IsNullOrWhiteSpace([string]$resumeRequest.forceThinkingLevel)) {
              $candidateThinking = ([string]$resumeRequest.forceThinkingLevel).Trim().ToLowerInvariant()
              if ($candidateThinking -in @("off", "minimal", "low", "medium", "high", "xhigh")) {
                $forceThinkingLevel = $candidateThinking
              }
            }

            $sessionLockPath = if ($resumeRequest.Contains("mainSessionLockPath") -and -not [string]::IsNullOrWhiteSpace([string]$resumeRequest.mainSessionLockPath)) { [string]$resumeRequest.mainSessionLockPath } else { "" }
            $lockPresent = (-not [string]::IsNullOrWhiteSpace($sessionLockPath) -and (Test-Path $sessionLockPath))

            $thinkingInvoke = $null
            if (-not [string]::IsNullOrWhiteSpace($forceThinkingLevel)) {
              $thinkingCommand = "/t $forceThinkingLevel"
              $thinkingInvoke = Invoke-ResumeAgentCommand -ProfileName $Profile -SessionId $sessionId -Message $thinkingCommand -AgentTimeoutSeconds $agentTimeoutSeconds -HardTimeoutSeconds $hardTimeoutSeconds
              if ($thinkingInvoke.ok) {
                Write-Log -Message "Resume pre-dispatch thinking level command succeeded (requestId=$requestId sessionId=$sessionId level=$forceThinkingLevel)."
              }
              else {
                Write-Log -Level "WARN" -Message "Resume pre-dispatch thinking level command failed (requestId=$requestId sessionId=$sessionId level=$forceThinkingLevel reason=$($thinkingInvoke.reason))."
              }
            }

            $dispatchAttemptEpochMs = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
            $invoke = Invoke-ResumeAgentCommand -ProfileName $Profile -SessionId $sessionId -Message $resumeText -AgentTimeoutSeconds $agentTimeoutSeconds -HardTimeoutSeconds $hardTimeoutSeconds
            $attemptCount += 1

            $dispatch = [ordered]@{
              at = (Get-Date).ToString("o")
              profile = $Profile
              port = $Port
              requestId = $requestId
              requestPath = $resumeRequestPath
              requestAttempt = $attemptCount
              maxAttempts = $maxAttempts
              requestedMaxAttempts = $requestedMaxAttempts
              retryDelaySeconds = $retryDelaySeconds
              baselineAssistantEpochMs = $baselineAssistantEpochMs
              dispatchAttemptEpochMs = $dispatchAttemptEpochMs
              sessionLockPath = $sessionLockPath
              sessionLockPresent = $lockPresent
              forceThinkingLevel = $forceThinkingLevel
              thinkingInvoke = $thinkingInvoke
              invoke = $invoke
            }
            Write-ResumeDispatchArtifact -Object $dispatch

            if ($invoke.ok) {
              Write-Log -Message "Resume request dispatched (requestId=$requestId sessionId=$sessionId attempt=$attemptCount lockPresent=$lockPresent)."
              Remove-ResumeRequest

              $state["lastResumeDispatchAt"] = [string]$dispatch.at
              $state["lastResumeDispatchOk"] = $true
              $state["lastResumeRequestId"] = $requestId
              $state["lastResumeSessionId"] = $sessionId
              $state["lastResumeDispatchReason"] = [string]$invoke.reason
              $state["resumeRequestPending"] = $false
              $state["resumeRequestStatus"] = "dispatched"
              $state["resumeRequestId"] = $null
            }
            else {
              $resumeRequest["attemptCount"] = $attemptCount
              $resumeRequest["lastAttemptAt"] = (Get-Date).ToString("o")
              $resumeRequest["lastError"] = [string]$invoke.reason
              $resumeRequest["maxAttempts"] = $maxAttempts
              $resumeRequest["retryDelaySeconds"] = $retryDelaySeconds

              $state["lastResumeDispatchAt"] = [string]$dispatch.at
              $state["lastResumeDispatchOk"] = $false
              $state["lastResumeRequestId"] = $requestId
              $state["lastResumeSessionId"] = $sessionId
              $state["lastResumeDispatchReason"] = [string]$invoke.reason

              $invokeLikelyDelivered = $false
              if ($invoke.parsedOk -and $null -ne $invoke.parsed -and ($invoke.parsed.PSObject.Properties.Name -contains "result") -and $null -ne $invoke.parsed.result) {
                try {
                  if ($invoke.parsed.result.PSObject.Properties.Name -contains "payloads") {
                    $payloads = @($invoke.parsed.result.payloads)
                    if ($payloads.Count -gt 0) {
                      $invokeLikelyDelivered = $true
                    }
                  }
                }
                catch {
                  $invokeLikelyDelivered = $false
                }
              }
              if (-not $invokeLikelyDelivered -and -not [string]::IsNullOrWhiteSpace([string]$invoke.raw) -and ([string]$invoke.raw -match '(?is)"payloads"\s*:')) {
                $invokeLikelyDelivered = $true
              }

              $resumeObservedAfterFailure = [ordered]@{
                observed = $false
                latest = [ordered]@{ epochMs = 0 }
                effectiveFloorEpochMs = [Math]::Max([int64]$baselineAssistantEpochMs, [int64]$dispatchAttemptEpochMs)
              }
              if ($invokeLikelyDelivered) {
                $resumeObservedAfterFailure = Test-ResumeObservedAfterBaseline -SessionFilePath $resumeSessionFilePath -BaselineEpochMs $baselineAssistantEpochMs -NotBeforeEpochMs $dispatchAttemptEpochMs
              }

              if ($invokeLikelyDelivered -and $resumeObservedAfterFailure.observed) {
                Remove-ResumeRequest

                Write-Log -Level "WARN" -Message "Resume invoke reported $($invoke.reason) but meaningful assistant turn is present after dispatch floor; clearing request (requestId=$requestId attempt=$attemptCount/$maxAttempts baselineEpochMs=$baselineAssistantEpochMs floorEpochMs=$($resumeObservedAfterFailure.effectiveFloorEpochMs) latestEpochMs=$($resumeObservedAfterFailure.latest.epochMs))."

                $state["lastResumeDispatchOk"] = $true
                $state["lastResumeDispatchReason"] = "observed-after-failed-invoke"
                $state["resumeRequestPending"] = $false
                $state["resumeRequestStatus"] = "observed-after-failed-invoke-cleared"
                $state["resumeRequestId"] = $null
              }
              elseif ($attemptCount -ge $maxAttempts) {
                $resumeRequest["status"] = "failed"
                $resumeRequest["nextAttemptAt"] = $null
                Write-ResumeRequest -Request $resumeRequest
                Remove-ResumeRequest

                Write-Log -Level "WARN" -Message "Resume request dispatch failed (requestId=$requestId attempt=$attemptCount/$maxAttempts reason=$($invoke.reason) lockPresent=$lockPresent deliveryEvidence=$invokeLikelyDelivered); clearing pending request."

                $state["resumeRequestPending"] = $false
                $state["resumeRequestStatus"] = "failed-max-attempts-cleared"
                $state["resumeRequestId"] = $null
              }
              else {
                $resumeRequest["status"] = "retrying"
                $resumeRequest["nextAttemptAt"] = (Get-Date).AddSeconds($retryDelaySeconds).ToString("o")
                Write-ResumeRequest -Request $resumeRequest

                Write-Log -Level "WARN" -Message "Resume request dispatch failed (requestId=$requestId attempt=$attemptCount/$maxAttempts reason=$($invoke.reason) lockPresent=$lockPresent deliveryEvidence=$invokeLikelyDelivered); retry in $retryDelaySeconds sec."

                $state["resumeRequestPending"] = $true
                $state["resumeRequestStatus"] = [string]$resumeRequest.status
                $state["resumeRequestId"] = $requestId
              }
            }
          }
          else {
            $state["resumeRequestPending"] = $true
            $state["resumeRequestStatus"] = if (-not $gatewayHealthy) { "waiting-gateway-healthy" } else { "waiting-next-attempt-window" }
            $state["resumeRequestId"] = $requestId
          }
        }
      }
      else {
        $state["resumeRequestPending"] = $true
        $state["resumeRequestStatus"] = "profile-port-mismatch"
        $state["resumeRequestId"] = $requestId
      }
    }
    else {
      $state["resumeRequestPending"] = $false
      $state["resumeRequestStatus"] = "none"
      $state["resumeRequestId"] = $null
    }

    $state["lastCheckAt"] = (Get-Date).ToString("o")
    $state["gatewayProcessCount"] = $gatewayProcs.Count
    $state["portListening"] = $portListening
    $state["gatewayHealthy"] = $gatewayHealthy
    $state["healthCheckMode"] = $healthCheckMode
    $state["consecutiveHealthFailures"] = $consecutiveHealthFailures
    if (-not [string]::IsNullOrWhiteSpace($healthProbeReason)) {
      $state["lastHealthProbeReason"] = $healthProbeReason
    }
    if (-not [string]::IsNullOrWhiteSpace($healthProbeError)) {
      $state["lastHealthProbeError"] = $healthProbeError
    }
    if ($null -ne $healthProbeExitCode) {
      $state["lastHealthProbeExitCode"] = $healthProbeExitCode
    }
    if ($null -ne $healthProbeDurationMs) {
      $state["lastHealthProbeDurationMs"] = $healthProbeDurationMs
    }
    $state["launcherAlive"] = Resolve-LauncherAlive -State $state
    $state["restartRequestPending"] = $restartRequestPending
    $state["restartInProgress"] = $restartInProgress
    if (-not [bool]$state["restartRequestPending"] -and -not [bool]$state["restartInProgress"]) {
      $state["restartRequestStatus"] = if ($portListening -and $gatewayHealthy) { "none" } elseif ($portListening) { "waiting-health" } else { "none" }
      if (-not [bool]$state["restartRequestPending"]) {
        $state["restartRequestId"] = $null
      }
    }
    elseif ([bool]$state["restartInProgress"]) {
      $state["restartRequestStatus"] = "in-progress"
    }
    elseif ([bool]$state["restartRequestPending"]) {
      $state["restartRequestStatus"] = "requested"
    }
    $state["profile"] = $Profile
    $state["port"] = $Port
    $state["bind"] = $Bind

    Write-State -State $state

    if ($Once.IsPresent) {
      [ordered]@{
        status = "ONCE_COMPLETE"
        profile = $Profile
        port = $Port
        bind = $Bind
        gatewayProcessCount = $gatewayProcs.Count
        portListening = $portListening
        gatewayHealthy = $gatewayHealthy
        healthCheckMode = $healthCheckMode
        consecutiveHealthFailures = $consecutiveHealthFailures
        launcherAlive = [bool]$state.launcherAlive
        launcherWindowPid = $state.launcherWindowPid
        restartProcessorPid = $state.restartProcessorPid
        restartRequestPending = $restartRequestPending
        restartInProgress = $restartInProgress
        restartRequestPath = $restartRequestPath
        restartInProgressPath = $restartInProgressPath
        at = (Get-Date).ToString("o")
      } | ConvertTo-Json -Depth 10
      return
    }

    Start-Sleep -Milliseconds $PollMilliseconds
  }
}
finally {
  if ($lockTaken) {
    $mutex.ReleaseMutex() | Out-Null
  }
  $mutex.Dispose()
}
