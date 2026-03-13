param(
  [string]$TargetFolder = "C:\Users\Ceausexu\.openclaw-fastlane-backvoice"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $TargetFolder)) {
  throw "Target folder not found: $TargetFolder"
}

$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$archiveName = "ARCHIVE-openclaw-fastlane-backvoice-$timestamp.zip"
$tempArchive = Join-Path $env:TEMP $archiveName
$finalArchive = Join-Path $TargetFolder $archiveName

if (Test-Path -LiteralPath $tempArchive) {
  Remove-Item -LiteralPath $tempArchive -Force
}

Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::CreateFromDirectory($TargetFolder, $tempArchive, [System.IO.Compression.CompressionLevel]::Optimal, $false)

Move-Item -LiteralPath $tempArchive -Destination $finalArchive -Force

Get-ChildItem -LiteralPath $TargetFolder -Force |
  Where-Object { $_.FullName -ne $finalArchive } |
  Remove-Item -Recurse -Force

[pscustomobject]@{
  targetFolder = $TargetFolder
  archivePath = $finalArchive
  remaining = @(Get-ChildItem -LiteralPath $TargetFolder -Force | Select-Object Name, Mode, Length, LastWriteTime)
} | ConvertTo-Json -Depth 5
