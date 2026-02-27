param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$Profile = "fastlane",
  [int]$HealthTimeoutSeconds = 45,
  [int]$PollMilliseconds = 750,
  [switch]$Watch,
  [int]$WatchIntervalSeconds = 5
)

$ErrorActionPreference = "Stop"

$lifecycleDir = Join-Path $WorkspaceRoot "brain\_state\lifecycle"
$requestPath = Join-Path $lifecycleDir "gateway-restart-request.json"
$inProgressPath = Join-Path $lifecycleDir "gateway-restart-in-progress.json"
$completedPath = Join-Path $lifecycleDir "gateway-restart-completed.json"
$failedPath = Join-Path $lifecycleDir "gateway-restart-failed.json"

New-Item -ItemType Directory -Path $lifecycleDir -Force | Out-Null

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

  if (-not (Test-Path $Path)) {
    return $null
  }

  $raw = Get-Content -Path $Path -Raw -ErrorAction Stop
  if ([string]::IsNullOrWhiteSpace($raw)) {
    return $null
  }

  return $raw | ConvertFrom-Json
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

  $startedAt = (Get-Date).ToString("o")
  $inProgress = [ordered]@{
    status = "IN_PROGRESS"
    requestId = $request.requestId
    startedAt = $startedAt
    profile = $reqProfile
    port = $reqPort
    bind = $reqBind
    reason = $request.reason
  }
  Write-JsonFile -Path $inProgressPath -Object $inProgress

  try {
    $startArgs = @("--profile", $reqProfile, "gateway", "run", "--port", "$reqPort", "--bind", $reqBind, "--force")
    $proc = Start-Process -FilePath "openclaw.cmd" -ArgumentList $startArgs -PassThru -WindowStyle Hidden

    $deadline = (Get-Date).AddSeconds($HealthTimeoutSeconds)
    $healthy = $false
    while ((Get-Date) -lt $deadline) {
      Start-Sleep -Milliseconds $PollMilliseconds
      if (Test-GatewayHealthy -ProfileName $reqProfile) {
        $healthy = $true
        break
      }
    }

    if (-not $healthy) {
      $failPayload = [ordered]@{
        status = "FAIL"
        requestId = $request.requestId
        failedAt = (Get-Date).ToString("o")
        reason = "gateway health timeout"
        profile = $reqProfile
        port = $reqPort
        bind = $reqBind
        launcherPid = $proc.Id
      }
      Write-JsonFile -Path $failedPath -Object $failPayload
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

    $passPayload = [ordered]@{
      status = "PASS"
      requestId = $request.requestId
      completedAt = (Get-Date).ToString("o")
      profile = $reqProfile
      port = $reqPort
      bind = $reqBind
      launcherPid = $proc.Id
      resumeCommand = $resumeCommand
      resumeResult = $resumeResult
    }

    Write-JsonFile -Path $completedPath -Object $passPayload

    Remove-Item -Path $requestPath -Force -ErrorAction SilentlyContinue
    Remove-Item -Path $inProgressPath -Force -ErrorAction SilentlyContinue

    return $passPayload
  }
  catch {
    $failPayload = [ordered]@{
      status = "FAIL"
      requestId = $request.requestId
      failedAt = (Get-Date).ToString("o")
      reason = $_.Exception.Message
    }
    Write-JsonFile -Path $failedPath -Object $failPayload
    return $failPayload
  }
}

if ($Watch.IsPresent) {
  while ($true) {
    $result = Invoke-RestartRequest
    ($result | ConvertTo-Json -Depth 12)
    Start-Sleep -Seconds $WatchIntervalSeconds
  }
}
else {
  $result = Invoke-RestartRequest
  ($result | ConvertTo-Json -Depth 12)
}
