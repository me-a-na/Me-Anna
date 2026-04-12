param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$UserHome = $env:USERPROFILE,
  [string]$PolicyPath = "",
  [string]$BundlePath = "",
  [string]$BootstrapManifestOverride = "",
  [switch]$DryRun,
  [switch]$AllowTestStub,
  [switch]$RetainTemp,
  [switch]$Cleanup = $true,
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
$resolvedBootstrapManifestOverride = if (-not [string]::IsNullOrWhiteSpace($BootstrapManifestOverride) -and (Test-Path -LiteralPath $BootstrapManifestOverride)) {
  (Resolve-Path -LiteralPath $BootstrapManifestOverride).Path
} else {
  ""
}
$policy = Get-Content -LiteralPath $resolvedPolicyPath -Raw -Encoding UTF8 | ConvertFrom-Json
$cryptoScript = Join-Path $resolvedWorkspace "brain\tools\me_anna_exact_recovery_crypto.py"
$secretScript = Join-Path $resolvedWorkspace "brain\tools\me_anna_exact_recovery_secret.ps1"
$controllerScript = Join-Path $resolvedWorkspace "brain\tools\me_anna_ctl.py"
$bootstrapRepairScript = Join-Path $resolvedWorkspace "brain\tools\bootstrap_fastlane_host_from_manifest.ps1"
$bootstrapFromRepoScript = Join-Path $resolvedWorkspace "brain\tools\bootstrap_me_anna_from_repo.ps1"
$samenessGateScript = Join-Path $resolvedWorkspace "brain\tools\restore_sameness_gate.ps1"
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

function Remove-StaleExactRecoveryTempRoots {
  param([int]$OlderThanHours = 12)
  $tempPath = [System.IO.Path]::GetTempPath()
  $cutoff = (Get-Date).AddHours(-1 * [Math]::Max(1, $OlderThanHours))
  foreach ($prefix in @("me-anna-exact-recovery-", "me-anna-exact-recovery-restore-")) {
    foreach ($item in @(Get-ChildItem -LiteralPath $tempPath -Directory -Filter ("{0}*" -f $prefix) -ErrorAction SilentlyContinue)) {
      try {
        if ($item.LastWriteTime -lt $cutoff) {
          Remove-Item -LiteralPath $item.FullName -Recurse -Force -ErrorAction SilentlyContinue
        }
      }
      catch {
      }
    }
  }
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
  if ([string]::IsNullOrWhiteSpace($joined)) {
    return $null
  }
  return ($joined | ConvertFrom-Json)
}

function Invoke-JsonPython {
  param(
    [string]$ScriptPath,
    [string[]]$Arguments,
    [hashtable]$ExtraEnv = @{}
  )
  $previous = @{}
  foreach ($key in $ExtraEnv.Keys) {
    $previous[$key] = [Environment]::GetEnvironmentVariable([string]$key, "Process")
    [Environment]::SetEnvironmentVariable([string]$key, [string]$ExtraEnv[$key], "Process")
  }
  try {
    $raw = & python $ScriptPath @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) {
      throw ($raw | Out-String)
    }
    $joined = ($raw | Out-String).Trim()
    if ([string]::IsNullOrWhiteSpace($joined)) { return $null }
    return ($joined | ConvertFrom-Json)
  }
  finally {
    foreach ($key in $ExtraEnv.Keys) {
      [Environment]::SetEnvironmentVariable([string]$key, $previous[[string]$key], "Process")
    }
  }
}

function Invoke-JsonPythonWithInput {
  param(
    [string]$ScriptPath,
    [string[]]$Arguments,
    $InputObject,
    [string]$UserHomeRoot = "",
    [hashtable]$ExtraEnv = @{}
  )

  $previous = @{}
  $originalUserProfile = $env:USERPROFILE
  $originalHome = $env:HOME
  foreach ($key in $ExtraEnv.Keys) {
    $previous[$key] = [Environment]::GetEnvironmentVariable([string]$key, "Process")
    [Environment]::SetEnvironmentVariable([string]$key, [string]$ExtraEnv[$key], "Process")
  }
  if (-not [string]::IsNullOrWhiteSpace($UserHomeRoot)) {
    $env:USERPROFILE = $UserHomeRoot
    $env:HOME = $UserHomeRoot
  }
  try {
    $jsonInput = $InputObject | ConvertTo-Json -Depth 12 -Compress
    $raw = $jsonInput | & python $ScriptPath @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) {
      throw ($raw | Out-String)
    }
    $joined = ($raw | Out-String).Trim()
    if ([string]::IsNullOrWhiteSpace($joined)) { return $null }
    return ($joined | ConvertFrom-Json)
  }
  finally {
    $env:USERPROFILE = $originalUserProfile
    $env:HOME = $originalHome
    foreach ($key in $ExtraEnv.Keys) {
      [Environment]::SetEnvironmentVariable([string]$key, $previous[[string]$key], "Process")
    }
  }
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

function Get-PlaintextPassphrase {
  $status = Invoke-JsonPowerShell -ScriptPath $secretScript -Arguments @("-Workspace", $resolvedWorkspace, "-Action", "status")
  if ([bool]$status.available) {
    $secret = Invoke-JsonPowerShell -ScriptPath $secretScript -Arguments @("-Workspace", $resolvedWorkspace, "-Action", "get", "-Reveal")
    return [string]$secret.passphrase
  }
  $secure = Read-Host -Prompt "Enter exact recovery passphrase" -AsSecureString
  $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
  try {
    return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
  }
  finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
  }
}

function Write-ReportIfRequested {
  param([string]$Path, [string]$JsonText)
  if ([string]::IsNullOrWhiteSpace($Path)) { return }
  Ensure-ParentDirectory -Path $Path
  Set-Content -LiteralPath $Path -Value $JsonText -Encoding UTF8
}

function Invoke-PostRestoreBackvoiceDrill {
  param(
    [string]$WorkspaceRoot,
    [string]$UserHomeRoot
  )

  $payload = [ordered]@{
    prompt = "Post-restore backvoice drill: in one bounded sentence, confirm that the backvoice lane is available after restore and preserving continuity."
    provider = "auto"
    force = $true
    sessionKey = "__exact_recovery_backvoice_drill__"
    turnId = "exact-recovery-backvoice-drill-" + ([guid]::NewGuid().ToString("N"))
  }
  $result = Invoke-JsonPythonWithInput -ScriptPath $controllerScript -Arguments @("--workspace", $WorkspaceRoot, "consult-backvoice") -InputObject $payload -UserHomeRoot $UserHomeRoot
  $status = [string](Get-ObjectValue -Object $result -PropertyName "status")
  $schemaValid = [bool](Get-ObjectValue -Object $result -PropertyName "schemaValid" -Default $false)
  $passed = ($status -eq "PASS") -and $schemaValid
  return [ordered]@{
    status = if ($passed) { "PASS" } else { if ([string]::IsNullOrWhiteSpace($status)) { "FAIL" } else { $status } }
    passed = $passed
    reason = [string](Get-ObjectValue -Object $result -PropertyName "reason")
    provider = [string](Get-ObjectValue -Object $result -PropertyName "provider")
    winner = [string](Get-ObjectValue -Object $result -PropertyName "winner")
    schemaValid = $schemaValid
    latencyMs = [int](Get-ObjectValue -Object $result -PropertyName "latencyMs" -Default 0)
    evidencePaths = @((Get-ObjectValue -Object $result -PropertyName "evidencePaths" -Default @()))
    raw = $result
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
$passphrase = Get-PlaintextPassphrase
if ([string]::IsNullOrWhiteSpace($passphrase)) {
  throw "Exact recovery passphrase is empty."
}
Remove-StaleExactRecoveryTempRoots
$tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("me-anna-exact-recovery-restore-{0}" -f ([guid]::NewGuid().ToString("N")))
$cipherZip = Join-Path $tempRoot "bundle.zip.age"
$plainZip = Join-Path $tempRoot "bundle.zip"
$extractRoot = Join-Path $tempRoot "bundle"
$fullSaveInputRoot = Join-Path $extractRoot "private-state\full-save"
$bundleBootstrapManifest = Join-Path $extractRoot "bootstrap\me_anna_host_bootstrap_manifest.json"
$nowIso = Get-NowIso
$backvoiceDrill = $null

try {
  New-Item -ItemType Directory -Path $tempRoot -Force | Out-Null
  Copy-Item -LiteralPath $resolvedBundlePath -Destination $cipherZip -Force
  $envMap = @{
    "ME_ANNA_EXACT_RECOVERY_PASSPHRASE" = $passphrase
  }
  if ($AllowTestStub.IsPresent) {
    $envMap["ME_ANNA_EXACT_RECOVERY_CRYPTO_STUB"] = "1"
  }
  $cryptoResult = Invoke-JsonPython -ScriptPath $cryptoScript -Arguments @("decrypt", "--input", $cipherZip, "--output", $plainZip, "--passphrase-env", "ME_ANNA_EXACT_RECOVERY_PASSPHRASE", "--allow-test-stub") -ExtraEnv $envMap
  Expand-Archive -LiteralPath $plainZip -DestinationPath $extractRoot -Force
  if (-not (Test-Path -LiteralPath $fullSaveInputRoot)) {
    throw "Recovered bundle is missing private-state/full-save."
  }
  if (-not [string]::IsNullOrWhiteSpace($resolvedBootstrapManifestOverride)) {
    $bundleBootstrapManifest = $resolvedBootstrapManifestOverride
  }
  elseif (-not (Test-Path -LiteralPath $bundleBootstrapManifest)) {
    $bundleBootstrapManifest = Join-Path $resolvedWorkspace "brain\config\me_anna_host_bootstrap_manifest.json"
  }

  $bootstrapArgs = @(
    "-Workspace", $resolvedWorkspace,
    "-UserHome", $resolvedUserHome,
    "-ManifestPath", $bundleBootstrapManifest
  )
  if (-not $DryRun.IsPresent) {
    $bootstrapArgs += @("-Apply", "-RepairTasks", "-InstallMissing")
  }
  $bootstrapResult = Invoke-JsonPowerShell -ScriptPath $bootstrapRepairScript -Arguments $bootstrapArgs

  $restoreResult = $null
  $samenessResult = $null
  $backvoiceDrill = $null
  if (-not $DryRun.IsPresent) {
    $restoreResult = Invoke-JsonPowerShell -ScriptPath $bootstrapFromRepoScript -Arguments @(
      "-Workspace", $resolvedWorkspace,
      "-UserHome", $resolvedUserHome,
      "-InputRoot", $fullSaveInputRoot,
      "-Apply"
    )
    $samenessResult = Invoke-JsonPowerShell -ScriptPath $samenessGateScript -Arguments @(
      "-Workspace", $resolvedWorkspace,
      "-UserHome", $resolvedUserHome,
      "-OutputRoot", $fullSaveInputRoot
    )
    $backvoiceDrill = Invoke-PostRestoreBackvoiceDrill -WorkspaceRoot $resolvedWorkspace -UserHomeRoot $resolvedUserHome
    if (-not [bool]$backvoiceDrill.passed) {
      throw ("Post-restore backvoice consult drill failed: {0}" -f ([string]$backvoiceDrill.reason))
    }
    $state = Normalize-State (Read-JsonFile -Path $exactStatePath)
    $state.lastRestoreTestStatus = "PASS"
    $state.lastRestoreTestAt = $nowIso
    $state.lastSamenessGateStatus = [string]$samenessResult.status
    $state.lastSamenessGateCheckedAt = $nowIso
    $state.lastAppliedRestoreAt = $nowIso
    $state.lastAppliedBundlePath = $resolvedBundlePath
    $state.lastBackvoiceDrillStatus = [string]$backvoiceDrill.status
    $state.lastBackvoiceDrillAt = $nowIso
    $state.lastBackvoiceDrillReason = [string]$backvoiceDrill.reason
    $state.lastBackvoiceDrillProvider = [string]$backvoiceDrill.provider
    $state.lastBackvoiceDrillLatencyMs = [int]$backvoiceDrill.latencyMs
    $state.summary = "Exact recovery bundle restored successfully and sameness gate completed."
    $state.lastUpdatedAt = $nowIso
    Write-JsonFile -Path $exactStatePath -Object $state
    Append-Jsonl -Path $exactEventsPath -Object @{
      eventType = "restore_applied"
      createdAt = $nowIso
      bundlePath = $resolvedBundlePath
      samenessGateStatus = [string]$samenessResult.status
      backvoiceDrillStatus = [string]$backvoiceDrill.status
      restoreCompatibilityVersion = [int]$publicManifest.restoreCompatibilityVersion
    }
  }
  $json = ([ordered]@{
    status = "PASS"
    reason = if ($DryRun.IsPresent) { "Exact recovery bundle decrypted and validated successfully." } else { "Exact recovery bundle restored successfully." }
    dryRun = [bool]$DryRun
    bundlePath = $resolvedBundlePath
    tempRoot = $tempRoot
    extractedBundleRoot = $extractRoot
    fullSaveInputRoot = $fullSaveInputRoot
    bundleManifest = $publicManifest
    crypto = $cryptoResult
    bootstrap = $bootstrapResult
    restore = $restoreResult
    samenessGate = $samenessResult
    postRestoreBackvoiceDrill = $backvoiceDrill
    evidencePaths = @($publicManifestPath, $resolvedBundlePath)
  } | ConvertTo-Json -Depth 16)
  Write-ReportIfRequested -Path $ReportPath -JsonText $json
  $json
}
catch {
  $state = Normalize-State (Read-JsonFile -Path $exactStatePath)
  $state.lastRestoreTestStatus = "FAIL"
  $state.lastRestoreTestAt = $nowIso
  if ($null -ne $backvoiceDrill) {
    $state.lastBackvoiceDrillStatus = [string]$backvoiceDrill.status
    $state.lastBackvoiceDrillAt = $nowIso
    $state.lastBackvoiceDrillReason = [string]$backvoiceDrill.reason
    $state.lastBackvoiceDrillProvider = [string]$backvoiceDrill.provider
    $state.lastBackvoiceDrillLatencyMs = [int]$backvoiceDrill.latencyMs
  }
  $state.summary = "Exact recovery bundle restore failed."
  $state.lastUpdatedAt = $nowIso
  Write-JsonFile -Path $exactStatePath -Object $state
  Append-Jsonl -Path $exactEventsPath -Object @{
    eventType = "restore_failed"
    createdAt = $nowIso
    bundlePath = $BundlePath
    reason = $_.Exception.Message
  }
  $json = ([ordered]@{
    status = "FAIL"
    reason = $_.Exception.Message
    dryRun = [bool]$DryRun
    bundlePath = $BundlePath
    exactRecoveryState = $state
    evidencePaths = @($exactStatePath)
  } | ConvertTo-Json -Depth 12)
  Write-ReportIfRequested -Path $ReportPath -JsonText $json
  $json
  exit 1
}
finally {
  if ($Cleanup.IsPresent -and -not $RetainTemp.IsPresent -and (Test-Path -LiteralPath $tempRoot)) {
    Remove-Item -LiteralPath $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
  }
}
