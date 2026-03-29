[CmdletBinding()]
param(
    [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace"
)

$ErrorActionPreference = "Stop"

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
$statePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-worker-state.json"
$eventsPath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-worker-events.jsonl"
$previous = $null
$workerPid = 0

if (Test-Path $statePath) {
    try {
        $previous = Get-Content -Path $statePath -Raw | ConvertFrom-Json
        $workerPid = [int]($previous.pid | ForEach-Object { $_ })
    } catch {
        $workerPid = 0
    }
}

if ($workerPid -gt 0) {
    $proc = Get-Process -Id $workerPid -ErrorAction SilentlyContinue
    if ($proc) {
        Stop-Process -Id $workerPid -Force
    }
}

Write-JsonFile -Path $statePath -Payload @{
    kind = "me_anna_temporal_worker_state_v1"
    running = $false
    pid = 0
    endpoint = if ($previous) { [string]$previous.endpoint } else { "127.0.0.1:7233" }
    namespace = if ($previous) { [string]$previous.namespace } else { "default" }
    taskQueue = if ($previous) { [string]$previous.taskQueue } else { "me-anna-outbound" }
    workerIdentity = if ($previous) { [string]$previous.workerIdentity } else { "me-anna-temporal-worker" }
    workflowTypes = @("OutboundCheckInWorkflow")
    startedAt = if ($previous) { [string]$previous.startedAt } else { "" }
    stoppedAt = (Get-Date).ToUniversalTime().ToString("o")
    lastError = ""
    summary = "Temporal worker is stopped."
    statePath = "brain\_state\lifecycle\temporal-worker-state.json"
    eventsPath = "brain\_state\lifecycle\temporal-worker-events.jsonl"
}

$event = @{
    eventType = "temporal_worker_stopped"
    createdAt = (Get-Date).ToUniversalTime().ToString("o")
    pid = $workerPid
    taskQueue = if ($previous) { [string]$previous.taskQueue } else { "me-anna-outbound" }
    sourceRef = "stop_temporal_worker.ps1"
    summary = "Temporal worker stopped."
} | ConvertTo-Json -Compress
Add-Content -Path $eventsPath -Value $event -Encoding UTF8

Write-Output "Temporal worker stopped."
