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

$workspacePath = [System.IO.Path]::GetFullPath($Workspace)
$vendorDir = Join-Path $workspacePath "brain\tools\vendor\temporal-cli"
$statePath = Join-Path $workspacePath "brain\_state\lifecycle\temporal-cli-install-state.json"
$zipPath = Join-Path $vendorDir "temporal_cli_windows_amd64.zip"
$checksumsPath = Join-Path $vendorDir "checksums.txt"
$extractDir = Join-Path $vendorDir "extract"
$binaryPath = Join-Path $vendorDir "temporal.exe"

New-Item -ItemType Directory -Force -Path $vendorDir | Out-Null
New-Item -ItemType Directory -Force -Path $extractDir | Out-Null

$releaseApi = if ($Version -eq "latest") {
    "https://api.github.com/repos/temporalio/cli/releases/latest"
} else {
    "https://api.github.com/repos/temporalio/cli/releases/tags/$Version"
}

$release = Invoke-RestMethod -Uri $releaseApi
$tag = [string]$release.tag_name
$versionNumber = $tag.TrimStart("v")
$assetName = "temporal_cli_${versionNumber}_windows_amd64.zip"
$asset = $release.assets | Where-Object { $_.name -eq $assetName } | Select-Object -First 1
$checksumsAsset = $release.assets | Where-Object { $_.name -eq "checksums.txt" } | Select-Object -First 1

if (-not $asset) {
    throw "Temporal CLI release $tag does not contain $assetName."
}
if (-not $checksumsAsset) {
    throw "Temporal CLI release $tag does not contain checksums.txt."
}

Invoke-WebRequest -Uri $asset.browser_download_url -OutFile $zipPath
Invoke-WebRequest -Uri $checksumsAsset.browser_download_url -OutFile $checksumsPath

$checksums = Get-Content -Path $checksumsPath
$checksumLine = $checksums | Where-Object { $_ -match [regex]::Escape($assetName) } | Select-Object -First 1
if (-not $checksumLine) {
    throw "Could not find checksum entry for $assetName."
}
$expectedHash = ([string]($checksumLine -split "\s+")[0]).ToLowerInvariant()
$actualHash = ([string](Get-FileHash -Algorithm SHA256 -Path $zipPath).Hash).ToLowerInvariant()
if ($expectedHash -ne $actualHash) {
    throw "Temporal CLI checksum mismatch for $assetName. expected=$expectedHash actual=$actualHash"
}

if (Test-Path $extractDir) {
    Get-ChildItem -Path $extractDir -Force | Remove-Item -Recurse -Force
}
Expand-Archive -Path $zipPath -DestinationPath $extractDir -Force
$exe = Get-ChildItem -Path $extractDir -Recurse -Filter "temporal.exe" | Select-Object -First 1
if (-not $exe) {
    throw "temporal.exe was not found after extracting $assetName."
}
Copy-Item -Path $exe.FullName -Destination $binaryPath -Force

$installedVersion = & $binaryPath --version 2>$null

Write-JsonFile -Path $statePath -Payload @{
    kind = "me_anna_temporal_cli_install_state_v1"
    installed = $true
    version = $tag
    binaryPath = "brain\tools\vendor\temporal-cli\temporal.exe"
    releaseAsset = $assetName
    installedAt = (Get-Date).ToUniversalTime().ToString("o")
    checksumVerified = $true
    checksumPath = "brain\tools\vendor\temporal-cli\checksums.txt"
    summary = "Temporal CLI $tag is installed locally for ME-ANNA Temporal development."
    versionOutput = [string]$installedVersion
}

Write-Output "Installed Temporal CLI $tag at $binaryPath"
