param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$Profile = "fastlane",
  [int]$Port = 18790,
  [string]$Bind = "loopback",
  [string]$Reason = "runtime restart requested",
  [string]$ResumeText = "",
  [ValidateSet("off", "minimal", "low", "medium", "high", "xhigh")][string]$PostRestartThinkingLevel = "xhigh",
  [switch]$DisablePostRestartThinkingLevel,
  [switch]$DisableResumeContextRecap,
  [int]$ResumeContextPreviewChars = 120,
  [ValidateSet("now", "next-heartbeat")][string]$WakeMode = "now",
  [int]$HealthTimeoutSeconds = 120,
  [int]$HealthPollMilliseconds = 750,
  [int]$EventTimeoutMs = 30000,
  [int]$ResumeObserveTimeoutSeconds = 180,
  [int]$ResumeObservePollMilliseconds = 3000,
  [int]$FallbackAgentTimeoutSeconds = 120,
  [int]$FallbackHardTimeoutSeconds = 180,
  [int]$FallbackObserveTimeoutSeconds = 180,
  [int]$FallbackObservePollMilliseconds = 3000,
  [int]$ResumeMaxAttempts = 3,
  [int]$ResumeRetryDelaySeconds = 10,
  [switch]$DisableAgentFallback,
  [switch]$SkipResumeObservation,
  [switch]$DryRun
)

$ErrorActionPreference = "Stop"
if ($PSVersionTable.PSVersion.Major -ge 7) {
  $PSNativeCommandUseErrorActionPreference = $false
}

$lifecycleDir = Join-Path $WorkspaceRoot "brain\_state\lifecycle"
$artifactPath = Join-Path $lifecycleDir "gateway-restart-autoresume-last.json"
$eventsPath = Join-Path $lifecycleDir "gateway-lifecycle-events.jsonl"
$resumeRequestPath = Join-Path $lifecycleDir "gateway-resume-request.json"
$restartRequestPath = Join-Path $lifecycleDir "gateway-restart-request.json"
$restartCompletedPath = Join-Path $lifecycleDir "gateway-restart-completed.json"
$restartFailedPath = Join-Path $lifecycleDir "gateway-restart-failed.json"
$gatewayHealthCommonPath = Join-Path $PSScriptRoot "gateway-health-common.ps1"
$guardianScriptPath = Join-Path $WorkspaceRoot "brain\tools\gateway-port-guardian.ps1"
$restartProcessorScriptPath = Join-Path $WorkspaceRoot "brain\tools\process_gateway_restart_request.ps1"
$fastlaneCliScriptPath = Join-Path $PSScriptRoot "openclaw-fastlane-cli.ps1"

New-Item -ItemType Directory -Path $lifecycleDir -Force | Out-Null

if (-not (Test-Path -LiteralPath $gatewayHealthCommonPath)) {
  throw "Gateway health helper missing: $gatewayHealthCommonPath"
}
. $gatewayHealthCommonPath

function Assert-FastlaneProfileName {
  param([Parameter(Mandatory = $true)][string]$ProfileName)

  if ($ProfileName -ne "fastlane") {
    throw "gateway-restart-autoresume.ps1 is fastlane-only for ME-ANNA runtime; profile '$ProfileName' is not supported in this path."
  }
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
    [Parameter(Mandatory = $true)][string[]]$OpenClawArguments,
    [string]$WorkingDirectory,
    [string]$RedirectStandardOutput,
    [string]$RedirectStandardError
  )

  Assert-FastlaneProfileName -ProfileName $ProfileName

  $startParams = @{
    FilePath = "powershell.exe"
    ArgumentList = (Get-FastlaneCliProcessArgumentList -OpenClawArguments $OpenClawArguments)
    PassThru = $true
  }

  if (-not [string]::IsNullOrWhiteSpace($WorkingDirectory)) {
    $startParams.WorkingDirectory = $WorkingDirectory
  }
  if (-not [string]::IsNullOrWhiteSpace($RedirectStandardOutput)) {
    $startParams.RedirectStandardOutput = $RedirectStandardOutput
  }
  if (-not [string]::IsNullOrWhiteSpace($RedirectStandardError)) {
    $startParams.RedirectStandardError = $RedirectStandardError
  }

  return Start-Process @startParams
}

function Invoke-FastlaneCliWithTimeout {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][string[]]$OpenClawArguments,
    [Parameter(Mandatory = $true)][int]$TimeoutSeconds
  )

  Assert-FastlaneProfileName -ProfileName $ProfileName

  $stdoutPath = [System.IO.Path]::GetTempFileName()
  $stderrPath = [System.IO.Path]::GetTempFileName()
  $timedOut = $false
  $killed = $false
  $exitCode = -1

  try {
    $proc = Start-FastlaneCliProcess `
      -ProfileName $ProfileName `
      -OpenClawArguments $OpenClawArguments `
      -RedirectStandardOutput $stdoutPath `
      -RedirectStandardError $stderrPath

    $deadline = (Get-Date).AddSeconds([Math]::Max(1, $TimeoutSeconds))
    while ((Get-Date) -lt $deadline) {
      Start-Sleep -Milliseconds 300
      try {
        $proc.Refresh()
      }
      catch {
        # ignore refresh failures
      }
      if ($proc.HasExited) {
        break
      }
    }

    try {
      $proc.Refresh()
    }
    catch {
      # ignore refresh failures
    }

    if (-not $proc.HasExited) {
      $timedOut = $true
      try {
        & taskkill /PID $proc.Id /T /F | Out-Null
        $killed = $true
      }
      catch {
        # ignore kill failures
      }
    }

    Start-Sleep -Milliseconds 200
    try {
      $proc.Refresh()
    }
    catch {
      # ignore refresh failures
    }

    if ($proc.HasExited) {
      $exitCode = [int]$proc.ExitCode
    }

    $stdout = if (Test-Path $stdoutPath) { Get-Content -Path $stdoutPath -Raw -ErrorAction SilentlyContinue } else { "" }
    $stderr = if (Test-Path $stderrPath) { Get-Content -Path $stderrPath -Raw -ErrorAction SilentlyContinue } else { "" }
    $raw = (@($stdout, $stderr) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }) -join [Environment]::NewLine

    return [ordered]@{
      raw = $raw
      exitCode = $exitCode
      timedOut = $timedOut
      killed = $killed
    }
  }
  finally {
    Remove-Item -Path $stdoutPath -Force -ErrorAction SilentlyContinue
    Remove-Item -Path $stderrPath -Force -ErrorAction SilentlyContinue
  }
}

function Write-Artifact {
  param([Parameter(Mandatory = $true)]$Object)

  $json = $Object | ConvertTo-Json -Depth 12
  Set-Content -Path $artifactPath -Value $json -Encoding UTF8
}

function Write-ResumeRequest {
  param([Parameter(Mandatory = $true)]$Object)

  $json = $Object | ConvertTo-Json -Depth 12
  Set-Content -Path $resumeRequestPath -Value $json -Encoding UTF8
}

function Write-RestartRequest {
  param([Parameter(Mandatory = $true)]$Object)

  $json = $Object | ConvertTo-Json -Depth 12
  Set-Content -Path $restartRequestPath -Value $json -Encoding UTF8
}

function Read-JsonFile {
  param([Parameter(Mandatory = $true)][string]$Path)

  if (-not (Test-Path -LiteralPath $Path)) {
    return $null
  }

  try {
    $raw = Get-Content -Path $Path -Raw -Encoding UTF8 -ErrorAction Stop
    if ([string]::IsNullOrWhiteSpace($raw)) {
      return $null
    }
    return $raw | ConvertFrom-Json
  }
  catch {
    return $null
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

function Remove-PathIfExists {
  param([Parameter(Mandatory = $true)][string]$Path)

  if (Test-Path -LiteralPath $Path) {
    Remove-Item -Path $Path -Force -ErrorAction SilentlyContinue
  }
}

function Write-LifecycleEvent {
  param(
    [Parameter(Mandatory = $true)][string]$EventType,
    [string]$RequestId = "",
    [string]$Summary = "",
    [string]$ReasonText = "",
    [string]$Result = "",
    [string]$HealthState = ""
  )

  $event = [ordered]@{
    eventType = $EventType
    createdAt = (Get-Date).ToString("o")
    requestId = $RequestId
    triggerSource = "gateway-restart-autoresume"
    profile = $Profile
    port = $Port
    result = $Result
    healthState = $HealthState
    summary = $Summary
    reason = $ReasonText
  }

  Append-JsonLine -Path $eventsPath -Object $event
}

function Reconcile-PendingResumeRequest {
  param(
    [string]$DefaultSessionFilePath = "",
    [int64]$DefaultBaselineAssistantEpochMs = 0
  )

  $existing = Read-JsonFile -Path $resumeRequestPath
  if ($null -eq $existing) {
    return [ordered]@{
      existed = $false
    }
  }

  $existingRequestId = if ($existing.requestId) { [string]$existing.requestId } else { "" }
  $sessionFilePath = if ($existing.mainSessionFilePath) { [string]$existing.mainSessionFilePath } else { $DefaultSessionFilePath }
  $baselineAssistantEpochMs = if ($existing.baselineAssistantEpochMs) { [int64]$existing.baselineAssistantEpochMs } else { [int64]$DefaultBaselineAssistantEpochMs }
  $notBeforeEpochMs = if ($existing.observeNotBeforeEpochMs) { [int64]$existing.observeNotBeforeEpochMs } else { 0 }
  $observed = Test-ResumeObservedAfterBaseline -SessionFilePath $sessionFilePath -BaselineEpochMs $baselineAssistantEpochMs -NotBeforeEpochMs $notBeforeEpochMs

  $outcome = if ($observed.observed) { "already_satisfied" } else { "classified_cleanup" }
  $reasonText = if ($observed.observed) { "preexisting_resume_request_already_satisfied" } else { "superseded_by_new_restart" }
  $summary = if ($observed.observed) {
    "Cleared stale pending resume request because a meaningful assistant turn was already present."
  }
  else {
    "Cleared stale pending resume request before starting a fresh restart."
  }

  Remove-PathIfExists -Path $resumeRequestPath
  Write-LifecycleEvent -EventType "resume_request_reconciled" -RequestId $existingRequestId -Summary $summary -ReasonText $reasonText -Result $outcome -HealthState "cleanup"

  return [ordered]@{
    existed = $true
    requestId = $existingRequestId
    outcome = $outcome
    reason = $reasonText
    observed = [bool]$observed.observed
    latestAssistantEpochMs = if ($observed.latest) { [int64]$observed.latest.epochMs } else { 0 }
  }
}

function Finalize-ResumeRequest {
  param(
    [Parameter(Mandatory = $true)][string]$TerminalStatus,
    [Parameter(Mandatory = $true)][string]$TerminalOutcome,
    [Parameter(Mandatory = $true)][string]$TerminalReason
  )

  $existing = Read-JsonFile -Path $resumeRequestPath
  if ($null -eq $existing) {
    return $true
  }

  $existing | Add-Member -NotePropertyName "status" -NotePropertyValue $TerminalStatus -Force
  $existing | Add-Member -NotePropertyName "terminalOutcome" -NotePropertyValue $TerminalOutcome -Force
  $existing | Add-Member -NotePropertyName "terminalReason" -NotePropertyValue $TerminalReason -Force
  $existing | Add-Member -NotePropertyName "completedAt" -NotePropertyValue ((Get-Date).ToString("o")) -Force

  try {
    Write-ResumeRequest -Object $existing
    return $true
  }
  catch {
    return $false
  }
}

function Test-ResumeRequestPending {
  $existing = Read-JsonFile -Path $resumeRequestPath
  if ($null -eq $existing) {
    return $false
  }

  $status = if ($existing.status) { ([string]$existing.status).Trim().ToLowerInvariant() } else { "pending" }
  return ($status -in @("pending", "retrying"))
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

function Get-GuardianProcessSnapshot {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber
  )

  $profileRx = ('-Profile\s+"?{0}"?' -f [regex]::Escape($ProfileName))
  $portRx = ('-Port\s+{0}' -f $PortNumber)

  Get-CimInstance Win32_Process |
    Where-Object {
      $cmd = $_.CommandLine
      $cmd -and
      $cmd -match "gateway-port-guardian\.ps1" -and
      $cmd -match $profileRx -and
      $cmd -match $portRx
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

function Test-GatewayHealthy {
  param([Parameter(Mandatory = $true)][string]$ProfileName)

  $probe = Invoke-CompositeGatewayHealthProbe `
    -ProfileName $ProfileName `
    -PortNumber $Port `
    -BindMode $Bind `
    -CliStatusInvoker {
      param($InnerProfile)
      Invoke-FastlaneCli -ProfileName $InnerProfile -OpenClawArguments @("status", "--json")
    }
  return [bool]$probe.healthy
}

function Wait-ForGatewayHealth {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$TimeoutSeconds,
    [Parameter(Mandatory = $true)][int]$PollMilliseconds
  )

  $result = Wait-ForCompositeGatewayHealth `
    -ProfileName $ProfileName `
    -PortNumber $Port `
    -BindMode $Bind `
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
    [Parameter(Mandatory = $true)][int]$PollMilliseconds
  )

  return (Wait-ForGatewayHealth -ProfileName $ProfileName -TimeoutSeconds 12 -PollMilliseconds $PollMilliseconds)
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

function Invoke-RestartProcessor {
  param(
    [Parameter(Mandatory = $true)][string]$WorkspacePath,
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$TimeoutSeconds,
    [Parameter(Mandatory = $true)][int]$PollMilliseconds
  )

  if (-not (Test-Path -LiteralPath $restartProcessorScriptPath)) {
    throw "Restart processor missing: $restartProcessorScriptPath"
  }

  $stdoutPath = [System.IO.Path]::GetTempFileName()
  $stderrPath = [System.IO.Path]::GetTempFileName()
  try {
    $proc = Start-Process -FilePath "powershell.exe" `
      -ArgumentList @(
        "-NoProfile",
        "-ExecutionPolicy", "Bypass",
        "-File", ('"{0}"' -f $restartProcessorScriptPath),
        "-WorkspaceRoot", ('"{0}"' -f $WorkspacePath),
        "-Profile", $ProfileName,
        "-HealthTimeoutSeconds", "$TimeoutSeconds",
        "-PollMilliseconds", "$PollMilliseconds"
      ) `
      -PassThru `
      -RedirectStandardOutput $stdoutPath `
      -RedirectStandardError $stderrPath

    $processorTimeoutSeconds = [Math]::Max(30, ($TimeoutSeconds + 30))
    $deadline = (Get-Date).AddSeconds($processorTimeoutSeconds)
    $timedOut = $false
    while ((Get-Date) -lt $deadline) {
      Start-Sleep -Milliseconds 300
      try {
        $proc.Refresh()
      }
      catch {
        # ignore refresh failures
      }
      if ($proc.HasExited) {
        break
      }
    }

    try {
      $proc.Refresh()
    }
    catch {
      # ignore refresh failures
    }

    if (-not $proc.HasExited) {
      $timedOut = $true
      try {
        & taskkill /PID $proc.Id /T /F | Out-Null
      }
      catch {
        # ignore kill failures
      }
      Start-Sleep -Milliseconds 200
      try {
        $proc.Refresh()
      }
      catch {
        # ignore refresh failures
      }
    }

    $stdout = if (Test-Path $stdoutPath) { Get-Content -Path $stdoutPath -Raw -Encoding UTF8 -ErrorAction SilentlyContinue } else { "" }
    $stderr = if (Test-Path $stderrPath) { Get-Content -Path $stderrPath -Raw -Encoding UTF8 -ErrorAction SilentlyContinue } else { "" }
    $raw = (@($stdout, $stderr) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }) -join [Environment]::NewLine
    $parsed = $null
    $parsedOk = $false
    if (-not [string]::IsNullOrWhiteSpace($raw)) {
      $attempt = Try-ParseJsonAny -RawText $raw
      $parsedOk = [bool]$attempt.ok
      $parsed = $attempt.value
    }

    return [ordered]@{
      exitCode = if ($proc.HasExited) { [int]$proc.ExitCode } else { -1 }
      timedOut = $timedOut
      raw = $raw
      parsedOk = $parsedOk
      parsed = $parsed
    }
  }
  finally {
    Remove-Item -Path $stdoutPath -Force -ErrorAction SilentlyContinue
    Remove-Item -Path $stderrPath -Force -ErrorAction SilentlyContinue
  }
}

function Get-MainSessionInfo {
  param([Parameter(Mandatory = $true)][string]$ProfileName)

  $sessionKey = "agent:main:main"
  $stateRoot = Join-Path $env:USERPROFILE ".openclaw-$ProfileName"
  $sessionsDir = Join-Path $stateRoot "agents\main\sessions"
  $indexPath = Join-Path $sessionsDir "sessions.json"

  $result = [ordered]@{
    sessionKey = $sessionKey
    sessionId = ""
    filePath = ""
    lastChannel = ""
    channel = ""
    deliveryContextChannel = ""
    indexPath = $indexPath
  }

  if (-not (Test-Path $indexPath)) {
    return $result
  }

  try {
    $index = Get-Content -Path $indexPath -Raw -Encoding UTF8 | ConvertFrom-Json
  }
  catch {
    return $result
  }

  $entry = $null
  if ($index.PSObject.Properties.Name -contains $sessionKey) {
    $entry = $index.$sessionKey
  }
  if ($null -eq $entry) {
    return $result
  }

  if (-not [string]::IsNullOrWhiteSpace([string]$entry.sessionId)) {
    $result.sessionId = [string]$entry.sessionId
  }
  if (-not [string]::IsNullOrWhiteSpace([string]$entry.lastChannel)) {
    $result.lastChannel = [string]$entry.lastChannel
  }
  if (-not [string]::IsNullOrWhiteSpace([string]$entry.channel)) {
    $result.channel = [string]$entry.channel
  }
  if ($entry.deliveryContext -and -not [string]::IsNullOrWhiteSpace([string]$entry.deliveryContext.channel)) {
    $result.deliveryContextChannel = [string]$entry.deliveryContext.channel
  }

  if (-not [string]::IsNullOrWhiteSpace([string]$entry.sessionFile) -and (Test-Path -LiteralPath ([string]$entry.sessionFile))) {
    $result.filePath = [string]$entry.sessionFile
  }

  if ([string]::IsNullOrWhiteSpace($result.filePath) -and -not [string]::IsNullOrWhiteSpace($result.sessionId)) {
    $path = Join-Path $sessionsDir ("{0}.jsonl" -f $result.sessionId)
    if (Test-Path $path) {
      $result.filePath = $path
    }
  }

  if ([string]::IsNullOrWhiteSpace($result.filePath)) {
    $fallback = Get-ChildItem -Path $sessionsDir -Filter '*.jsonl' -File -ErrorAction SilentlyContinue |
      Where-Object { $_.Name -notmatch '\.reset\.' } |
      Sort-Object LastWriteTime -Descending |
      Select-Object -First 1
    if ($fallback) {
      $result.filePath = $fallback.FullName
      if ([string]::IsNullOrWhiteSpace($result.sessionId)) {
        $result.sessionId = $fallback.BaseName
      }
    }
  }

  return $result
}

function Get-LatestMessageInfoByRole {
  param(
    [Parameter(Mandatory = $true)][string]$SessionFilePath,
    [Parameter(Mandatory = $true)][string]$Role
  )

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
      if ($null -eq $obj.message -or $obj.message.role -ne $Role) {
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
    # ignore read errors and return zero baseline
  }

  return [ordered]@{
    epochMs = $latestEpochMs
    timestamp = $latestTs
    text = $latestText
  }
}

function Get-LatestAssistantMessageInfo {
  param([Parameter(Mandatory = $true)][string]$SessionFilePath)
  return Get-LatestMessageInfoByRole -SessionFilePath $SessionFilePath -Role "assistant"
}

function Get-LatestUserMessageInfo {
  param([Parameter(Mandatory = $true)][string]$SessionFilePath)
  return Get-LatestMessageInfoByRole -SessionFilePath $SessionFilePath -Role "user"
}

function Remove-ReplyScaffolding {
  param([string]$Text)

  if ([string]::IsNullOrWhiteSpace($Text)) {
    return ""
  }

  $cleaned = $Text
  $pattern = '^(?:\s*\[\[(?:reply_to_current|reply_to_parent|reply_to_last_message)\]\]\s*)+'
  while ($cleaned -match $pattern) {
    $updated = ($cleaned -replace $pattern, "").TrimStart()
    if ($updated -eq $cleaned) {
      break
    }
    $cleaned = $updated
  }

  return $cleaned.Trim()
}

function Get-TextPreview {
  param(
    [string]$Text,
    [int]$MaxChars = 120
  )

  if ([string]::IsNullOrWhiteSpace($Text)) {
    return ""
  }

  $normalized = ((Remove-ReplyScaffolding -Text $Text) -replace "\s+", " ").Trim()
  if ($normalized.Length -le $MaxChars) {
    return $normalized
  }

  return ($normalized.Substring(0, [Math]::Max(0, $MaxChars - 3)) + "...")
}

function Build-ResumeContextRecap {
  param(
    $LatestUser,
    $LatestAssistant,
    [int]$PreviewChars = 120
  )

  $parts = @()

  if ($null -ne $LatestUser) {
    $userPreview = Get-TextPreview -Text ([string]$LatestUser.text) -MaxChars $PreviewChars
    if (-not [string]::IsNullOrWhiteSpace($userPreview) -and ($userPreview -notmatch '^(?i)Accessed\s+Memory\s*\(auto\):')) {
      $parts += "Last user: $userPreview"
    }
  }

  if ($null -ne $LatestAssistant) {
    $assistantPreview = Get-TextPreview -Text ([string]$LatestAssistant.text) -MaxChars $PreviewChars
    if (-not [string]::IsNullOrWhiteSpace($assistantPreview)) {
      $parts += "Last assistant: $assistantPreview"
    }
  }

  if ($parts.Count -eq 0) {
    return ""
  }

  return ("Resume recap before restart - " + ($parts -join " | "))
}

function Test-IsMeaningfulAssistantResumeText {
  param([string]$Text)

  if ([string]::IsNullOrWhiteSpace($Text)) {
    return $false
  }

  $trimmed = Remove-ReplyScaffolding -Text $Text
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

function Wait-ForAssistantResumeTurn {
  param(
    [Parameter(Mandatory = $true)][string]$SessionFilePath,
    [Parameter(Mandatory = $true)][int64]$BaselineEpochMs,
    [int64]$NotBeforeEpochMs = 0,
    [Parameter(Mandatory = $true)][int]$TimeoutSeconds,
    [Parameter(Mandatory = $true)][int]$PollMilliseconds
  )

  $effectiveFloorEpochMs = [Math]::Max([int64]$BaselineEpochMs, [int64]$NotBeforeEpochMs)
  if ([string]::IsNullOrWhiteSpace($SessionFilePath) -or -not (Test-Path -LiteralPath $SessionFilePath)) {
    return [ordered]@{
      observed = $false
      sawNewTurn = $false
      latestIsMeaningful = $false
      effectiveFloorEpochMs = $effectiveFloorEpochMs
      latest = [ordered]@{
        epochMs = 0
        text = ""
        timestamp = ""
      }
      skipped = $true
      reason = if ([string]::IsNullOrWhiteSpace($SessionFilePath)) { "session_file_missing" } else { "session_file_not_found" }
    }
  }
  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  $latest = Get-LatestAssistantMessageInfo -SessionFilePath $SessionFilePath
  $sawNewTurn = $false

  while ((Get-Date) -lt $deadline) {
    if ([int64]$latest.epochMs -gt $effectiveFloorEpochMs) {
      $sawNewTurn = $true
      $isMeaningful = Test-IsMeaningfulAssistantResumeText -Text ([string]$latest.text)
      if ($isMeaningful) {
        return [ordered]@{
          observed = $true
          sawNewTurn = $true
          latestIsMeaningful = $true
          effectiveFloorEpochMs = $effectiveFloorEpochMs
          latest = $latest
        }
      }
    }

    Start-Sleep -Milliseconds $PollMilliseconds
    $latest = Get-LatestAssistantMessageInfo -SessionFilePath $SessionFilePath
  }

  $latestIsMeaningful = $false
  if ([int64]$latest.epochMs -gt $effectiveFloorEpochMs) {
    $sawNewTurn = $true
    $latestIsMeaningful = Test-IsMeaningfulAssistantResumeText -Text ([string]$latest.text)
  }

  return [ordered]@{
    observed = ($sawNewTurn -and $latestIsMeaningful)
    sawNewTurn = $sawNewTurn
    latestIsMeaningful = $latestIsMeaningful
    effectiveFloorEpochMs = $effectiveFloorEpochMs
    latest = $latest
  }
}

function Test-ResumeObservedAfterBaseline {
  param(
    [string]$SessionFilePath,
    [int64]$BaselineEpochMs,
    [int64]$NotBeforeEpochMs = 0
  )

  $effectiveFloorEpochMs = [Math]::Max([int64]$BaselineEpochMs, [int64]$NotBeforeEpochMs)
  if ([string]::IsNullOrWhiteSpace($SessionFilePath) -or -not (Test-Path -LiteralPath $SessionFilePath)) {
    return [ordered]@{
      observed = $false
      isNewTurn = $false
      latestIsMeaningful = $false
      effectiveFloorEpochMs = $effectiveFloorEpochMs
      latest = [ordered]@{
        epochMs = 0
        text = ""
        timestamp = ""
      }
      skipped = $true
      reason = if ([string]::IsNullOrWhiteSpace($SessionFilePath)) { "session_file_missing" } else { "session_file_not_found" }
    }
  }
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

function Ensure-GuardianRunning {
  param(
    [Parameter(Mandatory = $true)][string]$ScriptPath,
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber,
    [Parameter(Mandatory = $true)][string]$BindMode,
    [Parameter(Mandatory = $true)][string]$WorkspacePath
  )

  $existing = @(Get-GuardianProcessSnapshot -ProfileName $ProfileName -PortNumber $PortNumber)
  if ($existing.Count -gt 0) {
    return [ordered]@{
      ok = $true
      started = $false
      processCount = $existing.Count
      pids = @($existing | ForEach-Object { [int]$_.ProcessId })
    }
  }

  if (-not (Test-Path $ScriptPath)) {
    return [ordered]@{
      ok = $false
      started = $false
      error = "guardian script missing: $ScriptPath"
    }
  }

  $taskName = "OpenClaw Gateway Port Guardian ($ProfileName)"
  $args = @(
    "-NoProfile",
    "-ExecutionPolicy", "Bypass",
    "-WindowStyle", "Hidden",
    "-File", $ScriptPath,
    "-WorkspaceRoot", $WorkspacePath,
    "-Profile", $ProfileName,
    "-Port", "$PortNumber",
    "-Bind", $BindMode,
    "-TaskName", $taskName
  )

  $proc = Start-Process -FilePath "powershell.exe" -ArgumentList $args -PassThru

  $deadline = (Get-Date).AddSeconds(8)
  while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 250
    $check = @(Get-GuardianProcessSnapshot -ProfileName $ProfileName -PortNumber $PortNumber)
    if ($check.Count -gt 0) {
      return [ordered]@{
        ok = $true
        started = $true
        launcherPid = $proc.Id
        processCount = $check.Count
        pids = @($check | ForEach-Object { [int]$_.ProcessId })
      }
    }
  }

  return [ordered]@{
    ok = $false
    started = $true
    launcherPid = $proc.Id
    error = "guardian failed to report as running"
  }
}

function Send-ResumeSystemEvent {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][string]$Mode,
    [Parameter(Mandatory = $true)][string]$Text,
    [Parameter(Mandatory = $true)][int]$TimeoutMs,
    [switch]$ExpectFinal
  )

  $args = @(
    "system", "event",
    "--mode", $Mode,
    "--text", $Text,
    "--timeout", "$TimeoutMs",
    "--json"
  )

  if ($ExpectFinal.IsPresent) {
    $args += "--expect-final"
  }

  $timeoutSeconds = [Math]::Max(5, [int][Math]::Ceiling($TimeoutMs / 1000.0))
  $cliResult = Invoke-FastlaneCliWithTimeout -ProfileName $ProfileName -OpenClawArguments $args -TimeoutSeconds $timeoutSeconds
  $raw = $cliResult.raw
  $exitCode = $cliResult.exitCode
  $combined = (($raw | Out-String).Trim())

  $parsed = if ([string]::IsNullOrWhiteSpace($combined)) {
    [ordered]@{ ok = $false; value = $null }
  }
  else {
    Try-ParseJsonAny -RawText $combined
  }
  $parsedStatus = ""
  if ($parsed.ok -and $null -ne $parsed.value -and $parsed.value.PSObject.Properties.Name -contains "status") {
    $parsedStatus = [string]$parsed.value.status
  }
  $rawPreview = ""
  if (-not [string]::IsNullOrWhiteSpace($combined)) {
    $rawPreview = if ($combined.Length -le 400) { $combined } else { ($combined.Substring(0, 397) + "...") }
  }

  return [ordered]@{
    ok = ($exitCode -eq 0 -and (-not [bool]$cliResult.timedOut))
    exitCode = $exitCode
    timedOut = [bool]$cliResult.timedOut
    killed = [bool]$cliResult.killed
    parsedOk = $parsed.ok
    parsedStatus = $parsedStatus
    rawPreview = $rawPreview
  }
}

function Invoke-AgentResumeFallback {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][string]$SessionId,
    [Parameter(Mandatory = $true)][string]$Text,
    [Parameter(Mandatory = $true)][int]$SoftTimeoutSeconds,
    [Parameter(Mandatory = $true)][int]$HardKillTimeoutSeconds,
    [Parameter(Mandatory = $true)][string]$Workdir,
    [Parameter(Mandatory = $true)][string]$LogDir
  )

  $result = [ordered]@{
    attempted = $false
    ok = $false
    reason = "not-run"
    sessionId = $SessionId
    startEpochMs = 0
    startedAt = ""
    softTimeoutSeconds = $SoftTimeoutSeconds
    hardKillTimeoutSeconds = $HardKillTimeoutSeconds
    processId = 0
    completed = $false
    timedOut = $false
    killed = $false
    exitCode = $null
    stdoutPath = ""
    stderrPath = ""
    raw = ""
    parsed = $null
    parsedOk = $false
  }

  if ([string]::IsNullOrWhiteSpace($SessionId)) {
    $result.reason = "session-id-unavailable"
    return $result
  }

  $result.attempted = $true
  $result.startEpochMs = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
  $result.startedAt = (Get-Date).ToString("o")
  New-Item -ItemType Directory -Path $LogDir -Force | Out-Null

  $suffix = (Get-Date).ToString("yyyyMMdd-HHmmss-fff")
  $stdoutPath = Join-Path $LogDir ("gateway-resume-agent-fallback-{0}.out.log" -f $suffix)
  $stderrPath = Join-Path $LogDir ("gateway-resume-agent-fallback-{0}.err.log" -f $suffix)
  $result.stdoutPath = $stdoutPath
  $result.stderrPath = $stderrPath

  $escapedSession = $SessionId.Replace('"', '""')
  $escapedText = $Text.Replace('"', '""')
  $fallbackArgs = @(
    "agent",
    "--session-id", $SessionId,
    "--message", $Text,
    "--timeout", "$SoftTimeoutSeconds",
    "--json"
  )

  $proc = $null
  try {
    $proc = Start-FastlaneCliProcess -ProfileName $ProfileName -OpenClawArguments $fallbackArgs -WorkingDirectory $Workdir -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath
  }
  catch {
    $result.reason = "start-failed"
    $result.raw = [string]$_.Exception.Message
    return $result
  }

  $result.processId = [int]$proc.Id

  $deadline = (Get-Date).AddSeconds($HardKillTimeoutSeconds)
  while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 300
    try {
      $proc.Refresh()
    }
    catch {
      # ignore refresh failures
    }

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
    try {
      $proc.Refresh()
    }
    catch {
      # ignore refresh failures
    }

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
    try {
      $stdoutText = Get-Content -Path $stdoutPath -Raw -Encoding UTF8
    }
    catch {
      # ignore read errors
    }
  }
  if (Test-Path $stderrPath) {
    try {
      $stderrText = Get-Content -Path $stderrPath -Raw -Encoding UTF8
    }
    catch {
      # ignore read errors
    }
  }

  $chunks = @()
  if (-not [string]::IsNullOrWhiteSpace($stdoutText)) {
    $chunks += $stdoutText.Trim()
  }
  if (-not [string]::IsNullOrWhiteSpace($stderrText)) {
    $chunks += $stderrText.Trim()
  }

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

if ([string]::IsNullOrWhiteSpace($ResumeText)) {
  $ResumeText = "Gateway restart complete. Continue the interrupted task."
}

$effectiveResumeContextPreviewChars = [Math]::Min([Math]::Max($ResumeContextPreviewChars, 60), 240)
$effectiveResumeMaxAttempts = [Math]::Min([Math]::Max($ResumeMaxAttempts, 1), 3)
$effectiveResumeRetryDelaySeconds = [Math]::Min([Math]::Max($ResumeRetryDelaySeconds, 5), 60)

$guardian = Ensure-GuardianRunning `
  -ScriptPath $guardianScriptPath `
  -ProfileName $Profile `
  -PortNumber $Port `
  -BindMode $Bind `
  -WorkspacePath $WorkspaceRoot

$beforeSnapshot = @(Get-GatewayRunProcessSnapshot -ProfileName $Profile -PortNumber $Port -BindMode $Bind)
$oldRootPids = @()
if ($beforeSnapshot.Count -gt 0) {
  $oldRootPids = @(Get-RootPidsFromSnapshot -Snapshot $beforeSnapshot)
}
$killTargetPids = @($beforeSnapshot | ForEach-Object { [int]$_.ProcessId } | Sort-Object -Unique)
$oldPortOwner = Get-GatewayPortOwnerSnapshot -PortNumber $Port

$mainSession = Get-MainSessionInfo -ProfileName $Profile
$mainSessionFilePath = [string]$mainSession.filePath
$fallbackSessionId = if (-not [string]::IsNullOrWhiteSpace([string]$mainSession.sessionId)) { [string]$mainSession.sessionId } else { [string]$mainSession.sessionKey }
$baselineAssistant = $null
$baselineUser = $null
if (-not [string]::IsNullOrWhiteSpace($mainSessionFilePath)) {
  $baselineAssistant = Get-LatestAssistantMessageInfo -SessionFilePath $mainSessionFilePath
  $baselineUser = Get-LatestUserMessageInfo -SessionFilePath $mainSessionFilePath
}

$resumeContextRecap = ""
if (-not $DisableResumeContextRecap.IsPresent) {
  $resumeContextRecap = Build-ResumeContextRecap -LatestUser $baselineUser -LatestAssistant $baselineAssistant -PreviewChars $effectiveResumeContextPreviewChars
}

$effectiveResumeText = $ResumeText
if (-not [string]::IsNullOrWhiteSpace($resumeContextRecap)) {
  $effectiveResumeText = ("{0}`n{1}" -f $ResumeText.Trim(), $resumeContextRecap).Trim()
}

$postRestartThinkingCommand = ""
if (-not $DisablePostRestartThinkingLevel.IsPresent) {
  $postRestartThinkingCommand = "/think $PostRestartThinkingLevel"
}

$mainSessionLockPath = ""
if (-not [string]::IsNullOrWhiteSpace($mainSessionFilePath)) {
  $mainSessionLockPath = "$mainSessionFilePath.lock"
}

$resumeRequest = [ordered]@{
  requestId = [guid]::NewGuid().ToString()
  createdAt = (Get-Date).ToString("o")
  source = "gateway-restart-autoresume"
  reason = $Reason
  profile = $Profile
  port = $Port
  bind = $Bind
  sessionKey = [string]$mainSession.sessionKey
  sessionId = $fallbackSessionId
  mainSessionFilePath = $mainSessionFilePath
  mainSessionLockPath = $mainSessionLockPath
  baselineAssistantEpochMs = if ($baselineAssistant) { [int64]$baselineAssistant.epochMs } else { 0 }
  observeNotBeforeEpochMs = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
  resumeText = $effectiveResumeText
  forceThinkingLevel = if ($DisablePostRestartThinkingLevel.IsPresent) { "" } else { $PostRestartThinkingLevel }
  status = "pending"
  attemptCount = 0
  maxAttempts = $effectiveResumeMaxAttempts
  retryDelaySeconds = $effectiveResumeRetryDelaySeconds
  agentTimeoutSeconds = $FallbackAgentTimeoutSeconds
  hardTimeoutSeconds = $FallbackHardTimeoutSeconds
}

$restartRequest = [ordered]@{
  requestId = [guid]::NewGuid().ToString()
  requestedAt = (Get-Date).ToString("o")
  requestedBy = "operator"
  source = "gateway-restart-autoresume"
  reason = $Reason
  profile = $Profile
  port = $Port
  bind = $Bind
  oldPid = if ([bool]$oldPortOwner.listening) { [int]$oldPortOwner.processId } else { 0 }
  oldStartedAt = if ([bool]$oldPortOwner.listening) { [string]$oldPortOwner.processStart } else { "" }
  activeRoot = ""
  continuitySessionKey = [string]$mainSession.sessionKey
}

if ($DryRun.IsPresent) {
  $dry = [ordered]@{
    status = if ($guardian.ok) { "DRY_RUN" } else { "DRY_RUN_BLOCKED" }
    reason = $Reason
    profile = $Profile
    port = $Port
    bind = $Bind
    guardian = $guardian
    oldMatchCount = $beforeSnapshot.Count
    oldRootPids = $oldRootPids
    killTargetPids = $killTargetPids
    oldPortOwner = $oldPortOwner
    primaryRestart = "gateway restart"
    fallbackRecovery = "kill_old_gateway_owner_then_retry_gateway_restart"
    mainSession = $mainSession
    mainSessionFilePath = $mainSessionFilePath
    fallbackSessionId = $fallbackSessionId
    baselineAssistantEpochMs = if ($baselineAssistant) { [int64]$baselineAssistant.epochMs } else { 0 }
    baselineUserEpochMs = if ($baselineUser) { [int64]$baselineUser.epochMs } else { 0 }
    wakeMode = $WakeMode
    resumeContextRecap = $resumeContextRecap
    resumeText = $effectiveResumeText
    postRestartThinking = [ordered]@{
      enabled = (-not $DisablePostRestartThinkingLevel.IsPresent)
      level = if ($DisablePostRestartThinkingLevel.IsPresent) { "" } else { $PostRestartThinkingLevel }
      command = $postRestartThinkingCommand
    }
    resumeDispatchPolicy = [ordered]@{
      maxAttempts = $effectiveResumeMaxAttempts
      retryDelaySeconds = $effectiveResumeRetryDelaySeconds
    }
    fallbackAgent = [ordered]@{
      enabled = (-not $DisableAgentFallback.IsPresent)
      cliTimeoutSeconds = $FallbackAgentTimeoutSeconds
      hardKillTimeoutSeconds = $FallbackHardTimeoutSeconds
      observeTimeoutSeconds = $FallbackObserveTimeoutSeconds
      observePollMilliseconds = $FallbackObservePollMilliseconds
    }
    resumeRequestPath = $resumeRequestPath
    resumeRequest = $resumeRequest
    restartRequestPath = $restartRequestPath
    restartRequest = $restartRequest
    at = (Get-Date).ToString("o")
  }
  $dry | ConvertTo-Json -Depth 12
  return
}

if (-not $guardian.ok) {
  $blocked = [ordered]@{
    status = "BLOCKED"
    reason = "guardian_unavailable"
    detail = $guardian.error
    profile = $Profile
    port = $Port
    bind = $Bind
    guardian = $guardian
    at = (Get-Date).ToString("o")
  }
  Write-Artifact -Object $blocked
  $blocked | ConvertTo-Json -Depth 12
  exit 2
}

$defaultBaselineAssistantEpochMs = if ($baselineAssistant) { [int64]$baselineAssistant.epochMs } else { 0 }
$staleResumeReconciliation = Reconcile-PendingResumeRequest `
  -DefaultSessionFilePath $mainSessionFilePath `
  -DefaultBaselineAssistantEpochMs $defaultBaselineAssistantEpochMs

Remove-PathIfExists -Path $restartCompletedPath
Remove-PathIfExists -Path $restartFailedPath

try {
  Write-ResumeRequest -Object $resumeRequest
  Write-RestartRequest -Object $restartRequest
}
catch {
  $blocked = [ordered]@{
    status = "BLOCKED"
    reason = "restart_or_resume_request_write_failed"
    detail = [string]$_.Exception.Message
    profile = $Profile
    port = $Port
    bind = $Bind
    guardian = $guardian
    resumeRequestPath = $resumeRequestPath
    restartRequestPath = $restartRequestPath
    at = (Get-Date).ToString("o")
  }
  Write-Artifact -Object $blocked
  $blocked | ConvertTo-Json -Depth 12
  exit 5
}

$restartExecutor = Invoke-RestartProcessor `
  -WorkspacePath $WorkspaceRoot `
  -ProfileName $Profile `
  -TimeoutSeconds $HealthTimeoutSeconds `
  -PollMilliseconds $HealthPollMilliseconds

$usedForcedRecovery = $false
$killedTargetPids = @()
$killedPortOwnerPids = @()
$ownerRotated = $false
$healthy = $false
$restartEffectReason = ""
$finalPortOwner = $null
$healthProbe = $null
$primaryRestartExitCode = $null
$primaryRestartRaw = ""
$fallbackRestartExitCode = $null
$fallbackRestartRaw = ""

if ($restartExecutor.parsedOk -and $null -ne $restartExecutor.parsed) {
  $executorPayload = $restartExecutor.parsed
  $healthy = ([string]$executorPayload.status -eq "PASS")
  $usedForcedRecovery = [bool]$executorPayload.forcedRecoveryUsed
  $killedTargetPids = @($executorPayload.killedTargetPids)
  $killedPortOwnerPids = @($executorPayload.killedPortOwnerPids)
  $ownerRotated = [bool]$executorPayload.ownerRotated
  $restartEffectReason = [string]$executorPayload.reason
  $finalPortOwner = $executorPayload.finalPortOwner
  $healthProbe = if ($executorPayload.PSObject.Properties.Name -contains "healthProbe") { $executorPayload.healthProbe } else { $null }
  $primaryRestartExitCode = if ($executorPayload.PSObject.Properties.Name -contains "primaryRestartExitCode") { $executorPayload.primaryRestartExitCode } else { $null }
  $primaryRestartRaw = if ($executorPayload.PSObject.Properties.Name -contains "primaryRestartRaw") { [string]$executorPayload.primaryRestartRaw } else { "" }
  $fallbackRestartExitCode = if ($executorPayload.PSObject.Properties.Name -contains "fallbackRestartExitCode") { $executorPayload.fallbackRestartExitCode } else { $null }
  $fallbackRestartRaw = if ($executorPayload.PSObject.Properties.Name -contains "fallbackRestartRaw") { [string]$executorPayload.fallbackRestartRaw } else { "" }
}
else {
  $restartEffectReason = "restart_executor_invalid_output"
}

if (-not $healthy) {
  Remove-PathIfExists -Path $resumeRequestPath
  $fail = [ordered]@{
    status = "FAIL"
    resultClass = "degraded"
    reason = if ([string]::IsNullOrWhiteSpace($restartEffectReason)) { "gateway_health_timeout" } else { $restartEffectReason }
    resumeOutcome = "resume_skipped"
    profile = $Profile
    port = $Port
    bind = $Bind
    guardian = $guardian
    staleResumeReconciliation = $staleResumeReconciliation
    oldMatchCount = $beforeSnapshot.Count
    usedForcedRecovery = $usedForcedRecovery
    oldPortOwner = $oldPortOwner
    killedTargetPids = $killedTargetPids
    killedPortOwnerPids = $killedPortOwnerPids
    ownerRotated = $ownerRotated
    finalPortOwner = $finalPortOwner
    healthProbe = $healthProbe
    primaryRestartExitCode = $primaryRestartExitCode
    primaryRestartRaw = $primaryRestartRaw
    fallbackRestartExitCode = $fallbackRestartExitCode
    fallbackRestartRaw = $fallbackRestartRaw
    healthTimeoutSeconds = $HealthTimeoutSeconds
    resumeRequestPath = $resumeRequestPath
    resumeRequestId = [string]$resumeRequest.requestId
    restartRequestPath = $restartRequestPath
    restartRequestId = [string]$restartRequest.requestId
    restartExecutorExitCode = [int]$restartExecutor.exitCode
    restartExecutorRaw = [string]$restartExecutor.raw
    at = (Get-Date).ToString("o")
  }
  Write-Artifact -Object $fail
  $fail | ConvertTo-Json -Depth 12
  exit 1
}

$postRestartThinking = [ordered]@{
  enabled = (-not $DisablePostRestartThinkingLevel.IsPresent)
  attempted = $false
  level = if ($DisablePostRestartThinkingLevel.IsPresent) { "" } else { $PostRestartThinkingLevel }
  command = $postRestartThinkingCommand
  ok = $false
  reason = if ($DisablePostRestartThinkingLevel.IsPresent) { "disabled" } else { "not-run" }
  invoke = $null
}

if (-not $DisablePostRestartThinkingLevel.IsPresent) {
  if (-not [string]::IsNullOrWhiteSpace($fallbackSessionId) -and -not [string]::IsNullOrWhiteSpace($postRestartThinkingCommand)) {
    $postRestartThinking.attempted = $true
    $thinkingInvoke = Invoke-AgentResumeFallback `
      -ProfileName $Profile `
      -SessionId $fallbackSessionId `
      -Text $postRestartThinkingCommand `
      -SoftTimeoutSeconds $FallbackAgentTimeoutSeconds `
      -HardKillTimeoutSeconds $FallbackHardTimeoutSeconds `
      -Workdir $WorkspaceRoot `
      -LogDir $lifecycleDir

    $postRestartThinking.invoke = $thinkingInvoke
    $postRestartThinking.ok = [bool]$thinkingInvoke.ok
    $postRestartThinking.reason = if ($thinkingInvoke.ok) {
      "thinking-level-set"
    }
    else {
      "thinking-level-set-failed-{0}" -f [string]$thinkingInvoke.reason
    }
  }
  else {
    $postRestartThinking.reason = "session-id-unavailable"
  }
}

$resumeObserveNotBeforeEpochMs = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
$event = [ordered]@{
  ok = $true
  timedOut = $false
  killed = $false
  parsedOk = $false
  parsedStatus = ""
  rawPreview = ""
  skipped = $false
  reason = ""
}
if ($SkipResumeObservation.IsPresent) {
  $event.skipped = $true
  $event.reason = "resume_event_skipped"
}
else {
  $event = Send-ResumeSystemEvent -ProfileName $Profile -Mode $WakeMode -Text $effectiveResumeText -TimeoutMs $EventTimeoutMs
}

$baselinePreview = ""
if ($baselineAssistant -and -not [string]::IsNullOrWhiteSpace([string]$baselineAssistant.text)) {
  $txt = [string]$baselineAssistant.text
  $baselinePreview = $txt.Substring(0, [Math]::Min(120, $txt.Length))
}

$resumeObservation = [ordered]@{
  attempted = $false
  observed = $false
  reason = "not-run"
  mainSession = $mainSession
  mainSessionFilePath = $mainSessionFilePath
  baselineAssistantEpochMs = if ($baselineAssistant) { [int64]$baselineAssistant.epochMs } else { 0 }
  notBeforeEpochMs = [int64]$resumeObserveNotBeforeEpochMs
  latestAssistantEpochMs = if ($baselineAssistant) { [int64]$baselineAssistant.epochMs } else { 0 }
  latestAssistantTimestamp = if ($baselineAssistant) { [string]$baselineAssistant.timestamp } else { "" }
  latestAssistantMeaningful = if ($baselineAssistant) { Test-IsMeaningfulAssistantResumeText -Text ([string]$baselineAssistant.text) } else { $false }
  latestAssistantTextPreview = $baselinePreview
}

$agentFallback = [ordered]@{
  enabled = (-not $DisableAgentFallback.IsPresent)
  attempted = $false
  observed = $false
  reason = if ($DisableAgentFallback.IsPresent) { "disabled" } elseif ($SkipResumeObservation.IsPresent) { "skipped-with-observation" } else { "not-run" }
  sessionId = $fallbackSessionId
  cliTimeoutSeconds = $FallbackAgentTimeoutSeconds
  hardKillTimeoutSeconds = $FallbackHardTimeoutSeconds
  observeTimeoutSeconds = $FallbackObserveTimeoutSeconds
  observePollMilliseconds = $FallbackObservePollMilliseconds
  notBeforeEpochMs = [int64]$resumeObserveNotBeforeEpochMs
  invoke = $null
  latestAssistantEpochMs = if ($baselineAssistant) { [int64]$baselineAssistant.epochMs } else { 0 }
  latestAssistantTimestamp = if ($baselineAssistant) { [string]$baselineAssistant.timestamp } else { "" }
  latestAssistantMeaningful = if ($baselineAssistant) { Test-IsMeaningfulAssistantResumeText -Text ([string]$baselineAssistant.text) } else { $false }
  latestAssistantTextPreview = $baselinePreview
}

if (-not $SkipResumeObservation.IsPresent) {
  if (-not [string]::IsNullOrWhiteSpace($mainSessionFilePath) -and $baselineAssistant) {
    $resumeObservation.attempted = $true
    $observed = Wait-ForAssistantResumeTurn `
      -SessionFilePath $mainSessionFilePath `
      -BaselineEpochMs ([int64]$baselineAssistant.epochMs) `
      -NotBeforeEpochMs ([int64]$resumeObserveNotBeforeEpochMs) `
      -TimeoutSeconds $ResumeObserveTimeoutSeconds `
      -PollMilliseconds $ResumeObservePollMilliseconds

    $latestInfo = $observed.latest
    $resumeObservation.observed = [bool]$observed.observed
    $resumeObservation.latestAssistantMeaningful = [bool]$observed.latestIsMeaningful
    $resumeObservation.reason = if ($observed.observed) {
      "assistant-meaningful-turn-observed"
    }
    elseif ($observed.sawNewTurn -and -not $observed.latestIsMeaningful) {
      "assistant-turn-non-meaningful-before-timeout"
    }
    else {
      "assistant-turn-not-observed-before-timeout"
    }
    $resumeObservation.latestAssistantEpochMs = [int64]$latestInfo.epochMs
    $resumeObservation.latestAssistantTimestamp = [string]$latestInfo.timestamp
    if (-not [string]::IsNullOrWhiteSpace([string]$latestInfo.text)) {
      $preview = [string]$latestInfo.text
      $resumeObservation.latestAssistantTextPreview = $preview.Substring(0, [Math]::Min(120, $preview.Length))
    }

    if ($resumeObservation.observed) {
      if (-not $DisableAgentFallback.IsPresent) {
        $agentFallback.reason = "not-needed"
      }
    }
    elseif (-not $DisableAgentFallback.IsPresent) {
      $agentFallback.attempted = $true
      $agentFallback.reason = "fallback-invoked"

      $invoke = Invoke-AgentResumeFallback `
        -ProfileName $Profile `
        -SessionId $fallbackSessionId `
        -Text $effectiveResumeText `
        -SoftTimeoutSeconds $FallbackAgentTimeoutSeconds `
        -HardKillTimeoutSeconds $FallbackHardTimeoutSeconds `
        -Workdir $WorkspaceRoot `
        -LogDir $lifecycleDir

      $agentFallback.invoke = $invoke

      if ($invoke.attempted -and -not [string]::IsNullOrWhiteSpace($mainSessionFilePath)) {
        $fallbackNotBeforeEpochMs = [int64]$resumeObserveNotBeforeEpochMs
        if ($invoke.PSObject.Properties.Name -contains 'startEpochMs') {
          try {
            $invokeStartEpoch = [int64]$invoke.startEpochMs
            if ($invokeStartEpoch -gt 0) {
              $fallbackNotBeforeEpochMs = $invokeStartEpoch
            }
          }
          catch {
            $fallbackNotBeforeEpochMs = [int64]$resumeObserveNotBeforeEpochMs
          }
        }
        $agentFallback.notBeforeEpochMs = $fallbackNotBeforeEpochMs

        $fallbackObserved = Wait-ForAssistantResumeTurn `
          -SessionFilePath $mainSessionFilePath `
          -BaselineEpochMs ([int64]$baselineAssistant.epochMs) `
          -NotBeforeEpochMs $fallbackNotBeforeEpochMs `
          -TimeoutSeconds $FallbackObserveTimeoutSeconds `
          -PollMilliseconds $FallbackObservePollMilliseconds

        $fallbackLatest = $fallbackObserved.latest
        $agentFallback.observed = [bool]$fallbackObserved.observed
        $agentFallback.latestAssistantMeaningful = [bool]$fallbackObserved.latestIsMeaningful
        $agentFallback.reason = if ($fallbackObserved.observed) {
          "assistant-meaningful-turn-observed-after-fallback"
        }
        elseif ($fallbackObserved.sawNewTurn -and -not $fallbackObserved.latestIsMeaningful) {
          "assistant-turn-non-meaningful-after-fallback"
        }
        else {
          "assistant-turn-not-observed-after-fallback"
        }
        $agentFallback.latestAssistantEpochMs = [int64]$fallbackLatest.epochMs
        $agentFallback.latestAssistantTimestamp = [string]$fallbackLatest.timestamp
        if (-not [string]::IsNullOrWhiteSpace([string]$fallbackLatest.text)) {
          $fallbackPreview = [string]$fallbackLatest.text
          $agentFallback.latestAssistantTextPreview = $fallbackPreview.Substring(0, [Math]::Min(120, $fallbackPreview.Length))
        }

        $resumeObservation.notBeforeEpochMs = $fallbackNotBeforeEpochMs
        $resumeObservation.latestAssistantEpochMs = $agentFallback.latestAssistantEpochMs
        $resumeObservation.latestAssistantTimestamp = $agentFallback.latestAssistantTimestamp
        $resumeObservation.latestAssistantMeaningful = $agentFallback.latestAssistantMeaningful
        $resumeObservation.latestAssistantTextPreview = $agentFallback.latestAssistantTextPreview

        if ($fallbackObserved.observed) {
          $resumeObservation.observed = $true
          $resumeObservation.reason = "assistant-meaningful-turn-observed-after-fallback"
        }
        elseif ($fallbackObserved.sawNewTurn -and -not $fallbackObserved.latestIsMeaningful) {
          $resumeObservation.reason = "assistant-turn-non-meaningful-after-fallback"
        }
        else {
          $resumeObservation.reason = "assistant-turn-not-observed-after-fallback"
        }
      }
      else {
        $agentFallback.reason = "fallback-not-attempted-{0}" -f $invoke.reason
        $resumeObservation.reason = "assistant-turn-not-observed-after-fallback"
      }
    }
  }
  else {
    $resumeObservation.attempted = $true
    $resumeObservation.reason = "main-session-file-unavailable"
    if (-not $DisableAgentFallback.IsPresent) {
      $agentFallback.attempted = $true
      $agentFallback.reason = "fallback-skipped-main-session-file-unavailable"
    }
  }
}

$resumeOutcome = "resume_skipped"
if (-not $SkipResumeObservation.IsPresent) {
  if ($resumeObservation.observed) {
    if ((-not $event.ok) -or ($agentFallback.attempted -and $null -ne $agentFallback.invoke -and (-not [bool]$agentFallback.invoke.ok))) {
      $resumeOutcome = "classified_cleanup"
    }
    else {
      $resumeOutcome = "meaningful_turn_observed"
    }
  }
  elseif ((-not $event.ok) -or ($agentFallback.attempted -and $null -ne $agentFallback.invoke -and (-not [bool]$agentFallback.invoke.ok))) {
    $resumeOutcome = "resume_dispatch_failed"
  }
  else {
    $resumeOutcome = "resume_observation_timeout"
  }
}

$resumeRequestCleared = $true
$terminalResumeStatus = if ($resumeOutcome -eq "resume_skipped") { "skipped" } else { "completed" }
$resumeTerminalReason = $resumeOutcome
if (-not (Finalize-ResumeRequest -TerminalStatus $terminalResumeStatus -TerminalOutcome $resumeOutcome -TerminalReason $resumeTerminalReason)) {
  $resumeRequestCleared = $false
}
elseif (Test-ResumeRequestPending) {
  $resumeRequestCleared = $false
}

$overallStatus = "PASS"
$resultClass = "clean"
if (-not $resumeRequestCleared) {
  $overallStatus = "FAIL"
  $resultClass = "degraded"
}
elseif (-not $event.ok) {
  $resultClass = "degraded"
}
elseif ($postRestartThinking.enabled -and $postRestartThinking.attempted -and (-not $postRestartThinking.ok)) {
  $resultClass = "degraded"
}
elseif ($resumeOutcome -in @("classified_cleanup", "resume_dispatch_failed", "resume_observation_timeout")) {
  $resultClass = "degraded"
}

$result = [ordered]@{
  status = $overallStatus
  resultClass = $resultClass
  reason = if ($overallStatus -eq "FAIL") { "resume_request_not_cleared" } else { $resumeOutcome }
  resumeOutcome = $resumeOutcome
  profile = $Profile
  port = $Port
  bind = $Bind
  guardian = $guardian
  staleResumeReconciliation = $staleResumeReconciliation
  oldMatchCount = $beforeSnapshot.Count
  usedForcedRecovery = $usedForcedRecovery
  oldPortOwner = $oldPortOwner
  killedTargetPids = $killedTargetPids
  killedPortOwnerPids = $killedPortOwnerPids
  ownerRotated = $ownerRotated
  finalPortOwner = $finalPortOwner
  primaryRestartExitCode = $primaryRestartExitCode
  primaryRestartRaw = $primaryRestartRaw
  fallbackRestartExitCode = $fallbackRestartExitCode
  fallbackRestartRaw = $fallbackRestartRaw
  gatewayHealthy = $healthy
  healthProbe = $healthProbe
  wakeMode = $WakeMode
  resumeContextRecap = $resumeContextRecap
  resumeText = $effectiveResumeText
  postRestartThinking = $postRestartThinking
  resumeDispatchPolicy = [ordered]@{
    maxAttempts = $effectiveResumeMaxAttempts
    retryDelaySeconds = $effectiveResumeRetryDelaySeconds
  }
  mainSession = $mainSession
  fallbackSessionId = $fallbackSessionId
  resumeRequestPath = $resumeRequestPath
  resumeRequestId = [string]$resumeRequest.requestId
  restartRequestPath = $restartRequestPath
  restartRequestId = [string]$restartRequest.requestId
  restartExecutorExitCode = [int]$restartExecutor.exitCode
  resumeRequestCleared = $resumeRequestCleared
  event = $event
  resumeObservation = $resumeObservation
  agentFallback = $agentFallback
  artifactPath = $artifactPath
  at = (Get-Date).ToString("o")
}

Write-Artifact -Object $result
$result | ConvertTo-Json -Depth 12

if ($overallStatus -ne "PASS") {
  exit 3
}
