[CmdletBinding()]
param(
    [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace"
)

$ErrorActionPreference = "Stop"

function Write-JsonFile {
    param([string]$Path,[hashtable]$Payload)
    $parent = Split-Path -Parent $Path
    if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
    $Payload | ConvertTo-Json -Depth 8 | Set-Content -Path $Path -Encoding UTF8
}

$workspacePath = [System.IO.Path]::GetFullPath($Workspace)
$statePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-postgres-server-state.json"
$previous = $null
$serverPid = 0

if (Test-Path $statePath) {
    try {
        $previous = Get-Content -Path $statePath -Raw | ConvertFrom-Json
        $serverPid = [int]($previous.pid | ForEach-Object { $_ })
    } catch {
        $serverPid = 0
    }
}

if ($serverPid -gt 0) {
    $proc = Get-Process -Id $serverPid -ErrorAction SilentlyContinue
    if ($proc) {
        Stop-Process -Id $serverPid -Force
    }
}

Write-JsonFile -Path $statePath -Payload @{
    kind = "me_anna_temporal_postgres_server_state_v1"
    running = $false
    pid = 0
    endpoint = if ($previous) { [string]$previous.endpoint } else { "127.0.0.1:9233" }
    httpEndpoint = if ($previous) { [string]$previous.httpEndpoint } else { "127.0.0.1:9243" }
    configFile = if ($previous) { [string]$previous.configFile } else { "" }
    stoppedAt = (Get-Date).ToUniversalTime().ToString("o")
    summary = "PostgreSQL-backed Temporal server is stopped."
}

Write-Output "Temporal PostgreSQL-backed server stopped."
