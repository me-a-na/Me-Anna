param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$RegistryPath = "",
  [string]$ManifestPath = "",
  [string]$PatchId = "openclaw_windows_atomic_write_eperm_retry_v1",
  [string]$RuntimeRoot = "",
  [switch]$Apply,
  [switch]$Force
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false

function Resolve-OptionalPath {
  param([string]$PathValue)
  if ([string]::IsNullOrWhiteSpace($PathValue)) {
    return ""
  }
  try {
    return (Resolve-Path -LiteralPath $PathValue).Path
  }
  catch {
    return $PathValue
  }
}

function Read-JsonFile {
  param([string]$PathValue)
  if ([string]::IsNullOrWhiteSpace($PathValue) -or -not (Test-Path -LiteralPath $PathValue)) {
    return $null
  }
  try {
    return Get-Content -LiteralPath $PathValue -Raw -Encoding UTF8 | ConvertFrom-Json
  }
  catch {
    return $null
  }
}

function Get-StringProperty {
  param($Object, [string]$PropertyName)
  if ($null -eq $Object) {
    return ""
  }
  if ($Object.PSObject.Properties.Name -contains $PropertyName) {
    return [string]$Object.$PropertyName
  }
  return ""
}

function Get-ObjectProperty {
  param($Object, [string]$PropertyName)
  if ($null -eq $Object) {
    return $null
  }
  if ($Object.PSObject.Properties.Name -contains $PropertyName) {
    return $Object.$PropertyName
  }
  return $null
}

function Get-StringSha256 {
  param([string]$Text)
  $bytes = [System.Text.Encoding]::UTF8.GetBytes($Text)
  $sha = [System.Security.Cryptography.SHA256]::Create()
  try {
    return ([System.BitConverter]::ToString($sha.ComputeHash($bytes))).Replace("-", "")
  }
  finally {
    $sha.Dispose()
  }
}

function Get-WindowsRenameRetryBlock {
  param([string]$Newline)
  $lines = @(
    "const WINDOWS_RENAME_EPERM_BACKOFF_MS = [50, 100, 200, 400, 800];",
    "async function sleep(ms) {",
    "	return await new Promise((resolve) => setTimeout(resolve, ms));",
    "}",
    "function isWindowsRenameEperm(error) {",
    '	return process.platform === "win32" && error?.code === "EPERM";',
    "}",
    "async function renameAtomicWithWindowsRetry(tmp, filePath) {",
    "	let lastError;",
    "	for (let attempt = 0; attempt <= WINDOWS_RENAME_EPERM_BACKOFF_MS.length; attempt++) {",
    "		try {",
    "			await fs.rename(tmp, filePath);",
    "			return;",
    "		} catch (error) {",
    "			if (!isWindowsRenameEperm(error)) throw error;",
    "			lastError = error;",
    "			if (attempt === WINDOWS_RENAME_EPERM_BACKOFF_MS.length) break;",
    "			try {",
    "				await fs.access(tmp);",
    "			} catch (accessError) {",
    '				const missingTmp = new Error(`atomic write temp file disappeared before rename retry: ${tmp}`);',
    '				missingTmp.code = "EPERM_TMP_MISSING";',
    "				missingTmp.cause = accessError;",
    "				throw missingTmp;",
    "			}",
    "			await sleep(WINDOWS_RENAME_EPERM_BACKOFF_MS[attempt]);",
    "		}",
    "	}",
    "	throw lastError;",
    "}"
  )
  return ($lines -join $Newline)
}

function Get-PatchedModelsAuthAgentScopeContent {
  param(
    [string]$RawText,
    $PatchSpec
  )

  $signals = Get-ObjectProperty -Object $PatchSpec -PropertyName "repairSignals"
  $contextStart = Get-StringProperty -Object $signals -PropertyName "unpatchedContextStart"
  $contextNeedle = Get-StringProperty -Object $signals -PropertyName "unpatchedContextNeedle"
  if ([string]::IsNullOrWhiteSpace($contextStart) -or -not $RawText.Contains($contextStart)) {
    throw "models auth context start not found"
  }
  if ([string]::IsNullOrWhiteSpace($contextNeedle) -or -not $RawText.Contains($contextNeedle)) {
    throw "models auth context shape not found"
  }

  $newline = if ($RawText.Contains("`r`n")) { "`r`n" } else { "`n" }
  $oldFunction = @(
    "async function resolveModelsAuthContext() {",
    "	const config = await loadValidConfigOrThrow();",
    "	const defaultAgentId = resolveDefaultAgentId(config);",
    "	const agentDir = resolveAgentDir(config, defaultAgentId);",
    "	const workspaceDir = resolveAgentWorkspaceDir(config, defaultAgentId) ?? resolveDefaultAgentWorkspaceDir();",
    "	return {",
    "		config,",
    "		agentDir,",
    "		workspaceDir,",
    "		providers: resolvePluginProviders({",
    "			config,",
    "			workspaceDir,",
    "			bundledProviderAllowlistCompat: true,",
    "			bundledProviderVitestCompat: true",
    "		})",
    "	};",
    "}"
  ) -join $newline
  $newFunction = @(
    "function resolveRequestedModelsAuthAgentId(config, rawAgentId) {",
    "	const agentId = resolveKnownAgentId(config, rawAgentId);",
    "	return agentId ?? resolveDefaultAgentId(config);",
    "}",
    "function resolveModelsAuthAgentFlag(rawAgentId) {",
    "	const requested = rawAgentId?.trim();",
    "	if (requested) return requested;",
    "	const argv = Array.isArray(process.argv) ? process.argv : [];",
    "	for (let index = 0; index < argv.length; index++) {",
    "		if (argv[index] === ""--agent"" && typeof argv[index + 1] === ""string"" && argv[index + 1].trim()) return argv[index + 1].trim();",
    "	}",
    "	return """";",
    "}",
    "async function resolveModelsAuthContext(rawAgentId) {",
    "	const config = await loadValidConfigOrThrow();",
    "	const resolvedAgentId = resolveRequestedModelsAuthAgentId(config, resolveModelsAuthAgentFlag(rawAgentId));",
    "	const agentDir = resolveAgentDir(config, resolvedAgentId);",
    "	const workspaceDir = resolveAgentWorkspaceDir(config, resolvedAgentId) ?? resolveDefaultAgentWorkspaceDir();",
    "	return {",
    "		config,",
    "		agentId: resolvedAgentId,",
    "		agentDir,",
    "		workspaceDir,",
    "		providers: resolvePluginProviders({",
    "			config,",
    "			workspaceDir,",
    "			bundledProviderAllowlistCompat: true,",
    "			bundledProviderVitestCompat: true",
    "		})",
    "	};",
    "}"
  ) -join $newline

  if ($RawText.Contains($newFunction)) {
    return $RawText
  }
  if (-not $RawText.Contains($oldFunction)) {
    throw "unpatched models auth context block not found"
  }
  return $RawText.Replace($oldFunction, $newFunction)
}

function Get-PatchedHelperContent {
  param(
    [string]$RawText,
    $PatchSpec
  )

  $patchKind = Get-StringProperty -Object $PatchSpec -PropertyName "patchKind"
  if ($patchKind -eq "models_auth_login_agent_scope") {
    return Get-PatchedModelsAuthAgentScopeContent -RawText $RawText -PatchSpec $PatchSpec
  }

  $signals = Get-ObjectProperty -Object $PatchSpec -PropertyName "repairSignals"
  $anchor = Get-StringProperty -Object $signals -PropertyName "insertAnchor"
  $renameNeedle = Get-StringProperty -Object $signals -PropertyName "unpatchedRenameNeedle"
  $tempFileNeedle = Get-StringProperty -Object $signals -PropertyName "tempFileNeedle"
  if ([string]::IsNullOrWhiteSpace($anchor) -or -not $RawText.Contains($anchor)) {
    throw "insert anchor not found"
  }
  if ([string]::IsNullOrWhiteSpace($tempFileNeedle) -or -not $RawText.Contains($tempFileNeedle)) {
    throw "temp file write shape not found"
  }

  $newline = if ($RawText.Contains("`r`n")) { "`r`n" } else { "`n" }
  $helperMarker = "async function renameAtomicWithWindowsRetry(tmp, filePath) {"
  $updated = $RawText

  $renameCall = "await renameAtomicWithWindowsRetry(tmp, filePath);"
  if (-not $updated.Contains($renameCall)) {
    if ([string]::IsNullOrWhiteSpace($renameNeedle) -or -not $updated.Contains($renameNeedle)) {
      throw "rename needle not found"
    }
    $updated = $updated.Replace($renameNeedle, $renameCall)
  }

  if (-not $updated.Contains($helperMarker)) {
    $anchorToken = $anchor + $newline
    if (-not $updated.Contains($anchorToken)) {
      throw "insert anchor newline boundary not found"
    }
    $insertBlock = Get-WindowsRenameRetryBlock -Newline $newline
    $updated = [regex]::Replace(
      $updated,
      [regex]::Escape($anchorToken),
      [System.Text.RegularExpressions.MatchEvaluator]{
        param($Match)
        return $Match.Value + $insertBlock + $newline
      },
      1
    )
  }

  return $updated
}

function Resolve-RuntimeRootPath {
  param(
    [string]$RuntimeRootPath,
    [string]$ManifestPathValue,
    $PatchSpec
  )

  if (-not [string]::IsNullOrWhiteSpace($RuntimeRootPath)) {
    return $RuntimeRootPath
  }

  $manifest = Read-JsonFile -PathValue $ManifestPathValue
  $manifestRoot = Get-StringProperty -Object (Get-ObjectProperty -Object $manifest -PropertyName "currentGatewayRuntime") -PropertyName "runtimeRoot"
  if (-not [string]::IsNullOrWhiteSpace($manifestRoot)) {
    return $manifestRoot
  }

  if ((Get-StringProperty -Object $PatchSpec -PropertyName "targetInstallMode") -eq "global" -and -not [string]::IsNullOrWhiteSpace($env:APPDATA)) {
    return (Join-Path $env:APPDATA "npm\node_modules\openclaw")
  }
  return ""
}

function Get-RuntimePatchState {
  param(
    [string]$RuntimeRootPath,
    $PatchSpec,
    [bool]$AllowUnsupportedVersion
  )

  $supportedVersions = @((Get-ObjectProperty -Object $PatchSpec -PropertyName "supportedPackageVersions"))
  $targetRelativePath = Get-StringProperty -Object $PatchSpec -PropertyName "targetHelperRelativePath"
  $patchFingerprint = Get-StringProperty -Object $PatchSpec -PropertyName "patchFingerprint"
  $patchedSha256 = (Get-StringProperty -Object $PatchSpec -PropertyName "patchedSha256").ToUpperInvariant()
  $requiredMarkers = @((Get-ObjectProperty -Object $PatchSpec -PropertyName "requiredPatchedMarkers"))

  $runtimeRootResolved = Resolve-OptionalPath -PathValue $RuntimeRootPath
  $packageJsonPath = if ($runtimeRootResolved) { Join-Path $runtimeRootResolved "package.json" } else { "" }
  $targetPath = if ($runtimeRootResolved -and $targetRelativePath) { Join-Path $runtimeRootResolved $targetRelativePath } else { "" }

  $base = [ordered]@{
    status = "PASS"
    patchId = Get-StringProperty -Object $PatchSpec -PropertyName "patchId"
    patchFingerprint = $patchFingerprint
    runtimeRoot = $runtimeRootResolved
    packageJsonPath = $packageJsonPath
    targetPath = $targetPath
    supportedPackageVersions = $supportedVersions
    observedPackageVersion = ""
    actualSha256 = ""
    expectedPatchedSha256 = $patchedSha256
    state = "drifted"
    patched = $false
    needsApply = $false
    canApply = $false
    applied = $false
    changed = $false
    summary = ""
    detail = ""
  }

  if ([string]::IsNullOrWhiteSpace($runtimeRootResolved) -or -not (Test-Path -LiteralPath $runtimeRootResolved)) {
    $base.state = "missing_runtime"
    $base.summary = "OpenClaw runtime root is missing."
    return $base
  }
  if (-not (Test-Path -LiteralPath $packageJsonPath)) {
    $base.state = "missing_package"
    $base.summary = "OpenClaw package.json is missing."
    return $base
  }

  $packageJson = Read-JsonFile -PathValue $packageJsonPath
  $observedVersion = Get-StringProperty -Object $packageJson -PropertyName "version"
  $base.observedPackageVersion = $observedVersion
  $versionSupported = $false
  if (-not [string]::IsNullOrWhiteSpace($observedVersion)) {
    $versionSupported = @($supportedVersions | Where-Object { [string]$_ -eq $observedVersion }).Count -gt 0
  }
  if (-not (Test-Path -LiteralPath $targetPath)) {
    $base.state = if ($versionSupported) { "drifted" } else { "unknown_version" }
    $base.summary = "Target helper file is missing."
    $base.detail = "missing target helper path"
    return $base
  }

  $raw = Get-Content -LiteralPath $targetPath -Raw -Encoding UTF8
  $base.actualSha256 = (Get-FileHash -LiteralPath $targetPath -Algorithm SHA256).Hash.ToUpperInvariant()
  $patchedMarkersPresent = $true
  foreach ($marker in $requiredMarkers) {
    if ([string]::IsNullOrWhiteSpace([string]$marker)) {
      continue
    }
    if (-not $raw.Contains([string]$marker)) {
      $patchedMarkersPresent = $false
      break
    }
  }

  if ($versionSupported -and $base.actualSha256 -eq $patchedSha256 -and $patchedMarkersPresent) {
    $base.state = "patched"
    $base.patched = $true
    $base.summary = "Runtime patch is present."
    return $base
  }

  $candidate = ""
  $candidateSha256 = ""
  $candidateReady = $false
  $candidateError = ""
  try {
    $candidate = Get-PatchedHelperContent -RawText $raw -PatchSpec $PatchSpec
    $candidateSha256 = (Get-StringSha256 -Text $candidate).ToUpperInvariant()
    $candidateReady = ($candidate -ne $raw)
  }
  catch {
    $candidateError = $_.Exception.Message
  }

  if (-not $versionSupported) {
    $base.state = "unknown_version"
    $base.summary = "Observed runtime version is not in the supported patch registry."
    $base.detail = if ($candidateError) { $candidateError } else { "unsupported package version" }
    $base.canApply = [bool]($AllowUnsupportedVersion -and ($candidateReady -or ($candidate -and $candidateSha256 -eq $patchedSha256)))
    $base.needsApply = $base.canApply
    return $base
  }

  $base.state = "drifted"
  if ($patchedMarkersPresent -and -not $candidateReady) {
    $base.state = "patched"
    $base.patched = $true
    $base.summary = "Runtime patch is present."
    if ($base.actualSha256 -ne $patchedSha256) {
      $base.detail = "patched helper content converged but byte hash differs from the canonical fingerprint"
    }
    return $base
  }
  if ($candidateReady -or ($candidate -and $candidateSha256 -eq $patchedSha256)) {
    $base.needsApply = $true
    $base.canApply = $true
    $base.summary = "Runtime patch is missing or drifted and can be repaired."
    return $base
  }

  $base.summary = "Runtime helper shape drifted and cannot be patched safely."
  $base.detail = if ($candidateError) { $candidateError } else { "unsupported helper shape" }
  return $base
}

function Write-Utf8NoBom {
  param(
    [string]$PathValue,
    [string]$Content
  )
  $encoding = New-Object System.Text.UTF8Encoding($false)
  [System.IO.File]::WriteAllText($PathValue, $Content, $encoding)
}

$resolvedWorkspaceRoot = Resolve-OptionalPath -PathValue $WorkspaceRoot
if ([string]::IsNullOrWhiteSpace($RegistryPath)) {
  $RegistryPath = Join-Path $resolvedWorkspaceRoot "brain\config\openclaw_runtime_patch_registry.json"
}
if ([string]::IsNullOrWhiteSpace($ManifestPath)) {
  $ManifestPath = Join-Path $resolvedWorkspaceRoot "brain\config\me_anna_host_bootstrap_manifest.json"
}
$resolvedRegistryPath = Resolve-OptionalPath -PathValue $RegistryPath
$resolvedManifestPath = Resolve-OptionalPath -PathValue $ManifestPath
$registry = Read-JsonFile -PathValue $resolvedRegistryPath
if ($null -eq $registry) {
  throw "Runtime patch registry missing or invalid: $resolvedRegistryPath"
}
$patchSpec = @((Get-ObjectProperty -Object $registry -PropertyName "patches")) | Where-Object {
  (Get-StringProperty -Object $_ -PropertyName "patchId") -eq $PatchId
} | Select-Object -First 1
if ($null -eq $patchSpec) {
  throw "Unknown runtime patch id: $PatchId"
}
$resolvedRuntimeRoot = Resolve-RuntimeRootPath -RuntimeRootPath $RuntimeRoot -ManifestPathValue $resolvedManifestPath -PatchSpec $patchSpec
$inspection = Get-RuntimePatchState -RuntimeRootPath $resolvedRuntimeRoot -PatchSpec $patchSpec -AllowUnsupportedVersion $Force.IsPresent

if (-not $Apply) {
  ($inspection | ConvertTo-Json -Depth 8)
  exit 0
}

if ([bool]$inspection.patched) {
  $inspection.applied = $true
  $inspection.changed = $false
  $inspection.summary = "Runtime patch already present."
  ($inspection | ConvertTo-Json -Depth 8)
  exit 0
}

if (-not [bool]$inspection.canApply -or -not [bool]$inspection.needsApply) {
  $failure = [ordered]@{} + $inspection
  $failure.status = "FAIL"
  if ([string]::IsNullOrWhiteSpace([string]$failure.summary)) {
    $failure.summary = "Runtime patch cannot be applied safely."
  }
  ($failure | ConvertTo-Json -Depth 8)
  exit 1
}

$rawTarget = Get-Content -LiteralPath $inspection.targetPath -Raw -Encoding UTF8
$patchedText = Get-PatchedHelperContent -RawText $rawTarget -PatchSpec $patchSpec
Write-Utf8NoBom -PathValue $inspection.targetPath -Content $patchedText
$post = Get-RuntimePatchState -RuntimeRootPath $resolvedRuntimeRoot -PatchSpec $patchSpec -AllowUnsupportedVersion $Force.IsPresent
$post.applied = $true
$post.changed = $post.actualSha256 -ne $inspection.actualSha256
if (-not [bool]$post.patched) {
  $post.status = "FAIL"
  if ([string]::IsNullOrWhiteSpace([string]$post.summary)) {
    $post.summary = "Runtime patch apply did not converge to the expected patched state."
  }
  ($post | ConvertTo-Json -Depth 8)
  exit 1
}
$post.summary = if ([bool]$post.changed) { "Runtime patch applied successfully." } else { "Runtime patch already matched the expected state." }
($post | ConvertTo-Json -Depth 8)
exit 0
