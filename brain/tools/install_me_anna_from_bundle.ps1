param(
  [string]$BundleRoot = "",
  [string]$BundlePath = "",
  [string]$CloneRoot = "",
  [string]$RepoUrl = "",
  [string]$Branch = "",
  [string]$PythonCommand = "",
  [string]$Passphrase = "",
  [switch]$ReadPassphraseFromStdin,
  [switch]$DryRunOnly,
  [switch]$SkipPythonInstall,
  [switch]$SkipSeedLocalSecret,
  [switch]$ForceFreshClone,
  [string]$ReportPath = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false

function Ensure-ParentDirectory {
  param([string]$Path)
  $parent = Split-Path -Parent $Path
  if (-not [string]::IsNullOrWhiteSpace($parent) -and -not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
  }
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

function Normalize-Text {
  param($Value)
  if ($null -eq $Value) { return "" }
  return [string]$Value
}

function Convert-ToPortableRemoteUrl {
  param([string]$RemoteUrl)
  $text = Normalize-Text $RemoteUrl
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

function Resolve-BundlePath {
  param(
    [string]$Root,
    [string]$Requested
  )
  if (-not [string]::IsNullOrWhiteSpace($Requested)) {
    if (-not (Test-Path -LiteralPath $Requested)) {
      throw "Bundle path does not exist: $Requested"
    }
    return (Resolve-Path -LiteralPath $Requested).Path
  }
  $candidates = @(
    (Join-Path $Root "me-anna-exact-recovery.age"),
    (Join-Path $Root "latest\me-anna-exact-recovery.age")
  )
  foreach ($candidate in $candidates) {
    if (Test-Path -LiteralPath $candidate) {
      return (Resolve-Path -LiteralPath $candidate).Path
    }
  }
  throw "No exact recovery bundle found under $Root."
}

function Resolve-GitCommandPath {
  $candidates = @(
    (Get-Command git.exe -ErrorAction SilentlyContinue | Select-Object -First 1).Source,
    (Get-Command git -ErrorAction SilentlyContinue | Select-Object -First 1).Source,
    (Join-Path ${env:ProgramFiles} "Git\cmd\git.exe"),
    (Join-Path ${env:ProgramFiles(x86)} "Git\cmd\git.exe")
  ) | Where-Object { -not [string]::IsNullOrWhiteSpace($_) }

  foreach ($candidate in $candidates) {
    if (Test-Path -LiteralPath $candidate -PathType Leaf -ErrorAction SilentlyContinue) {
      return $candidate
    }
    if ($candidate -in @("git", "git.exe")) {
      return $candidate
    }
  }

  $winget = Get-Command winget -ErrorAction SilentlyContinue
  if ($null -eq $winget) {
    throw "Git is not installed and winget is unavailable to install it."
  }
  $raw = & winget install --id Git.Git --exact --accept-package-agreements --accept-source-agreements --disable-interactivity 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw ("Git install failed: {0}" -f (($raw | Out-String).Trim()))
  }
  foreach ($candidate in @(
    (Join-Path ${env:ProgramFiles} "Git\cmd\git.exe"),
    (Join-Path ${env:ProgramFiles(x86)} "Git\cmd\git.exe"),
    "git.exe",
    "git"
  )) {
    if ([string]::IsNullOrWhiteSpace($candidate)) { continue }
    if ($candidate -in @("git", "git.exe")) { return $candidate }
    if (Test-Path -LiteralPath $candidate -PathType Leaf -ErrorAction SilentlyContinue) {
      return $candidate
    }
  }
  throw "Git installation completed but git.exe is still not resolvable."
}

function Invoke-Git {
  param(
    [string]$GitCommand,
    [string[]]$Arguments,
    [string]$WorkingDirectory = ""
  )
  $raw = if ([string]::IsNullOrWhiteSpace($WorkingDirectory)) {
    & $GitCommand @Arguments 2>&1
  } else {
    & $GitCommand -C $WorkingDirectory @Arguments 2>&1
  }
  if ($LASTEXITCODE -ne 0) {
    throw (($raw | Out-String).Trim())
  }
  return (($raw | Out-String).Trim())
}

function Resolve-PassphraseText {
  if (-not [string]::IsNullOrWhiteSpace($Passphrase)) {
    return $Passphrase
  }
  if ($ReadPassphraseFromStdin.IsPresent) {
    return [string]::Join("", [Console]::In.ReadToEnd())
  }
  return ""
}

$scriptDir = if (-not [string]::IsNullOrWhiteSpace($PSCommandPath)) { Split-Path -Parent $PSCommandPath } else { (Get-Location).Path }
$resolvedBundleRoot = if ([string]::IsNullOrWhiteSpace($BundleRoot)) { $scriptDir } else { (Resolve-Path -LiteralPath $BundleRoot).Path }
$resolvedBundlePath = ""
$resolvedCloneRoot = ""
$effectiveRepoUrl = ""
$effectiveBranch = ""

try {
  $resolvedBundlePath = Resolve-BundlePath -Root $resolvedBundleRoot -Requested $BundlePath
  $publicManifestPath = Join-Path (Split-Path -Parent $resolvedBundlePath) "me-anna-exact-recovery.manifest.json"
  if (-not (Test-Path -LiteralPath $publicManifestPath)) {
    throw "Public bundle manifest missing next to the bundle: $publicManifestPath"
  }
  $publicManifest = Get-Content -LiteralPath $publicManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
  $effectiveRepoUrl = if (-not [string]::IsNullOrWhiteSpace($RepoUrl)) { $RepoUrl } else { Normalize-Text $publicManifest.sourceRemoteUrl }
  if ([string]::IsNullOrWhiteSpace($effectiveRepoUrl)) {
    $effectiveRepoUrl = Normalize-Text $publicManifest.sourceRemoteUrlOriginal
  }
  $effectiveRepoUrl = Convert-ToPortableRemoteUrl -RemoteUrl $effectiveRepoUrl
  $effectiveBranch = if (-not [string]::IsNullOrWhiteSpace($Branch)) { $Branch } else { Normalize-Text $publicManifest.sourceBranch }
  if ([string]::IsNullOrWhiteSpace($effectiveBranch)) {
    $effectiveBranch = "codex/me-anna-clean"
  }
  if ([string]::IsNullOrWhiteSpace($effectiveRepoUrl)) {
    throw "Bundle manifest does not record a sourceRemoteUrl and no -RepoUrl override was provided."
  }

  $gitCommand = Resolve-GitCommandPath
  $resolvedCloneRoot = if ([string]::IsNullOrWhiteSpace($CloneRoot)) {
    Join-Path $resolvedBundleRoot "workspace"
  } else {
    $CloneRoot
  }

  $cloneAction = ""
  if (Test-Path -LiteralPath $resolvedCloneRoot) {
    if ($ForceFreshClone.IsPresent) {
      Remove-Item -LiteralPath $resolvedCloneRoot -Recurse -Force
    }
  }

  if (-not (Test-Path -LiteralPath $resolvedCloneRoot)) {
    Ensure-ParentDirectory -Path (Join-Path $resolvedCloneRoot "placeholder.txt")
    $null = Invoke-Git -GitCommand $gitCommand -Arguments @("clone", "--branch", $effectiveBranch, $effectiveRepoUrl, $resolvedCloneRoot)
    $cloneAction = "cloned"
  }
  else {
    if (-not (Test-Path -LiteralPath (Join-Path $resolvedCloneRoot ".git"))) {
      throw "Clone root already exists but is not a git repository: $resolvedCloneRoot"
    }
    $null = Invoke-Git -GitCommand $gitCommand -Arguments @("fetch", "origin", $effectiveBranch) -WorkingDirectory $resolvedCloneRoot
    $null = Invoke-Git -GitCommand $gitCommand -Arguments @("checkout", $effectiveBranch) -WorkingDirectory $resolvedCloneRoot
    $null = Invoke-Git -GitCommand $gitCommand -Arguments @("pull", "--ff-only", "origin", $effectiveBranch) -WorkingDirectory $resolvedCloneRoot
    $cloneAction = "updated"
  }

  $installerScript = Join-Path $resolvedCloneRoot "brain\tools\install_exact_recovery_bundle.ps1"
  if (-not (Test-Path -LiteralPath $installerScript)) {
    throw "Cloned repo is missing the installer script: $installerScript"
  }

  $installerArgs = @(
    "-Workspace", $resolvedCloneRoot,
    "-BundlePath", $resolvedBundlePath
  )
  if (-not [string]::IsNullOrWhiteSpace($PythonCommand)) {
    $installerArgs += @("-PythonCommand", $PythonCommand)
  }
  $passphraseText = Resolve-PassphraseText
  if (-not [string]::IsNullOrWhiteSpace($passphraseText)) {
    $installerArgs += @("-Passphrase", $passphraseText)
  }
  if ($DryRunOnly.IsPresent) {
    $installerArgs += "-DryRunOnly"
  }
  if ($SkipPythonInstall.IsPresent) {
    $installerArgs += "-SkipPythonInstall"
  }
  if ($SkipSeedLocalSecret.IsPresent) {
    $installerArgs += "-SkipSeedLocalSecret"
  }
  $installerResult = Invoke-JsonPowerShell -ScriptPath $installerScript -Arguments $installerArgs

  $payload = [ordered]@{
    status = "PASS"
    reason = "Bundle launcher cloned or updated the repo and invoked the exact recovery installer."
    bundleRoot = $resolvedBundleRoot
    bundlePath = $resolvedBundlePath
    bundleManifestPath = $publicManifestPath
    repoUrl = $effectiveRepoUrl
    branch = $effectiveBranch
    cloneRoot = $resolvedCloneRoot
    gitCommand = $gitCommand
    cloneAction = $cloneAction
    installer = $installerResult
    evidencePaths = @($resolvedBundlePath, $publicManifestPath, $installerScript)
  }
  $json = $payload | ConvertTo-Json -Depth 20
  Write-ReportIfRequested -Path $ReportPath -JsonText $json
  $json
}
catch {
  $payload = [ordered]@{
    status = "FAIL"
    reason = $_.Exception.Message
    bundleRoot = $resolvedBundleRoot
    bundlePath = if ($resolvedBundlePath) { $resolvedBundlePath } else { "" }
    cloneRoot = if ($resolvedCloneRoot) { $resolvedCloneRoot } else { "" }
    repoUrl = if ($effectiveRepoUrl) { $effectiveRepoUrl } else { "" }
    branch = if ($effectiveBranch) { $effectiveBranch } else { "" }
  }
  $json = $payload | ConvertTo-Json -Depth 12
  Write-ReportIfRequested -Path $ReportPath -JsonText $json
  $json
  exit 1
}
