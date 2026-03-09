param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$controller = Join-Path $Workspace "brain\tools\me_anna_ctl.py"
$codexBridge = Join-Path $Workspace "brain\tools\codex_backvoice_query.py"
$codexIdleBridge = Join-Path $Workspace "brain\tools\codex_idle_query.py"
$notifyHelper = Join-Path $Workspace "brain\tools\me_anna_notify.py"
$fastRegression = Join-Path $Workspace "brain\tools\me_anna_regression.ps1"
$soakRegression = Join-Path $Workspace "brain\tools\me_anna_soak_xhigh.ps1"
$exportPrivateState = Join-Path $Workspace "brain\tools\export_private_state.ps1"
$restorePrivateState = Join-Path $Workspace "brain\tools\restore_private_state.ps1"
$bootstrapPrivateState = Join-Path $Workspace "brain\tools\bootstrap_me_anna_from_repo.ps1"
$tsconfig = Join-Path $Workspace ".openclaw\extensions\brain-autorecall\tsconfig.validate.json"
$vendorRoot = Join-Path $Workspace "vendor\openclaw-src"
$skillValidator = "C:\Users\Ceausexu\.codex\skills\.system\skill-creator\scripts\quick_validate.py"
$skillPath = Join-Path $Workspace "skills\me-anna-backvoice"
$idleSkillPath = Join-Path $Workspace "skills\me-anna-idle-cognition"
$installedIdleSkillPath = "C:\Users\Ceausexu\.codex\skills\me-anna-idle-cognition"
$curiosityAutomation = "C:\Users\Ceausexu\.codex\automations\me-anna-curiosity-cycle\automation.toml"
$dreamAutomation = "C:\Users\Ceausexu\.codex\automations\me-anna-dream-cycle\automation.toml"

function Invoke-Step {
  param(
    [string]$Name,
    [scriptblock]$Action
  )

  Write-Host "== $Name =="
  & $Action
  if ($LASTEXITCODE -ne 0) {
    throw "$Name failed with exit code $LASTEXITCODE"
  }
}

Invoke-Step "Python syntax" { python -m py_compile $controller }
Invoke-Step "Codex bridge syntax" { python -m py_compile $codexBridge }
Invoke-Step "Codex idle bridge syntax" { python -m py_compile $codexIdleBridge }
Invoke-Step "Notify helper syntax" { python -m py_compile $notifyHelper }
Invoke-Step "Regression and backup scripts exist" {
  foreach ($path in @($fastRegression, $soakRegression, $exportPrivateState, $restorePrivateState, $bootstrapPrivateState)) {
    if (-not (Test-Path $path)) { throw "Missing script: $path" }
  }
}
Invoke-Step "Private-state export contract" {
  $raw = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $exportPrivateState -Workspace $Workspace -DryRun 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw ($raw | Out-String)
  }

  $result = (($raw | Out-String).Trim() | ConvertFrom-Json)
  if ([string]$result.status -ne "PASS") { throw "Export contract did not pass." }

  $requiredTrees = @(".codex", ".openclaw-fastlane", "MEMORY.md", "memory", "brain\nodes", "brain\scratch", "brain\_state")
  $present = @($result.includedTrees | ForEach-Object {
      if ($_.PSObject.Properties.Name -contains "relative") {
        ([string]$_.relative).ToLowerInvariant()
      }
      else {
        ([string]$_.name).ToLowerInvariant()
      }
    })
  foreach ($tree in $requiredTrees) {
    if ($tree.ToLowerInvariant() -notin $present) {
      throw "Export manifest missing required tree: $tree"
    }
  }

  if ([string]$result.manifestPreview.format -ne "me_anna_private_state_v3") {
    throw "Unexpected export format: $($result.manifestPreview.format)"
  }
  if ([int]$result.manifestPreview.restoreCompatibilityVersion -lt 3) {
    throw "Restore compatibility version too low."
  }
  if ([string]$result.liveSnapshot.mainModelId -ne "openai-codex/gpt-5.4") {
    throw "Live snapshot main model drifted: $($result.liveSnapshot.mainModelId)"
  }
  if ([string]$result.liveSnapshot.reasoningDefault -ne "xhigh") {
    throw "Live snapshot reasoning drifted: $($result.liveSnapshot.reasoningDefault)"
  }
  if ([string]$result.liveSnapshot.backvoiceMode -ne "codex_only") {
    throw "Live snapshot backvoice mode drifted: $($result.liveSnapshot.backvoiceMode)"
  }
  if ([string]$result.liveSnapshot.activeRoot -ne "Is gate_snapshot a true runtime regression or a bookkeeping split?") {
    throw "Live snapshot active root drifted: $($result.liveSnapshot.activeRoot)"
  }
  if (-not [bool]$result.liveSnapshot.continuity.requiredFirst) {
    throw "Continuity required-first flag missing."
  }
  if ([bool]$result.liveSnapshot.continuity.fallbackUsed) {
    throw "Continuity fallback unexpectedly in use."
  }
}
Invoke-Step "Private-state git portability contract" {
  $snapshotRoot = Join-Path $Workspace "private-state\full-save"
  $manifestPath = Join-Path $snapshotRoot "manifest.json"
  if (-not (Test-Path -LiteralPath $manifestPath)) {
    throw "Snapshot manifest missing: $manifestPath"
  }

  $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
  if ([string]$manifest.format -ne "me_anna_private_state_v3") {
    throw "Unexpected saved snapshot format: $($manifest.format)"
  }
  if ([int]$manifest.restoreCompatibilityVersion -lt 3) {
    throw "Saved snapshot restore compatibility version too low."
  }

  $treeRoots = @{}
  foreach ($tree in @($manifest.includedTrees)) {
    if ($tree.PSObject.Properties.Name -contains "name" -and $tree.PSObject.Properties.Name -contains "relative") {
      $treeRoots[[string]$tree.name] = [string]$tree.relative
    }
  }

  $storedFiles = Get-ChildItem -LiteralPath $snapshotRoot -Recurse -Force -File
  $tooLarge = @($storedFiles | Where-Object { $_.Length -gt (99MB) })
  if ($tooLarge.Count -gt 0) {
    $paths = $tooLarge | ForEach-Object { "$($_.FullName) [$($_.Length) bytes]" }
    throw ("Git-host unsafe snapshot files remain:`n" + ($paths -join "`n"))
  }

  $compressedEntries = @($manifest.compressedFiles)
  foreach ($entry in $compressedEntries) {
    $storedRelative = [string]$entry.storedRelative
    if ([string]::IsNullOrWhiteSpace($storedRelative)) {
      throw "Compressed manifest entry missing storedRelative."
    }
    $treeRelative = if ($treeRoots.Contains([string]$entry.tree)) { [string]$treeRoots[[string]$entry.tree] } else { "" }
    $storedPath = Join-Path (Join-Path $snapshotRoot $treeRelative) $storedRelative
    if (-not (Test-Path -LiteralPath $storedPath)) {
      throw "Compressed manifest target missing: $storedRelative"
    }
  }

  foreach ($artifact in @($manifest.sqliteArtifacts)) {
    foreach ($stored in @($artifact.storedFiles)) {
      $storedRelative = if ($stored.PSObject.Properties.Name -contains "storedRelative") {
        [string]$stored.storedRelative
      }
      else {
        [string]$stored.relative
      }
      $treeRelative = if ($treeRoots.Contains([string]$artifact.tree)) { [string]$treeRoots[[string]$artifact.tree] } else { "" }
      $storedPath = Join-Path (Join-Path $snapshotRoot $treeRelative) $storedRelative
      if (-not (Test-Path -LiteralPath $storedPath)) {
        throw "SQLite manifest target missing: $storedRelative"
      }
    }
  }
}
Invoke-Step "Private-state restore contract" {
  $raw = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $restorePrivateState -Workspace $Workspace -UserHome $env:USERPROFILE 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw ($raw | Out-String)
  }

  $result = (($raw | Out-String).Trim() | ConvertFrom-Json)
  if ([string]$result.status -ne "PASS") { throw "Restore contract did not pass." }
  if ([int]$result.restoreCompatibilityVersion -lt 3) { throw "Restore compatibility version too low." }
  if (-not [bool]$result.verification.restoreCompatibilityOk) { throw "Restore compatibility verification failed." }
  if (-not $result.pathRebindings) { throw "Restore path rebinding plan missing." }
}
Invoke-Step "Private-state bootstrap contract" {
  $raw = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $bootstrapPrivateState -Workspace $Workspace -UserHome $env:USERPROFILE 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw ($raw | Out-String)
  }

  $result = (($raw | Out-String).Trim() | ConvertFrom-Json)
  if ([string]$result.status -ne "PASS") { throw "Bootstrap contract did not pass." }
}
Invoke-Step "Control plane status" { python $controller status | Out-Host }
Invoke-Step "Backvoice skill validate" { python $skillValidator $skillPath }
Invoke-Step "Idle cognition skill validate" { python $skillValidator $idleSkillPath }
Invoke-Step "Installed idle skill exists" { if (-not (Test-Path $installedIdleSkillPath)) { throw "Installed idle skill missing: $installedIdleSkillPath" } }
Invoke-Step "Idle automations exist" {
  if (-not (Test-Path $curiosityAutomation)) { throw "Missing automation: $curiosityAutomation" }
  if (-not (Test-Path $dreamAutomation)) { throw "Missing automation: $dreamAutomation" }
}

Push-Location $vendorRoot
try {
  Invoke-Step "Plugin TypeScript compile" { corepack pnpm exec tsc -p $tsconfig }
} finally {
  Pop-Location
}

Write-Host "Validation passed."
