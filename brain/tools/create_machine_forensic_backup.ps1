param(
  [string]$SourceRoot = "C:\OpenClaw Brain FastLane",
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$UserHome = $env:USERPROFILE,
  [string]$OutputRoot = "C:\OpenClaw Brain Backups\machine-forensic",
  [string]$ExistingArchivePath = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false

$resolvedSourceRoot = (Resolve-Path -LiteralPath $SourceRoot).Path
$resolvedWorkspace = (Resolve-Path -LiteralPath $Workspace).Path
$resolvedUserHome = (Resolve-Path -LiteralPath $UserHome).Path
New-Item -ItemType Directory -Path $OutputRoot -Force | Out-Null
$resolvedOutputRoot = (Resolve-Path -LiteralPath $OutputRoot).Path

$restoreGate = Join-Path $resolvedWorkspace "brain\tools\restore_sameness_gate.ps1"
$manifestPath = Join-Path $resolvedWorkspace "private-state\full-save\manifest.json"
if (-not (Test-Path -LiteralPath $manifestPath)) {
  throw "Canonical save manifest missing: $manifestPath"
}

function Invoke-PowerShellJson {
  param(
    [string]$ScriptPath,
    [string[]]$Arguments,
    [string]$UserHomeRoot = ""
  )

  $originalUserProfile = $env:USERPROFILE
  $originalHome = $env:HOME
  try {
    if (-not [string]::IsNullOrWhiteSpace($UserHomeRoot)) {
      $env:USERPROFILE = $UserHomeRoot
      $env:HOME = $UserHomeRoot
    }
    $raw = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $ScriptPath @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) {
      throw ($raw | Out-String)
    }
    return (($raw | Out-String).Trim() | ConvertFrom-Json)
  }
  finally {
    $env:USERPROFILE = $originalUserProfile
    $env:HOME = $originalHome
  }
}

function Get-ArchiveFileSelection {
  param(
    [string]$SourceRoot,
    [string]$ArchiveLeaf
  )

  $entries = New-Object System.Collections.Generic.List[string]
  $skippedReparsePoints = New-Object System.Collections.Generic.List[string]
  $rootInfo = Get-Item -LiteralPath $SourceRoot -Force
  $pending = New-Object System.Collections.Generic.Stack[System.IO.DirectoryInfo]
  $pending.Push([System.IO.DirectoryInfo]$rootInfo)

  while ($pending.Count -gt 0) {
    $directory = $pending.Pop()
    foreach ($child in Get-ChildItem -LiteralPath $directory.FullName -Force -ErrorAction SilentlyContinue) {
      $relative = Join-Path $ArchiveLeaf ($child.FullName.Substring($SourceRoot.Length).TrimStart('\'))
      $isReparsePoint = (($child.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0)
      if ($isReparsePoint) {
        $skippedReparsePoints.Add($relative)
        continue
      }
      if ($child.PSIsContainer) {
        $pending.Push([System.IO.DirectoryInfo]$child.FullName)
        continue
      }
      $entries.Add($relative)
    }
  }

  return [ordered]@{
    entries = @($entries | Sort-Object -Unique)
    skippedReparsePoints = @($skippedReparsePoints | Sort-Object -Unique)
  }
}

$sourceRepo = [ordered]@{
  branch = (git -C $resolvedWorkspace rev-parse --abbrev-ref HEAD 2>$null | Out-String).Trim()
  head = (git -C $resolvedWorkspace rev-parse HEAD 2>$null | Out-String).Trim()
}
$saveManifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
$restoreResult = Invoke-PowerShellJson -ScriptPath $restoreGate -Arguments @("-Workspace", $resolvedWorkspace, "-UserHome", $resolvedUserHome) -UserHomeRoot $resolvedUserHome

$stamp = [DateTime]::UtcNow.ToString("yyyyMMdd-HHmmss")
$archivePath = if (-not [string]::IsNullOrWhiteSpace($ExistingArchivePath)) {
  (Resolve-Path -LiteralPath $ExistingArchivePath).Path
}
else {
  Join-Path $resolvedOutputRoot ("openclaw-brain-fastlane-machine-forensic-{0}.zip" -f $stamp)
}
$archiveParent = Split-Path -Parent $resolvedSourceRoot
$archiveLeaf = Split-Path -Leaf $resolvedSourceRoot
$selection = Get-ArchiveFileSelection -SourceRoot $resolvedSourceRoot -ArchiveLeaf $archiveLeaf
if (@($selection.entries).Count -eq 0) {
  throw "No archive entries were discovered under $resolvedSourceRoot"
}
if ([string]::IsNullOrWhiteSpace($ExistingArchivePath)) {
  $listPath = Join-Path ([System.IO.Path]::GetTempPath()) ("me-anna-machine-forensic-{0}.txt" -f ([guid]::NewGuid().ToString("N")))
  $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
  [System.IO.File]::WriteAllLines($listPath, @($selection.entries), $utf8NoBom)
  Push-Location $archiveParent
  try {
    $tarRaw = & tar.exe -a -cf $archivePath -T $listPath 2>&1
    if ($LASTEXITCODE -ne 0) {
      throw ($tarRaw | Out-String)
    }
  }
  finally {
    Pop-Location
    if (Test-Path -LiteralPath $listPath) {
      Remove-Item -LiteralPath $listPath -Force -ErrorAction SilentlyContinue
    }
  }
}

$archiveItem = Get-Item -LiteralPath $archivePath
$hash = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash
$sidecarPath = "$archivePath.manifest.json"
$manifestCheckedAt = if ($saveManifest.liveSnapshot -and $saveManifest.liveSnapshot.checkedAt) {
  [string]$saveManifest.liveSnapshot.checkedAt
}
else {
  [string]$saveManifest.checkedAt
}
$sidecar = [ordered]@{
  sourceRoot = $resolvedSourceRoot
  workspaceBranch = $sourceRepo.branch
  workspaceCommit = $sourceRepo.head
  manifestCheckedAt = $manifestCheckedAt
  restoreSameness = [ordered]@{
    status = [string]$restoreResult.status
    reason = [string]$restoreResult.reason
    mismatches = @($restoreResult.mismatches).Count
  }
  archiveEntryCount = @($selection.entries).Count
  skippedReparsePoints = @($selection.skippedReparsePoints)
  archivePath = $archivePath
  archiveBytes = [int64]$archiveItem.Length
  sha256 = $hash
  canonical = $false
  warning = "Machine-forensic backup only. This archive may contain secrets and machine-local residue and must not replace the canonical repo-backed save."
}
($sidecar | ConvertTo-Json -Depth 12) | Set-Content -Path $sidecarPath -Encoding UTF8

[ordered]@{
  status = "PASS"
  sourceRoot = $resolvedSourceRoot
  workspaceBranch = $sourceRepo.branch
  workspaceCommit = $sourceRepo.head
  manifestCheckedAt = $manifestCheckedAt
  restoreSameness = $sidecar.restoreSameness
  archiveEntryCount = @($selection.entries).Count
  skippedReparsePoints = @($selection.skippedReparsePoints)
  archivePath = $archivePath
  archiveBytes = [int64]$archiveItem.Length
  sha256 = $hash
  sidecarPath = $sidecarPath
  canonical = $false
} | ConvertTo-Json -Depth 12
