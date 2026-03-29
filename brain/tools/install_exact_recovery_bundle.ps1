param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$UserHome = $env:USERPROFILE,
  [string]$PolicyPath = "",
  [string]$BundlePath = "",
  [string]$PythonCommand = "",
  [string]$Passphrase = "",
  [switch]$ReadPassphraseFromStdin,
  [switch]$SkipSeedLocalSecret,
  [switch]$DryRunOnly,
  [switch]$SkipPythonInstall,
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
$secretScript = Join-Path $resolvedWorkspace "brain\tools\me_anna_exact_recovery_secret.ps1"
$restoreScript = Join-Path $resolvedWorkspace "brain\tools\restore_exact_recovery_bundle.ps1"
$controllerScript = Join-Path $resolvedWorkspace "brain\tools\me_anna_ctl.py"
$bodyLoopGuardianScript = Join-Path $resolvedWorkspace "brain\tools\body-loop-guardian.ps1"
$hostBootstrapManifestPath = Join-Path $resolvedWorkspace "brain\config\me_anna_host_bootstrap_manifest.json"
$latestBundleDefault = Join-Path (Join-Path ([string]$policy.offsiteRoot) ([string]$policy.latestDirName)) ("{0}.age" -f ([string]$policy.bundleBaseName))
$resolvedBundlePath = if ([string]::IsNullOrWhiteSpace($BundlePath)) {
  (Resolve-Path -LiteralPath $latestBundleDefault).Path
} else {
  (Resolve-Path -LiteralPath $BundlePath).Path
}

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

function Invoke-JsonPython {
  param(
    [string]$PythonExe,
    [string]$ScriptPath,
    [string[]]$Arguments,
    [string]$UserHomeRoot = ""
  )
  $originalUserProfile = $env:USERPROFILE
  $originalHome = $env:HOME
  $stdoutPath = Join-Path ([System.IO.Path]::GetTempPath()) ("me-anna-installer-python-{0}.stdout" -f ([guid]::NewGuid().ToString("N")))
  $stderrPath = Join-Path ([System.IO.Path]::GetTempPath()) ("me-anna-installer-python-{0}.stderr" -f ([guid]::NewGuid().ToString("N")))
  try {
    if (-not [string]::IsNullOrWhiteSpace($UserHomeRoot)) {
      $env:USERPROFILE = $UserHomeRoot
      $env:HOME = $UserHomeRoot
    }
    $process = Start-Process -FilePath $PythonExe -ArgumentList @($ScriptPath) + @($Arguments) -Wait -PassThru -NoNewWindow -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath
    $stdout = if (Test-Path -LiteralPath $stdoutPath) { [string](Get-Content -LiteralPath $stdoutPath -Raw) } else { "" }
    $stderr = if (Test-Path -LiteralPath $stderrPath) { [string](Get-Content -LiteralPath $stderrPath -Raw) } else { "" }
    if ($process.ExitCode -ne 0) {
      throw ("python failed for {0}`nSTDOUT:`n{1}`nSTDERR:`n{2}" -f $ScriptPath, $stdout.Trim(), $stderr.Trim())
    }
    $joined = ($stdout | Out-String).Trim()
    if ([string]::IsNullOrWhiteSpace($joined)) { return $null }
    return ($joined | ConvertFrom-Json)
  }
  finally {
    $env:USERPROFILE = $originalUserProfile
    $env:HOME = $originalHome
    Remove-Item -LiteralPath $stdoutPath,$stderrPath -Force -ErrorAction SilentlyContinue
  }
}

function Test-IsAdministrator {
  return ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Invoke-NativeCommand {
  param(
    [string]$FilePath,
    [string[]]$Arguments = @()
  )
  $raw = & $FilePath @Arguments 2>&1
  return [ordered]@{
    exitCode = [int]$LASTEXITCODE
    output = (($raw | Out-String).Trim())
  }
}

function Resolve-PythonCommandPath {
  param(
    [string]$Preferred,
    [switch]$InstallIfMissing
  )

  function Resolve-Candidate([string]$Candidate) {
    if ([string]::IsNullOrWhiteSpace($Candidate)) { return "" }
    try {
      $result = Invoke-NativeCommand -FilePath $Candidate -Arguments @("-c", "import sys; print(sys.executable)")
      if ($result.exitCode -eq 0 -and -not [string]::IsNullOrWhiteSpace($result.output)) {
        return ($result.output -split "`r?`n" | Select-Object -Last 1).Trim()
      }
    }
    catch {
    }
    return ""
  }

  function Resolve-PyLauncher {
    try {
      $result = Invoke-NativeCommand -FilePath "py" -Arguments @("-3", "-c", "import sys; print(sys.executable)")
      if ($result.exitCode -eq 0 -and -not [string]::IsNullOrWhiteSpace($result.output)) {
        return ($result.output -split "`r?`n" | Select-Object -Last 1).Trim()
      }
    }
    catch {
    }
    return ""
  }

  $resolved = Resolve-Candidate -Candidate $Preferred
  if ([string]::IsNullOrWhiteSpace($resolved)) {
    $resolved = Resolve-Candidate -Candidate "python"
  }
  if ([string]::IsNullOrWhiteSpace($resolved)) {
    $resolved = Resolve-PyLauncher
  }
  if (-not [string]::IsNullOrWhiteSpace($resolved)) {
    return $resolved
  }
  if (-not $InstallIfMissing.IsPresent) {
    return ""
  }
  $winget = Get-Command winget -ErrorAction SilentlyContinue
  if ($null -eq $winget) {
    throw "Python is not available and winget is not installed."
  }
  $install = Invoke-NativeCommand -FilePath "winget" -Arguments @(
    "install",
    "--id", "Python.Python.3.13",
    "--exact",
    "--accept-package-agreements",
    "--accept-source-agreements",
    "--disable-interactivity"
  )
  if ($install.exitCode -ne 0) {
    throw ("Failed to install Python via winget: {0}" -f $install.output)
  }
  $resolved = Resolve-Candidate -Candidate "python"
  if ([string]::IsNullOrWhiteSpace($resolved)) {
    $resolved = Resolve-PyLauncher
  }
  if ([string]::IsNullOrWhiteSpace($resolved)) {
    throw "Python installation completed, but no python command is available in this session."
  }
  return $resolved
}

function Ensure-PyrageInstalled {
  param([string]$PythonExe)
  $check = Invoke-NativeCommand -FilePath $PythonExe -Arguments @("-c", "import importlib.metadata; print(importlib.metadata.version('pyrage'))")
  if ($check.exitCode -eq 0 -and (($check.output -split "`r?`n" | Select-Object -Last 1).Trim() -eq "1.3.0")) {
    return [ordered]@{ status = "PASS"; installed = $false; version = "1.3.0" }
  }
  $install = Invoke-NativeCommand -FilePath $PythonExe -Arguments @("-m", "pip", "install", "pyrage==1.3.0")
  if ($install.exitCode -ne 0) {
    throw ("Failed to install pyrage: {0}" -f $install.output)
  }
  return [ordered]@{ status = "PASS"; installed = $true; version = "1.3.0" }
}

function Get-ManifestDependencyPath {
  param(
    $Manifest,
    [string]$DependencyId
  )
  foreach ($section in @("required", "optionalOrScopeLimited")) {
    $items = $Manifest.dependencies.$section
    foreach ($item in @($items)) {
      if ([string]$item.id -eq $DependencyId) {
        return [string]$item.path
      }
    }
  }
  return ""
}

function Convert-RebasedValue {
  param(
    $Value,
    [string]$SourceWorkspace,
    [string]$TargetWorkspace,
    [string]$SourceUserHome,
    [string]$TargetUserHome
  )
  if ($null -eq $Value) { return $null }
  if ($Value -is [string]) {
    $text = [string]$Value
    if (-not [string]::IsNullOrWhiteSpace($SourceWorkspace)) {
      $text = $text.Replace($SourceWorkspace, $TargetWorkspace)
    }
    if (-not [string]::IsNullOrWhiteSpace($SourceUserHome)) {
      $text = $text.Replace($SourceUserHome, $TargetUserHome)
    }
    return $text
  }
  if ($Value -is [System.Collections.IDictionary]) {
    $mapped = [ordered]@{}
    foreach ($key in $Value.Keys) {
      $mapped[$key] = Convert-RebasedValue -Value $Value[$key] -SourceWorkspace $SourceWorkspace -TargetWorkspace $TargetWorkspace -SourceUserHome $SourceUserHome -TargetUserHome $TargetUserHome
    }
    return $mapped
  }
  if ($Value -is [System.Collections.IEnumerable] -and -not ($Value -is [string])) {
    $items = @()
    foreach ($item in $Value) {
      $items += ,(Convert-RebasedValue -Value $item -SourceWorkspace $SourceWorkspace -TargetWorkspace $TargetWorkspace -SourceUserHome $SourceUserHome -TargetUserHome $TargetUserHome)
    }
    return ,@($items)
  }
  if ($Value -is [pscustomobject]) {
    $mapped = [ordered]@{}
    foreach ($prop in $Value.PSObject.Properties) {
      $mapped[$prop.Name] = Convert-RebasedValue -Value $prop.Value -SourceWorkspace $SourceWorkspace -TargetWorkspace $TargetWorkspace -SourceUserHome $SourceUserHome -TargetUserHome $TargetUserHome
    }
    return $mapped
  }
  return $Value
}

function Build-RebasedBootstrapManifest {
  param(
    [string]$SourceManifestPath,
    [string]$TargetWorkspace,
    [string]$TargetUserHome,
    [string]$ResolvedPythonExe
  )

  $manifest = Get-Content -LiteralPath $SourceManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
  $sourceWorkspace = Get-ManifestDependencyPath -Manifest $manifest -DependencyId "workspace_repo"
  $fastlaneStateDir = Get-ManifestDependencyPath -Manifest $manifest -DependencyId "fastlane_state_dir"
  $sourceUserHome = if (-not [string]::IsNullOrWhiteSpace($fastlaneStateDir)) { Split-Path -Parent $fastlaneStateDir } else { "" }
  $rebased = Convert-RebasedValue -Value $manifest -SourceWorkspace $sourceWorkspace -TargetWorkspace $TargetWorkspace -SourceUserHome $sourceUserHome -TargetUserHome $TargetUserHome

  foreach ($section in @("required", "optionalOrScopeLimited")) {
    $items = if ($rebased.dependencies -and $rebased.dependencies.$section) { @($rebased.dependencies.$section) } else { @() }
    foreach ($item in $items) {
      if ([string]$item.id -eq "pyrage_python_package") {
        $item.path = $ResolvedPythonExe
        if ($item.install) {
          $item.install.pythonCommand = $ResolvedPythonExe
        }
      }
      elseif ([string]$item.id -eq "python313") {
        $item.path = $ResolvedPythonExe
      }
    }
  }

  $tempPath = Join-Path ([System.IO.Path]::GetTempPath()) ("me-anna-bootstrap-manifest-{0}.json" -f ([guid]::NewGuid().ToString("N")))
  Ensure-ParentDirectory -Path $tempPath
  $rebased | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $tempPath -Encoding UTF8
  return $tempPath
}

function Get-PassphraseText {
  param([bool]$PromptIfMissing)

  if (-not [string]::IsNullOrWhiteSpace($Passphrase)) {
    return $Passphrase
  }
  if ($ReadPassphraseFromStdin.IsPresent) {
    return [string]::Join("", [Console]::In.ReadToEnd())
  }
  if (-not $PromptIfMissing) {
    return ""
  }
  $secure = Read-Host -Prompt "Exact recovery passphrase" -AsSecureString
  $bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)
  try {
    return [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
  }
  finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
  }
}

function Set-LocalSecretIfNeeded {
  param([string]$ResolvedPassphrase)
  $status = Invoke-JsonPowerShell -ScriptPath $secretScript -Arguments @("-Workspace", $resolvedWorkspace, "-Action", "status")
  if ([bool]$status.available -and [string]::IsNullOrWhiteSpace($ResolvedPassphrase)) {
    return [ordered]@{ status = "PASS"; seeded = $false; secretAlreadyPresent = $true }
  }
  if ($SkipSeedLocalSecret.IsPresent -and [string]::IsNullOrWhiteSpace($ResolvedPassphrase)) {
    return [ordered]@{ status = "PASS"; seeded = $false; secretAlreadyPresent = [bool]$status.available }
  }
  $toStore = $ResolvedPassphrase
  if ([string]::IsNullOrWhiteSpace($toStore)) {
    $toStore = Get-PassphraseText -PromptIfMissing $true
  }
  if ([string]::IsNullOrWhiteSpace($toStore)) {
    throw "Exact recovery passphrase is required to seed the local secret."
  }
  $raw = $toStore | & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $secretScript -Workspace $resolvedWorkspace -Action set -ReadFromStdin 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw ($raw | Out-String)
  }
  $joined = ($raw | Out-String).Trim()
  $parsed = if ([string]::IsNullOrWhiteSpace($joined)) { $null } else { $joined | ConvertFrom-Json }
  return [ordered]@{
    status = "PASS"
    seeded = $true
    secretAlreadyPresent = [bool]$status.available
    secretPath = if ($parsed) { [string]$parsed.secretPath } else { "" }
  }
}

function Get-BundleRootFromBundlePath {
  param([string]$Path)
  if ([string]::IsNullOrWhiteSpace($Path)) { return "" }
  $resolved = (Resolve-Path -LiteralPath $Path).Path
  $parent = Split-Path -Parent $resolved
  if ([string]::Compare((Split-Path -Leaf $parent), "latest", $true) -eq 0) {
    return Split-Path -Parent $parent
  }
  return $parent
}

$tempManifestPath = ""
$resolvedPythonExe = ""

try {
  if (-not (Test-IsAdministrator) -and -not $DryRunOnly.IsPresent) {
    throw "Administrator privileges are required for a full replacement-machine install."
  }

  $resolvedPythonExe = Resolve-PythonCommandPath -Preferred $PythonCommand -InstallIfMissing:(-not $SkipPythonInstall.IsPresent)
  if ([string]::IsNullOrWhiteSpace($resolvedPythonExe)) {
    throw "Python is required for exact recovery installation."
  }
  $pythonDir = Split-Path -Parent $resolvedPythonExe
  if (-not [string]::IsNullOrWhiteSpace($pythonDir) -and (-not ($env:PATH -split ';' | Where-Object { $_ -eq $pythonDir }))) {
    $env:PATH = "$pythonDir;$env:PATH"
  }

  $pyrage = Ensure-PyrageInstalled -PythonExe $resolvedPythonExe
  $passphraseText = if ($SkipSeedLocalSecret.IsPresent) { Get-PassphraseText -PromptIfMissing $false } else { "" }
  $secretResult = Set-LocalSecretIfNeeded -ResolvedPassphrase $passphraseText
  $tempManifestPath = Build-RebasedBootstrapManifest -SourceManifestPath $hostBootstrapManifestPath -TargetWorkspace $resolvedWorkspace -TargetUserHome $resolvedUserHome -ResolvedPythonExe $resolvedPythonExe

  $restoreArgs = @(
    "-Workspace", $resolvedWorkspace,
    "-UserHome", $resolvedUserHome,
    "-PolicyPath", $resolvedPolicyPath,
    "-BundlePath", $resolvedBundlePath,
    "-BootstrapManifestOverride", $tempManifestPath,
    "-DryRun"
  )
  if ($AllowTestStub.IsPresent) {
    $restoreArgs += "-AllowTestStub"
  }
  $dryRunResult = Invoke-JsonPowerShell -ScriptPath $restoreScript -Arguments $restoreArgs

  $applyResult = $null
  $controllerReview = $null
  $bodyLoopStatus = $null
  $ownerLease = Invoke-JsonPython -PythonExe $resolvedPythonExe -ScriptPath $controllerScript -Arguments @("--workspace", $resolvedWorkspace, "owner-lease-review", "--bundle-root", (Get-BundleRootFromBundlePath -Path $resolvedBundlePath))
  if (-not $DryRunOnly.IsPresent) {
    $applyArgs = @(
      "-Workspace", $resolvedWorkspace,
      "-UserHome", $resolvedUserHome,
      "-PolicyPath", $resolvedPolicyPath,
      "-BundlePath", $resolvedBundlePath,
      "-BootstrapManifestOverride", $tempManifestPath
    )
    if ($AllowTestStub.IsPresent) {
      $applyArgs += "-AllowTestStub"
    }
    $applyResult = Invoke-JsonPowerShell -ScriptPath $restoreScript -Arguments $applyArgs
    $controllerReview = Invoke-JsonPython -PythonExe $resolvedPythonExe -ScriptPath $controllerScript -Arguments @("--workspace", $resolvedWorkspace, "exact-recovery-review")
    $bodyLoopStatus = Invoke-JsonPowerShell -ScriptPath $bodyLoopGuardianScript -Arguments @("-WorkspaceRoot", $resolvedWorkspace, "-Status")
    $ownerLease = Invoke-JsonPython -PythonExe $resolvedPythonExe -ScriptPath $controllerScript -Arguments @("--workspace", $resolvedWorkspace, "owner-lease-review", "--bundle-root", (Get-BundleRootFromBundlePath -Path $resolvedBundlePath))
  }

  $payload = [ordered]@{
    status = "PASS"
    reason = if ($DryRunOnly.IsPresent) { "Exact recovery installer dry-run completed successfully." } else { "Exact recovery installer completed successfully." }
    workspace = $resolvedWorkspace
    userHome = $resolvedUserHome
    bundlePath = $resolvedBundlePath
    pythonExe = $resolvedPythonExe
    pyrage = $pyrage
    localSecret = $secretResult
    rebasedBootstrapManifestPath = $tempManifestPath
    dryRun = $dryRunResult
    restore = $applyResult
    controllerReview = $controllerReview
    bodyLoopStatus = $bodyLoopStatus
    ownerLease = $ownerLease
    evidencePaths = @($resolvedBundlePath, $resolvedPolicyPath, $hostBootstrapManifestPath)
  }
  $json = $payload | ConvertTo-Json -Depth 20
  Write-ReportIfRequested -Path $ReportPath -JsonText $json
  $json
}
catch {
  $payload = [ordered]@{
    status = "FAIL"
    reason = $_.Exception.Message
    workspace = $resolvedWorkspace
    userHome = $resolvedUserHome
    bundlePath = $resolvedBundlePath
    pythonExe = $resolvedPythonExe
    rebasedBootstrapManifestPath = $tempManifestPath
    evidencePaths = @($resolvedPolicyPath, $hostBootstrapManifestPath)
  }
  $json = $payload | ConvertTo-Json -Depth 12
  Write-ReportIfRequested -Path $ReportPath -JsonText $json
  $json
  exit 1
}
finally {
  if (-not [string]::IsNullOrWhiteSpace($tempManifestPath) -and (Test-Path -LiteralPath $tempManifestPath)) {
    Remove-Item -LiteralPath $tempManifestPath -Force -ErrorAction SilentlyContinue
  }
}
