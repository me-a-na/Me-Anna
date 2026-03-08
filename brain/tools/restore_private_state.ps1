param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$UserHome = $env:USERPROFILE,
  [string]$InputRoot = "",
  [switch]$Apply
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Add-Type -AssemblyName System.IO.Compression.FileSystem

if ([string]::IsNullOrWhiteSpace($InputRoot)) {
  $InputRoot = Join-Path $Workspace "private-state\full-save"
}

$resolvedWorkspace = (Resolve-Path -LiteralPath $Workspace).Path
$resolvedUserHome = (Resolve-Path -LiteralPath $UserHome).Path
if (-not (Test-Path -LiteralPath $InputRoot)) {
  throw "Private-state input root missing: $InputRoot"
}
$resolvedInputRoot = (Resolve-Path -LiteralPath $InputRoot).Path
$manifestPath = Join-Path $resolvedInputRoot "manifest.json"
$scheduledTasksPath = Join-Path $resolvedInputRoot "scheduled-tasks.json"
$manifest = if (Test-Path -LiteralPath $manifestPath) {
  Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
} else {
  $null
}
$scheduledTasks = if (Test-Path -LiteralPath $scheduledTasksPath) {
  @((Get-Content -LiteralPath $scheduledTasksPath -Raw | ConvertFrom-Json))
} else {
  @()
}

function Copy-Tree {
  param(
    [string]$SourceRoot,
    [string]$DestinationRoot,
    [switch]$ApplyCopy
  )

  $copiedFiles = 0
  $copiedBytes = 0
  if (-not (Test-Path -LiteralPath $SourceRoot)) {
    return [ordered]@{
      exists = $false
      copiedFiles = 0
      copiedBytes = 0
    }
  }

  if ($ApplyCopy -and -not (Test-Path -LiteralPath $DestinationRoot)) {
    New-Item -ItemType Directory -Path $DestinationRoot -Force | Out-Null
  }

  $files = Get-ChildItem -LiteralPath $SourceRoot -Recurse -Force -File
  foreach ($file in $files) {
    $relative = $file.FullName.Substring($SourceRoot.Length).TrimStart('\')
    $targetRelative = $relative
    $decompress = $false
    if ($file.Name.ToLowerInvariant().EndsWith(".jsonl.gz")) {
      $targetRelative = $relative.Substring(0, $relative.Length - 3)
      $decompress = $true
    }
    $target = Join-Path $DestinationRoot $targetRelative
    if ($ApplyCopy) {
      $parent = Split-Path -Parent $target
      if (-not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
      }
      if ($decompress) {
        $sourceStream = [System.IO.File]::OpenRead($file.FullName)
        try {
          $gzipStream = New-Object System.IO.Compression.GzipStream($sourceStream, [System.IO.Compression.CompressionMode]::Decompress)
          try {
            $targetStream = [System.IO.File]::Create($target)
            try {
              $gzipStream.CopyTo($targetStream)
            } finally {
              $targetStream.Dispose()
            }
          } finally {
            $gzipStream.Dispose()
          }
        } finally {
          $sourceStream.Dispose()
        }
      } else {
        Copy-Item -LiteralPath $file.FullName -Destination $target -Force
      }
    }
    $copiedFiles += 1
    $copiedBytes += [int64]$file.Length
  }

  return [ordered]@{
    exists = $true
    copiedFiles = $copiedFiles
    copiedBytes = $copiedBytes
  }
}

function Apply-ScheduledTaskSnapshot {
  param(
    [object[]]$TaskSnapshot,
    [switch]$ApplyState
  )

  $results = @()
  foreach ($entry in @($TaskSnapshot)) {
    $taskName = [string]$entry.taskName
    $taskPath = [string]$entry.taskPath
    $desiredState = [string]$entry.state
    $task = Get-ScheduledTask -TaskName $taskName -TaskPath $taskPath -ErrorAction SilentlyContinue
    $found = $null -ne $task
    $applied = $false
    if ($ApplyState -and $found) {
      if ($desiredState -eq "Disabled") {
        Disable-ScheduledTask -TaskName $taskName -TaskPath $taskPath | Out-Null
        $applied = $true
      } else {
        Enable-ScheduledTask -TaskName $taskName -TaskPath $taskPath | Out-Null
        $applied = $true
      }
    }
    $currentState = ""
    if ($found) {
      $refreshedTask = Get-ScheduledTask -TaskName $taskName -TaskPath $taskPath -ErrorAction SilentlyContinue
      if ($null -ne $refreshedTask) {
        $currentState = [string]$refreshedTask.State
      }
    }
    $results += [ordered]@{
      taskName = $taskName
      taskPath = $taskPath
      desiredState = $desiredState
      found = [bool]$found
      applied = [bool]$applied
      currentState = $currentState
    }
  }
  return $results
}

$treeNames = @(".codex", ".openclaw-fastlane", ".openclaw-fastlane-backvoice")
$results = @()
foreach ($name in $treeNames) {
  $source = Join-Path $resolvedInputRoot $name
  if (-not (Test-Path -LiteralPath $source)) {
    continue
  }
  $destination = Join-Path $resolvedUserHome $name
  $copyResult = Copy-Tree -SourceRoot $source -DestinationRoot $destination -ApplyCopy:$Apply
  $results += [ordered]@{
    name = $name
    source = $source
    destination = $destination
    exists = [bool]$copyResult.exists
    copiedFiles = [int]$copyResult.copiedFiles
    copiedBytes = [int64]$copyResult.copiedBytes
  }
}

$verification = [ordered]@{
  codexConfig = Test-Path -LiteralPath (Join-Path $resolvedUserHome ".codex\config.toml")
  codexAutomations = Test-Path -LiteralPath (Join-Path $resolvedUserHome ".codex\automations")
  openclawConfig = Test-Path -LiteralPath (Join-Path $resolvedUserHome ".openclaw-fastlane\openclaw.json")
  openclawAgents = Test-Path -LiteralPath (Join-Path $resolvedUserHome ".openclaw-fastlane\agents")
  openclawSessions = Test-Path -LiteralPath (Join-Path $resolvedUserHome ".openclaw-fastlane\agents\main\sessions\sessions.json")
}

$scheduledTaskResults = Apply-ScheduledTaskSnapshot -TaskSnapshot @($scheduledTasks) -ApplyState:$Apply

[ordered]@{
  status = "PASS"
  applied = [bool]$Apply
  workspace = $resolvedWorkspace
  inputRoot = $resolvedInputRoot
  manifestPath = $manifestPath
  scheduledTasksPath = $scheduledTasksPath
  snapshotCreatedAt = if ($manifest) { [string]$manifest.createdAt } else { "" }
  restoredTrees = $results
  restoredScheduledTasks = @($scheduledTaskResults)
  verification = $verification
} | ConvertTo-Json -Depth 8
