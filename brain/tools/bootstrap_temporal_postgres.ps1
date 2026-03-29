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

function Invoke-PsqlFile {
    param(
        [string]$PsqlPath,
        [string]$HostName,
        [int]$Port,
        [string]$User,
        [string]$Password,
        [string]$Database,
        [string]$Sql
    )
    $env:PGPASSWORD = $Password
    & $PsqlPath -h $HostName -p $Port -U $User -d $Database -v ON_ERROR_STOP=1 -c $Sql | Out-Null
    Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
}

function Invoke-PsqlScalar {
    param(
        [string]$PsqlPath,
        [string]$HostName,
        [int]$Port,
        [string]$User,
        [string]$Password,
        [string]$Database,
        [string]$Sql
    )
    $env:PGPASSWORD = $Password
    $result = & $PsqlPath -h $HostName -p $Port -U $User -d $Database -t -A -c $Sql
    Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
    return [string]($result | Select-Object -First 1)
}

function Invoke-TemporalSqlUpdate {
    param(
        [string]$SqlToolPath,
        [string]$WorkingDirectory,
        [string]$HostName,
        [int]$Port,
        [string]$User,
        [string]$Password,
        [string]$Database
    )
    Push-Location $WorkingDirectory
    try {
        & $SqlToolPath --plugin postgres12 --endpoint $HostName --port $Port --user $User --password $Password --database $Database update-schema --schema-dir . | Out-Null
    } finally {
        Pop-Location
    }
}

$workspacePath = [System.IO.Path]::GetFullPath($Workspace)
$stateDir = Join-Path $workspacePath "brain\_state\lifecycle"
$credentialsPath = Join-Path $stateDir "temporal-postgres-credentials.json"
$pgInstallStatePath = Join-Path $stateDir "temporal-postgres-install-state.json"
$serverInstallStatePath = Join-Path $stateDir "temporal-server-install-state.json"
$bootstrapStatePath = Join-Path $stateDir "temporal-postgres-bootstrap-state.json"
$prodConfigPath = Join-Path $stateDir "temporal-postgres-production.yaml"
$dynamicConfigDir = Join-Path $stateDir "temporal-postgres-config\dynamicconfig"
$dynamicConfigPath = Join-Path $dynamicConfigDir "development-sql.yaml"

if (-not (Test-Path $credentialsPath)) { throw "Temporal PostgreSQL credentials are missing. Run install_postgresql_temporal.ps1 first." }
if (-not (Test-Path $pgInstallStatePath)) { throw "Temporal PostgreSQL install state is missing. Run install_postgresql_temporal.ps1 first." }
if (-not (Test-Path $serverInstallStatePath)) { throw "Temporal server install state is missing. Run install_temporal_server.ps1 first." }

$creds = Get-Content -Path $credentialsPath -Raw | ConvertFrom-Json
$pgState = Get-Content -Path $pgInstallStatePath -Raw | ConvertFrom-Json
$serverState = Get-Content -Path $serverInstallStatePath -Raw | ConvertFrom-Json

$psqlPath = [string]$pgState.psqlPath
$sqlToolPath = [string]$serverState.temporalSqlToolExe
$schemaDir = [string]$serverState.schemaDir

if (-not (Test-Path $psqlPath)) { throw "psql.exe not found at $psqlPath" }
if (-not (Test-Path $sqlToolPath)) { throw "temporal-sql-tool.exe not found at $sqlToolPath" }
if (-not (Test-Path $schemaDir)) { throw "Temporal schema dir not found at $schemaDir" }

Invoke-PsqlFile -PsqlPath $psqlPath -HostName ([string]$creds.host) -Port ([int]$creds.port) -User ([string]$creds.superUser) -Password ([string]$creds.superPassword) -Database "postgres" -Sql "DO `$`$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = '$([string]$creds.temporalUser)') THEN CREATE ROLE $([string]$creds.temporalUser) LOGIN PASSWORD '$([string]$creds.temporalPassword)'; ELSE ALTER ROLE $([string]$creds.temporalUser) WITH LOGIN PASSWORD '$([string]$creds.temporalPassword)'; END IF; END `$`$;"
$temporalDbExists = ([string](Invoke-PsqlScalar -PsqlPath $psqlPath -HostName ([string]$creds.host) -Port ([int]$creds.port) -User ([string]$creds.superUser) -Password ([string]$creds.superPassword) -Database "postgres" -Sql "SELECT 1 FROM pg_database WHERE datname = 'temporal';")).Trim()
if ($temporalDbExists -ne "1") {
    Invoke-PsqlFile -PsqlPath $psqlPath -HostName ([string]$creds.host) -Port ([int]$creds.port) -User ([string]$creds.superUser) -Password ([string]$creds.superPassword) -Database "postgres" -Sql "CREATE DATABASE temporal OWNER $([string]$creds.temporalUser);"
}
$visibilityDbExists = ([string](Invoke-PsqlScalar -PsqlPath $psqlPath -HostName ([string]$creds.host) -Port ([int]$creds.port) -User ([string]$creds.superUser) -Password ([string]$creds.superPassword) -Database "postgres" -Sql "SELECT 1 FROM pg_database WHERE datname = 'temporal_visibility';")).Trim()
if ($visibilityDbExists -ne "1") {
    Invoke-PsqlFile -PsqlPath $psqlPath -HostName ([string]$creds.host) -Port ([int]$creds.port) -User ([string]$creds.superUser) -Password ([string]$creds.superPassword) -Database "postgres" -Sql "CREATE DATABASE temporal_visibility OWNER $([string]$creds.temporalUser);"
}

$env:SQL_PLUGIN = "postgres12"
$env:SQL_HOST = [string]$creds.host
$env:SQL_PORT = [string]$creds.port
$env:SQL_USER = [string]$creds.temporalUser
$env:SQL_PASSWORD = [string]$creds.temporalPassword

& $sqlToolPath --plugin postgres12 --endpoint ([string]$creds.host) --port ([int]$creds.port) --user ([string]$creds.temporalUser) --password ([string]$creds.temporalPassword) --database temporal setup-schema --version 0.0 | Out-Null
Invoke-TemporalSqlUpdate -SqlToolPath $sqlToolPath -WorkingDirectory (Join-Path $schemaDir "temporal\versioned") -HostName ([string]$creds.host) -Port ([int]$creds.port) -User ([string]$creds.temporalUser) -Password ([string]$creds.temporalPassword) -Database "temporal"
& $sqlToolPath --plugin postgres12 --endpoint ([string]$creds.host) --port ([int]$creds.port) --user ([string]$creds.temporalUser) --password ([string]$creds.temporalPassword) --database temporal_visibility setup-schema --version 0.0 --schema-name postgresql/v12/visibility | Out-Null
Invoke-TemporalSqlUpdate -SqlToolPath $sqlToolPath -WorkingDirectory (Join-Path $schemaDir "visibility\versioned") -HostName ([string]$creds.host) -Port ([int]$creds.port) -User ([string]$creds.temporalUser) -Password ([string]$creds.temporalPassword) -Database "temporal_visibility"

New-Item -ItemType Directory -Force -Path $dynamicConfigDir | Out-Null
Copy-Item -Force -Path (Join-Path ([string]$serverState.extractDir) "config\dynamicconfig\development-sql.yaml") -Destination $dynamicConfigPath

$yaml = @"
log:
  stdout: true
  level: info

persistence:
  defaultStore: postgres-default
  visibilityStore: postgres-visibility
  numHistoryShards: 4
  datastores:
    postgres-default:
      sql:
        pluginName: "postgres12"
        databaseName: "temporal"
        connectAddr: "$([string]$creds.host):$([int]$creds.port)"
        connectProtocol: "tcp"
        user: "$([string]$creds.temporalUser)"
        password: "$([string]$creds.temporalPassword)"
        maxConns: 20
        maxIdleConns: 20
        maxConnLifetime: "1h"
    postgres-visibility:
      sql:
        pluginName: "postgres12"
        databaseName: "temporal_visibility"
        connectAddr: "$([string]$creds.host):$([int]$creds.port)"
        connectProtocol: "tcp"
        user: "$([string]$creds.temporalUser)"
        password: "$([string]$creds.temporalPassword)"
        maxConns: 10
        maxIdleConns: 10
        maxConnLifetime: "1h"

global:
  membership:
    maxJoinDuration: 30s
    broadcastAddress: "127.0.0.1"
  pprof:
    port: 9936
  metrics:
    prometheus:
      framework: "tally"
      timerType: "histogram"
      listenAddress: "127.0.0.1:9900"

services:
  frontend:
    rpc:
      grpcPort: 9233
      membershipPort: 9933
      bindOnLocalHost: true
      httpPort: 9243

  matching:
    rpc:
      grpcPort: 9235
      membershipPort: 9935
      bindOnLocalHost: true

  history:
    rpc:
      grpcPort: 9234
      membershipPort: 9934
      bindOnLocalHost: true

  worker:
    rpc:
      grpcPort: 9239
      membershipPort: 9939
      bindOnLocalHost: true

clusterMetadata:
  enableGlobalNamespace: false
  failoverVersionIncrement: 10
  masterClusterName: "active"
  currentClusterName: "active"
  clusterInformation:
    active:
      enabled: true
      initialFailoverVersion: 1
      rpcName: "frontend"
      rpcAddress: "localhost:9233"

dcRedirectionPolicy:
  policy: "noop"

archival:
  history:
    state: "disabled"
  visibility:
    state: "disabled"

dynamicConfigClient:
  filepath: "$($dynamicConfigPath.Replace('\','/'))"
  pollInterval: "10s"
"@

Set-Content -Path $prodConfigPath -Value $yaml -Encoding UTF8

Write-JsonFile -Path $bootstrapStatePath -Payload @{
    kind = "me_anna_temporal_postgres_bootstrap_state_v1"
    bootstrapped = $true
    postgresHost = [string]$creds.host
    postgresPort = [int]$creds.port
    temporalDatabase = "temporal"
    visibilityDatabase = "temporal_visibility"
    configFile = $prodConfigPath
    schemaDir = $schemaDir
    bootstrappedAt = (Get-Date).ToUniversalTime().ToString("o")
    summary = "Temporal PostgreSQL databases, schema, and production-style config are bootstrapped."
}

Write-Output "Bootstrapped Temporal PostgreSQL schema and config at $prodConfigPath"
