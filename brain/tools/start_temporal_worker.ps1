[CmdletBinding()]
param(
    [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace"
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

function Write-JsonFile {
    param(
        [string]$Path,
        [hashtable]$Payload
    )
    $parent = Split-Path -Parent $Path
    if (-not (Test-Path $parent)) {
        New-Item -ItemType Directory -Force -Path $parent | Out-Null
    }
    $Payload | ConvertTo-Json -Depth 8 | Set-Content -Path $Path -Encoding UTF8
}

$workspacePath = [System.IO.Path]::GetFullPath($Workspace)
$workerScript = Join-Path $workspacePath "brain\tools\me_anna_temporal_worker.py"
$statePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-worker-state.json"
$eventsPath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-worker-events.jsonl"
$stdoutPath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-worker.stdout.log"
$stderrPath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-worker.stderr.log"
$configPath = Join-Path $workspacePath "brain\config\me_anna_temporal_runtime.json"

if (-not (Test-Path $configPath)) {
    throw "Temporal runtime config is missing at $configPath."
}
$config = Get-Content -Path $configPath -Raw | ConvertFrom-Json
if (-not [bool]$config.enabled) {
    throw "Temporal runtime config is disabled; enable it before starting the Temporal worker."
}

if (Test-Path $statePath) {
    try {
        $existing = Get-Content -Path $statePath -Raw | ConvertFrom-Json
        $existingPid = [int]($existing.pid | ForEach-Object { $_ })
        if ($existingPid -gt 0 -and (Get-Process -Id $existingPid -ErrorAction SilentlyContinue)) {
            Write-Output "Temporal worker is already running on pid $existingPid."
            exit 0
        }
    } catch {
    }
}

$proc = Start-Process -FilePath "python" `
    -ArgumentList @("""$workerScript""", "--workspace", """$workspacePath""") `
    -WorkingDirectory (Split-Path -Parent $workerScript) `
    -WindowStyle Hidden `
    -PassThru `
    -RedirectStandardOutput $stdoutPath `
    -RedirectStandardError $stderrPath

Start-Sleep -Seconds 2
if (-not (Get-Process -Id $proc.Id -ErrorAction SilentlyContinue)) {
    throw "Temporal worker exited before reaching steady state."
}

Write-JsonFile -Path $statePath -Payload @{
    kind = "me_anna_temporal_worker_state_v1"
    running = $true
    pid = $proc.Id
    endpoint = [string]$config.endpoint
    namespace = [string]$config.namespace
    taskQueue = [string]$config.taskQueue
    workerIdentity = [string]$config.workerIdentity
    workflowTypes = @("OutboundCheckInWorkflow")
    startedAt = (Get-Date).ToUniversalTime().ToString("o")
    stoppedAt = ""
    lastError = ""
    summary = "Temporal worker is running for ME-ANNA mirror execution."
    statePath = "brain\_state\lifecycle\temporal-worker-state.json"
    eventsPath = "brain\_state\lifecycle\temporal-worker-events.jsonl"
}

$event = @{
    eventType = "temporal_worker_started"
    createdAt = (Get-Date).ToUniversalTime().ToString("o")
    pid = $proc.Id
    taskQueue = [string]$config.taskQueue
    sourceRef = "start_temporal_worker.ps1"
    summary = "Temporal worker started for ME-ANNA mirror execution."
} | ConvertTo-Json -Compress
Add-Content -Path $eventsPath -Value $event -Encoding UTF8

Write-Output "Temporal worker started on pid $($proc.Id)"
