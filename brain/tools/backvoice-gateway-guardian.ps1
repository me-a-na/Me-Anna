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
$probeStatePath = Join-Path $stateDir "backvoice-gateway-probe-state.json"
$tokenPath = Join-Path $stateDir "backvoice-gateway-token.txt"
$policyPath = Join-Path $WorkspaceRoot "brain\config\me_anna_backvoice_worker_policy.json"
$gatewayScriptPath = Join-Path $WorkspaceRoot "brain\tools\backvoice_gateway.py"
$gatewayCmdPath = Join-Path $HOME ".openclaw-fastlane-backvoice\gateway.cmd"
$templatePath = Join-Path $WorkspaceRoot "brain\config\windows_task_templates\openclaw-backvoice-gateway-fastlane.task.xml"
$logPath = Join-Path $stateDir "backvoice-gateway-guardian.log"

New-Item -ItemType Directory -Path $stateDir -Force | Out-Null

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

function Write-ProbeState {
  param($Payload)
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
    statePath = "brain\\_state\\lifecycle\\backvoice-gateway-probe-state.json"
    lastUpdatedAt = (Get-Date).ToUniversalTime().ToString("o")
  }
  foreach ($key in $current.Keys) {
    $state[$key] = $current[$key]
  }
  Set-Content -LiteralPath $probeStatePath -Value ($state | ConvertTo-Json -Depth 8) -Encoding UTF8
  return $state
}

function Get-GatewayConfig {
  $policy = Read-JsonFile -Path $policyPath
  $gateway = if ($policy -and $policy.PSObject.Properties.Name -contains "gateway") { $policy.gateway } else { $null }
  $auth = if ($gateway -and $gateway.PSObject.Properties.Name -contains "auth") { $gateway.auth } else { $null }
  return [ordered]@{
    host = if ($gateway -and $gateway.PSObject.Properties.Name -contains "host") { [string]$gateway.host } else { "127.0.0.1" }
    port = if ($gateway -and $gateway.PSObject.Properties.Name -contains "port") { [int]$gateway.port } else { 18789 }
    token = if ($auth -and $auth.PSObject.Properties.Name -contains "token") { [string]$auth.token } else { "" }
  }
}

function Get-RunningGatewayProcesses {
  $config = Get-GatewayConfig
  $port = [int]$config.port
  $escapedGatewayCmdPath = [regex]::Escape($gatewayCmdPath)
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      (($_.Name -eq 'node.exe') -and ([string]$_.CommandLine -like "*index.js gateway --port $port*")) -or
      (($_.Name -eq 'cmd.exe') -and ([string]$_.CommandLine -match $escapedGatewayCmdPath))
    } |
    Sort-Object CreationDate
  return @($items)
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
  $proc = Start-Process -FilePath $openclawCmd -ArgumentList @('--profile','fastlane','gateway','health','--url',("ws://{0}:{1}" -f $Config.host, $Config.port),'--token',$Token,'--json') -PassThru -WindowStyle Hidden -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath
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
  $gatewayPid = 0
  if ($state -and $state.PSObject.Properties.Name -contains "pid") {
    try { $gatewayPid = [int]$state.pid } catch { $gatewayPid = 0 }
  }
  $running = $false
  if ($gatewayPid -gt 0) {
    $running = $null -ne (Get-Process -Id $gatewayPid -ErrorAction SilentlyContinue)
  }
  $gatewayProcesses = Get-RunningGatewayProcesses
  if (-not $running -and $gatewayProcesses.Count -gt 0) {
    $running = $true
    $gatewayPid = [int]$gatewayProcesses[0].ProcessId
  }
  $ready = $false
  if ($running -and -not [string]::IsNullOrWhiteSpace($token)) {
    $probe = Invoke-GatewayReadinessProbe -Config $config -Token $token
    $ready = [bool]($probe.ok)
  }
  return [ordered]@{
    available = ($null -ne $state)
    running = $running
    ready = $ready
    pid = $gatewayPid
    port = [int]$config.port
    state = $state
    runningGatewayCount = $gatewayProcesses.Count
  }
}

function Start-GatewayProcess {
  $existing = Get-RunningGatewayProcesses
  if ($existing.Count -gt 0) {
    $existingPid = [int]$existing[0].ProcessId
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
  if (-not $health.running) {
    Start-GatewayProcess | Out-Null
    Start-Sleep -Milliseconds 1500
    $health = Test-GatewayHealthy
  }
  elseif (-not $health.ready) {
    Write-Log -Level "WARN" -Message ("Backvoice gateway is running but not ready; suppressing relaunch to avoid duplicate visible windows.")
  }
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
  Write-Output (@{
    status = "PASS"
    taskName = $TaskName
    health = $health
    statePath = $statePath
  } | ConvertTo-Json -Depth 8)
  exit 0
}

if ($Once) {
  $health = Invoke-GuardianPass
  Write-Output (@{
    status = "PASS"
    taskName = $TaskName
    health = $health
    statePath = $statePath
  } | ConvertTo-Json -Depth 8)
  exit 0
}

while ($true) {
  try {
    Invoke-GuardianPass | Out-Null
  }
  catch {
    Write-Log -Level "WARN" -Message $_.Exception.Message
  }
  Start-Sleep -Milliseconds ([Math]::Max(500, $PollMilliseconds))
}
