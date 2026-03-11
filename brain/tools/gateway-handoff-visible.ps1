param(
  [string]$Profile = "fastlane",
  [int]$Port = 18790,
  [string]$Bind = "loopback",
  [int]$CutoverDelayMs = 1000,
  [int]$RetryDelayMs = 250,
  [int]$HealthTimeoutSeconds = 120,
  [int]$HealthPollMilliseconds = 750,
  [switch]$DryRun
)

$ErrorActionPreference = "Stop"
if ($PSVersionTable.PSVersion.Major -ge 7) {
  $PSNativeCommandUseErrorActionPreference = $false
}

$workspaceRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$lifecycleDir = Join-Path $workspaceRoot "brain\_state\lifecycle"
$requestPath = Join-Path $lifecycleDir "gateway-restart-request.json"
$inProgressPath = Join-Path $lifecycleDir "gateway-restart-in-progress.json"
$completedPath = Join-Path $lifecycleDir "gateway-restart-completed.json"
$failedPath = Join-Path $lifecycleDir "gateway-restart-failed.json"
$eventsPath = Join-Path $lifecycleDir "gateway-lifecycle-events.jsonl"
$processorScriptPath = Join-Path $PSScriptRoot "process_gateway_restart_request.ps1"

New-Item -ItemType Directory -Path $lifecycleDir -Force | Out-Null

function Assert-FastlaneProfileName {
  param([Parameter(Mandatory = $true)][string]$ProfileName)

  if ($ProfileName -ne "fastlane") {
    throw "gateway-handoff-visible.ps1 is fastlane-only for ME-ANNA runtime; profile '$ProfileName' is not supported in this path."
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

function Read-JsonFile {
  param([Parameter(Mandatory = $true)][string]$Path)

  if (-not (Test-Path -LiteralPath $Path)) {
    return $null
  }

  $raw = Get-Content -Path $Path -Raw -Encoding UTF8 -ErrorAction Stop
  if ([string]::IsNullOrWhiteSpace($raw)) {
    return $null
  }

  return ($raw | ConvertFrom-Json)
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

function Start-RestartProcessor {
  param(
    [Parameter(Mandatory = $true)][string]$WorkspacePath,
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$TimeoutSeconds,
    [Parameter(Mandatory = $true)][int]$PollMilliseconds
  )

  if (-not (Test-Path -LiteralPath $processorScriptPath)) {
    throw "Restart processor missing: $processorScriptPath"
  }

  return Start-Process -FilePath "powershell.exe" `
    -ArgumentList @(
      "-NoProfile",
      "-ExecutionPolicy", "Bypass",
      "-WindowStyle", "Hidden",
      "-File", ('"{0}"' -f $processorScriptPath),
      "-WorkspaceRoot", ('"{0}"' -f $WorkspacePath),
      "-Profile", $ProfileName,
      "-HealthTimeoutSeconds", "$TimeoutSeconds",
      "-PollMilliseconds", "$PollMilliseconds"
    ) `
    -PassThru `
    -WindowStyle Hidden
}

Assert-FastlaneProfileName -ProfileName $Profile

$oldPortOwner = Get-GatewayPortOwnerSnapshot -PortNumber $Port
$restartRequest = [ordered]@{
  requestId = [guid]::NewGuid().ToString()
  requestedAt = (Get-Date).ToString("o")
  requestedBy = "operator"
  source = "gateway-handoff-visible"
  reason = "visible_handoff_restart"
  profile = $Profile
  port = $Port
  bind = $Bind
  oldPid = if ([bool]$oldPortOwner.listening) { [int]$oldPortOwner.processId } else { 0 }
  oldStartedAt = if ([bool]$oldPortOwner.listening) { [string]$oldPortOwner.processStart } else { "" }
  activeRoot = ""
  continuitySessionKey = ""
}

if ($DryRun.IsPresent) {
  [ordered]@{
    status = "DRY_RUN"
    profile = $Profile
    port = $Port
    bind = $Bind
    healthTimeoutSeconds = $HealthTimeoutSeconds
    healthPollMilliseconds = $HealthPollMilliseconds
    cutoverDelayMs = $CutoverDelayMs
    retryDelayMs = $RetryDelayMs
    requestPath = $requestPath
    inProgressPath = $inProgressPath
    completedPath = $completedPath
    failedPath = $failedPath
    eventsPath = $eventsPath
    processorScriptPath = $processorScriptPath
    oldPortOwner = $oldPortOwner
    restartRequest = $restartRequest
    at = (Get-Date).ToString("o")
  } | ConvertTo-Json -Depth 12
  return
}

if (Test-Path -LiteralPath $inProgressPath) {
  $inProgress = Read-JsonFile -Path $inProgressPath
  [ordered]@{
    status = "IN_PROGRESS"
    requestId = if ($inProgress -and $inProgress.requestId) { [string]$inProgress.requestId } else { "" }
    requestedAt = if ($inProgress -and $inProgress.requestedAt) { [string]$inProgress.requestedAt } else { "" }
    profile = $Profile
    port = $Port
    bind = $Bind
    requestPath = $requestPath
    inProgressPath = $inProgressPath
    completedPath = $completedPath
    failedPath = $failedPath
    eventsPath = $eventsPath
    processorScriptPath = $processorScriptPath
    oldPortOwner = $oldPortOwner
    at = (Get-Date).ToString("o")
  } | ConvertTo-Json -Depth 12
  return
}

Write-JsonFile -Path $requestPath -Object $restartRequest
$processor = Start-RestartProcessor `
  -WorkspacePath $workspaceRoot `
  -ProfileName $Profile `
  -TimeoutSeconds $HealthTimeoutSeconds `
  -PollMilliseconds $HealthPollMilliseconds

[ordered]@{
  status = "REQUESTED"
  requestId = [string]$restartRequest.requestId
  requestedAt = [string]$restartRequest.requestedAt
  requestedBy = [string]$restartRequest.requestedBy
  profile = $Profile
  port = $Port
  bind = $Bind
  oldPortOwner = $oldPortOwner
  requestPath = $requestPath
  inProgressPath = $inProgressPath
  completedPath = $completedPath
  failedPath = $failedPath
  eventsPath = $eventsPath
  processorScriptPath = $processorScriptPath
  restartProcessorPid = if ($processor) { [int]$processor.Id } else { 0 }
  cutoverDelayMs = $CutoverDelayMs
  retryDelayMs = $RetryDelayMs
  at = (Get-Date).ToString("o")
} | ConvertTo-Json -Depth 12
return
