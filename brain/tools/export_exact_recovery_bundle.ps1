param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$UserHome = $env:USERPROFILE,
  [string]$PolicyPath = "",
  [switch]$SkipCanonicalExport,
  [switch]$Force,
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
$exportScript = Join-Path $resolvedWorkspace "brain\tools\export_private_state.ps1"
$cryptoScript = Join-Path $resolvedWorkspace "brain\tools\me_anna_exact_recovery_crypto.py"
$secretScript = Join-Path $resolvedWorkspace "brain\tools\me_anna_exact_recovery_secret.ps1"
$bootstrapManifestPath = Join-Path $resolvedWorkspace "brain\config\me_anna_host_bootstrap_manifest.json"
$taskTemplatesDir = Join-Path $resolvedWorkspace "brain\config\windows_task_templates"
$bundleInstallerPsTemplate = Join-Path $resolvedWorkspace "brain\tools\install_me_anna_from_bundle.ps1"
$bundleInstallerCmdTemplate = Join-Path $resolvedWorkspace "brain\tools\install_me_anna_from_bundle.cmd"
$exactStatePath = Join-Path $resolvedWorkspace "brain\_state\lifecycle\exact-recovery-state.json"
$exactEventsPath = Join-Path $resolvedWorkspace "brain\_state\lifecycle\exact-recovery-events.jsonl"
$fullSaveRoot = Join-Path $resolvedWorkspace "private-state\full-save"
$fullSaveManifestPath = Join-Path $fullSaveRoot "manifest.json"
$policy = Get-Content -LiteralPath $resolvedPolicyPath -Raw -Encoding UTF8 | ConvertFrom-Json

function Ensure-ParentDirectory {
  param([string]$Path)
  $parent = Split-Path -Parent $Path
  if (-not [string]::IsNullOrWhiteSpace($parent) -and -not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
  }
}

function Read-JsonFile {
  param([string]$Path)
  if (-not (Test-Path -LiteralPath $Path)) {
    return $null
  }
  return (Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json)
}

function Write-JsonFile {
  param([string]$Path, $Object)
  Ensure-ParentDirectory -Path $Path
  $Object | ConvertTo-Json -Depth 12 | Set-Content -LiteralPath $Path -Encoding UTF8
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

function Append-Jsonl {
  param([string]$Path, $Object)
  Ensure-ParentDirectory -Path $Path
  Add-Content -LiteralPath $Path -Value (($Object | ConvertTo-Json -Depth 12 -Compress)) -Encoding UTF8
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
    if ([string]::IsNullOrWhiteSpace($joined)) {
      return $null
    }
    return ($joined | ConvertFrom-Json)
  }
  finally {
    foreach ($key in $ExtraEnv.Keys) {
      [Environment]::SetEnvironmentVariable([string]$key, $previous[[string]$key], "Process")
    }
  }
}

function Get-FileSha256 {
  param([string]$Path)
  return [string](Get-FileHash -Algorithm SHA256 -LiteralPath $Path).Hash
}

function Get-NowIso {
  return [DateTimeOffset]::UtcNow.ToString("o")
}

function Get-GitText {
  param([string[]]$GitArgs)
  $gitCmd = (Get-Command git.exe -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  if ([string]::IsNullOrWhiteSpace($gitCmd)) {
    $gitCmd = (Get-Command git -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  }
  if ([string]::IsNullOrWhiteSpace($gitCmd)) {
    return ""
  }
  $raw = & $gitCmd -C $resolvedWorkspace @GitArgs 2>$null
  if ($LASTEXITCODE -ne 0) {
    return ""
  }
  return ($raw | Out-String).Trim()
}

function Convert-ToPortableRemoteUrl {
  param([string]$RemoteUrl)

  $text = [string]$RemoteUrl
  if ([string]::IsNullOrWhiteSpace($text)) {
    return ""
  }
  if ($text -match '^(?:ssh://)?git@([^/:]+)[:/]([^/].+)$') {
    $remoteHost = [string]$matches[1]
    $repoPath = ([string]$matches[2]).TrimStart("/")
    return ("https://{0}/{1}" -f $remoteHost, $repoPath)
  }
  return $text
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
    sourceBranch = [string](Get-ObjectValue -Object $payload -PropertyName "sourceBranch")
    sourceCommit = [string](Get-ObjectValue -Object $payload -PropertyName "sourceCommit")
    cryptoProvider = [string](Get-ObjectValue -Object $payload -PropertyName "cryptoProvider")
    summary = [string](Get-ObjectValue -Object $payload -PropertyName "summary")
    statePath = $base.statePath
    lastUpdatedAt = [string](Get-ObjectValue -Object $payload -PropertyName "lastUpdatedAt")
  }
}

function Copy-Tree {
  param([string]$Source, [string]$Destination)
  if (-not (Test-Path -LiteralPath $Source)) {
    return
  }
  Ensure-ParentDirectory -Path $Destination
  Copy-Item -LiteralPath $Source -Destination $Destination -Recurse -Force
}

function Publish-PortableLauncherFiles {
  param(
    [string]$OffsiteRootPath,
    [string]$LatestDirPath,
    [string]$HistoryDirPath
  )

  foreach ($targetDir in @($OffsiteRootPath, $LatestDirPath, $HistoryDirPath)) {
    if ([string]::IsNullOrWhiteSpace($targetDir)) { continue }
    Ensure-ParentDirectory -Path (Join-Path $targetDir "install_me_anna_from_bundle.ps1")
    if (Test-Path -LiteralPath $bundleInstallerPsTemplate) {
      Copy-Item -LiteralPath $bundleInstallerPsTemplate -Destination (Join-Path $targetDir "install_me_anna_from_bundle.ps1") -Force
    }
    if (Test-Path -LiteralPath $bundleInstallerCmdTemplate) {
      Copy-Item -LiteralPath $bundleInstallerCmdTemplate -Destination (Join-Path $targetDir "install_me_anna_from_bundle.cmd") -Force
    }
  }
}

function Write-ReportIfRequested {
  param([string]$Path, [string]$JsonText)
  if ([string]::IsNullOrWhiteSpace($Path)) { return }
  Ensure-ParentDirectory -Path $Path
  Set-Content -LiteralPath $Path -Value $JsonText -Encoding UTF8
}

if (-not $SkipCanonicalExport.IsPresent) {
  if (-not (Test-Path -LiteralPath $exportScript)) {
    throw "Canonical export script missing: $exportScript"
  }
  $null = Invoke-JsonPowerShell -ScriptPath $exportScript -Arguments @("-Workspace", $resolvedWorkspace, "-UserHome", $resolvedUserHome, "-OutputRoot", $fullSaveRoot)
}

if (-not (Test-Path -LiteralPath $fullSaveManifestPath)) {
  throw "Canonical full-save manifest missing: $fullSaveManifestPath"
}
if (-not (Test-Path -LiteralPath $bootstrapManifestPath)) {
  throw "Host bootstrap manifest missing: $bootstrapManifestPath"
}
if (-not (Test-Path -LiteralPath $taskTemplatesDir)) {
  throw "Task template directory missing: $taskTemplatesDir"
}

$fullSaveManifest = Get-Content -LiteralPath $fullSaveManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
$fullSaveManifestSha256 = Get-FileSha256 -Path $fullSaveManifestPath
$bootstrapManifestSha256 = Get-FileSha256 -Path $bootstrapManifestPath
$offsiteRoot = [string]$policy.offsiteRoot
if ([string]::IsNullOrWhiteSpace($offsiteRoot)) {
  throw "Exact recovery offsiteRoot is empty in policy."
}
$latestDir = Join-Path $offsiteRoot ([string]$policy.latestDirName)
$historyDir = Join-Path $offsiteRoot ([string]$policy.historyDirName)
$bundleBaseName = [string]$policy.bundleBaseName
$bundleFileName = "{0}.age" -f $bundleBaseName
$bundleManifestName = [string]$policy.bundleManifestName
$historyRetention = [int]($policy.historyRetentionCount)
$maxAgeHours = [int]($policy.maxBundleAgeHours)
$rotateOnManifestChange = [bool]$policy.rotateOnManifestChange
$rotateOnAgeExpiry = [bool]$policy.rotateOnAgeExpiry
$existingState = Normalize-State (Read-JsonFile -Path $exactStatePath)
$latestManifestPath = Join-Path $latestDir $bundleManifestName
$latestPublicManifest = Read-JsonFile -Path $latestManifestPath
$nowIso = Get-NowIso
$sourceRemoteUrlRaw = Get-GitText -GitArgs @("remote", "get-url", "origin")
$sourceRemoteUrlFallbackRaw = Get-GitText -GitArgs @("config", "--get", "remote.origin.url")
$sourceBranch = Get-GitText -GitArgs @("rev-parse", "--abbrev-ref", "HEAD")
$sourceCommit = Get-GitText -GitArgs @("rev-parse", "HEAD")
if ([string]::IsNullOrWhiteSpace($sourceRemoteUrlRaw)) {
  $sourceRemoteUrlRaw = $sourceRemoteUrlFallbackRaw
}
if ([string]::IsNullOrWhiteSpace($sourceRemoteUrlRaw) -and $latestPublicManifest) {
  $sourceRemoteUrlRaw = [string]$latestPublicManifest.sourceRemoteUrlOriginal
}
if ([string]::IsNullOrWhiteSpace($sourceRemoteUrlRaw) -and $latestPublicManifest) {
  $sourceRemoteUrlRaw = [string]$latestPublicManifest.sourceRemoteUrl
}
if ([string]::IsNullOrWhiteSpace($sourceRemoteUrlRaw)) {
  $sourceRemoteUrlRaw = ""
}
$sourceRemoteUrl = Convert-ToPortableRemoteUrl -RemoteUrl $sourceRemoteUrlRaw
if ([string]::IsNullOrWhiteSpace($sourceBranch) -and $fullSaveManifest.PSObject.Properties.Name -contains "sourceRepo" -and $fullSaveManifest.sourceRepo) {
  $sourceBranch = [string]$fullSaveManifest.sourceRepo.branch
}
if ([string]::IsNullOrWhiteSpace($sourceCommit) -and $fullSaveManifest.PSObject.Properties.Name -contains "sourceRepo" -and $fullSaveManifest.sourceRepo) {
  $sourceCommit = [string]$fullSaveManifest.sourceRepo.head
}
$shouldRotate = $Force.IsPresent

if (-not $shouldRotate) {
  if ($rotateOnManifestChange -and [string]$existingState.latestFullSaveManifestSha256 -ne $fullSaveManifestSha256) {
    $shouldRotate = $true
  }
  if (-not $shouldRotate -and $rotateOnAgeExpiry -and -not [string]::IsNullOrWhiteSpace([string]$existingState.latestBundleTimestamp)) {
    try {
      $latestDt = [DateTimeOffset]::Parse([string]$existingState.latestBundleTimestamp)
      if (([DateTimeOffset]::UtcNow - $latestDt).TotalHours -ge $maxAgeHours) {
        $shouldRotate = $true
      }
    }
    catch {
      $shouldRotate = $true
    }
  }
  if (-not $shouldRotate -and -not (Test-Path -LiteralPath (Join-Path $latestDir $bundleFileName))) {
    $shouldRotate = $true
  }
}

$secretStatus = Invoke-JsonPowerShell -ScriptPath $secretScript -Arguments @("-Workspace", $resolvedWorkspace, "-Action", "status")
$passphraseAvailable = [bool]$secretStatus.available
if (-not $passphraseAvailable) {
  $state = Normalize-State @{
    available = [bool]$existingState.available
    offsiteRoot = $offsiteRoot
    latestBundleTimestamp = [string]$existingState.latestBundleTimestamp
    latestBundlePath = [string]$existingState.latestBundlePath
    latestBundleManifestPath = [string]$existingState.latestBundleManifestPath
    latestBundleSha256 = [string]$existingState.latestBundleSha256
    latestBundleBytes = [int64]$existingState.latestBundleBytes
    latestFullSaveManifestSha256 = [string]$existingState.latestFullSaveManifestSha256
    lastSuccessfulExportStatus = "FAIL"
    lastSuccessfulExportAt = [string]$existingState.lastSuccessfulExportAt
    lastRestoreTestStatus = [string]$existingState.lastRestoreTestStatus
    lastRestoreTestAt = [string]$existingState.lastRestoreTestAt
    lastSamenessGateStatus = [string]$existingState.lastSamenessGateStatus
    lastSamenessGateCheckedAt = [string]$existingState.lastSamenessGateCheckedAt
    sourceBranch = $sourceBranch
    sourceCommit = $sourceCommit
    cryptoProvider = "age_passphrase"
    summary = "Exact recovery bundle export is blocked because the DPAPI passphrase is not stored locally."
    lastUpdatedAt = $nowIso
  }
  Write-JsonFile -Path $exactStatePath -Object $state
  Append-Jsonl -Path $exactEventsPath -Object @{
    eventType = "export_blocked_missing_passphrase"
    createdAt = $nowIso
    offsiteRoot = $offsiteRoot
    summary = $state.summary
  }
  $json = ([ordered]@{
    status = "FAIL"
    reason = $state.summary
    exactRecoveryState = $state
    passphraseAvailable = $false
    evidencePaths = @($exactStatePath)
  } | ConvertTo-Json -Depth 12)
  Write-ReportIfRequested -Path $ReportPath -JsonText $json
  $json
  exit 1
}

if (-not $shouldRotate) {
  $state = Normalize-State @{
    available = [bool]$existingState.available
    offsiteRoot = $offsiteRoot
    latestBundleTimestamp = [string]$existingState.latestBundleTimestamp
    latestBundlePath = [string]$existingState.latestBundlePath
    latestBundleManifestPath = [string]$existingState.latestBundleManifestPath
    latestBundleSha256 = [string]$existingState.latestBundleSha256
    latestBundleBytes = [int64]$existingState.latestBundleBytes
    latestFullSaveManifestSha256 = $fullSaveManifestSha256
    lastSuccessfulExportStatus = "SKIP"
    lastSuccessfulExportAt = [string]$existingState.lastSuccessfulExportAt
    lastRestoreTestStatus = [string]$existingState.lastRestoreTestStatus
    lastRestoreTestAt = [string]$existingState.lastRestoreTestAt
    lastSamenessGateStatus = [string]$existingState.lastSamenessGateStatus
    lastSamenessGateCheckedAt = [string]$existingState.lastSamenessGateCheckedAt
    sourceBranch = $sourceBranch
    sourceCommit = $sourceCommit
    cryptoProvider = "age_passphrase"
    summary = "Exact recovery bundle is current; no rotation was needed."
    lastUpdatedAt = $nowIso
  }
  Write-JsonFile -Path $exactStatePath -Object $state
  Append-Jsonl -Path $exactEventsPath -Object @{
    eventType = "export_skipped_current"
    createdAt = $nowIso
    offsiteRoot = $offsiteRoot
    latestBundlePath = [string]$state.latestBundlePath
    latestFullSaveManifestSha256 = $fullSaveManifestSha256
  }
  $json = ([ordered]@{
    status = "SKIP"
    reason = $state.summary
    exactRecoveryState = $state
    latestBundleManifest = $latestPublicManifest
    evidencePaths = @($exactStatePath, $latestManifestPath)
  } | ConvertTo-Json -Depth 12)
  Write-ReportIfRequested -Path $ReportPath -JsonText $json
  $json
  exit 0
}

$secretGet = Invoke-JsonPowerShell -ScriptPath $secretScript -Arguments @("-Workspace", $resolvedWorkspace, "-Action", "get", "-Reveal")
$passphrase = [string]$secretGet.passphrase
if ([string]::IsNullOrWhiteSpace($passphrase)) {
  throw "DPAPI passphrase retrieval returned empty."
}

Remove-StaleExactRecoveryTempRoots
$tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("me-anna-exact-recovery-{0}" -f ([guid]::NewGuid().ToString("N")))
$bundleStage = Join-Path $tempRoot "bundle"
$plainArchive = Join-Path $tempRoot ("{0}.zip" -f $bundleBaseName)
$historyStamp = [DateTimeOffset]::UtcNow.ToString("yyyyMMdd-HHmmss")
$historyEntryDir = Join-Path $historyDir $historyStamp
$historyBundlePath = Join-Path $historyEntryDir $bundleFileName
$historyManifestPath = Join-Path $historyEntryDir $bundleManifestName
$latestBundlePath = Join-Path $latestDir $bundleFileName

try {
  New-Item -ItemType Directory -Path $bundleStage -Force | Out-Null
  Copy-Tree -Source $fullSaveRoot -Destination (Join-Path $bundleStage "private-state\full-save")
  Copy-Tree -Source $bootstrapManifestPath -Destination (Join-Path $bundleStage "bootstrap\me_anna_host_bootstrap_manifest.json")
  Copy-Tree -Source $taskTemplatesDir -Destination (Join-Path $bundleStage "bootstrap\windows_task_templates")
  if (Test-Path -LiteralPath $plainArchive) {
    Remove-Item -LiteralPath $plainArchive -Force
  }
  Compress-Archive -Path (Join-Path $bundleStage "*") -DestinationPath $plainArchive -Force

  Ensure-ParentDirectory -Path $historyBundlePath
  Ensure-ParentDirectory -Path $latestBundlePath
  $envMap = @{
    "ME_ANNA_EXACT_RECOVERY_PASSPHRASE" = $passphrase
  }
  if ($AllowTestStub.IsPresent) {
    $envMap["ME_ANNA_EXACT_RECOVERY_CRYPTO_STUB"] = "1"
  }
  $cryptoResult = Invoke-JsonPython -ScriptPath $cryptoScript -Arguments @("encrypt", "--input", $plainArchive, "--output", $historyBundlePath, "--passphrase-env", "ME_ANNA_EXACT_RECOVERY_PASSPHRASE", "--allow-test-stub") -ExtraEnv $envMap
  Copy-Item -LiteralPath $historyBundlePath -Destination $latestBundlePath -Force
  $bundleSha256 = Get-FileSha256 -Path $historyBundlePath
  $bundleBytes = (Get-Item -LiteralPath $historyBundlePath).Length
  $publicManifest = [ordered]@{
    kind = "me_anna_exact_recovery_bundle_manifest_v1"
    createdAt = $nowIso
    encryptionMode = "age_passphrase"
    cryptoProvider = "pyrage"
    usedTestStub = [bool]$cryptoResult.usedTestStub
    sourceRemoteUrlOriginal = $sourceRemoteUrlRaw
    sourceRemoteUrl = $sourceRemoteUrl
    sourceBranch = $sourceBranch
    sourceCommit = $sourceCommit
    fullSaveManifestCreatedAt = [string]$fullSaveManifest.createdAt
    fullSaveManifestSha256 = $fullSaveManifestSha256
    restoreCompatibilityVersion = [int]$fullSaveManifest.restoreCompatibilityVersion
    bootstrapManifestSha256 = $bootstrapManifestSha256
    bundleSha256 = $bundleSha256
    bundleBytes = $bundleBytes
    bundleRelativePath = ("history\{0}\{1}" -f $historyStamp, $bundleFileName)
    latestBundleRelativePath = ("latest\{0}" -f $bundleFileName)
    includedPaths = @(
      "private-state/full-save",
      "bootstrap/me_anna_host_bootstrap_manifest.json",
      "bootstrap/windows_task_templates"
    )
  }
  Write-JsonFile -Path $historyManifestPath -Object $publicManifest
  Write-JsonFile -Path (Join-Path $latestDir $bundleManifestName) -Object $publicManifest
  Publish-PortableLauncherFiles -OffsiteRootPath $offsiteRoot -LatestDirPath $latestDir -HistoryDirPath $historyEntryDir

  $historyDirectories = @(Get-ChildItem -LiteralPath $historyDir -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending)
  if ($historyRetention -gt 0 -and @($historyDirectories).Count -gt $historyRetention) {
    foreach ($dir in $historyDirectories[$historyRetention..(@($historyDirectories).Count - 1)]) {
      Remove-Item -LiteralPath $dir.FullName -Recurse -Force -ErrorAction SilentlyContinue
    }
  }

  $state = Normalize-State @{
    available = $true
    offsiteRoot = $offsiteRoot
    latestBundleTimestamp = $nowIso
    latestBundlePath = $latestBundlePath
    latestBundleManifestPath = (Join-Path $latestDir $bundleManifestName)
    latestBundleSha256 = $bundleSha256
    latestBundleBytes = $bundleBytes
    latestFullSaveManifestSha256 = $fullSaveManifestSha256
    lastSuccessfulExportStatus = "PASS"
    lastSuccessfulExportAt = $nowIso
    lastRestoreTestStatus = [string]$existingState.lastRestoreTestStatus
    lastRestoreTestAt = [string]$existingState.lastRestoreTestAt
    lastSamenessGateStatus = [string]$existingState.lastSamenessGateStatus
    lastSamenessGateCheckedAt = [string]$existingState.lastSamenessGateCheckedAt
    sourceBranch = $sourceBranch
    sourceCommit = $sourceCommit
    cryptoProvider = "age_passphrase"
    summary = "Encrypted exact recovery bundle is current and stored off-machine."
    lastUpdatedAt = $nowIso
  }
  Write-JsonFile -Path $exactStatePath -Object $state
  Append-Jsonl -Path $exactEventsPath -Object @{
    eventType = "export_written"
    createdAt = $nowIso
    latestBundlePath = $latestBundlePath
    latestBundleManifestPath = (Join-Path $latestDir $bundleManifestName)
    latestBundleSha256 = $bundleSha256
    latestFullSaveManifestSha256 = $fullSaveManifestSha256
    sourceBranch = $sourceBranch
    sourceCommit = $sourceCommit
  }
  $json = ([ordered]@{
    status = "PASS"
    reason = $state.summary
    exactRecoveryState = $state
    bundleManifest = $publicManifest
    crypto = $cryptoResult
    evidencePaths = @($exactStatePath, $historyManifestPath, (Join-Path $latestDir $bundleManifestName))
  } | ConvertTo-Json -Depth 14)
  Write-ReportIfRequested -Path $ReportPath -JsonText $json
  $json
}
finally {
  if (Test-Path -LiteralPath $plainArchive) {
    Remove-Item -LiteralPath $plainArchive -Force -ErrorAction SilentlyContinue
  }
  if (Test-Path -LiteralPath $tempRoot) {
    Remove-Item -LiteralPath $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
  }
}
