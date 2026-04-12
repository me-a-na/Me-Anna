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

function Read-JsonFile {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return $null }
    try {
        $raw = Get-Content -LiteralPath $Path -Raw -Encoding UTF8
        if ([string]::IsNullOrWhiteSpace($raw)) { return $null }
        return ($raw | ConvertFrom-Json)
    } catch {
        return $null
    }
}

function Resolve-PythonInvocation {
    $pythonCmd = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($pythonCmd) {
        return [ordered]@{ FilePath = $pythonCmd.Source; PrefixArgs = @() }
    }
    $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCmd) {
        return [ordered]@{ FilePath = $pythonCmd.Source; PrefixArgs = @() }
    }
    $pyCmd = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($pyCmd) {
        return [ordered]@{ FilePath = $pyCmd.Source; PrefixArgs = @("-3") }
    }
    throw "Python runtime not found for Temporal UI viewer."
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

function Get-TemporalUiListenerPid {
    param([int]$Port = 8233)
    $listener = Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
        Where-Object { $_.LocalAddress -eq '127.0.0.1' -and $_.LocalPort -eq $Port } |
        Select-Object -First 1
    if ($listener) {
        return [int]$listener.OwningProcess
    }
    return 0
}

function Stop-TemporalUiViewerProcesses {
    param(
        [array]$Processes,
        [int]$KeepPid = 0
    )
    $stopped = @()
    foreach ($proc in @($Processes)) {
        $procId = [int]($proc.ProcessId | ForEach-Object { $_ })
        if ($procId -le 0 -or ($KeepPid -gt 0 -and $procId -eq $KeepPid)) {
            continue
        }
        try { Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue } catch {}
        try { & taskkill /PID $procId /T /F | Out-Null } catch {}
        $stopped += $procId
    }
    return @($stopped | Select-Object -Unique)
}

function Start-TemporalUiViewer {
    param(
        [string]$WorkspacePath,
        [string]$UiStatePath,
        [string]$UiStdoutPath,
        [string]$UiStderrPath,
        [string]$ApiBaseUrl
    )
    $uiScriptPath = Join-Path $WorkspacePath "brain\tools\temporal_postgres_ui.py"
    if (-not (Test-Path -LiteralPath $uiScriptPath)) {
        throw "Temporal UI viewer script missing at $uiScriptPath"
    }
    $existingUiProcesses = @(Get-TemporalUiViewerProcesses -WorkspacePath $WorkspacePath -UiScriptPath $uiScriptPath)
    $listenerPid = Get-TemporalUiListenerPid -Port 8233
    $canonicalUiPid = 0
    $existingUi = Read-JsonFile $UiStatePath
    if ($existingUi) {
        $existingUiPid = [int]($existingUi.pid | ForEach-Object { $_ })
        if ($existingUiPid -gt 0 -and (Get-Process -Id $existingUiPid -ErrorAction SilentlyContinue) -and ($listenerPid -eq 0 -or $listenerPid -eq $existingUiPid) -and (Test-TcpPort -Address "127.0.0.1" -Port 8233)) {
            $canonicalUiPid = $existingUiPid
        }
    }
    if ($canonicalUiPid -le 0 -and $listenerPid -gt 0) {
        $matchingListener = $existingUiProcesses | Where-Object { [int]($_.ProcessId | ForEach-Object { $_ }) -eq $listenerPid } | Select-Object -First 1
        if ($matchingListener) {
            $canonicalUiPid = $listenerPid
        }
    }
    if ($canonicalUiPid -gt 0) {
        $staleUiPids = Stop-TemporalUiViewerProcesses -Processes $existingUiProcesses -KeepPid $canonicalUiPid
        Write-JsonFile -Path $UiStatePath -Payload @{
            kind = "me_anna_temporal_postgres_ui_state_v1"
            running = $true
            pid = $canonicalUiPid
            uiUrl = "http://127.0.0.1:8233"
            apiBaseUrl = $ApiBaseUrl
            startedAt = if ($existingUi -and $existingUi.startedAt) { [string]$existingUi.startedAt } else { (Get-Date).ToUniversalTime().ToString("o") }
            stdoutPath = "brain\_state\lifecycle\temporal-postgres-ui.stdout.log"
            stderrPath = "brain\_state\lifecycle\temporal-postgres-ui.stderr.log"
            staleDuplicatePidsRetired = @($staleUiPids)
            summary = "Temporal PostgreSQL-backed workflow viewer is running on 127.0.0.1:8233."
        }
        return $canonicalUiPid
    }
    Stop-TemporalUiViewerProcesses -Processes $existingUiProcesses | Out-Null
    $python = Resolve-PythonInvocation
    $argumentList = @(
        $python.PrefixArgs +
        @(
            ('"{0}"' -f $uiScriptPath),
            "--workspace", ('"{0}"' -f $WorkspacePath),
            "--bind", "127.0.0.1",
            "--port", "8233",
            "--api-base", $ApiBaseUrl,
            "--namespace", "default"
        )
    )
    $proc = Start-Process -FilePath $python.FilePath `
        -ArgumentList $argumentList `
        -WorkingDirectory $WorkspacePath `
        -WindowStyle Hidden `
        -PassThru `
        -RedirectStandardOutput $UiStdoutPath `
        -RedirectStandardError $UiStderrPath
    $uiDeadline = (Get-Date).AddSeconds(20)
    while ((Get-Date) -lt $uiDeadline) {
        Start-Sleep -Milliseconds 500
        if (Test-TcpPort -Address "127.0.0.1" -Port 8233) {
            Write-JsonFile -Path $UiStatePath -Payload @{
                kind = "me_anna_temporal_postgres_ui_state_v1"
                running = $true
                pid = $proc.Id
                uiUrl = "http://127.0.0.1:8233"
                apiBaseUrl = $ApiBaseUrl
                startedAt = (Get-Date).ToUniversalTime().ToString("o")
                stdoutPath = "brain\_state\lifecycle\temporal-postgres-ui.stdout.log"
                stderrPath = "brain\_state\lifecycle\temporal-postgres-ui.stderr.log"
                summary = "Temporal PostgreSQL-backed workflow viewer is running on 127.0.0.1:8233."
            }
            return $proc.Id
        }
        if (-not (Get-Process -Id $proc.Id -ErrorAction SilentlyContinue)) {
            break
        }
    }
    throw "Temporal PostgreSQL workflow viewer failed to reach ready state on 127.0.0.1:8233."
}

$workspacePath = [System.IO.Path]::GetFullPath($Workspace)
$serverInstallStatePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-server-install-state.json"
$bootstrapStatePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-postgres-bootstrap-state.json"
$statePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-postgres-server-state.json"
$stdoutPath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-postgres-server.stdout.log"
$stderrPath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-postgres-server.stderr.log"
$uiStatePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-postgres-ui-state.json"
$uiStdoutPath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-postgres-ui.stdout.log"
$uiStderrPath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-postgres-ui.stderr.log"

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
                $uiPid = Start-TemporalUiViewer -WorkspacePath $workspacePath -UiStatePath $uiStatePath -UiStdoutPath $uiStdoutPath -UiStderrPath $uiStderrPath -ApiBaseUrl "http://127.0.0.1:9243"
                Write-JsonFile -Path $uiStatePath -Payload @{
                    kind = "me_anna_temporal_postgres_ui_state_v1"
                    running = $true
                    pid = $uiPid
                    uiUrl = "http://127.0.0.1:8233"
                    apiBaseUrl = "http://127.0.0.1:9243"
                    startedAt = if ($existing -and $existing.startedAt) { [string]$existing.startedAt } else { (Get-Date).ToUniversalTime().ToString("o") }
                    stdoutPath = "brain\_state\lifecycle\temporal-postgres-ui.stdout.log"
                    stderrPath = "brain\_state\lifecycle\temporal-postgres-ui.stderr.log"
                    summary = "Temporal PostgreSQL-backed workflow viewer is running on 127.0.0.1:8233."
                }
                Write-JsonFile -Path $statePath -Payload @{
                    kind = "me_anna_temporal_postgres_server_state_v1"
                    running = $true
                    pid = $existingPid
                    endpoint = "127.0.0.1:9233"
                    httpEndpoint = "127.0.0.1:9243"
                    uiPid = $uiPid
                    uiUrl = "http://127.0.0.1:8233"
                    configFile = $configFile
                    startedAt = if ($existing.startedAt) { [string]$existing.startedAt } else { (Get-Date).ToUniversalTime().ToString("o") }
                    stdoutPath = "brain\_state\lifecycle\temporal-postgres-server.stdout.log"
                    stderrPath = "brain\_state\lifecycle\temporal-postgres-server.stderr.log"
                    summary = "PostgreSQL-backed Temporal server and workflow viewer are running for ME-ANNA staging."
                }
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

 $uiPid = Start-TemporalUiViewer -WorkspacePath $workspacePath -UiStatePath $uiStatePath -UiStdoutPath $uiStdoutPath -UiStderrPath $uiStderrPath -ApiBaseUrl "http://127.0.0.1:9243"
 Write-JsonFile -Path $uiStatePath -Payload @{
    kind = "me_anna_temporal_postgres_ui_state_v1"
    running = $true
    pid = $uiPid
    uiUrl = "http://127.0.0.1:8233"
    apiBaseUrl = "http://127.0.0.1:9243"
    startedAt = (Get-Date).ToUniversalTime().ToString("o")
    stdoutPath = "brain\_state\lifecycle\temporal-postgres-ui.stdout.log"
    stderrPath = "brain\_state\lifecycle\temporal-postgres-ui.stderr.log"
    summary = "Temporal PostgreSQL-backed workflow viewer is running on 127.0.0.1:8233."
 }

Write-JsonFile -Path $statePath -Payload @{
    kind = "me_anna_temporal_postgres_server_state_v1"
    running = $true
    pid = $proc.Id
    endpoint = "127.0.0.1:9233"
    httpEndpoint = "127.0.0.1:9243"
    uiPid = $uiPid
    uiUrl = "http://127.0.0.1:8233"
    configFile = $configFile
    startedAt = (Get-Date).ToUniversalTime().ToString("o")
    stdoutPath = "brain\_state\lifecycle\temporal-postgres-server.stdout.log"
    stderrPath = "brain\_state\lifecycle\temporal-postgres-server.stderr.log"
    summary = "PostgreSQL-backed Temporal server and workflow viewer are running for ME-ANNA staging."
}

Write-Output "Temporal PostgreSQL-backed server started on pid $($proc.Id)"
