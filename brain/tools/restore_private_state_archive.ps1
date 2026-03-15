param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$UserHome = $env:USERPROFILE,
  [string]$ArchivePath = "",
  [switch]$Apply
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($ArchivePath)) {
  throw "ArchivePath is required."
}

$resolvedWorkspace = (Resolve-Path -LiteralPath $Workspace).Path
$resolvedUserHome = (Resolve-Path -LiteralPath $UserHome).Path
$resolvedArchivePath = (Resolve-Path -LiteralPath $ArchivePath).Path
$restoreScript = Join-Path $resolvedWorkspace "brain\tools\restore_private_state.ps1"
$tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("me-anna-restore-archive-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tempRoot -Force | Out-Null

try {
  Expand-Archive -LiteralPath $resolvedArchivePath -DestinationPath $tempRoot -Force
  $inputRoot = $tempRoot
  if (-not (Test-Path -LiteralPath (Join-Path $inputRoot "manifest.json"))) {
    $manifestChild = Get-ChildItem -LiteralPath $tempRoot -Recurse -Filter "manifest.json" -File -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($manifestChild) {
      $inputRoot = Split-Path -Parent $manifestChild.FullName
    }
  }
  if (-not (Test-Path -LiteralPath (Join-Path $inputRoot "manifest.json"))) {
    throw "Expanded archive does not contain a restore manifest."
  }

  $raw = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $restoreScript -Workspace $resolvedWorkspace -UserHome $resolvedUserHome -InputRoot $inputRoot @($(if ($Apply) { "-Apply" })) 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw ($raw | Out-String)
  }
  $parsed = (($raw | Out-String).Trim() | ConvertFrom-Json)
  [ordered]@{
    status = "PASS"
    archivePath = $resolvedArchivePath
    expandedInputRoot = $inputRoot
    apply = [bool]$Apply
    restoreResult = $parsed
  } | ConvertTo-Json -Depth 12
}
finally {
  Remove-Item -LiteralPath $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
}
