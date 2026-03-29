[CmdletBinding()]
param(
    [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace"
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

function Test-TcpPort {
    param([string]$Address,[int]$Port)
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $iar = $client.BeginConnect($Address, $Port, $null, $null)
        $ok = $iar.AsyncWaitHandle.WaitOne(500)
        if (-not $ok) { return $false }
        $client.EndConnect($iar)
        return $true
    } catch {
        return $false
    } finally {
        $client.Close()
    }
}

function Write-JsonFile {
    param([string]$Path,[hashtable]$Payload)
    $parent = Split-Path -Parent $Path
    if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Force -Path $parent | Out-Null }
    $Payload | ConvertTo-Json -Depth 8 | Set-Content -Path $Path -Encoding UTF8
}

$workspacePath = [System.IO.Path]::GetFullPath($Workspace)
$serverInstallStatePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-server-install-state.json"
$bootstrapStatePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-postgres-bootstrap-state.json"
$statePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-postgres-server-state.json"
$stdoutPath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-postgres-server.stdout.log"
$stderrPath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-postgres-server.stderr.log"

if (-not (Test-Path $serverInstallStatePath)) { throw "Temporal server install state is missing. Run install_temporal_server.ps1 first." }
if (-not (Test-Path $bootstrapStatePath)) { throw "Temporal PostgreSQL bootstrap state is missing. Run bootstrap_temporal_postgres.ps1 first." }

$serverState = Get-Content -Path $serverInstallStatePath -Raw | ConvertFrom-Json
$bootstrapState = Get-Content -Path $bootstrapStatePath -Raw | ConvertFrom-Json
$serverExe = [string]$serverState.temporalServerExe
$configFile = [string]$bootstrapState.configFile

if (-not (Test-Path $serverExe)) { throw "temporal-server.exe not found at $serverExe" }
if (-not (Test-Path $configFile)) { throw "Temporal production config file not found at $configFile" }

if (Test-Path $statePath) {
    try {
        $existing = Get-Content -Path $statePath -Raw | ConvertFrom-Json
        $existingPid = [int]($existing.pid | ForEach-Object { $_ })
        if ($existingPid -gt 0 -and (Get-Process -Id $existingPid -ErrorAction SilentlyContinue)) {
            if (Test-TcpPort -Address "127.0.0.1" -Port 9233) {
                Write-Output "Temporal PostgreSQL server is already running on pid $existingPid."
                exit 0
            }
        }
    } catch {
    }
}

$proc = Start-Process -FilePath $serverExe `
    -ArgumentList @("--config-file", """$configFile""", "--allow-no-auth", "start") `
    -WorkingDirectory (Split-Path -Parent $serverExe) `
    -WindowStyle Hidden `
    -PassThru `
    -RedirectStandardOutput $stdoutPath `
    -RedirectStandardError $stderrPath

$deadline = (Get-Date).AddSeconds(40)
$ready = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 500
    if (Test-TcpPort -Address "127.0.0.1" -Port 9233) {
        $ready = $true
        break
    }
    if (-not (Get-Process -Id $proc.Id -ErrorAction SilentlyContinue)) {
        break
    }
}

if (-not $ready) {
    throw "Temporal PostgreSQL-backed server failed to reach ready state on 127.0.0.1:9233."
}

Write-JsonFile -Path $statePath -Payload @{
    kind = "me_anna_temporal_postgres_server_state_v1"
    running = $true
    pid = $proc.Id
    endpoint = "127.0.0.1:9233"
    httpEndpoint = "127.0.0.1:9243"
    configFile = $configFile
    startedAt = (Get-Date).ToUniversalTime().ToString("o")
    stdoutPath = "brain\_state\lifecycle\temporal-postgres-server.stdout.log"
    stderrPath = "brain\_state\lifecycle\temporal-postgres-server.stderr.log"
    summary = "PostgreSQL-backed Temporal server is running for ME-ANNA staging."
}

Write-Output "Temporal PostgreSQL-backed server started on pid $($proc.Id)"
