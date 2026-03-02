param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$Profile = "fastlane",
  [int]$Port = 18790,
  [string]$Bind = "loopback",
  [int]$PollMilliseconds = 1000,
  [int]$RetryDelayMs = 250,
  [int]$LaunchCooldownSeconds = 20,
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
$logPath = Join-Path $stateDir "gateway-port-guardian.log"
$resumeRequestPath = Join-Path $stateDir "gateway-resume-request.json"
$resumeDispatchPath = Join-Path $stateDir "gateway-resume-dispatch-last.json"

New-Item -ItemType Directory -Path $stateDir -Force | Out-Null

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

  $escapedProfile = $ProfileName.Replace('"', '""')
  $escapedSession = $SessionId.Replace('"', '""')
  $escapedMessage = $Message.Replace('"', '""')
  $argLine = "--profile `"$escapedProfile`" agent --session-id `"$escapedSession`" --message `"$escapedMessage`" --timeout $AgentTimeoutSeconds --json"

  $proc = $null
  try {
    $proc = Start-Process -FilePath "openclaw.cmd" -ArgumentList $argLine -PassThru -WindowStyle Hidden -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath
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

  if (-not $State.Contains("launcherWindowPid")) {
    return $false
  }

  $launcherPid = 0
  try {
    $launcherPid = [int]$State.launcherWindowPid
  }
  catch {
    return $false
  }

  if ($launcherPid -le 0) {
    return $false
  }

  return [bool](Get-Process -Id $launcherPid -ErrorAction SilentlyContinue)
}

function Start-VisibleGatewayWindow {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber,
    [Parameter(Mandatory = $true)][string]$BindMode,
    [Parameter(Mandatory = $true)][int]$RetryMilliseconds
  )

  $openclawCmd = (Get-Command openclaw.cmd -ErrorAction Stop).Source
  $openclawEsc = Escape-SingleQuoted -Value $openclawCmd
  $profileEsc = Escape-SingleQuoted -Value $ProfileName
  $bindEsc = Escape-SingleQuoted -Value $BindMode

  $launcherScript = @"
`$ErrorActionPreference = 'Continue'
try {
  `$Host.UI.RawUI.WindowTitle = 'OpenClaw Fastlane Gateway (auto-retry)'
} catch {}
Write-Host '[port-guardian] visible gateway launcher started.'
Write-Host '[port-guardian] command: openclaw.cmd --profile $ProfileName gateway run --port $PortNumber --bind $BindMode'
while (`$true) {
  & '$openclawEsc' --profile '$profileEsc' gateway run --port $PortNumber --bind '$bindEsc'
  `$code = `$LASTEXITCODE
  Write-Host "[port-guardian] gateway exited code `$code; retrying in $RetryMilliseconds ms..."
  Start-Sleep -Milliseconds $RetryMilliseconds
}
"@

  $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($launcherScript))
  $proc = Start-Process -FilePath "powershell.exe" -ArgumentList @(
      "-NoExit",
      "-NoProfile",
      "-ExecutionPolicy", "Bypass",
      "-EncodedCommand", $encoded
    ) -PassThru

  Start-Sleep -Milliseconds 250
  if (-not (Get-Process -Id $proc.Id -ErrorAction SilentlyContinue)) {
    throw "Failed to spawn visible gateway launcher window."
  }

  return $proc.Id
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

  return (@(
      "-NoProfile",
      "-ExecutionPolicy Bypass",
      "-WindowStyle Hidden",
      "-File $escapedScriptPath",
      "-WorkspaceRoot $escapedWorkspace",
      "-Profile $escapedProfile",
      "-Port $Port",
      "-Bind $escapedBind",
      "-PollMilliseconds $PollMilliseconds",
      "-RetryDelayMs $RetryDelayMs",
      "-LaunchCooldownSeconds $LaunchCooldownSeconds",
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

    $action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $argLine
    $trigger = New-ScheduledTaskTrigger -AtLogOn
    $settings = New-ScheduledTaskSettingsSet `
      -AllowStartIfOnBatteries `
      -DontStopIfGoingOnBatteries `
      -MultipleInstances IgnoreNew

    $userId = "$env:USERDOMAIN\$env:USERNAME"
    $principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel Limited

    Register-ScheduledTask `
      -TaskName $TaskLabel `
      -Description "Keeps OpenClaw fastlane gateway window alive by launching visible gateway run when port is free" `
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
    Write-Log -Level "WARN" -Message "Scheduled task install failed, falling back to Startup folder: $scheduledTaskError"
  }

  if (-not $scheduledTaskInstalled) {
    $cmdContent = @"
@echo off
powershell.exe $argLine
"@
    Set-Content -Path $startupCmdPath -Value $cmdContent -Encoding ASCII

    if ($StartNow.IsPresent) {
      Start-Process -FilePath "powershell.exe" -ArgumentList $argLine -WindowStyle Hidden | Out-Null
    }

    Write-Log -Message "Startup folder fallback installed: $startupCmdPath (startNow=$($StartNow.IsPresent))"

    return ([ordered]@{
      status = "INSTALLED_STARTUP_FOLDER"
      taskName = $TaskLabel
      startupCmdPath = $startupCmdPath
      startNow = [bool]$StartNow.IsPresent
      scheduledTaskError = $scheduledTaskError
      at = (Get-Date).ToString("o")
    } | ConvertTo-Json -Depth 10)
  }

  return ([ordered]@{
    status = "INSTALLED_SCHEDULED_TASK"
    taskName = $TaskLabel
    startNow = [bool]$StartNow.IsPresent
    startupCmdPath = $startupCmdPath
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
  $task = Get-ScheduledTask -TaskName $TaskLabel -ErrorAction SilentlyContinue
  $taskInfo = if ($task) { Get-ScheduledTaskInfo -TaskName $TaskLabel -ErrorAction SilentlyContinue } else { $null }
  $startupCmdPath = Get-StartupCmdPath -ProfileName $Profile -PortNumber $Port

  $gatewayProcs = @(Get-GatewayProcessSnapshot -ProfileName $Profile -PortNumber $Port -BindMode $Bind)
  $portListening = Test-PortListening -PortNumber $Port
  $launcherAlive = Resolve-LauncherAlive -State $state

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
      resumeRequestPending = [bool](Test-Path $resumeRequestPath)
      resumeRequestPath = $resumeRequestPath
      resumeDispatchPath = $resumeDispatchPath
      lastResumeRequestId = if ($state.Contains("lastResumeRequestId")) { $state.lastResumeRequestId } else { $null }
      lastResumeDispatchAt = if ($state.Contains("lastResumeDispatchAt")) { $state.lastResumeDispatchAt } else { $null }
      lastResumeDispatchOk = if ($state.Contains("lastResumeDispatchOk")) { $state.lastResumeDispatchOk } else { $null }
      statePath = $statePath
      logPath = $logPath
    }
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

  Write-Log -Message "Guardian loop started (profile=$Profile, port=$Port, bind=$Bind, pollMs=$PollMilliseconds, cooldownSec=$LaunchCooldownSeconds)"

  while ($true) {
    $state = Read-State
    $gatewayProcs = @(Get-GatewayProcessSnapshot -ProfileName $Profile -PortNumber $Port -BindMode $Bind)
    $portListening = Test-PortListening -PortNumber $Port
    $launcherAlive = Resolve-LauncherAlive -State $state

    if (-not $launcherAlive -and $state.Contains("launcherWindowPid")) {
      $state["launcherWindowPid"] = $null
    }

    $lastLaunchAt = $null
    if ($state.Contains("lastLaunchAt") -and -not [string]::IsNullOrWhiteSpace([string]$state.lastLaunchAt)) {
      try {
        $lastLaunchAt = [DateTimeOffset]::Parse([string]$state.lastLaunchAt).UtcDateTime
      }
      catch {
        $lastLaunchAt = $null
      }
    }

    $cooldownReady = $true
    if ($null -ne $lastLaunchAt) {
      $elapsedSec = ((Get-Date).ToUniversalTime() - $lastLaunchAt).TotalSeconds
      $cooldownReady = ($elapsedSec -ge $LaunchCooldownSeconds)
    }

    $shouldLaunch = (-not $portListening) -and ($gatewayProcs.Count -eq 0) -and (-not $launcherAlive) -and $cooldownReady

    if ($shouldLaunch) {
      try {
        $newWindowPid = Start-VisibleGatewayWindow -ProfileName $Profile -PortNumber $Port -BindMode $Bind -RetryMilliseconds $RetryDelayMs
        $launchCount = 0
        if ($state.Contains("launchCount") -and $null -ne $state.launchCount) {
          $launchCount = [int]$state.launchCount
        }

        $state["launcherWindowPid"] = $newWindowPid
        $state["lastLaunchAt"] = (Get-Date).ToString("o")
        $state["launchCount"] = ($launchCount + 1)

        Write-Log -Message "Launched visible gateway window pid=$newWindowPid (profile=$Profile port=$Port bind=$Bind)"
      }
      catch {
        Write-Log -Level "ERROR" -Message "Launch failed: $($_.Exception.Message)"
      }
    }

    $resumeRequest = Read-ResumeRequest
    if ($null -ne $resumeRequest) {
      $requestProfile = if ($resumeRequest.Contains("profile")) { [string]$resumeRequest.profile } else { "" }
      $requestPort = if ($resumeRequest.Contains("port")) { [int]$resumeRequest.port } else { 0 }
      $profileMatches = ([string]::IsNullOrWhiteSpace($requestProfile) -or ($requestProfile -eq $Profile))
      $portMatches = ($requestPort -eq 0 -or $requestPort -eq $Port)

      $requestId = if ($resumeRequest.Contains("requestId") -and -not [string]::IsNullOrWhiteSpace([string]$resumeRequest.requestId)) { [string]$resumeRequest.requestId } else { "" }

      if ($profileMatches -and $portMatches) {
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
          $gatewayHealthy = $false
          if ($portListening -and $gatewayProcs.Count -gt 0) {
            $gatewayHealthy = Test-GatewayHealthy -ProfileName $Profile
          }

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
    $state["launcherAlive"] = Resolve-LauncherAlive -State $state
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
        launcherAlive = [bool]$state.launcherAlive
        launcherWindowPid = $state.launcherWindowPid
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
