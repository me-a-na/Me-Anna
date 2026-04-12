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
  Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
}
else {
  $null
}
$scheduledTasks = if (Test-Path -LiteralPath $scheduledTasksPath) {
  @((Get-Content -LiteralPath $scheduledTasksPath -Raw -Encoding UTF8 | ConvertFrom-Json))
}
else {
  @()
}

function Get-CurrentUserPrincipal {
  $identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
  return [ordered]@{
    name = $identity.Name
    sid = $identity.User.Value
  }
}

function Ensure-ParentDirectory {
  param([string]$Path)

  $parent = Split-Path -Parent $Path
  if (-not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
  }
}

function Get-NormalizedRelativePath {
  param([string]$RelativePath)

  return $RelativePath.Replace('/', '\').TrimStart('\').ToLowerInvariant()
}

function Copy-Tree {
  param(
    [string]$SourceRoot,
    [string]$DestinationRoot,
    [hashtable]$StoredFilePlan = @{},
    [switch]$LegacyCompressionFallback,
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

  $sourceItem = Get-Item -LiteralPath $SourceRoot
  if ($sourceItem.PSIsContainer) {
    $files = Get-ChildItem -LiteralPath $SourceRoot -Recurse -Force -File | Sort-Object FullName
    foreach ($file in $files) {
      $relative = $file.FullName.Substring($SourceRoot.Length).TrimStart('\')
      $targetRelative = $relative
      $decompress = $false
      $chunked = $false
      $partIndex = 0
      $partCount = 1
      $planKey = Get-NormalizedRelativePath -RelativePath $relative
      if ($StoredFilePlan.ContainsKey($planKey)) {
        $planEntry = $StoredFilePlan[$planKey]
        $targetRelative = [string]$planEntry.targetRelative
        $decompress = [bool]$planEntry.decompress
        $chunked = [bool]$planEntry.chunked
        $partIndex = [int]$planEntry.partIndex
        $partCount = [int]$planEntry.partCount
      }
      elseif ($LegacyCompressionFallback -and $file.Name.ToLowerInvariant().EndsWith(".jsonl.gz")) {
        $targetRelative = $relative.Substring(0, $relative.Length - 3)
        $decompress = $true
      }
      $target = Join-Path $DestinationRoot $targetRelative
      if ($ApplyCopy) {
        Ensure-ParentDirectory -Path $target
        if ($chunked) {
          $assemblyPath = if ($decompress) { "$target.__assembled.gz" } else { $target }
          Ensure-ParentDirectory -Path $assemblyPath
          if ($partIndex -eq 0 -and (Test-Path -LiteralPath $assemblyPath)) {
            Remove-Item -LiteralPath $assemblyPath -Force -ErrorAction SilentlyContinue
          }
          $sourceStream = [System.IO.File]::OpenRead($file.FullName)
          try {
            $mode = if ($partIndex -eq 0) { [System.IO.FileMode]::Create } else { [System.IO.FileMode]::Append }
            $targetStream = New-Object System.IO.FileStream($assemblyPath, $mode, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
            try {
              $sourceStream.CopyTo($targetStream)
            }
            finally {
              $targetStream.Dispose()
            }
          }
          finally {
            $sourceStream.Dispose()
          }
          if ($decompress -and $partIndex -eq ($partCount - 1)) {
            $sourceStream = [System.IO.File]::OpenRead($assemblyPath)
            try {
              $gzipStream = New-Object System.IO.Compression.GzipStream($sourceStream, [System.IO.Compression.CompressionMode]::Decompress)
              try {
                $targetStream = [System.IO.File]::Create($target)
                try {
                  $gzipStream.CopyTo($targetStream)
                }
                finally {
                  $targetStream.Dispose()
                }
              }
              finally {
                $gzipStream.Dispose()
              }
            }
            finally {
              $sourceStream.Dispose()
            }
            Remove-Item -LiteralPath $assemblyPath -Force -ErrorAction SilentlyContinue
          }
        }
        elseif ($decompress) {
          $sourceStream = [System.IO.File]::OpenRead($file.FullName)
          try {
            $gzipStream = New-Object System.IO.Compression.GzipStream($sourceStream, [System.IO.Compression.CompressionMode]::Decompress)
            try {
              $targetStream = [System.IO.File]::Create($target)
              try {
                $gzipStream.CopyTo($targetStream)
              }
              finally {
                $targetStream.Dispose()
              }
            }
            finally {
              $gzipStream.Dispose()
            }
          }
          finally {
            $sourceStream.Dispose()
          }
        }
        else {
          Copy-Item -LiteralPath $file.FullName -Destination $target -Force
        }
      }
      $copiedFiles += 1
      $copiedBytes += [int64]$file.Length
    }
  }
  else {
    if ($ApplyCopy) {
      Ensure-ParentDirectory -Path $DestinationRoot
      Copy-Item -LiteralPath $sourceItem.FullName -Destination $DestinationRoot -Force
    }
    $copiedFiles = 1
    $copiedBytes = [int64]$sourceItem.Length
  }

  return [ordered]@{
    exists = $true
    copiedFiles = $copiedFiles
    copiedBytes = $copiedBytes
  }
}

function Get-IncludedItems {
  param($ManifestObject)

  if ($ManifestObject -and $ManifestObject.PSObject.Properties.Name -contains "includedTrees") {
    $legacyMap = @{
      ".codex" = [ordered]@{ name = ".codex"; kind = "home"; relative = ".codex" }
      ".openclaw" = [ordered]@{ name = ".openclaw"; kind = "home"; relative = ".openclaw" }
      ".openclaw-fastlane" = [ordered]@{ name = ".openclaw-fastlane"; kind = "home"; relative = ".openclaw-fastlane" }
      ".openclaw-fastlane-backvoice" = [ordered]@{ name = ".openclaw-fastlane-backvoice"; kind = "home"; relative = ".openclaw-fastlane-backvoice" }
      "MEMORY.md" = [ordered]@{ name = "MEMORY.md"; kind = "workspace"; relative = "MEMORY.md" }
      "memory" = [ordered]@{ name = "memory"; kind = "workspace"; relative = "memory" }
      "brain\nodes" = [ordered]@{ name = "brain\nodes"; kind = "workspace"; relative = "brain\nodes" }
      "brain\scratch" = [ordered]@{ name = "brain\scratch"; kind = "workspace"; relative = "brain\scratch" }
      "brain\_state" = [ordered]@{ name = "brain\_state"; kind = "workspace"; relative = "brain\_state" }
    }

    $normalized = @()
    foreach ($item in @($ManifestObject.includedTrees)) {
      if ($item.PSObject.Properties.Name -contains "relative") {
        $normalized += $item
        continue
      }

      $name = [string]$item.name
      if ($legacyMap.ContainsKey($name)) {
        $normalized += $legacyMap[$name]
      }
    }
    if ($normalized.Count -gt 0) {
      return $normalized
    }
  }

  return @(
    [ordered]@{ name = ".codex"; kind = "home"; relative = ".codex" },
    [ordered]@{ name = ".openclaw-fastlane"; kind = "home"; relative = ".openclaw-fastlane" },
    [ordered]@{ name = ".openclaw-fastlane-backvoice"; kind = "home"; relative = ".openclaw-fastlane-backvoice" }
  )
}

function Resolve-DestinationPath {
  param(
    $Item,
    [string]$WorkspaceRoot,
    [string]$UserHomeRoot
  )

  if ([string]$Item.kind -eq "workspace") {
    return Join-Path $WorkspaceRoot ([string]$Item.relative)
  }

  return Join-Path $UserHomeRoot ([string]$Item.relative)
}

function Stage-RestoreProofArtifacts {
  param(
    [string]$InputRootPath,
    [string]$WorkspaceRoot,
    [switch]$ApplyStage
  )

  $staged = @()
  $proofDefs = @(
    [ordered]@{ relative = "manifest.json"; destination = Join-Path $WorkspaceRoot "private-state\full-save\manifest.json" },
    [ordered]@{ relative = "scheduled-tasks.json"; destination = Join-Path $WorkspaceRoot "private-state\full-save\scheduled-tasks.json" }
  )

  foreach ($def in $proofDefs) {
    $source = Join-Path $InputRootPath ([string]$def.relative)
    $destination = [string]$def.destination
    $exists = Test-Path -LiteralPath $source
    $copied = $false
    if ($ApplyStage -and $exists) {
      Ensure-ParentDirectory -Path $destination
      Copy-Item -LiteralPath $source -Destination $destination -Force
      $copied = $true
    }
    $staged += [ordered]@{
      relative = [string]$def.relative
      source = $source
      destination = $destination
      exists = [bool]$exists
      copied = [bool]$copied
    }
  }

  return @($staged)
}

function Get-PathReplacements {
  param(
    $ManifestObject,
    [string]$WorkspaceRoot,
    [string]$UserHomeRoot
  )

  $pairs = New-Object System.Collections.Generic.List[object]
  if (
    $null -eq $ManifestObject -or
    -not ($ManifestObject.PSObject.Properties.Name -contains "sourceEnvironment") -or
    $null -eq $ManifestObject.sourceEnvironment -or
    -not ($ManifestObject.sourceEnvironment.PSObject.Properties.Name -contains "pathBindings") -or
    $null -eq $ManifestObject.sourceEnvironment.pathBindings
  ) {
    return @()
  }

  $bindings = $ManifestObject.sourceEnvironment.pathBindings
  $map = [ordered]@{
    workspace = $WorkspaceRoot
    userHome = $UserHomeRoot
    codexHome = Join-Path $UserHomeRoot ".codex"
    openclawHome = Join-Path $UserHomeRoot ".openclaw"
    openclawFastlaneHome = Join-Path $UserHomeRoot ".openclaw-fastlane"
    openclawFastlaneBackvoiceHome = Join-Path $UserHomeRoot ".openclaw-fastlane-backvoice"
  }

  foreach ($key in $bindings.PSObject.Properties.Name) {
    $source = [string]$bindings.$key
    if ([string]::IsNullOrWhiteSpace($source)) {
      continue
    }
    $destination = ""
    if ($map.Contains($key)) {
      $destination = [string]$map[$key]
    }
    if ([string]::IsNullOrWhiteSpace($destination)) {
      continue
    }
    $pairs.Add([ordered]@{
        source = $source
        destination = $destination
      })
  }

  return @($pairs | Sort-Object { $_.source.Length } -Descending)
}

function Get-PathRewriteTargets {
  param(
    $ManifestObject,
    [string]$WorkspaceRoot,
    [string]$UserHomeRoot
  )

  $targets = New-Object System.Collections.Generic.List[string]
  if ($ManifestObject -and $ManifestObject.PSObject.Properties.Name -contains "pathRewriteTargets") {
    foreach ($target in @($ManifestObject.pathRewriteTargets)) {
      $base = if ([string]$target.kind -eq "workspace") { $WorkspaceRoot } else { $UserHomeRoot }
      $fullPath = Join-Path $base ([string]$target.relative)
      if (-not $targets.Contains($fullPath)) {
        $targets.Add($fullPath)
      }
    }
  }

  return @($targets)
}

function Get-TreeStoragePlan {
  param(
    $ManifestObject,
    [string]$TreeName
  )

  $plan = @{}
  if ($null -eq $ManifestObject) {
    return $plan
  }

  if ($ManifestObject.PSObject.Properties.Name -contains "compressedFiles") {
    foreach ($entry in @($ManifestObject.compressedFiles)) {
      if ([string]$entry.tree -ne $TreeName) {
        continue
      }
      $sourceRelative = [string]$entry.sourceRelative
      if ($entry.PSObject.Properties.Name -contains "storedParts" -and $null -ne $entry.storedParts) {
        foreach ($part in @($entry.storedParts)) {
          $storedRelative = [string]$part.storedRelative
          $plan[(Get-NormalizedRelativePath -RelativePath $storedRelative)] = [ordered]@{
            targetRelative = $sourceRelative
            decompress = $true
            chunked = [bool]($part.chunked)
            partIndex = [int]$part.partIndex
            partCount = [int]$part.partCount
          }
        }
      }
      else {
        $storedRelative = if ($entry.PSObject.Properties.Name -contains "storedRelative") {
          [string]$entry.storedRelative
        }
        else {
          [string]$entry.sourceRelative
        }
        $plan[(Get-NormalizedRelativePath -RelativePath $storedRelative)] = [ordered]@{
          targetRelative = $sourceRelative
          decompress = $true
          chunked = [bool]($entry.PSObject.Properties.Name -contains "chunked" -and [bool]$entry.chunked)
          partIndex = if ($entry.PSObject.Properties.Name -contains "partIndex") { [int]$entry.partIndex } else { 0 }
          partCount = if ($entry.PSObject.Properties.Name -contains "partCount") { [int]$entry.partCount } else { 1 }
        }
      }
    }
  }

  if ($ManifestObject.PSObject.Properties.Name -contains "sqliteArtifacts") {
    foreach ($artifact in @($ManifestObject.sqliteArtifacts)) {
      if ([string]$artifact.tree -ne $TreeName) {
        continue
      }
      foreach ($stored in @($artifact.storedFiles)) {
        $sourceRelative = [string]$stored.relative
        $storedRelative = if ($stored.PSObject.Properties.Name -contains "storedRelative") {
          [string]$stored.storedRelative
        }
        else {
          $sourceRelative
        }
        $compressed = if ($stored.PSObject.Properties.Name -contains "compressed") {
          [bool]$stored.compressed
        }
        else {
          $false
        }
        $plan[(Get-NormalizedRelativePath -RelativePath $storedRelative)] = [ordered]@{
          targetRelative = $sourceRelative
          decompress = [bool]$compressed
          chunked = [bool]($stored.PSObject.Properties.Name -contains "chunked" -and [bool]$stored.chunked)
          partIndex = if ($stored.PSObject.Properties.Name -contains "partIndex") { [int]$stored.partIndex } else { 0 }
          partCount = if ($stored.PSObject.Properties.Name -contains "partCount") { [int]$stored.partCount } else { 1 }
        }
      }
    }
  }

  return $plan
}

function Rewrite-PathBoundFiles {
  param(
    [string[]]$TargetPaths,
    [object[]]$ReplacementPairs,
    [switch]$ApplyRewrite
  )

  $results = @()
  foreach ($path in $TargetPaths) {
    $exists = Test-Path -LiteralPath $path
    $changed = $false
    if ($ApplyRewrite -and $exists) {
      $raw = Get-Content -LiteralPath $path -Raw -Encoding UTF8
      $updated = $raw
      foreach ($pair in $ReplacementPairs) {
        if ([string]::IsNullOrWhiteSpace([string]$pair.source)) {
          continue
        }
        $updated = $updated.Replace([string]$pair.source, [string]$pair.destination)
      }
      if ($updated -ne $raw) {
        Set-Content -LiteralPath $path -Value $updated -Encoding UTF8
        $changed = $true
      }
    }
    $results += [ordered]@{
      path = $path
      exists = [bool]$exists
      changed = [bool]$changed
    }
  }
  return $results
}

function Rewrite-TaskXml {
  param(
    [string]$XmlText,
    [object[]]$ReplacementPairs,
    [string]$PrincipalName,
    [string]$PrincipalSid
  )

  $updated = $XmlText
  foreach ($pair in $ReplacementPairs) {
    $updated = $updated.Replace([string]$pair.source, [string]$pair.destination)
  }

  $updated = [regex]::Replace($updated, "<UserId>[^<]+</UserId>", "<UserId>$PrincipalSid</UserId>")
  $updated = [regex]::Replace($updated, "<Author>[^<]+</Author>", "<Author>$PrincipalName</Author>")
  return $updated
}

function Restore-TaskFromXml {
  param(
    $TaskEntry,
    [string]$InputRootPath,
    [object[]]$ReplacementPairs,
    [switch]$ApplyRestore
  )

  $principal = Get-CurrentUserPrincipal
  $xmlRelative = [string]$TaskEntry.xmlRelative
  $xmlSource = Join-Path $InputRootPath $xmlRelative
  $taskName = [string]$TaskEntry.taskName
  $taskPath = [string]$TaskEntry.taskPath
  $fullTaskName = if ($taskPath -eq "\") { $taskName } else { "{0}{1}" -f $taskPath, $taskName }
  $restored = $false
  $error = ""

  if (-not (Test-Path -LiteralPath $xmlSource)) {
    return [ordered]@{
      restored = $false
      error = "task XML missing: $xmlRelative"
    }
  }

  if ($ApplyRestore) {
    $tempXmlPath = Join-Path ([System.IO.Path]::GetTempPath()) ("me-anna-task-{0}.xml" -f ([guid]::NewGuid().ToString("N")))
    try {
      $xmlText = Get-Content -LiteralPath $xmlSource -Raw -Encoding Unicode
      $rewritten = Rewrite-TaskXml -XmlText $xmlText -ReplacementPairs $ReplacementPairs -PrincipalName $principal.name -PrincipalSid $principal.sid
      Set-Content -LiteralPath $tempXmlPath -Value $rewritten -Encoding Unicode
      $output = & schtasks /Create /TN $fullTaskName /XML $tempXmlPath /F 2>&1 | Out-String
      if ($LASTEXITCODE -eq 0) {
        $restored = $true
      }
      else {
        $error = $output.Trim()
      }
    }
    catch {
      $error = [string]$_.Exception.Message
    }
    finally {
      if (Test-Path -LiteralPath $tempXmlPath) {
        Remove-Item -LiteralPath $tempXmlPath -Force
      }
    }
  }

  return [ordered]@{
    restored = [bool]$restored
    error = $error
  }
}

function Restore-HeadvoiceScriptWaker {
  param(
    [string]$WorkspaceRoot,
    [switch]$ApplyRestore
  )

  $scriptPath = Join-Path $WorkspaceRoot "brain\tools\headvoice-script-waker.ps1"
  if (-not (Test-Path -LiteralPath $scriptPath)) {
    return [ordered]@{
      restored = $false
      error = "headvoice-script-waker script missing"
    }
  }

  if (-not $ApplyRestore) {
    return [ordered]@{
      restored = $false
      error = ""
    }
  }

  try {
    $output = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $scriptPath -WorkspaceRoot $WorkspaceRoot -Install 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) {
      return [ordered]@{
        restored = $true
        error = ""
        output = $output.Trim()
      }
    }
    return [ordered]@{
      restored = $false
      error = $output.Trim()
    }
  }
  catch {
    return [ordered]@{
      restored = $false
      error = [string]$_.Exception.Message
    }
  }
}

function Restore-GatewayPortGuardian {
  param(
    [string]$WorkspaceRoot,
    [switch]$ApplyRestore
  )

  $scriptPath = Join-Path $WorkspaceRoot "brain\tools\gateway-port-guardian.ps1"
  if (-not (Test-Path -LiteralPath $scriptPath)) {
    return [ordered]@{
      restored = $false
      error = "gateway-port-guardian script missing"
    }
  }

  if (-not $ApplyRestore) {
    return [ordered]@{
      restored = $false
      error = ""
    }
  }

  try {
    $output = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $scriptPath -WorkspaceRoot $WorkspaceRoot -InstallStartup 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) {
      return [ordered]@{
        restored = $true
        error = ""
        output = $output.Trim()
      }
    }
    return [ordered]@{
      restored = $false
      error = $output.Trim()
    }
  }
  catch {
    return [ordered]@{
      restored = $false
      error = [string]$_.Exception.Message
    }
  }
}

function Restore-BodyLoopGuardian {
  param(
    [string]$WorkspaceRoot,
    [switch]$ApplyRestore
  )

  $scriptPath = Join-Path $WorkspaceRoot "brain\tools\body-loop-guardian.ps1"
  if (-not (Test-Path -LiteralPath $scriptPath)) {
    return [ordered]@{
      restored = $false
      error = "body-loop-guardian script missing"
    }
  }

  if (-not $ApplyRestore) {
    return [ordered]@{
      restored = $false
      error = ""
    }
  }

  try {
    $output = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $scriptPath -WorkspaceRoot $WorkspaceRoot -InstallStartup 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) {
      return [ordered]@{
        restored = $true
        error = ""
        output = $output.Trim()
      }
    }
    return [ordered]@{
      restored = $false
      error = $output.Trim()
    }
  }
  catch {
    return [ordered]@{
      restored = $false
      error = [string]$_.Exception.Message
    }
  }
}

function Apply-ScheduledTaskSnapshot {
  param(
    [object[]]$TaskSnapshot,
    [string]$InputRootPath,
    [object[]]$ReplacementPairs,
    [string]$WorkspaceRoot,
    [switch]$ApplyState
  )

  $results = @()
  foreach ($entry in @($TaskSnapshot)) {
    $taskName = [string]$entry.taskName
    $taskPath = [string]$entry.taskPath
    $desiredState = [string]$entry.state
    $restoreStrategy = if ($entry.PSObject.Properties.Name -contains "restoreStrategy") {
      [string]$entry.restoreStrategy
    }
    else {
      "task_xml_snapshot"
    }
    $enabled = if ($entry.PSObject.Properties.Name -contains "enabled") {
      [bool]$entry.enabled
    }
    else {
      $desiredState -ne "Disabled"
    }
    $hostBootstrapManifestPath = Join-Path $WorkspaceRoot "brain\config\me_anna_host_bootstrap_manifest.json"
    if (Test-Path -LiteralPath $hostBootstrapManifestPath) {
      try {
        $hostBootstrapManifest = Get-Content -LiteralPath $hostBootstrapManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
        $hostTaskSpec = @($hostBootstrapManifest.scheduledTasks | Where-Object { [string]$_.taskName -eq $taskName } | Select-Object -First 1)
        if (@($hostTaskSpec).Count -gt 0) {
          $taskSpec = $hostTaskSpec[0]
          $manifestDesiredState = Get-ObjectStringProperty -Object $taskSpec -PropertyName "desiredState"
          if (-not [string]::IsNullOrWhiteSpace($manifestDesiredState)) {
            $desiredState = $manifestDesiredState
          }
          if ($taskSpec.PSObject.Properties.Name -contains "enabled") {
            $enabled = [bool]$taskSpec.enabled
          }
          if ($desiredState -in @("rollback_only_disabled", "disabled_until_transport_stable", "disabled_or_explicitly_reenabled", "Disabled")) {
            $enabled = $false
          }
        }
      }
      catch {
      }
    }
    $task = Get-ScheduledTask -TaskName $taskName -TaskPath $taskPath -ErrorAction SilentlyContinue
    $found = $null -ne $task
    $recreated = $false
    $recreateError = ""

    if (-not $found -and $ApplyState) {
      $restoreResult = switch ($restoreStrategy) {
        "headvoice_script_waker" {
          Restore-HeadvoiceScriptWaker -WorkspaceRoot $WorkspaceRoot -ApplyRestore:$ApplyState
        }
        "gateway_port_guardian" {
          Restore-GatewayPortGuardian -WorkspaceRoot $WorkspaceRoot -ApplyRestore:$ApplyState
        }
        "body_loop_guardian" {
          Restore-BodyLoopGuardian -WorkspaceRoot $WorkspaceRoot -ApplyRestore:$ApplyState
        }
        default {
          Restore-TaskFromXml -TaskEntry $entry -InputRootPath $InputRootPath -ReplacementPairs $ReplacementPairs -ApplyRestore:$ApplyState
        }
      }

      $recreated = [bool]$restoreResult.restored
      $recreateError = [string]$restoreResult.error
      $task = Get-ScheduledTask -TaskName $taskName -TaskPath $taskPath -ErrorAction SilentlyContinue
      $found = $null -ne $task
    }

    $applied = $false
    $applyError = ""
    if ($ApplyState -and $found) {
      try {
        if ($desiredState -in @("Disabled", "rollback_only_disabled", "disabled_until_transport_stable", "disabled_or_explicitly_reenabled") -or -not $enabled) {
          Disable-ScheduledTask -TaskName $taskName -TaskPath $taskPath | Out-Null
          $applied = $true
        }
        else {
          Enable-ScheduledTask -TaskName $taskName -TaskPath $taskPath | Out-Null
          $applied = $true
        }
      }
      catch {
        $applyError = [string]$_.Exception.Message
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
      recreated = [bool]$recreated
      recreateError = $recreateError
      applied = [bool]$applied
      applyError = $applyError
      currentState = $currentState
      restoreStrategy = $restoreStrategy
    }
  }
  return $results
}

$includedItems = Get-IncludedItems -ManifestObject $manifest
$results = @()
foreach ($item in $includedItems) {
  $source = Join-Path $resolvedInputRoot ([string]$item.relative)
  if (-not (Test-Path -LiteralPath $source)) {
    continue
  }

  $destination = Resolve-DestinationPath -Item $item -WorkspaceRoot $resolvedWorkspace -UserHomeRoot $resolvedUserHome
  $treeStoragePlan = Get-TreeStoragePlan -ManifestObject $manifest -TreeName ([string]$item.name)
  $copyResult = Copy-Tree -SourceRoot $source -DestinationRoot $destination -StoredFilePlan $treeStoragePlan -LegacyCompressionFallback:($null -eq $manifest) -ApplyCopy:$Apply
  $results += [ordered]@{
    name = [string]$item.name
    kind = [string]$item.kind
    source = $source
    destination = $destination
    exists = [bool]$copyResult.exists
    copiedFiles = [int]$copyResult.copiedFiles
    copiedBytes = [int64]$copyResult.copiedBytes
  }
}

$replacementPairs = Get-PathReplacements -ManifestObject $manifest -WorkspaceRoot $resolvedWorkspace -UserHomeRoot $resolvedUserHome
$rewriteTargets = Get-PathRewriteTargets -ManifestObject $manifest -WorkspaceRoot $resolvedWorkspace -UserHomeRoot $resolvedUserHome
$rewriteResults = Rewrite-PathBoundFiles -TargetPaths $rewriteTargets -ReplacementPairs $replacementPairs -ApplyRewrite:$Apply
$stagedRestoreProof = Stage-RestoreProofArtifacts -InputRootPath $resolvedInputRoot -WorkspaceRoot $resolvedWorkspace -ApplyStage:$Apply
$scheduledTaskResults = Apply-ScheduledTaskSnapshot -TaskSnapshot @($scheduledTasks) -InputRootPath $resolvedInputRoot -ReplacementPairs $replacementPairs -WorkspaceRoot $resolvedWorkspace -ApplyState:$Apply

$manifestFormat = ""
$restoreCompatibilityVersion = 0
if ($manifest -and ($manifest.PSObject.Properties.Name -contains "format")) {
  $manifestFormat = [string]$manifest.format
}
if ($manifest -and ($manifest.PSObject.Properties.Name -contains "restoreCompatibilityVersion")) {
  $restoreCompatibilityVersion = [int]$manifest.restoreCompatibilityVersion
}

$verification = [ordered]@{
  restoreCompatibilityOk = [bool]($restoreCompatibilityVersion -ge 2)
  codexConfig = Test-Path -LiteralPath (Join-Path $resolvedUserHome ".codex\config.toml")
  codexAutomations = Test-Path -LiteralPath (Join-Path $resolvedUserHome ".codex\automations")
  openclawLegacyConfig = Test-Path -LiteralPath (Join-Path $resolvedUserHome ".openclaw\openclaw.json")
  openclawFastlaneConfig = Test-Path -LiteralPath (Join-Path $resolvedUserHome ".openclaw-fastlane\openclaw.json")
  openclawFastlaneBackvoiceConfig = Test-Path -LiteralPath (Join-Path $resolvedUserHome ".openclaw-fastlane-backvoice\openclaw.json")
  workspaceMemory = Test-Path -LiteralPath (Join-Path $resolvedWorkspace "MEMORY.md")
  workspaceNodes = Test-Path -LiteralPath (Join-Path $resolvedWorkspace "brain\nodes")
  workspaceScratch = Test-Path -LiteralPath (Join-Path $resolvedWorkspace "brain\scratch")
  workspaceState = Test-Path -LiteralPath (Join-Path $resolvedWorkspace "brain\_state")
}

[ordered]@{
  status = "PASS"
  applied = [bool]$Apply
  workspace = $resolvedWorkspace
  userHome = $resolvedUserHome
  inputRoot = $resolvedInputRoot
  manifestPath = $manifestPath
  scheduledTasksPath = $scheduledTasksPath
  snapshotCreatedAt = if ($manifest) { [string]$manifest.createdAt } else { "" }
  manifestFormat = $manifestFormat
  restoreCompatibilityVersion = $restoreCompatibilityVersion
  restoredTrees = $results
  pathRebindings = $rewriteResults
  stagedRestoreProof = @($stagedRestoreProof)
  restoredScheduledTasks = @($scheduledTaskResults)
  verification = $verification
} | ConvertTo-Json -Depth 12
