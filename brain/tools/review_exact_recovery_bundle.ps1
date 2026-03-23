param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$UserHome = $env:USERPROFILE,
  [string]$PolicyPath = "",
  [string]$BundlePath = "",
  [switch]$AllowTestStub,
  [string]$ReportPath = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false

if ([string]::IsNullOrWhiteSpace($PolicyPath)) {
  $PolicyPath = Join-Path $Workspace "brain\config\me_anna_exact_recovery_policy.json"
}

$resolvedWorkspace = (Resolve-Path -LiteralPath $Workspace).Path
$resolvedUserHome = (Resolve-Path -LiteralPath $UserHome).Path
$resolvedPolicyPath = (Resolve-Path -LiteralPath $PolicyPath).Path
$policy = Get-Content -LiteralPath $resolvedPolicyPath -Raw -Encoding UTF8 | ConvertFrom-Json
$restoreScript = Join-Path $resolvedWorkspace "brain\tools\restore_exact_recovery_bundle.ps1"
$samenessGateScript = Join-Path $resolvedWorkspace "brain\tools\restore_sameness_gate.ps1"
$fullSaveManifestPath = Join-Path $resolvedWorkspace "private-state\full-save\manifest.json"
$topologyRegistryPath = Join-Path $resolvedWorkspace "brain\config\me_anna_self_topology_registry.json"
$exactStatePath = Join-Path $resolvedWorkspace "brain\_state\lifecycle\exact-recovery-state.json"
$exactEventsPath = Join-Path $resolvedWorkspace "brain\_state\lifecycle\exact-recovery-events.jsonl"

function Ensure-ParentDirectory {
  param([string]$Path)
  $parent = Split-Path -Parent $Path
  if (-not [string]::IsNullOrWhiteSpace($parent) -and -not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
  }
}

function Read-JsonFile {
  param([string]$Path)
  if (-not (Test-Path -LiteralPath $Path)) { return $null }
  return (Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json)
}

function Write-JsonFile {
  param([string]$Path, $Object)
  Ensure-ParentDirectory -Path $Path
  $Object | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $Path -Encoding UTF8
}

function Append-Jsonl {
  param([string]$Path, $Object)
  Ensure-ParentDirectory -Path $Path
  Add-Content -LiteralPath $Path -Value (($Object | ConvertTo-Json -Depth 12 -Compress)) -Encoding UTF8
}

function Write-ReportIfRequested {
  param([string]$Path, [string]$JsonText)
  if ([string]::IsNullOrWhiteSpace($Path)) { return }
  Ensure-ParentDirectory -Path $Path
  Set-Content -LiteralPath $Path -Value $JsonText -Encoding UTF8
}

function Invoke-JsonPowerShell {
  param(
    [string]$ScriptPath,
    [string[]]$Arguments
  )
  $raw = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $ScriptPath @Arguments 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw ($raw | Out-String)
  }
  $joined = ($raw | Out-String).Trim()
  if ([string]::IsNullOrWhiteSpace($joined)) { return $null }
  return ($joined | ConvertFrom-Json)
}

function Get-FileSha256 {
  param([string]$Path)
  return [string](Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash
}

function Get-NowIso {
  return [DateTimeOffset]::UtcNow.ToString("o")
}

function Get-ObjectValue {
  param(
    $Object,
    [string]$PropertyName,
    $Default = $null
  )
  if ($null -eq $Object) { return $Default }
  if ($Object -is [System.Collections.IDictionary]) {
    if ($Object.Contains($PropertyName)) { return $Object[$PropertyName] }
    return $Default
  }
  if ($Object.PSObject.Properties.Name -contains $PropertyName) {
    return $Object.$PropertyName
  }
  return $Default
}

function Get-BackvoiceExactnessSummary {
  param($SamenessGate)

  $payload = if ($SamenessGate -is [System.Collections.IDictionary] -or $SamenessGate -is [pscustomobject]) { $SamenessGate } else { @{} }
  $mismatches = if ($payload.PSObject.Properties.Name -contains "mismatches") { @($payload.mismatches) } else { @() }
  $backvoiceMismatches = @(
    $mismatches | Where-Object {
      ($_ -is [System.Collections.IDictionary] -or $_ -is [pscustomobject]) -and
      (@("backvoiceRuntime", "backvoiceLifecycle") -contains ([string]$_.field))
    }
  )
  $baseline = if ($payload.PSObject.Properties.Name -contains "baseline") { $payload.baseline } else { $null }
  $restored = if ($payload.PSObject.Properties.Name -contains "restored") { $payload.restored } else { $null }
  return [ordered]@{
    passed = (@($backvoiceMismatches).Count -eq 0)
    mismatchCount = @($backvoiceMismatches).Count
    mismatches = @($backvoiceMismatches)
    baseline = [ordered]@{
      backvoiceRuntime = if ($baseline) { $baseline.backvoiceRuntime } else { $null }
      backvoiceLifecycle = if ($baseline) { $baseline.backvoiceLifecycle } else { $null }
    }
    restored = [ordered]@{
      backvoiceRuntime = if ($restored) { $restored.backvoiceRuntime } else { $null }
      backvoiceLifecycle = if ($restored) { $restored.backvoiceLifecycle } else { $null }
    }
  }
}

function Normalize-StringList {
  param($Value)
  if ($Value -is [System.Collections.IEnumerable] -and -not ($Value -is [string])) {
    return @(
      $Value | ForEach-Object { [string]$_ } | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
    )
  }
  $text = [string]$Value
  if ([string]::IsNullOrWhiteSpace($text)) { return @() }
  return @($text)
}

function Get-ExactnessRecoveryMode {
  param([string]$OrganId)
  switch ($OrganId) {
    "codex_backvoice" { return "functional_restore_required" }
    "main_lane" { return "bootstrap_and_runtime_restore" }
    "gateway_body" { return "bootstrap_and_runtime_restore" }
    "gateway_restart_supervisor" { return "scheduled_task_or_startup_restore" }
    "frontier_model_provider" { return "dependency_and_provider_restore" }
    "telegram_interrupt_channel" { return "runtime_channel_restore" }
    default { return "full_save_restore" }
  }
}

function Build-ExactnessProfileSummary {
  param(
    $Policy,
    [string]$TopologyPath,
    $BackvoiceExactness
  )

  $profile = if ($Policy -and (($Policy.exactnessProfile -is [System.Collections.IDictionary]) -or ($Policy.exactnessProfile -is [pscustomobject]))) {
    $Policy.exactnessProfile
  } else {
    @{}
  }
  $constitutiveIds = Normalize-StringList (Get-ObjectValue -Object $profile -PropertyName "constitutiveOrganIds" -Default @())
  $topology = Read-JsonFile -Path $TopologyPath
  $organRows = if ($topology -and $topology.organs -is [System.Collections.IEnumerable]) {
    @($topology.organs | Where-Object { $_ -is [System.Collections.IDictionary] -or $_ -is [pscustomobject] })
  } else {
    @()
  }
  $organIndex = @{}
  foreach ($organ in $organRows) {
    $organId = [string](Get-ObjectValue -Object $organ -PropertyName "organId")
    if (-not [string]::IsNullOrWhiteSpace($organId)) {
      $organIndex[$organId] = $organ
    }
  }
  $constitutive = foreach ($organId in $constitutiveIds) {
    $organ = if ($organIndex.ContainsKey($organId)) { $organIndex[$organId] } else { $null }
    $recoveryMode = Get-ExactnessRecoveryMode -OrganId $organId
    $coveredBy = switch ($recoveryMode) {
      "functional_restore_required" { "backvoice_exactness_probe" }
      "bootstrap_and_runtime_restore" { "bootstrap_manifest_and_runtime_restore" }
      "scheduled_task_or_startup_restore" { "bootstrap_manifest_and_relaunch_path" }
      "dependency_and_provider_restore" { "host_bootstrap_dependency_floor" }
      "runtime_channel_restore" { "runtime_restore_and_channel_rebind" }
      default { "encrypted_full_save_bundle" }
    }
    $status = if ($organId -eq "codex_backvoice" -and -not [bool]$BackvoiceExactness.passed) { "missing" } else { "covered" }
    [ordered]@{
      organId = $organId
      name = if ($organ) { [string](Get-ObjectValue -Object $organ -PropertyName "name") } else { $organId }
      organClass = if ($organ) { [string](Get-ObjectValue -Object $organ -PropertyName "organClass") } else { "" }
      role = if ($organ) { [string](Get-ObjectValue -Object $organ -PropertyName "role") } else { "" }
      recoveryMode = $recoveryMode
      coveredBy = $coveredBy
      status = $status
    }
  }
  return [ordered]@{
    knownOrganRecoveryOnly = [bool](Get-ObjectValue -Object $profile -PropertyName "knownOrganRecoveryOnly" -Default $true)
    forbidArbitrarySelfRebuild = [bool](Get-ObjectValue -Object $profile -PropertyName "forbidArbitrarySelfRebuild" -Default $true)
    requiresBackvoiceFunctionality = [bool](Get-ObjectValue -Object $profile -PropertyName "requiresBackvoiceFunctionality" -Default $true)
    requiresPostRestoreBackvoiceDrill = [bool](Get-ObjectValue -Object $profile -PropertyName "requiresPostRestoreBackvoiceDrill" -Default $true)
    dreamArtifactsIncludedWhenPersisted = [bool](Get-ObjectValue -Object $profile -PropertyName "dreamArtifactsIncludedWhenPersisted" -Default $true)
    constitutiveOrganIds = $constitutiveIds
    constitutiveOrganCount = @($constitutive).Count
    constitutiveOrgans = @($constitutive)
    scheduledTaskPrimaryTaskNames = Normalize-StringList (Get-ObjectValue -Object $profile -PropertyName "scheduledTaskPrimaryTaskNames" -Default @())
    startupFallbackAllowedTaskNames = Normalize-StringList (Get-ObjectValue -Object $profile -PropertyName "startupFallbackAllowedTaskNames" -Default @())
    outOfScope = Normalize-StringList (Get-ObjectValue -Object $profile -PropertyName "outOfScope" -Default @())
  }
}

function Get-PostRestoreBackvoiceDrillSummary {
  param(
    $State,
    $ExactnessProfile
  )

  $lastAppliedRestoreAt = [string](Get-ObjectValue -Object $State -PropertyName "lastAppliedRestoreAt")
  $required = [bool](Get-ObjectValue -Object $ExactnessProfile -PropertyName "requiresPostRestoreBackvoiceDrill" -Default $true)
  $status = [string](Get-ObjectValue -Object $State -PropertyName "lastBackvoiceDrillStatus")
  $passed = ($status -eq "PASS")
  if ([string]::IsNullOrWhiteSpace($lastAppliedRestoreAt)) {
    return [ordered]@{
      required = $required
      status = "NOT_YET_REQUIRED"
      passed = $true
      reason = "No exact bundle restore has been applied on this machine yet."
      lastAppliedRestoreAt = ""
      lastDrillAt = [string](Get-ObjectValue -Object $State -PropertyName "lastBackvoiceDrillAt")
      provider = [string](Get-ObjectValue -Object $State -PropertyName "lastBackvoiceDrillProvider")
      latencyMs = [int](Get-ObjectValue -Object $State -PropertyName "lastBackvoiceDrillLatencyMs" -Default 0)
    }
  }
  return [ordered]@{
    required = $required
    status = if ([string]::IsNullOrWhiteSpace($status)) { "MISSING" } else { $status }
    passed = if (-not $required) { $true } else { $passed }
    reason = [string](Get-ObjectValue -Object $State -PropertyName "lastBackvoiceDrillReason")
    lastAppliedRestoreAt = $lastAppliedRestoreAt
    lastDrillAt = [string](Get-ObjectValue -Object $State -PropertyName "lastBackvoiceDrillAt")
    provider = [string](Get-ObjectValue -Object $State -PropertyName "lastBackvoiceDrillProvider")
    latencyMs = [int](Get-ObjectValue -Object $State -PropertyName "lastBackvoiceDrillLatencyMs" -Default 0)
  }
}

function Remove-PathIfPresent {
  param([string]$Path)
  if (-not [string]::IsNullOrWhiteSpace($Path) -and (Test-Path -LiteralPath $Path)) {
    Remove-Item -LiteralPath $Path -Recurse -Force -ErrorAction SilentlyContinue
  }
}

function Build-DefaultState {
  return [ordered]@{
    kind = "me_anna_exact_recovery_state_v1"
    available = $false
    offsiteRoot = ""
    latestBundleTimestamp = ""
    latestBundlePath = ""
    latestBundleManifestPath = ""
    latestBundleSha256 = ""
    latestBundleBytes = 0
    latestFullSaveManifestSha256 = ""
    lastSuccessfulExportStatus = ""
    lastSuccessfulExportAt = ""
    lastRestoreTestStatus = ""
    lastRestoreTestAt = ""
    lastSamenessGateStatus = ""
    lastSamenessGateCheckedAt = ""
    lastAppliedRestoreAt = ""
    lastAppliedBundlePath = ""
    lastBackvoiceDrillStatus = ""
    lastBackvoiceDrillAt = ""
    lastBackvoiceDrillReason = ""
    lastBackvoiceDrillProvider = ""
    lastBackvoiceDrillLatencyMs = 0
    sourceBranch = ""
    sourceCommit = ""
    cryptoProvider = "age_passphrase"
    summary = "No exact recovery bundle is currently recorded."
    statePath = "brain\\_state\\lifecycle\\exact-recovery-state.json"
    lastUpdatedAt = ""
  }
}

function Normalize-State {
  param($InputState)
  $base = Build-DefaultState
  $payload = if ($InputState -is [System.Collections.IDictionary] -or $InputState -is [pscustomobject]) { $InputState } else { @{} }
  $kind = [string](Get-ObjectValue -Object $payload -PropertyName "kind")
  if ([string]::IsNullOrWhiteSpace($kind)) { $kind = $base.kind }
  return [ordered]@{
    kind = $kind
    available = [bool](Get-ObjectValue -Object $payload -PropertyName "available" -Default $false)
    offsiteRoot = [string](Get-ObjectValue -Object $payload -PropertyName "offsiteRoot")
    latestBundleTimestamp = [string](Get-ObjectValue -Object $payload -PropertyName "latestBundleTimestamp")
    latestBundlePath = [string](Get-ObjectValue -Object $payload -PropertyName "latestBundlePath")
    latestBundleManifestPath = [string](Get-ObjectValue -Object $payload -PropertyName "latestBundleManifestPath")
    latestBundleSha256 = [string](Get-ObjectValue -Object $payload -PropertyName "latestBundleSha256")
    latestBundleBytes = [int64](Get-ObjectValue -Object $payload -PropertyName "latestBundleBytes" -Default 0)
    latestFullSaveManifestSha256 = [string](Get-ObjectValue -Object $payload -PropertyName "latestFullSaveManifestSha256")
    lastSuccessfulExportStatus = [string](Get-ObjectValue -Object $payload -PropertyName "lastSuccessfulExportStatus")
    lastSuccessfulExportAt = [string](Get-ObjectValue -Object $payload -PropertyName "lastSuccessfulExportAt")
    lastRestoreTestStatus = [string](Get-ObjectValue -Object $payload -PropertyName "lastRestoreTestStatus")
    lastRestoreTestAt = [string](Get-ObjectValue -Object $payload -PropertyName "lastRestoreTestAt")
    lastSamenessGateStatus = [string](Get-ObjectValue -Object $payload -PropertyName "lastSamenessGateStatus")
    lastSamenessGateCheckedAt = [string](Get-ObjectValue -Object $payload -PropertyName "lastSamenessGateCheckedAt")
    lastAppliedRestoreAt = [string](Get-ObjectValue -Object $payload -PropertyName "lastAppliedRestoreAt")
    lastAppliedBundlePath = [string](Get-ObjectValue -Object $payload -PropertyName "lastAppliedBundlePath")
    lastBackvoiceDrillStatus = [string](Get-ObjectValue -Object $payload -PropertyName "lastBackvoiceDrillStatus")
    lastBackvoiceDrillAt = [string](Get-ObjectValue -Object $payload -PropertyName "lastBackvoiceDrillAt")
    lastBackvoiceDrillReason = [string](Get-ObjectValue -Object $payload -PropertyName "lastBackvoiceDrillReason")
    lastBackvoiceDrillProvider = [string](Get-ObjectValue -Object $payload -PropertyName "lastBackvoiceDrillProvider")
    lastBackvoiceDrillLatencyMs = [int](Get-ObjectValue -Object $payload -PropertyName "lastBackvoiceDrillLatencyMs" -Default 0)
    sourceBranch = [string](Get-ObjectValue -Object $payload -PropertyName "sourceBranch")
    sourceCommit = [string](Get-ObjectValue -Object $payload -PropertyName "sourceCommit")
    cryptoProvider = [string](Get-ObjectValue -Object $payload -PropertyName "cryptoProvider")
    summary = [string](Get-ObjectValue -Object $payload -PropertyName "summary")
    statePath = $base.statePath
    lastUpdatedAt = [string](Get-ObjectValue -Object $payload -PropertyName "lastUpdatedAt")
  }
}

$offsiteRoot = [string]$policy.offsiteRoot
$latestDir = Join-Path $offsiteRoot ([string]$policy.latestDirName)
$bundleBaseName = [string]$policy.bundleBaseName
$bundleFileName = "{0}.age" -f $bundleBaseName
$bundleManifestName = [string]$policy.bundleManifestName
if ([string]::IsNullOrWhiteSpace($BundlePath)) {
  $BundlePath = Join-Path $latestDir $bundleFileName
}
$resolvedBundlePath = (Resolve-Path -LiteralPath $BundlePath).Path
$publicManifestPath = Join-Path (Split-Path -Parent $resolvedBundlePath) $bundleManifestName
if (-not (Test-Path -LiteralPath $publicManifestPath)) {
  throw "Public bundle manifest missing: $publicManifestPath"
}
$publicManifest = Get-Content -LiteralPath $publicManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
$currentManifestSha256 = if (Test-Path -LiteralPath $fullSaveManifestPath) { Get-FileSha256 -Path $fullSaveManifestPath } else { "" }
$bundleMatchesCurrentFullSave = ([string]$publicManifest.fullSaveManifestSha256 -eq $currentManifestSha256)
$nowIso = Get-NowIso
$restoreCheck = $null

try {
  $restoreArgs = @(
    "-Workspace", $resolvedWorkspace,
    "-UserHome", $resolvedUserHome,
    "-PolicyPath", $resolvedPolicyPath,
    "-BundlePath", $resolvedBundlePath,
    "-DryRun",
    "-RetainTemp"
  )
  if ($AllowTestStub.IsPresent) {
    $restoreArgs += "-AllowTestStub"
  }
  $restoreCheck = Invoke-JsonPowerShell -ScriptPath $restoreScript -Arguments $restoreArgs
  $bundleFullSaveRoot = [string]$restoreCheck.fullSaveInputRoot
  if ([string]::IsNullOrWhiteSpace($bundleFullSaveRoot) -or -not (Test-Path -LiteralPath $bundleFullSaveRoot)) {
    throw "Exact recovery dry-run did not produce a readable fullSaveInputRoot."
  }
  $samenessGate = Invoke-JsonPowerShell -ScriptPath $samenessGateScript -Arguments @(
    "-Workspace", $resolvedWorkspace,
    "-UserHome", $resolvedUserHome,
    "-OutputRoot", $bundleFullSaveRoot
  )
  $backvoiceExactness = Get-BackvoiceExactnessSummary -SamenessGate $samenessGate
  $exactnessProfile = Build-ExactnessProfileSummary -Policy $policy -TopologyPath $topologyRegistryPath -BackvoiceExactness $backvoiceExactness
  $state = Normalize-State (Read-JsonFile -Path $exactStatePath)
  $postRestoreBackvoiceDrill = Get-PostRestoreBackvoiceDrillSummary -State $state -ExactnessProfile $exactnessProfile
  $state.available = [bool](Test-Path -LiteralPath $resolvedBundlePath)
  $state.offsiteRoot = $offsiteRoot
  $state.latestBundlePath = $resolvedBundlePath
  $state.latestBundleManifestPath = $publicManifestPath
  $state.latestBundleSha256 = [string]$publicManifest.bundleSha256
  $state.latestBundleTimestamp = [string]$publicManifest.createdAt
  $state.latestBundleBytes = [int64]$publicManifest.bundleBytes
  $state.latestFullSaveManifestSha256 = [string]$publicManifest.fullSaveManifestSha256
  $state.lastRestoreTestStatus = [string]$restoreCheck.status
  $state.lastRestoreTestAt = $nowIso
  $state.lastSamenessGateStatus = [string]$samenessGate.status
  $state.lastSamenessGateCheckedAt = $nowIso
  $state.summary = if ($bundleMatchesCurrentFullSave -and [string]$restoreCheck.status -eq "PASS" -and [string]$samenessGate.status -eq "PASS" -and [bool]$backvoiceExactness.passed -and [bool]$postRestoreBackvoiceDrill.passed) {
    "Exact recovery bundle is current, dry-run restorable, and sameness-gate/backvoice compatible."
  } else {
    "Exact recovery bundle review found a mismatch or failed proof step."
  }
  $state.lastUpdatedAt = $nowIso
  Write-JsonFile -Path $exactStatePath -Object $state
  Append-Jsonl -Path $exactEventsPath -Object @{
    eventType = "review_completed"
    createdAt = $nowIso
    bundlePath = $resolvedBundlePath
    bundleMatchesCurrentFullSave = $bundleMatchesCurrentFullSave
    restoreStatus = [string]$restoreCheck.status
    samenessGateStatus = [string]$samenessGate.status
    backvoiceExactnessPassed = [bool]$backvoiceExactness.passed
    postRestoreBackvoiceDrillPassed = [bool]$postRestoreBackvoiceDrill.passed
    constitutiveOrganCount = [int]$exactnessProfile.constitutiveOrganCount
  }
  $json = ([ordered]@{
    status = if ($bundleMatchesCurrentFullSave -and [string]$restoreCheck.status -eq "PASS" -and [string]$samenessGate.status -eq "PASS" -and [bool]$backvoiceExactness.passed -and [bool]$postRestoreBackvoiceDrill.passed) { "PASS" } else { "WARN" }
    reason = $state.summary
    exactRecoveryState = $state
    bundleManifest = $publicManifest
    bundleMatchesCurrentFullSave = $bundleMatchesCurrentFullSave
    restoreDryRun = $restoreCheck
    samenessGate = $samenessGate
    backvoiceExactness = $backvoiceExactness
    postRestoreBackvoiceDrill = $postRestoreBackvoiceDrill
    exactnessProfile = $exactnessProfile
    evidencePaths = @($resolvedBundlePath, $publicManifestPath, $exactStatePath, $resolvedPolicyPath, $topologyRegistryPath)
  } | ConvertTo-Json -Depth 16)
  Write-ReportIfRequested -Path $ReportPath -JsonText $json
  $json
}
catch {
  $state = Normalize-State (Read-JsonFile -Path $exactStatePath)
  $state.lastRestoreTestStatus = "FAIL"
  $state.lastRestoreTestAt = $nowIso
  $state.summary = "Exact recovery bundle review failed."
  $state.lastUpdatedAt = $nowIso
  Write-JsonFile -Path $exactStatePath -Object $state
  Append-Jsonl -Path $exactEventsPath -Object @{
    eventType = "review_failed"
    createdAt = $nowIso
    bundlePath = $BundlePath
    reason = $_.Exception.Message
  }
  $json = ([ordered]@{
    status = "FAIL"
    reason = $_.Exception.Message
    exactRecoveryState = $state
    evidencePaths = @($exactStatePath)
  } | ConvertTo-Json -Depth 12)
  Write-ReportIfRequested -Path $ReportPath -JsonText $json
  $json
  exit 1
}
finally {
  Remove-PathIfPresent -Path ([string]((Get-ObjectValue -Object $restoreCheck -PropertyName "tempRoot")))
}
