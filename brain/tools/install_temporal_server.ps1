[CmdletBinding()]
param(
    [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace",
    [string]$Version = "latest"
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

function Copy-TemporalSchemaTree {
    param(
        [string]$SourceRoot,
        [string]$DestinationRoot
    )
    New-Item -ItemType Directory -Force -Path $DestinationRoot | Out-Null
    Copy-Item -Recurse -Force -Path (Join-Path $SourceRoot "schema\postgresql\v12\*") -Destination $DestinationRoot
}

$workspacePath = [System.IO.Path]::GetFullPath($Workspace)
$vendorDir = Join-Path $workspacePath "brain\tools\vendor\temporal-server"
$statePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-server-install-state.json"
$zipPath = Join-Path $vendorDir "temporal_windows_amd64.zip"
$checksumsPath = Join-Path $vendorDir "checksums.txt"
$extractDir = Join-Path $vendorDir "extract"
$schemaDir = Join-Path $vendorDir "schema"
$sourceZip = Join-Path $vendorDir "temporal-source.zip"
$sourceExtract = Join-Path $vendorDir "source-extract"

New-Item -ItemType Directory -Force -Path $vendorDir | Out-Null

$releaseApi = if ($Version -eq "latest") {
    "https://api.github.com/repos/temporalio/temporal/releases/latest"
} else {
    "https://api.github.com/repos/temporalio/temporal/releases/tags/$Version"
}
$release = Invoke-RestMethod -Uri $releaseApi -Headers @{ 'User-Agent'='codex' }
$tag = [string]$release.tag_name
$versionNumber = $tag.TrimStart("v")
$assetName = "temporal_${versionNumber}_windows_amd64.zip"
$asset = $release.assets | Where-Object { $_.name -eq $assetName } | Select-Object -First 1
$checksumsAsset = $release.assets | Where-Object { $_.name -eq "checksums.txt" } | Select-Object -First 1
if (-not $asset) { throw "Could not find $assetName in Temporal release $tag." }
if (-not $checksumsAsset) { throw "Could not find checksums.txt in Temporal release $tag." }

Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $zipPath
Invoke-WebRequest -Uri $checksumsAsset.browser_download_url -OutFile $checksumsPath
$sumLine = Get-Content $checksumsPath | Where-Object { $_ -match [regex]::Escape($assetName) } | Select-Object -First 1
$expected = ($sumLine -split "\s+")[0].ToLowerInvariant()
$actual = (Get-FileHash -Algorithm SHA256 -Path $zipPath).Hash.ToLowerInvariant()
if ($expected -ne $actual) {
    throw "Temporal server checksum mismatch. expected=$expected actual=$actual"
}

if (Test-Path $extractDir) { Remove-Item -Recurse -Force $extractDir }
Expand-Archive -Path $zipPath -DestinationPath $extractDir -Force

$sourceUrl = "https://github.com/temporalio/temporal/archive/refs/tags/$tag.zip"
Invoke-WebRequest -Uri $sourceUrl -OutFile $sourceZip
if (Test-Path $sourceExtract) { Remove-Item -Recurse -Force $sourceExtract }
Expand-Archive -Path $sourceZip -DestinationPath $sourceExtract -Force
$sourceRoot = Get-ChildItem -Path $sourceExtract -Directory | Select-Object -First 1
if (-not $sourceRoot) {
    throw "Could not extract Temporal source archive for schema files."
}
if (Test-Path $schemaDir) { Remove-Item -Recurse -Force $schemaDir }
Copy-TemporalSchemaTree -SourceRoot $sourceRoot.FullName -DestinationRoot $schemaDir

Write-JsonFile -Path $statePath -Payload @{
    kind = "me_anna_temporal_server_install_state_v1"
    installed = $true
    version = $tag
    extractDir = $extractDir
    schemaDir = $schemaDir
    temporalServerExe = (Join-Path $extractDir "temporal-server.exe")
    temporalSqlToolExe = (Join-Path $extractDir "temporal-sql-tool.exe")
    installedAt = (Get-Date).ToUniversalTime().ToString("o")
    summary = "Temporal server binaries and PostgreSQL schema files are installed for the ME-ANNA production stack."
}

Write-Output "Installed Temporal server $tag for ME-ANNA production stack"
