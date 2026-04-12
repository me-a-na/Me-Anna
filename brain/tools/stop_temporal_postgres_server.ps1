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

function Normalize-MatchText {
    param([string]$Value)
    return ([string]$Value).ToLower().Replace('/','\')
}

function Get-TemporalUiViewerProcesses {
    param(
        [string]$WorkspacePath,
        [string]$UiScriptPath
    )
    $workspaceNormalized = Normalize-MatchText $WorkspacePath
    $scriptNormalized = Normalize-MatchText $UiScriptPath
    $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
        Where-Object {
            (($_.Name -eq 'python.exe') -or ($_.Name -eq 'pythonw.exe') -or ($_.Name -eq 'py.exe')) -and
            ([string]$_.CommandLine).ToLower().Replace('/','\').Contains($workspaceNormalized) -and
            ([string]$_.CommandLine).ToLower().Replace('/','\').Contains($scriptNormalized)
        } |
        Sort-Object CreationDate
    return @($items)
}

function Stop-ProcessTreeBestEffort {
    param([int]$ProcessId)
    if ($ProcessId -le 0) {
        return $false
    }
    try { Stop-Process -Id $ProcessId -Force -ErrorAction SilentlyContinue } catch {}
    try { & taskkill /PID $ProcessId /T /F | Out-Null } catch {}
    return $true
}

$workspacePath = [System.IO.Path]::GetFullPath($Workspace)
$statePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-postgres-server-state.json"
$uiStatePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-postgres-ui-state.json"
$uiScriptPath = Join-Path $workspacePath "brain\tools\temporal_postgres_ui.py"
$previous = $null
$serverPid = 0
$uiPrevious = $null
$uiPid = 0

if (Test-Path $statePath) {
    try {
        $previous = Get-Content -Path $statePath -Raw | ConvertFrom-Json
        $serverPid = [int]($previous.pid | ForEach-Object { $_ })
    } catch {
        $serverPid = 0
    }
}
if (Test-Path $uiStatePath) {
    try {
        $uiPrevious = Get-Content -Path $uiStatePath -Raw | ConvertFrom-Json
        $uiPid = [int]($uiPrevious.pid | ForEach-Object { $_ })
    } catch {
        $uiPid = 0
    }
}

if ($serverPid -gt 0) {
    $proc = Get-Process -Id $serverPid -ErrorAction SilentlyContinue
    if ($proc) {
        Stop-ProcessTreeBestEffort -ProcessId $serverPid | Out-Null
    }
}
 $retiredUiPids = @()
if ($uiPid -gt 0) {
    $uiProc = Get-Process -Id $uiPid -ErrorAction SilentlyContinue
    if ($uiProc) {
        if (Stop-ProcessTreeBestEffort -ProcessId $uiPid) {
            $retiredUiPids += $uiPid
        }
    }
}
$uiProcesses = if (Test-Path -LiteralPath $uiScriptPath) { @(Get-TemporalUiViewerProcesses -WorkspacePath $workspacePath -UiScriptPath $uiScriptPath) } else { @() }
foreach ($uiProc in $uiProcesses) {
    $procId = [int]($uiProc.ProcessId | ForEach-Object { $_ })
    if ($procId -le 0 -or $retiredUiPids -contains $procId) {
        continue
    }
    if (Stop-ProcessTreeBestEffort -ProcessId $procId) {
        $retiredUiPids += $procId
    }
}

Write-JsonFile -Path $statePath -Payload @{
    kind = "me_anna_temporal_postgres_server_state_v1"
    running = $false
    pid = 0
    endpoint = if ($previous) { [string]$previous.endpoint } else { "127.0.0.1:9233" }
    httpEndpoint = if ($previous) { [string]$previous.httpEndpoint } else { "127.0.0.1:9243" }
    uiPid = 0
    uiUrl = if ($previous) { [string]$previous.uiUrl } else { "http://127.0.0.1:8233" }
    configFile = if ($previous) { [string]$previous.configFile } else { "" }
    stoppedAt = (Get-Date).ToUniversalTime().ToString("o")
    summary = "PostgreSQL-backed Temporal server is stopped."
}
Write-JsonFile -Path $uiStatePath -Payload @{
    kind = "me_anna_temporal_postgres_ui_state_v1"
    running = $false
    pid = 0
    uiUrl = if ($uiPrevious) { [string]$uiPrevious.uiUrl } else { "http://127.0.0.1:8233" }
    apiBaseUrl = if ($uiPrevious) { [string]$uiPrevious.apiBaseUrl } else { "http://127.0.0.1:9243" }
    retiredUiPids = @($retiredUiPids | Select-Object -Unique)
    stoppedAt = (Get-Date).ToUniversalTime().ToString("o")
    summary = "Temporal PostgreSQL workflow viewer is stopped."
}

Write-Output "Temporal PostgreSQL-backed server stopped."
