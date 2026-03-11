param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$UserHome = $env:USERPROFILE,
  [string]$InputRoot = "",
  [switch]$Apply
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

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
  $originalUserProfile = $env:USERPROFILE
  $originalHome = $env:HOME
  try {
    $env:USERPROFILE = $resolvedUserHome
    $env:HOME = $resolvedUserHome

    $statusRaw = & python $controller status 2>&1
    if ($LASTEXITCODE -ne 0) {
      throw ($statusRaw | Out-String)
    }
    $recoverRaw = & python $controller recover 2>&1
    if ($LASTEXITCODE -ne 0) {
      throw ($recoverRaw | Out-String)
    }

    $statusResult = (($statusRaw | Out-String).Trim() | ConvertFrom-Json)
    $recoverResult = (($recoverRaw | Out-String).Trim() | ConvertFrom-Json)
  }
  finally {
    $env:USERPROFILE = $originalUserProfile
    $env:HOME = $originalHome
  }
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
