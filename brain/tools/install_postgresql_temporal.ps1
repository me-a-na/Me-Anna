[CmdletBinding()]
param(
    [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace",
    [string]$VersionId = "PostgreSQL.PostgreSQL.17"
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
$stateDir = Join-Path $workspacePath "brain\_state\lifecycle"
$credentialsPath = Join-Path $stateDir "temporal-postgres-credentials.json"
$installStatePath = Join-Path $stateDir "temporal-postgres-install-state.json"

$serviceName = "postgresql-x64-17"
$prefix = "C:\Program Files\PostgreSQL\17"
$psqlPath = Join-Path $prefix "bin\psql.exe"
$port = 5432
$superUser = "postgres"
$superPassword = "postgres"
$temporalUser = "temporal"
$temporalPassword = "postgres"

$service = Get-Service -Name $serviceName -ErrorAction SilentlyContinue
if (-not $service) {
    winget install --id $VersionId --exact --accept-package-agreements --accept-source-agreements --disable-interactivity
    $service = Get-Service -Name $serviceName -ErrorAction SilentlyContinue
}

if (-not $service) {
    throw "PostgreSQL service $serviceName was not found after winget install."
}
if (-not (Test-Path $psqlPath)) {
    throw "psql.exe was not found at $psqlPath after PostgreSQL installation."
}

Write-JsonFile -Path $credentialsPath -Payload @{
    kind = "me_anna_temporal_postgres_credentials_v1"
    host = "127.0.0.1"
    port = $port
    serviceName = $serviceName
    superUser = $superUser
    superPassword = $superPassword
    temporalUser = $temporalUser
    temporalPassword = $temporalPassword
    createdAt = (Get-Date).ToUniversalTime().ToString("o")
    summary = "ME-ANNA Temporal PostgreSQL credentials are aligned to the official winget-installed PostgreSQL service."
}

Write-JsonFile -Path $installStatePath -Payload @{
    kind = "me_anna_temporal_postgres_install_state_v1"
    installed = $true
    serviceName = $serviceName
    host = "127.0.0.1"
    port = $port
    prefix = $prefix
    dataDir = "C:\Program Files\PostgreSQL\17\data"
    installerPath = "winget:PostgreSQL.PostgreSQL.17"
    debugTracePath = ""
    psqlPath = $psqlPath
    installedAt = (Get-Date).ToUniversalTime().ToString("o")
    summary = "PostgreSQL is installed for the ME-ANNA Temporal production stack through the official winget package."
}

Write-Output "PostgreSQL is available for the ME-ANNA Temporal production stack."
