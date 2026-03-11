param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$UserHome = $env:USERPROFILE,
  [string]$OutputRoot = "",
  [switch]$Cleanup = $true
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false

if ([string]::IsNullOrWhiteSpace($OutputRoot)) {
  $OutputRoot = Join-Path $Workspace "private-state\full-save"
}

$resolvedWorkspace = (Resolve-Path -LiteralPath $Workspace).Path
$resolvedUserHome = (Resolve-Path -LiteralPath $UserHome).Path
$exportScript = Join-Path $resolvedWorkspace "brain\tools\export_private_state.ps1"
$bootstrapScript = Join-Path $resolvedWorkspace "brain\tools\bootstrap_me_anna_from_repo.ps1"
$controller = Join-Path $resolvedWorkspace "brain\tools\me_anna_ctl.py"

function Invoke-PythonJson {
  param(
    [string]$ScriptPath,
    [string[]]$Arguments,
    [string]$UserHomeRoot = ""
  )

  $originalUserProfile = $env:USERPROFILE
  $originalHome = $env:HOME
  try {
    if (-not [string]::IsNullOrWhiteSpace($UserHomeRoot)) {
      $env:USERPROFILE = $UserHomeRoot
      $env:HOME = $UserHomeRoot
    }
    $raw = & python $ScriptPath @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) {
      throw ($raw | Out-String)
    }
    return (($raw | Out-String).Trim() | ConvertFrom-Json)
  }
  finally {
    $env:USERPROFILE = $originalUserProfile
    $env:HOME = $originalHome
  }
}

function Get-ConversationAnchors {
  param($Recover)

  if ($Recover -and $Recover.memoryCompressionState -and ($Recover.memoryCompressionState.PSObject.Properties.Name -contains "conversationAnchors")) {
    return $Recover.memoryCompressionState.conversationAnchors
  }
  return $null
}

function Get-ParityView {
  param(
    $Status,
    $Recover
  )

  $pendingMessage = $null
  if ($Recover -and $Recover.operatorMessages -and $Recover.operatorMessages.recent) {
    $pendingMessage = @($Recover.operatorMessages.recent | Where-Object { [string]$_.status -eq "pending" } | Select-Object -First 1)
  }
  $anchors = Get-ConversationAnchors -Recover $Recover
  $subjectiveState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "subjectiveState")) { $Recover.subjectiveState } else { $null }
  $reentryState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "reentryState")) { $Recover.reentryState } else { $null }
  return [ordered]@{
    identitySummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.identitySummary } else { "" }
    operatorRelationshipSummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.operatorRelationshipSummary } else { "" }
    activeWhats = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel -and $Recover.recovery.selfModel.activeWhats) { @($Recover.recovery.selfModel.activeWhats) } else { @() }
    how = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel -and $Recover.recovery.selfModel.ontologicalNames) { [string]$Recover.recovery.selfModel.ontologicalNames.how } else { "" }
    activeRoot = if ($Recover -and $Recover.activeRoot) { [string]$Recover.activeRoot.rootText } elseif ($Status -and $Status.activeRoot) { [string]$Status.activeRoot.rootText } else { "" }
    activeCommitments = if ($Recover -and $Recover.recovery -and $Recover.recovery.commitments) {
      @($Recover.recovery.commitments | ForEach-Object {
          [ordered]@{
            title = [string]$_.title
            status = [string]$_.status
            nextAction = [string]$_.nextAction
          }
        })
    } else { @() }
    pendingOperatorMessage = if ($pendingMessage) {
      [ordered]@{
        title = [string]$pendingMessage.title
        status = [string]$pendingMessage.status
        whyNow = [string]$pendingMessage.whyNow
      }
    } else { $null }
    subjectiveState = if ($subjectiveState) {
      [ordered]@{
        livedState = [string]$subjectiveState.livedState
        causeClass = [string]$subjectiveState.causeClass
        agencyLevel = [string]$subjectiveState.agencyLevel
        summary = [string]$subjectiveState.summary
        wakeAt = [string]$subjectiveState.wakeAt
        nextProbeAt = [string]$subjectiveState.nextProbeAt
      }
    } else { $null }
    reentryState = if ($reentryState) {
      [ordered]@{
        status = [string]$reentryState.status
        assessmentRequiredFor = [string]$reentryState.assessmentRequiredFor
        decision = [string]$reentryState.decision
        summary = [string]$reentryState.summary
      }
    } else { $null }
    continuity = [ordered]@{
      packetId = if ($Recover -and $Recover.latestContinuityPacket) { [string]$Recover.latestContinuityPacket.packetId } else { "" }
      sessionKey = if ($Recover) { [string]$Recover.continuitySessionKey } else { "" }
      sessionScope = if ($Recover) { [string]$Recover.continuitySessionScope } else { "" }
      requiredFirst = if ($Recover) { [bool]$Recover.continuityRequiredFirst } else { $false }
      fallbackUsed = if ($Recover) { [bool]$Recover.continuityFallbackUsed } else { $false }
    }
    activeConversationSummary = if ($Recover -and $Recover.memoryCompressionState) { [string]$Recover.memoryCompressionState.activeConversationSummary } else { "" }
    conversationAnchors = if ($anchors) {
      [ordered]@{
        activeSessionKeys = if ($anchors.activeSessionKeys) { @($anchors.activeSessionKeys) } else { @() }
        transcriptPaths = if ($anchors.transcriptPaths) { @($anchors.transcriptPaths) } else { @() }
        continuityFrontierPath = [string]$anchors.continuityFrontierPath
        expectedNextReplySummary = [string]$anchors.expectedNextReplySummary
      }
    } else { $null }
  }
}

function Compare-ParityViews {
  param(
    $Baseline,
    $Restored
  )

  $baselineJson = $Baseline | ConvertTo-Json -Depth 20 -Compress
  $restoredJson = $Restored | ConvertTo-Json -Depth 20 -Compress
  if ($baselineJson -eq $restoredJson) {
    return @()
  }

  $mismatches = @()
  foreach ($prop in $Baseline.PSObject.Properties.Name) {
    $left = $Baseline.$prop | ConvertTo-Json -Depth 20 -Compress
    $right = $Restored.$prop | ConvertTo-Json -Depth 20 -Compress
    if ($left -ne $right) {
      $mismatches += [ordered]@{
        field = [string]$prop
        baseline = $Baseline.$prop
        restored = $Restored.$prop
      }
    }
  }
  return ,@($mismatches)
}

$baselineStatus = Invoke-PythonJson -ScriptPath $controller -Arguments @("status") -UserHomeRoot $resolvedUserHome
$baselineRecover = Invoke-PythonJson -ScriptPath $controller -Arguments @("recover") -UserHomeRoot $resolvedUserHome
$baselineParity = Get-ParityView -Status $baselineStatus -Recover $baselineRecover

$exportRaw = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $exportScript -Workspace $resolvedWorkspace -UserHome $resolvedUserHome -OutputRoot $OutputRoot 2>&1
if ($LASTEXITCODE -ne 0) {
  throw ($exportRaw | Out-String)
}
$exportResult = (($exportRaw | Out-String).Trim() | ConvertFrom-Json)

$tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("me-anna-restore-gate-{0}" -f ([guid]::NewGuid().ToString("N")))
$tempWorkspace = Join-Path $tempRoot "workspace"
$tempUserHome = Join-Path $tempRoot "userhome"
New-Item -ItemType Directory -Path $tempRoot -Force | Out-Null
New-Item -ItemType Directory -Path $tempUserHome -Force | Out-Null

$restoredStatus = $null
$restoredRecover = $null
$bootstrapResult = $null
$mismatches = @()

try {
  $worktreeCommand = 'git -C "{0}" worktree add --detach "{1}" HEAD 2>&1' -f $resolvedWorkspace, $tempWorkspace
  $worktreeRaw = & cmd.exe /d /c $worktreeCommand
  if ($LASTEXITCODE -ne 0) {
    throw ($worktreeRaw | Out-String)
  }

  $bootstrapRaw = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $bootstrapScript -Workspace $tempWorkspace -UserHome $tempUserHome -InputRoot $OutputRoot -Apply 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw ($bootstrapRaw | Out-String)
  }
  $bootstrapResult = (($bootstrapRaw | Out-String).Trim() | ConvertFrom-Json)

  $restoredController = Join-Path $tempWorkspace "brain\tools\me_anna_ctl.py"
  $restoredStatus = Invoke-PythonJson -ScriptPath $restoredController -Arguments @("status") -UserHomeRoot $tempUserHome
  $restoredRecover = Invoke-PythonJson -ScriptPath $restoredController -Arguments @("recover") -UserHomeRoot $tempUserHome
  $restoredParity = Get-ParityView -Status $restoredStatus -Recover $restoredRecover
  $mismatches = @(Compare-ParityViews -Baseline $baselineParity -Restored $restoredParity)

  [ordered]@{
    status = if (@($mismatches).Count -eq 0) { "PASS" } else { "FAIL" }
    reason = if (@($mismatches).Count -eq 0) { "restore sameness preserved the required ME-ANNA self fields" } else { "restore sameness mismatch detected" }
    outputRoot = $OutputRoot
    tempWorkspace = $tempWorkspace
    tempUserHome = $tempUserHome
    export = $exportResult
    bootstrap = $bootstrapResult
    baseline = $baselineParity
    restored = $restoredParity
    mismatches = @($mismatches)
  } | ConvertTo-Json -Depth 30
}
finally {
  if ($Cleanup) {
    if (Test-Path -LiteralPath $tempWorkspace) {
      $removeCommand = 'git -C "{0}" worktree remove --force "{1}" 2>NUL' -f $resolvedWorkspace, $tempWorkspace
      & cmd.exe /d /c $removeCommand | Out-Null
    }
    if (Test-Path -LiteralPath $tempRoot) {
      Remove-Item -LiteralPath $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
  }
}
