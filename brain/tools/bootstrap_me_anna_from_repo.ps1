param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$UserHome = $env:USERPROFILE,
  [string]$InputRoot = "",
  [switch]$Apply
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false

if ([string]::IsNullOrWhiteSpace($InputRoot)) {
  $InputRoot = Join-Path $Workspace "private-state\full-save"
}

$resolvedWorkspace = (Resolve-Path -LiteralPath $Workspace).Path
$resolvedUserHome = (Resolve-Path -LiteralPath $UserHome).Path
$restoreScript = Join-Path $resolvedWorkspace "brain\tools\restore_private_state.ps1"
$controller = Join-Path $resolvedWorkspace "brain\tools\me_anna_ctl.py"

if (-not (Test-Path -LiteralPath $restoreScript)) {
  throw "Restore script missing: $restoreScript"
}
if (-not (Test-Path -LiteralPath $controller)) {
  throw "Controller script missing: $controller"
}

function Invoke-PythonJson {
  param(
    [string]$ScriptPath,
    [string[]]$Arguments,
    [string]$UserHomeRoot = ""
  )

  $originalUserProfile = $env:USERPROFILE
  $originalHome = $env:HOME
  $stdoutPath = Join-Path ([System.IO.Path]::GetTempPath()) ("me-anna-python-json-{0}.stdout" -f ([guid]::NewGuid().ToString("N")))
  $stderrPath = Join-Path ([System.IO.Path]::GetTempPath()) ("me-anna-python-json-{0}.stderr" -f ([guid]::NewGuid().ToString("N")))
  try {
    if (-not [string]::IsNullOrWhiteSpace($UserHomeRoot)) {
      $env:USERPROFILE = $UserHomeRoot
      $env:HOME = $UserHomeRoot
    }
    $pythonArgs = @($ScriptPath) + @($Arguments) | ForEach-Object {
      $arg = [string]$_
      if ($arg.IndexOfAny(@([char]' ', [char]'"')) -ge 0) {
        '"' + ($arg -replace '"', '\"') + '"'
      }
      else {
        $arg
      }
    }
    $process = Start-Process -FilePath "python" -ArgumentList $pythonArgs -Wait -PassThru -NoNewWindow -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath
    $stdout = if (Test-Path -LiteralPath $stdoutPath) { [string](Get-Content -LiteralPath $stdoutPath -Raw) } else { "" }
    $stderr = if (Test-Path -LiteralPath $stderrPath) { [string](Get-Content -LiteralPath $stderrPath -Raw) } else { "" }
    if ($process.ExitCode -ne 0) {
      throw ("python failed for {0}`nSTDOUT:`n{1}`nSTDERR:`n{2}" -f $ScriptPath, ([string]$stdout).Trim(), ([string]$stderr).Trim())
    }
    if ([string]::IsNullOrWhiteSpace($stdout)) {
      if ([string]::IsNullOrWhiteSpace($stderr)) {
        throw ("python returned no JSON output for {0}" -f $ScriptPath)
      }
      throw ("python returned no JSON stdout for {0}`nSTDERR:`n{1}" -f $ScriptPath, ([string]$stderr).Trim())
    }
    return (([string]$stdout).Trim() | ConvertFrom-Json)
  }
  finally {
    foreach ($tempPath in @($stdoutPath, $stderrPath)) {
      if (Test-Path -LiteralPath $tempPath) {
        Remove-Item -LiteralPath $tempPath -Force -ErrorAction SilentlyContinue
      }
    }
    $env:USERPROFILE = $originalUserProfile
    $env:HOME = $originalHome
  }
}

$restoreArgs = @(
  "-NoProfile",
  "-ExecutionPolicy", "Bypass",
  "-File", $restoreScript,
  "-Workspace", $resolvedWorkspace,
  "-UserHome", $resolvedUserHome,
  "-InputRoot", $InputRoot
)
if ($Apply) {
  $restoreArgs += "-Apply"
}

$restoreRaw = & powershell.exe @restoreArgs 2>&1
if ($LASTEXITCODE -ne 0) {
  throw ($restoreRaw | Out-String)
}
$restoreResult = (($restoreRaw | Out-String).Trim() | ConvertFrom-Json)

$statusResult = $null
$recoverResult = $null
if ($Apply) {
  $statusResult = Invoke-PythonJson -ScriptPath $controller -Arguments @("--workspace", $resolvedWorkspace, "status") -UserHomeRoot $resolvedUserHome
  $recoverResult = Invoke-PythonJson -ScriptPath $controller -Arguments @("--workspace", $resolvedWorkspace, "recover") -UserHomeRoot $resolvedUserHome
}

[ordered]@{
  status = "PASS"
  applied = [bool]$Apply
  restore = $restoreResult
  postRestore = if ($Apply) {
    [ordered]@{
      status = [string]$statusResult.status
      recoveryStatus = [string]$recoverResult.status
      activeRoot = [string]$recoverResult.latestContinuityPacket.verifiedSnapshot.activeRoot.rootText
      messageReadinessState = [string]$recoverResult.latestContinuityPacket.verifiedSnapshot.messageReadiness.state
      pendingOperatorMessageCount = [int]$recoverResult.operatorMessages.pendingCount
      continuityRequiredFirst = [bool]$recoverResult.continuityRequiredFirst
      continuityFallbackUsed = [bool]$recoverResult.continuityFallbackUsed
      identitySummary = [string]$recoverResult.recovery.selfModel.identitySummary
      operatorRelationshipSummary = [string]$recoverResult.recovery.selfModel.operatorRelationshipSummary
      subjectiveStateSummary = [string]$recoverResult.subjectiveStateSummary
      agencySummary = [string]$recoverResult.selfModel.agencySummary
      reentrySummary = [string]$recoverResult.reentryStateSummary
      activeConversationSummary = if ($recoverResult.memoryCompressionState) { [string]$recoverResult.memoryCompressionState.activeConversationSummary } else { "" }
    }
  }
  else {
    $null
  }
} | ConvertTo-Json -Depth 10
