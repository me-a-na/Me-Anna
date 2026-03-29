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
$statePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-dev-server-state.json"

$serverPid = 0
if (Test-Path $statePath) {
    try {
        $existing = Get-Content -Path $statePath -Raw | ConvertFrom-Json
        $serverPid = [int]($existing.pid | ForEach-Object { $_ })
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
    kind = "me_anna_temporal_dev_server_state_v1"
    running = $false
    pid = 0
    endpoint = "127.0.0.1:7233"
    uiUrl = "http://127.0.0.1:8233"
    binaryPath = "brain\tools\vendor\temporal-cli\temporal.exe"
    stoppedAt = (Get-Date).ToUniversalTime().ToString("o")
    summary = "Temporal CLI dev server is stopped."
}

Write-Output "Temporal dev server stopped."
