param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$UserHome = $env:USERPROFILE,
  [string]$OutputRoot = "",
  [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($OutputRoot)) {
  $OutputRoot = Join-Path $Workspace "private-state\full-save"
}

$resolvedWorkspace = (Resolve-Path -LiteralPath $Workspace).Path
$resolvedUserHome = (Resolve-Path -LiteralPath $UserHome).Path
$resolvedOutputRoot = $OutputRoot
if (Test-Path -LiteralPath $OutputRoot) {
  $resolvedOutputRoot = (Resolve-Path -LiteralPath $OutputRoot).Path
}

function Test-EphemeralFile {
  param([System.IO.FileInfo]$File)

  if ($File.FullName -match '(\\|/)\.git(\\|/|$)') { return $true }
  $name = $File.Name.ToLowerInvariant()
  $extension = $File.Extension.ToLowerInvariant()
  if ($name -in @("lock", "pid")) { return $true }
  if ($extension -in @(".lock", ".pid", ".sock", ".socket", ".pipe")) { return $true }
  if ($name -like "*.lock.json" -or $name -like "*.pid.json") { return $true }
  return $false
}

function Copy-FilteredTree {
  param(
    [string]$SourceRoot,
    [string]$DestinationRoot,
    [switch]$DryRunCopy
  )

  $copiedFiles = 0
  $copiedBytes = 0
  $skipped = New-Object System.Collections.Generic.List[string]

  if (-not (Test-Path -LiteralPath $SourceRoot)) {
    return [ordered]@{
      exists = $false
      copiedFiles = 0
      copiedBytes = 0
      skipped = @()
    }
  }

  if (-not $DryRunCopy -and (Test-Path -LiteralPath $DestinationRoot)) {
    Remove-Item -LiteralPath $DestinationRoot -Recurse -Force
  }

  $files = Get-ChildItem -LiteralPath $SourceRoot -Recurse -Force -File
  foreach ($file in $files) {
    if (Test-EphemeralFile -File $file) {
      $skipped.Add($file.FullName.Substring($SourceRoot.Length).TrimStart('\'))
      continue
    }
    $relative = $file.FullName.Substring($SourceRoot.Length).TrimStart('\')
    $target = Join-Path $DestinationRoot $relative
    if (-not $DryRunCopy) {
      $parent = Split-Path -Parent $target
      if (-not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
      }
      Copy-Item -LiteralPath $file.FullName -Destination $target -Force
    }
    $copiedFiles += 1
    $copiedBytes += [int64]$file.Length
  }

  return [ordered]@{
    exists = $true
    copiedFiles = $copiedFiles
    copiedBytes = $copiedBytes
    skipped = @($skipped)
  }
}

function Get-ScheduledTaskSnapshot {
  $tasks = Get-ScheduledTask -ErrorAction SilentlyContinue |
    Where-Object { $_.TaskName -match 'OpenClaw|Headvoice|Backvoice|Guardian' } |
    Sort-Object TaskName
  $snapshot = @()
  foreach ($task in $tasks) {
    $snapshot += [ordered]@{
      taskName = [string]$task.TaskName
      taskPath = [string]$task.TaskPath
      state = [string]$task.State
    }
  }
  return $snapshot
}

$sourceMap = [ordered]@{
  ".codex" = Join-Path $resolvedUserHome ".codex"
  ".openclaw-fastlane" = Join-Path $resolvedUserHome ".openclaw-fastlane"
}
$optionalBackvoice = Join-Path $resolvedUserHome ".openclaw-fastlane-backvoice"
if (Test-Path -LiteralPath $optionalBackvoice) {
  $sourceMap[".openclaw-fastlane-backvoice"] = $optionalBackvoice
}

if (-not $DryRun -and -not (Test-Path -LiteralPath $OutputRoot)) {
  New-Item -ItemType Directory -Path $OutputRoot -Force | Out-Null
}

$manifest = [ordered]@{
  createdAt = (Get-Date).ToUniversalTime().ToString("o")
  workspace = $resolvedWorkspace
  userHome = $resolvedUserHome
  outputRoot = $OutputRoot
  includedTrees = @()
  copiedFiles = 0
  copiedBytes = 0
  skippedEphemeral = @()
  scheduledTasks = @()
  scheduledTasksPath = Join-Path $OutputRoot "scheduled-tasks.json"
}

foreach ($entry in $sourceMap.GetEnumerator()) {
  $name = [string]$entry.Key
  $source = [string]$entry.Value
  $destination = Join-Path $OutputRoot $name
  $copyResult = Copy-FilteredTree -SourceRoot $source -DestinationRoot $destination -DryRunCopy:$DryRun
  $manifest.includedTrees += [ordered]@{
    name = $name
    source = $source
    destination = $destination
    exists = [bool]$copyResult.exists
    copiedFiles = [int]$copyResult.copiedFiles
    copiedBytes = [int64]$copyResult.copiedBytes
  }
  $manifest.copiedFiles += [int]$copyResult.copiedFiles
  $manifest.copiedBytes += [int64]$copyResult.copiedBytes
  foreach ($item in @($copyResult.skipped)) {
    $manifest.skippedEphemeral += "$name\$item"
  }
}

$scheduledTasks = Get-ScheduledTaskSnapshot
$manifest.scheduledTasks = $scheduledTasks

$manifestPath = Join-Path $OutputRoot "manifest.json"
if (-not $DryRun) {
  $scheduledTasks | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $manifest.scheduledTasksPath -Encoding UTF8
  $manifest | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $manifestPath -Encoding UTF8
}

[ordered]@{
  status = "PASS"
  dryRun = [bool]$DryRun
  outputRoot = $OutputRoot
  manifestPath = $manifestPath
  copiedFiles = $manifest.copiedFiles
  copiedBytes = $manifest.copiedBytes
  includedTrees = $manifest.includedTrees
  skippedEphemeral = $manifest.skippedEphemeral
  scheduledTasks = $manifest.scheduledTasks
  scheduledTasksPath = $manifest.scheduledTasksPath
} | ConvertTo-Json -Depth 8
