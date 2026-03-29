[CmdletBinding()]
param(
    [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace",
    [switch]$InstallIfMissing
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

function Test-TcpPort {
    param(
        [string]$Address,
        [int]$Port
    )
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $iar = $client.BeginConnect($Address, $Port, $null, $null)
        $ok = $iar.AsyncWaitHandle.WaitOne(500)
        if (-not $ok) {
            return $false
        }
        $client.EndConnect($iar)
        return $true
    } catch {
        return $false
    } finally {
        $client.Close()
    }
}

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

function Write-ServerState {
    param(
        [int]$ProcessId
    )
    Write-JsonFile -Path $statePath -Payload @{
        kind = "me_anna_temporal_dev_server_state_v1"
        running = $true
        pid = $ProcessId
        endpoint = "127.0.0.1:7233"
        uiUrl = "http://127.0.0.1:8233"
        binaryPath = "brain\tools\vendor\temporal-cli\temporal.exe"
        startedAt = (Get-Date).ToUniversalTime().ToString("o")
        stdoutPath = "brain\_state\lifecycle\temporal-dev-server.stdout.log"
        stderrPath = "brain\_state\lifecycle\temporal-dev-server.stderr.log"
        summary = "Temporal CLI dev server is running for ME-ANNA mirror-mode development."
    }
}

$workspacePath = [System.IO.Path]::GetFullPath($Workspace)
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$installScript = Join-Path $scriptDir "install_temporal_cli.ps1"
$binaryPath = Join-Path $workspacePath "brain\tools\vendor\temporal-cli\temporal.exe"
$statePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-dev-server-state.json"
$stdoutPath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-dev-server.stdout.log"
$stderrPath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-dev-server.stderr.log"

if (-not (Test-Path $binaryPath)) {
    if (-not $InstallIfMissing) {
        throw "Temporal CLI is not installed. Run install_temporal_cli.ps1 first or pass -InstallIfMissing."
    }
    & $installScript -Workspace $workspacePath | Out-Null
}

if (Test-Path $statePath) {
    try {
        $existing = Get-Content -Path $statePath -Raw | ConvertFrom-Json
        $existingPid = [int]($existing.pid | ForEach-Object { $_ })
        if ($existingPid -gt 0 -and (Get-Process -Id $existingPid -ErrorAction SilentlyContinue)) {
            if ((Test-TcpPort -Address "127.0.0.1" -Port 7233) -and (Test-TcpPort -Address "127.0.0.1" -Port 8233)) {
                Write-ServerState -ProcessId $existingPid
                Write-Output "Temporal dev server is already running on pid $existingPid."
                exit 0
            }
        }
    } catch {
    }
}

$runningProc = Get-Process temporal -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $binaryPath } | Select-Object -First 1
if ($runningProc -and (Test-TcpPort -Address "127.0.0.1" -Port 7233) -and (Test-TcpPort -Address "127.0.0.1" -Port 8233)) {
    Write-ServerState -ProcessId $runningProc.Id
    Write-Output "Temporal dev server is already running on pid $($runningProc.Id)."
    exit 0
}

$proc = Start-Process -FilePath $binaryPath `
    -ArgumentList @("server", "start-dev", "--ip", "0.0.0.0") `
    -WorkingDirectory (Split-Path -Parent $binaryPath) `
    -WindowStyle Hidden `
    -PassThru `
    -RedirectStandardOutput $stdoutPath `
    -RedirectStandardError $stderrPath

$deadline = (Get-Date).AddSeconds(30)
$ready = $false
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Milliseconds 500
    if ((Test-TcpPort -Address "127.0.0.1" -Port 7233) -and (Test-TcpPort -Address "127.0.0.1" -Port 8233)) {
        $ready = $true
        break
    }
    if (-not (Get-Process -Id $proc.Id -ErrorAction SilentlyContinue)) {
        break
    }
}

if (-not $ready) {
    throw "Temporal dev server failed to reach ready state on ports 7233/8233."
}

Write-ServerState -ProcessId $proc.Id

Write-Output "Temporal dev server started on pid $($proc.Id)"
