param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$Profile = "fastlane",
  [int]$Port = 18790,
  [string]$Bind = "loopback",
  [string]$Reason = "runtime restart requested",
  [string]$ResumeText = "",
  [ValidateSet("now", "next-heartbeat")][string]$WakeMode = "now",
  [int]$HealthTimeoutSeconds = 75,
  [int]$HealthPollMilliseconds = 750,
  [int]$EventTimeoutMs = 30000,
  [int]$ResumeObserveTimeoutSeconds = 180,
  [int]$ResumeObservePollMilliseconds = 3000,
  [switch]$SkipResumeObservation,
  [switch]$DryRun
)

$ErrorActionPreference = "Stop"

$lifecycleDir = Join-Path $WorkspaceRoot "brain\_state\lifecycle"
$artifactPath = Join-Path $lifecycleDir "gateway-restart-autoresume-last.json"
$guardianScriptPath = Join-Path $WorkspaceRoot "brain\tools\gateway-port-guardian.ps1"

New-Item -ItemType Directory -Path $lifecycleDir -Force | Out-Null

function Write-Artifact {
  param([Parameter(Mandatory = $true)]$Object)

  $json = $Object | ConvertTo-Json -Depth 12
  Set-Content -Path $artifactPath -Value $json -Encoding UTF8
}

function Get-GatewayRunProcessSnapshot {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber,
    [Parameter(Mandatory = $true)][string]$BindMode
  )

  $profileRx = "--profile\s+$([regex]::Escape($ProfileName))"
  $portRx = "--port\s+$PortNumber"
  $bindRx = "--bind\s+$([regex]::Escape($BindMode))"
  $gatewayRx = "gateway\s+run"

  Get-CimInstance Win32_Process |
    Where-Object {
      $cmd = $_.CommandLine
      $cmd -and
      $cmd -match $gatewayRx -and
      $cmd -match $profileRx -and
      $cmd -match $portRx -and
      $cmd -match $bindRx -and
      $cmd -match "openclaw(\\.cmd)?|openclaw\\.mjs"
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

  try {
    $raw = & openclaw.cmd --profile $ProfileName status --json 2>$null
    if (-not $raw) {
      return $false
    }

    $obj = $raw | ConvertFrom-Json
    if ($null -eq $obj.gateway) {
      return $false
    }

    return [bool]$obj.gateway.reachable
  }
  catch {
    return $false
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

function Get-MainSessionFilePath {
  param([Parameter(Mandatory = $true)][string]$ProfileName)

  $stateRoot = Join-Path $env:USERPROFILE ".openclaw-$ProfileName"
  $sessionsDir = Join-Path $stateRoot "agents\main\sessions"
  $indexPath = Join-Path $sessionsDir "sessions.json"
  if (-not (Test-Path $indexPath)) {
    return $null
  }

  try {
    $index = Get-Content -Path $indexPath -Raw -Encoding UTF8 | ConvertFrom-Json
  }
  catch {
    return $null
  }

  $entry = $null
  if ($index.PSObject.Properties.Name -contains "agent:main:main") {
    $entry = $index."agent:main:main"
  }
  if ($null -eq $entry) {
    return $null
  }

  $sessionId = $entry.sessionId
  if ([string]::IsNullOrWhiteSpace($sessionId)) {
    return $null
  }

  $path = Join-Path $sessionsDir ("{0}.jsonl" -f $sessionId)
  if (-not (Test-Path $path)) {
    return $null
  }

  return $path
}

function Get-LatestAssistantMessageInfo {
  param([Parameter(Mandatory = $true)][string]$SessionFilePath)

  $latestEpochMs = 0
  $latestTs = ""
  $latestText = ""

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

      $hasUserText = $false
      $textValue = ""
      if ($obj.message.content -is [System.Collections.IEnumerable]) {
        foreach ($part in $obj.message.content) {
          if ($part.type -eq "text" -and -not [string]::IsNullOrWhiteSpace([string]$part.text)) {
            $hasUserText = $true
            $textValue = [string]$part.text
            break
          }
        }
      }

      if (-not $hasUserText) {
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

function Wait-ForAssistantResumeTurn {
  param(
    [Parameter(Mandatory = $true)][string]$SessionFilePath,
    [Parameter(Mandatory = $true)][int64]$BaselineEpochMs,
    [Parameter(Mandatory = $true)][int]$TimeoutSeconds,
    [Parameter(Mandatory = $true)][int]$PollMilliseconds
  )

  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  $latest = Get-LatestAssistantMessageInfo -SessionFilePath $SessionFilePath
  while ((Get-Date) -lt $deadline) {
    if ([int64]$latest.epochMs -gt $BaselineEpochMs) {
      return [ordered]@{
        observed = $true
        latest = $latest
      }
    }

    Start-Sleep -Milliseconds $PollMilliseconds
    $latest = Get-LatestAssistantMessageInfo -SessionFilePath $SessionFilePath
  }

  return [ordered]@{
    observed = ([int64]$latest.epochMs -gt $BaselineEpochMs)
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
    "--profile", $ProfileName,
    "system", "event",
    "--mode", $Mode,
    "--text", $Text,
    "--timeout", "$TimeoutMs",
    "--json"
  )

  if ($ExpectFinal.IsPresent) {
    $args += "--expect-final"
  }

  $raw = & openclaw.cmd @args 2>&1
  $exitCode = $LASTEXITCODE
  $combined = (($raw | Out-String).Trim())

  $parsed = Try-ParseJsonAny -RawText $combined

  return [ordered]@{
    ok = ($exitCode -eq 0)
    exitCode = $exitCode
    raw = $combined
    parsed = $parsed.value
    parsedOk = $parsed.ok
  }
}

if ([string]::IsNullOrWhiteSpace($ResumeText)) {
  $ResumeText = "Gateway restart finished. Resume pending task now. Reason: $Reason"
}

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

$mainSessionFilePath = Get-MainSessionFilePath -ProfileName $Profile
$baselineAssistant = $null
if ($mainSessionFilePath) {
  $baselineAssistant = Get-LatestAssistantMessageInfo -SessionFilePath $mainSessionFilePath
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
    mainSessionFilePath = $mainSessionFilePath
    baselineAssistantEpochMs = if ($baselineAssistant) { [int64]$baselineAssistant.epochMs } else { 0 }
    wakeMode = $WakeMode
    resumeText = $ResumeText
    at = (Get-Date).ToString("o")
  }
  Write-Artifact -Object $dry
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

$killedTargetPids = @()
foreach ($targetPid in $killTargetPids) {
  if (Get-Process -Id $targetPid -ErrorAction SilentlyContinue) {
    & taskkill /PID $targetPid /F | Out-Null
    $killedTargetPids += $targetPid
  }
}

$deadline = (Get-Date).AddSeconds($HealthTimeoutSeconds)
$healthy = Test-GatewayHealthy -ProfileName $Profile
while (-not $healthy -and (Get-Date) -lt $deadline) {
  Start-Sleep -Milliseconds $HealthPollMilliseconds
  $healthy = Test-GatewayHealthy -ProfileName $Profile
}

if (-not $healthy) {
  $fail = [ordered]@{
    status = "FAIL"
    reason = "gateway_health_timeout"
    profile = $Profile
    port = $Port
    bind = $Bind
    guardian = $guardian
    oldMatchCount = $beforeSnapshot.Count
    killedTargetPids = $killedTargetPids
    healthTimeoutSeconds = $HealthTimeoutSeconds
    at = (Get-Date).ToString("o")
  }
  Write-Artifact -Object $fail
  $fail | ConvertTo-Json -Depth 12
  exit 1
}

$event = Send-ResumeSystemEvent -ProfileName $Profile -Mode $WakeMode -Text $ResumeText -TimeoutMs $EventTimeoutMs -ExpectFinal

$resumeObservation = [ordered]@{
  attempted = $false
  observed = $false
  reason = "not-run"
  mainSessionFilePath = $mainSessionFilePath
  baselineAssistantEpochMs = if ($baselineAssistant) { [int64]$baselineAssistant.epochMs } else { 0 }
  latestAssistantEpochMs = if ($baselineAssistant) { [int64]$baselineAssistant.epochMs } else { 0 }
  latestAssistantTimestamp = if ($baselineAssistant) { [string]$baselineAssistant.timestamp } else { "" }
  latestAssistantTextPreview = if ($baselineAssistant) { ([string]$baselineAssistant.text).Substring(0, [Math]::Min(120, ([string]$baselineAssistant.text).Length)) } else { "" }
}

if (-not $SkipResumeObservation.IsPresent) {
  if ($mainSessionFilePath -and $baselineAssistant) {
    $resumeObservation.attempted = $true
    $observed = Wait-ForAssistantResumeTurn `
      -SessionFilePath $mainSessionFilePath `
      -BaselineEpochMs ([int64]$baselineAssistant.epochMs) `
      -TimeoutSeconds $ResumeObserveTimeoutSeconds `
      -PollMilliseconds $ResumeObservePollMilliseconds

    $latestInfo = $observed.latest
    $resumeObservation.observed = [bool]$observed.observed
    $resumeObservation.reason = if ($observed.observed) { "assistant-turn-observed" } else { "assistant-turn-not-observed-before-timeout" }
    $resumeObservation.latestAssistantEpochMs = [int64]$latestInfo.epochMs
    $resumeObservation.latestAssistantTimestamp = [string]$latestInfo.timestamp
    if (-not [string]::IsNullOrWhiteSpace([string]$latestInfo.text)) {
      $preview = [string]$latestInfo.text
      $resumeObservation.latestAssistantTextPreview = $preview.Substring(0, [Math]::Min(120, $preview.Length))
    }
  }
  else {
    $resumeObservation.attempted = $true
    $resumeObservation.reason = "main-session-file-unavailable"
  }
}

$overallStatus = "PASS"
if (-not $event.ok) {
  $overallStatus = "DEGRADED"
}
elseif ($resumeObservation.attempted -and -not $resumeObservation.observed) {
  $overallStatus = "DEGRADED"
}

$result = [ordered]@{
  status = $overallStatus
  reason = $Reason
  profile = $Profile
  port = $Port
  bind = $Bind
  guardian = $guardian
  oldMatchCount = $beforeSnapshot.Count
  killedTargetPids = $killedTargetPids
  gatewayHealthy = $healthy
  wakeMode = $WakeMode
  resumeText = $ResumeText
  event = $event
  resumeObservation = $resumeObservation
  artifactPath = $artifactPath
  at = (Get-Date).ToString("o")
}

Write-Artifact -Object $result
$result | ConvertTo-Json -Depth 12

if (-not $event.ok) {
  exit 3
}

if ($resumeObservation.attempted -and -not $resumeObservation.observed) {
  exit 4
}
