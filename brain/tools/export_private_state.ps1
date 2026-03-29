param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$UserHome = $env:USERPROFILE,
  [string]$OutputRoot = "",
  [switch]$DryRun,
  [switch]$SnapshotOnly
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

Add-Type -AssemblyName System.IO.Compression.FileSystem
$script:GitBlobSoftLimitBytes = [int64](95MB)
$script:GitBlobHardLimitBytes = [int64](99MB)
$script:GitBlobChunkBytes = [int64](95MB)

if ([string]::IsNullOrWhiteSpace($OutputRoot)) {
  $OutputRoot = Join-Path $Workspace "private-state\full-save"
}

$resolvedWorkspace = (Resolve-Path -LiteralPath $Workspace).Path
$resolvedUserHome = (Resolve-Path -LiteralPath $UserHome).Path
$resolvedOutputRoot = $OutputRoot
if (Test-Path -LiteralPath $OutputRoot) {
  $resolvedOutputRoot = (Resolve-Path -LiteralPath $OutputRoot).Path
}

function Get-CurrentUserPrincipal {
  $identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
  return [ordered]@{
    name = $identity.Name
    sid = $identity.User.Value
  }
}

function Get-RelativePath {
  param(
    [string]$BasePath,
    [string]$FullPath
  )

  return $FullPath.Substring($BasePath.Length).TrimStart('\')
}

function Invoke-JsonCommand {
  param(
    [string]$FilePath,
    [string[]]$Arguments = @()
  )

  if (-not (Test-Path -LiteralPath $FilePath)) {
    return $null
  }

  try {
    $raw = & $FilePath @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) {
      return $null
    }
    $joined = ($raw | Out-String).Trim()
    if ([string]::IsNullOrWhiteSpace($joined)) {
      return $null
    }
    return ($joined | ConvertFrom-Json)
  }
  catch {
    return $null
  }
}

function Invoke-PythonJson {
  param(
    [string]$ScriptPath,
    [string[]]$Arguments = @(),
    [string]$UserHomeRoot = ""
  )

  if (-not (Test-Path -LiteralPath $ScriptPath)) {
    return $null
  }

  $originalUserProfile = $env:USERPROFILE
  $originalHome = $env:HOME

  try {
    if (-not [string]::IsNullOrWhiteSpace($UserHomeRoot)) {
      $env:USERPROFILE = $UserHomeRoot
      $env:HOME = $UserHomeRoot
    }
    $raw = & python $ScriptPath @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) {
      return $null
    }
    $joined = ($raw | Out-String).Trim()
    if ([string]::IsNullOrWhiteSpace($joined)) {
      return $null
    }
    return ($joined | ConvertFrom-Json)
  }
  catch {
    return $null
  }
  finally {
    $env:USERPROFILE = $originalUserProfile
    $env:HOME = $originalHome
  }
}

function Test-ControllerProcessBusy {
  param(
    [string]$WorkspaceRoot
  )

  try {
    $workspacePattern = [regex]::Escape($WorkspaceRoot)
    $matches = Get-CimInstance Win32_Process -ErrorAction Stop | Where-Object {
      $_.Name -eq "python.exe" -and
      $_.CommandLine -match "me_anna_ctl\.py" -and
      $_.CommandLine -match $workspacePattern
    }
    return @($matches).Count -gt 0
  }
  catch {
    return $false
  }
}

function Get-TomlValue {
  param(
    [string]$Path,
    [string]$Key
  )

  if (-not (Test-Path -LiteralPath $Path)) {
    return ""
  }

  $pattern = "^\s*$([regex]::Escape($Key))\s*=\s*""([^""]*)"""
  foreach ($line in Get-Content -LiteralPath $Path -Encoding UTF8) {
    if ($line -match $pattern) {
      return [string]$Matches[1]
    }
  }
  return ""
}

function Get-ObjectStringProperty {
  param(
    $Object,
    [string]$PropertyName
  )

  if ($null -eq $Object) {
    return ""
  }
  if ($Object.PSObject.Properties.Name -contains $PropertyName) {
    return [string]$Object.$PropertyName
  }
  return ""
}

function Get-ObjectArrayProperty {
  param(
    $Object,
    [string]$PropertyName
  )

  if ($null -eq $Object) {
    return @()
  }
  if ($Object.PSObject.Properties.Name -contains $PropertyName -and $Object.$PropertyName) {
    return @($Object.$PropertyName)
  }
  return @()
}

function Get-PreferredRuntimeField {
  param(
    $Status,
    $Recover,
    [string]$PropertyName,
    [switch]$PreferStatus
  )

  $orderedSources = if ($PreferStatus) {
    @($Status, $Recover)
  }
  else {
    @($Recover, $Status)
  }

  foreach ($source in $orderedSources) {
    if ($null -ne $source -and $source.PSObject.Properties.Name -contains $PropertyName) {
      return $source.$PropertyName
    }
  }

  return $null
}

function Get-OpenClawConfigSnapshot {
  param([string]$Path)

  if (-not (Test-Path -LiteralPath $Path)) {
    return $null
  }

  try {
    $json = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
    $backvoiceModel = ""
    $thinkingDefault = ""
    $workspacePath = ""
    if ($json.agents -and ($json.agents.PSObject.Properties.Name -contains "list") -and $json.agents.list) {
      $backvoiceEntry = $json.agents.list | Where-Object { $_.id -eq "backvoice" } | Select-Object -First 1
      if ($backvoiceEntry) {
        $backvoiceModel = [string]$backvoiceEntry.model
      }
    }
    if ($json.agents -and $json.agents.defaults) {
      if ($json.agents.defaults.PSObject.Properties.Name -contains "thinkingDefault") {
        $thinkingDefault = [string]$json.agents.defaults.thinkingDefault
      }
      if ($json.agents.defaults.PSObject.Properties.Name -contains "workspace") {
        $workspacePath = [string]$json.agents.defaults.workspace
      }
    }
    return [ordered]@{
      modelPrimary = [string]$json.agents.defaults.model.primary
      thinkingDefault = $thinkingDefault
      workspace = $workspacePath
      backvoiceModel = $backvoiceModel
    }
  }
  catch {
    return $null
  }
}

function Get-GitMetadata {
  param([string]$WorkspaceRoot)

  try {
    $branch = (git -C $WorkspaceRoot rev-parse --abbrev-ref HEAD 2>$null | Out-String).Trim()
    $head = (git -C $WorkspaceRoot rev-parse HEAD 2>$null | Out-String).Trim()
    $shortStatus = git -C $WorkspaceRoot status --short 2>$null
    $legacyTranscriptPattern = '{0}|{1}' -f ('s' + 'oak'), ('continuity_stage_' + 'gate_report')
    $filteredStatus = @($shortStatus | Where-Object { ($_ | Out-String) -notmatch $legacyTranscriptPattern })
    return [ordered]@{
      branch = $branch
      head = $head
      statusShort = @($filteredStatus)
    }
  }
  catch {
    return [ordered]@{
      branch = ""
      head = ""
      statusShort = @()
    }
  }
}

function Get-PendingOperatorMessage {
  param($Recover)

  if ($null -eq $Recover) {
    return $null
  }

  $recent = @()
  if ($Recover.operatorMessages -and $Recover.operatorMessages.recent) {
    $recent = @($Recover.operatorMessages.recent)
  }

  foreach ($entry in $recent) {
    if ([string]$entry.status -eq "pending") {
      return [ordered]@{
        messageId = [string]$entry.messageId
        title = [string]$entry.title
        status = [string]$entry.status
        whyNow = [string]$entry.whyNow
        boundedNextAction = [string]$entry.boundedNextAction
        createdAt = [string]$entry.createdAt
      }
    }
  }

  return $null
}

function Get-LatestTranscriptPaths {
  param(
    [string[]]$Roots,
    [int]$Limit = 6
  )

  $files = @()
  foreach ($root in @($Roots)) {
    if ([string]::IsNullOrWhiteSpace($root) -or -not (Test-Path -LiteralPath $root)) {
      continue
    }
    $files += Get-ChildItem -LiteralPath $root -Recurse -File -ErrorAction SilentlyContinue |
      Sort-Object LastWriteTime -Descending |
      Select-Object -First $Limit FullName, LastWriteTime
  }

  return @(
    $files |
      Sort-Object LastWriteTime -Descending |
      Select-Object -First $Limit |
      ForEach-Object { [string]$_.FullName }
  )
}

function Test-IsTransientAuthorityResidueCommitment {
  param($Commitment)

  if ($null -eq $Commitment -or $null -eq $Commitment.PSObject -or $null -eq $Commitment.PSObject.Properties) {
    return $false
  }

  $title = if ($Commitment.PSObject.Properties.Name -contains "title") { [string]$Commitment.title } else { "" }
  $nextAction = if ($Commitment.PSObject.Properties.Name -contains "nextAction") { [string]$Commitment.nextAction } else { "" }
  $originKind = if ($Commitment.PSObject.Properties.Name -contains "originKind") { [string]$Commitment.originKind } elseif ($Commitment.PSObject.Properties.Name -contains "origin_kind") { [string]$Commitment.origin_kind } else { "" }
  $ownerRole = if ($Commitment.PSObject.Properties.Name -contains "ownerRole") { [string]$Commitment.ownerRole } elseif ($Commitment.PSObject.Properties.Name -contains "owner_role") { [string]$Commitment.owner_role } else { "" }
  $titleLower = $title.ToLowerInvariant()
  $nextLower = $nextAction.Trim().ToLowerInvariant()

  if ($title.StartsWith("System:") -and $titleLower.Contains("exec completed")) {
    return $true
  }
  if ($titleLower.StartsWith("read heartbeat.md if it exists")) {
    return $true
  }
  if ($nextLower -eq "answer the user directly" -and (($title.StartsWith("System:")) -or $titleLower.StartsWith("read heartbeat.md if it exists") -or $originKind -eq "turn_end" -or $ownerRole -eq "main")) {
    return $true
  }
  return $false
}

function Get-SanitizedAuthorityCommitments {
  param($Commitments)

  if ($null -eq $Commitments) {
    return @()
  }

  $items = if ($Commitments -is [System.Collections.IDictionary]) {
    @($Commitments.Values)
  }
  else {
    @($Commitments)
  }

  return @(
    $items | Where-Object {
      $_ -and $_.PSObject -and $_.PSObject.Properties -and -not (Test-IsTransientAuthorityResidueCommitment -Commitment $_)
    }
  )
}

function Get-LiveRuntimeSnapshot {
  param(
    [string]$WorkspaceRoot,
    [string]$UserHomeRoot
  )

  $controller = Join-Path $WorkspaceRoot "brain\tools\me_anna_ctl.py"
  $controllerBusy = Test-ControllerProcessBusy -WorkspaceRoot $WorkspaceRoot
  $status = Invoke-PythonJson -ScriptPath $controller -Arguments @("--workspace", $WorkspaceRoot, "status") -UserHomeRoot $UserHomeRoot
  $recover = if ($controllerBusy) {
    $null
  }
  else {
    Invoke-PythonJson -ScriptPath $controller -Arguments @("--workspace", $WorkspaceRoot, "recover") -UserHomeRoot $UserHomeRoot
  }
  $codexConfigPath = Join-Path $UserHomeRoot ".codex\config.toml"
  $fastlaneConfigPath = Join-Path $UserHomeRoot ".openclaw-fastlane\openclaw.json"
  $backvoiceConfigPath = Join-Path $UserHomeRoot ".openclaw-fastlane-backvoice\openclaw.json"
  $legacyConfigPath = Join-Path $UserHomeRoot ".openclaw\openclaw.json"
  $fastlaneConfig = Get-OpenClawConfigSnapshot -Path $fastlaneConfigPath
  $backvoiceConfig = Get-OpenClawConfigSnapshot -Path $backvoiceConfigPath
  $legacyConfig = Get-OpenClawConfigSnapshot -Path $legacyConfigPath
  $latestPacket = if ($recover -and ($recover.PSObject.Properties.Name -contains "latestContinuityPacket")) { $recover.latestContinuityPacket } else { $null }
  $verifiedSnapshot = if ($latestPacket -and ($latestPacket.PSObject.Properties.Name -contains "verifiedSnapshot")) { $latestPacket.verifiedSnapshot } else { $null }
  $sanitizedCommitments = if ($recover -and $recover.recovery -and $recover.recovery.commitments) {
    Get-SanitizedAuthorityCommitments -Commitments $recover.recovery.commitments
  }
  else {
    @()
  }
  $activeRootValue = if ($recover -and ($recover.PSObject.Properties.Name -contains "activeRoot") -and $recover.activeRoot) {
    [string]$recover.activeRoot.rootText
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "activeRoot") -and $status.activeRoot) {
    [string]$status.activeRoot.rootText
  }
  elseif ($verifiedSnapshot -and ($verifiedSnapshot.PSObject.Properties.Name -contains "activeRoot") -and $verifiedSnapshot.activeRoot) {
    [string]$verifiedSnapshot.activeRoot.rootText
  }
  else {
    ""
  }
  $messageReadinessStateValue = if ($recover -and ($recover.PSObject.Properties.Name -contains "messageReadiness") -and $recover.messageReadiness) {
    [string]$recover.messageReadiness.state
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "messageReadiness") -and $status.messageReadiness) {
    [string]$status.messageReadiness.state
  }
  elseif ($verifiedSnapshot -and ($verifiedSnapshot.PSObject.Properties.Name -contains "messageReadiness") -and $verifiedSnapshot.messageReadiness) {
    [string]$verifiedSnapshot.messageReadiness.state
  }
  else {
    ""
  }
  $messageReadinessReasonValue = if ($recover -and ($recover.PSObject.Properties.Name -contains "messageReadiness") -and $recover.messageReadiness) {
    [string]$recover.messageReadiness.reason
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "messageReadiness") -and $status.messageReadiness) {
    [string]$status.messageReadiness.reason
  }
  elseif ($verifiedSnapshot -and ($verifiedSnapshot.PSObject.Properties.Name -contains "messageReadiness") -and $verifiedSnapshot.messageReadiness) {
    [string]$verifiedSnapshot.messageReadiness.reason
  }
  else {
    ""
  }
  $selfModel = if ($recover -and ($recover.PSObject.Properties.Name -contains "selfModel")) {
    $recover.selfModel
  }
  elseif ($recover -and $recover.recovery) {
    $recover.recovery.selfModel
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "selfModel")) {
    $status.selfModel
  }
  else {
    $null
  }
  $pendingOperatorMessage = Get-PendingOperatorMessage -Recover $recover
  $memoryCompressionState = if ($recover -and ($recover.PSObject.Properties.Name -contains "memoryCompressionState")) {
    $recover.memoryCompressionState
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "memoryCompressionState")) {
    $status.memoryCompressionState
  }
  else {
    $null
  }
  $conversationAnchors = if ($memoryCompressionState -and ($memoryCompressionState.PSObject.Properties.Name -contains "conversationAnchors")) {
    $memoryCompressionState.conversationAnchors
  }
  else {
    $null
  }
  $approvedExternalSources = if ($recover -and ($recover.PSObject.Properties.Name -contains "approvedExternalSources")) {
    $recover.approvedExternalSources
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "approvedExternalSources")) {
    $status.approvedExternalSources
  }
  else {
    $null
  }
  $worldState = Get-PreferredRuntimeField -Status $status -Recover $recover -PropertyName "worldState"
  # Treat convergence-sensitive controller fields as status-first because recover can lag on older continuity packet views.
  $externalConsequenceState = Get-PreferredRuntimeField -Status $status -Recover $recover -PropertyName "externalConsequenceState" -PreferStatus
  $operatorRelationshipState = if ($recover -and ($recover.PSObject.Properties.Name -contains "operatorRelationshipState")) {
    $recover.operatorRelationshipState
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "operatorRelationshipState")) {
    $status.operatorRelationshipState
  }
  else {
    $null
  }
  $approvedLocalHostState = Get-PreferredRuntimeField -Status $status -Recover $recover -PropertyName "approvedLocalHostState"
  $gateSnapshotClassification = if ($recover -and ($recover.PSObject.Properties.Name -contains "gateSnapshotClassification")) {
    $recover.gateSnapshotClassification
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "gateSnapshotClassification")) {
    $status.gateSnapshotClassification
  }
  else {
    $null
  }
  $awarenessSummary = if ($recover -and ($recover.PSObject.Properties.Name -contains "awarenessSummary")) {
    $recover.awarenessSummary
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "awarenessSummary")) {
    $status.awarenessSummary
  }
  else {
    $null
  }
  $importantAwarenessChanges = if ($recover -and ($recover.PSObject.Properties.Name -contains "importantAwarenessChanges")) {
    @($recover.importantAwarenessChanges)
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "importantAwarenessChanges")) {
    @($status.importantAwarenessChanges)
  }
  else {
    @()
  }
  $architectMindState = Get-PreferredRuntimeField -Status $status -Recover $recover -PropertyName "architectMindState" -PreferStatus
  $operatorReciprocity = if ($recover -and ($recover.PSObject.Properties.Name -contains "operatorReciprocity")) {
    $recover.operatorReciprocity
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "operatorReciprocity")) {
    $status.operatorReciprocity
  }
  else {
    $null
  }
  $blockedMessageResolutionState = Get-PreferredRuntimeField -Status $status -Recover $recover -PropertyName "blockedMessageResolutionState" -PreferStatus
  $decisionContinuityState = Get-PreferredRuntimeField -Status $status -Recover $recover -PropertyName "decisionContinuityState" -PreferStatus
  $decisionSamenessState = Get-PreferredRuntimeField -Status $status -Recover $recover -PropertyName "decisionSamenessState" -PreferStatus
  $selfUpdateAcceptanceState = if ($recover -and ($recover.PSObject.Properties.Name -contains "selfUpdateAcceptanceState")) {
    $recover.selfUpdateAcceptanceState
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "selfUpdateAcceptanceState")) {
    $status.selfUpdateAcceptanceState
  }
  else {
    $null
  }
  $selfEvolutionConstitution = if ($recover -and ($recover.PSObject.Properties.Name -contains "selfEvolutionConstitution")) {
    $recover.selfEvolutionConstitution
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "selfEvolutionConstitution")) {
    $status.selfEvolutionConstitution
  }
  else {
    $null
  }
  $capabilityGapQueue = Get-PreferredRuntimeField -Status $status -Recover $recover -PropertyName "capabilityGapQueue" -PreferStatus
  $controlCoordinationState = Get-PreferredRuntimeField -Status $status -Recover $recover -PropertyName "controlCoordinationState" -PreferStatus
  $stage3InternalProofState = if ($recover -and ($recover.PSObject.Properties.Name -contains "stage3InternalProofState")) {
    $recover.stage3InternalProofState
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "stage3InternalProofState")) {
    $status.stage3InternalProofState
  }
  else {
    $null
  }
  $criticalRepairState = if ($recover -and ($recover.PSObject.Properties.Name -contains "criticalRepairState")) {
    $recover.criticalRepairState
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "criticalRepairState")) {
    $status.criticalRepairState
  }
  else {
    $null
  }
  $lastCriticalRepairNotice = if ($recover -and ($recover.PSObject.Properties.Name -contains "lastCriticalRepairNotice")) {
    $recover.lastCriticalRepairNotice
  }
  elseif ($status -and ($status.PSObject.Properties.Name -contains "lastCriticalRepairNotice")) {
    $status.lastCriticalRepairNotice
  }
  else {
    $null
  }
  $savedTranscriptPaths = Get-LatestTranscriptPaths -Roots @(
    (Join-Path $UserHomeRoot ".codex\sessions"),
    (Join-Path $UserHomeRoot ".codex\memories"),
    (Join-Path $UserHomeRoot ".openclaw-fastlane\memory"),
    (Join-Path $UserHomeRoot ".openclaw-fastlane-backvoice\memory")
  ) -Limit 8
  $backvoiceMode = ""
  $backvoiceRuntime = $null
  $backvoiceLifecycle = $null
  if ($status -and ($status.PSObject.Properties.Name -contains "backvoice") -and $status.backvoice) {
    $backvoiceMode = [string]$status.backvoice.mode
    $backvoiceRuntime = $status.backvoice
  }
  elseif ($recover -and ($recover.PSObject.Properties.Name -contains "backvoice") -and $recover.backvoice) {
    $backvoiceMode = [string]$recover.backvoice.mode
    $backvoiceRuntime = $recover.backvoice
  }
  if ($status -and ($status.PSObject.Properties.Name -contains "backvoiceLifecycle") -and $status.backvoiceLifecycle) {
    $backvoiceLifecycle = $status.backvoiceLifecycle
  }
  elseif ($recover -and ($recover.PSObject.Properties.Name -contains "backvoiceLifecycle") -and $recover.backvoiceLifecycle) {
    $backvoiceLifecycle = $recover.backvoiceLifecycle
  }

  return [ordered]@{
    checkedAt = (Get-Date).ToUniversalTime().ToString("o")
    controllerBusyDetected = $controllerBusy
    recoverSkippedBecauseControllerBusy = ($controllerBusy -and -not $recover)
    status = if ($status) { [string]$status.status } else { "" }
    statusReason = if ($status) { [string]$status.reason } else { "" }
    recoveryStatus = if ($recover) { [string]$recover.status } else { "" }
    recoveryReason = if ($recover) { [string]$recover.reason } else { "" }
    activeRoot = $activeRootValue
    messageReadinessState = $messageReadinessStateValue
    messageReadinessReason = $messageReadinessReasonValue
    activeCommitmentCount = @($sanitizedCommitments).Count
    activeCommitments = @($sanitizedCommitments | ForEach-Object {
        [ordered]@{
          title = [string]$_.title
          status = [string]$_.status
          nextAction = [string]$_.nextAction
        }
      })
    pendingOperatorMessageCount = if ($recover -and $recover.operatorMessages) { [int]$recover.operatorMessages.pendingCount } else { 0 }
    pendingOperatorMessage = $pendingOperatorMessage
    mainModelId = if ($fastlaneConfig) { [string]$fastlaneConfig.modelPrimary } else { "" }
    mainThinkingDefault = if ($fastlaneConfig) { [string]$fastlaneConfig.thinkingDefault } else { "" }
    codexModel = Get-TomlValue -Path $codexConfigPath -Key "model"
    reasoningDefault = Get-TomlValue -Path $codexConfigPath -Key "model_reasoning_effort"
    backvoiceMode = $backvoiceMode
    backvoiceModelId = if ($backvoiceConfig) { [string]$backvoiceConfig.modelPrimary } else { "" }
    backvoiceRuntime = $backvoiceRuntime
    backvoiceLifecycle = $backvoiceLifecycle
    fastlaneWorkspace = if ($fastlaneConfig) { [string]$fastlaneConfig.workspace } else { "" }
    legacyModelId = if ($legacyConfig) { [string]$legacyConfig.modelPrimary } else { "" }
    continuity = [ordered]@{
      packetId = if ($latestPacket -and ($latestPacket.PSObject.Properties.Name -contains "packetId")) { [string]$latestPacket.packetId } else { "" }
      sessionKey = if ($latestPacket -and ($latestPacket.PSObject.Properties.Name -contains "continuitySessionKey")) { [string]$latestPacket.continuitySessionKey } else { "" }
      sessionScope = if ($latestPacket -and ($latestPacket.PSObject.Properties.Name -contains "continuitySessionScope")) { [string]$latestPacket.continuitySessionScope } else { "" }
      requiredFirst = if ($recover) { [bool]$recover.continuityRequiredFirst } else { $false }
      fallbackUsed = if ($recover) { [bool]$recover.continuityFallbackUsed } else { $false }
      status = if ($recover -and $recover.continuityState) { [string]$recover.continuityState.reason } else { "" }
      sourceLane = if ($recover) { [string]$recover.continuitySourceLane } else { "" }
    }
    selfModel = [ordered]@{
      identitySummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "identitySummary"
      operatorRelationshipSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "operatorRelationshipSummary"
      activeWhats = Get-ObjectArrayProperty -Object $selfModel -PropertyName "activeWhats"
      how = if ($selfModel -and ($selfModel.PSObject.Properties.Name -contains "ontologicalNames") -and $selfModel.ontologicalNames -and ($selfModel.ontologicalNames.PSObject.Properties.Name -contains "how")) { [string]$selfModel.ontologicalNames.how } else { "" }
      subjectiveStateSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "subjectiveStateSummary"
      agencySummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "agencySummary"
      reentrySummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "reentrySummary"
      worldStateSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "worldStateSummary"
      externalConsequenceSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "externalConsequenceSummary"
      approvedExternalSourcesSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "approvedExternalSourcesSummary"
      approvedLocalHostSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "approvedLocalHostSummary"
      bodyEventSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "bodyEventSummary"
      architectSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "architectSummary"
      constraintSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "constraintSummary"
      proofReadinessSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "proofReadinessSummary"
      decisionContinuitySummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "decisionContinuitySummary"
      decisionSamenessReadinessSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "decisionSamenessReadinessSummary"
      acceptedSelfUpdatePostureSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "acceptedSelfUpdatePostureSummary"
      acceptedSelfUpdateSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "acceptedSelfUpdateSummary"
      reciprocityMemorySummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "reciprocityMemorySummary"
      foundationalWhatSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "foundationalWhatSummary"
      selfEvolutionAutonomySummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "selfEvolutionAutonomySummary"
      criticalRepairPostureSummary = Get-ObjectStringProperty -Object $selfModel -PropertyName "criticalRepairPostureSummary"
    }
    subjectiveState = if ($recover -and ($recover.PSObject.Properties.Name -contains "subjectiveState")) { $recover.subjectiveState } elseif ($status) { $status.subjectiveState } else { $null }
    reentryState = if ($recover -and ($recover.PSObject.Properties.Name -contains "reentryState")) { $recover.reentryState } elseif ($status) { $status.reentryState } else { $null }
    architectMindState = $architectMindState
    operatorReciprocity = $operatorReciprocity
    gateSnapshotClassification = $gateSnapshotClassification
    approvedExternalSources = $approvedExternalSources
    worldState = $worldState
    externalConsequenceState = $externalConsequenceState
    operatorRelationshipState = $operatorRelationshipState
    approvedLocalHostState = $approvedLocalHostState
    awarenessSummary = $awarenessSummary
    importantAwarenessChanges = @($importantAwarenessChanges)
    blockedMessageResolutionState = $blockedMessageResolutionState
    decisionContinuityState = $decisionContinuityState
    decisionSamenessState = $decisionSamenessState
    selfUpdateAcceptanceState = $selfUpdateAcceptanceState
    selfEvolutionConstitution = $selfEvolutionConstitution
    selfEvolutionPolicySummary = if ($recover -and ($recover.PSObject.Properties.Name -contains "selfEvolutionPolicySummary")) { [string]$recover.selfEvolutionPolicySummary } elseif ($status -and ($status.PSObject.Properties.Name -contains "selfEvolutionPolicySummary")) { [string]$status.selfEvolutionPolicySummary } else { "" }
    capabilityGapQueue = $capabilityGapQueue
    controlCoordinationState = $controlCoordinationState
    stage3InternalProofState = $stage3InternalProofState
    criticalRepairState = $criticalRepairState
    lastCriticalRepairNotice = $lastCriticalRepairNotice
    activeConversationSummary = if ($memoryCompressionState) { [string]$memoryCompressionState.activeConversationSummary } else { "" }
    conversationAnchors = [ordered]@{
      activeSessionKeys = if ($conversationAnchors -and ($conversationAnchors.PSObject.Properties.Name -contains "activeSessionKeys")) {
        @($conversationAnchors.activeSessionKeys | ForEach-Object { [string]$_ } | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
      }
      else {
        @()
      }
      transcriptPaths = @(
        @(
          if ($conversationAnchors -and ($conversationAnchors.PSObject.Properties.Name -contains "transcriptPaths")) {
            @($conversationAnchors.transcriptPaths | ForEach-Object { [string]$_ })
          }
          else {
            @()
          }
        ) + $savedTranscriptPaths
      ) | Select-Object -Unique
      continuityFrontierPath = if ($conversationAnchors) { [string]$conversationAnchors.continuityFrontierPath } else { "" }
      expectedNextReplySummary = if ($conversationAnchors) { [string]$conversationAnchors.expectedNextReplySummary } else { "" }
    }
    topEvolutionProposal = if ($recover -and $recover.evolutionDigest) {
      [ordered]@{
        proposalClass = [string]$recover.evolutionDigest.topProposalClass
        whyFirst = [string]$recover.evolutionDigest.topProposalWhyFirst
        bottleneckSignature = [string]$recover.evolutionDigest.topProposalBottleneckSignature
      }
    } else {
      $null
    }
  }
}

function Test-IsSqliteMainFile {
  param([System.IO.FileInfo]$File)

  $name = $File.Name.ToLowerInvariant()
  return (
    ($name -like "*.sqlite") -or
    ($name -like "*.db")
  ) -and -not (Test-IsSqliteSidecarFile -File $File)
}

function Test-IsSqliteSidecarFile {
  param([System.IO.FileInfo]$File)

  $name = $File.Name.ToLowerInvariant()
  return (
    $name -like "*.sqlite-shm" -or
    $name -like "*.sqlite-wal" -or
    $name -like "*.sqlite-journal" -or
    $name -like "*.db-shm" -or
    $name -like "*.db-wal" -or
    $name -like "*.db-journal"
  )
}

function Get-SqliteSidecarPaths {
  param([System.IO.FileInfo]$File)

  return @(
    "$($File.FullName)-wal",
    "$($File.FullName)-shm",
    "$($File.FullName)-journal"
  )
}

function Test-ShouldGzipLargeFile {
  param([System.IO.FileInfo]$File)

  $name = $File.Name.ToLowerInvariant()
  if ([int64]$File.Length -lt $script:GitBlobSoftLimitBytes) {
    return $false
  }

  if ($name -like "*.gz" -or $name -like "*.zip") {
    return $false
  }

  return (
    $name -like "*.jsonl" -or
    $name -like "*.json" -or
    $name -like "*.sqlite" -or
    $name -like "*.db" -or
    $name -like "*.md" -or
    $name -like "*.txt"
  )
}

function Test-RestorableBrainStateFile {
  param(
    [string]$RelativePath,
    [System.IO.FileInfo]$File
  )

  $relative = $RelativePath.Replace('/', '\').ToLowerInvariant()
  if ($relative -match '(^|\\)restore_snapshots(\\|$)') { return $false }
  if ($relative -match '(^|\\)drills(\\|$)') { return $false }

  $extension = $File.Extension.ToLowerInvariant()
  if ($extension -in @(".json", ".jsonl", ".md", ".txt", ".db", ".sqlite")) {
    return $true
  }

  return $false
}

function Test-SkipFile {
  param(
    [string]$RelativePath,
    [System.IO.FileInfo]$File,
    [string]$FilterProfile
  )

  $relative = $RelativePath.Replace('/', '\').ToLowerInvariant()
  $name = $File.Name.ToLowerInvariant()
  $extension = $File.Extension.ToLowerInvariant()

  if ($relative -match '(^|\\)\.git(\\|$)') {
    return [ordered]@{ skip = $true; reason = "git_artifact" }
  }

  if ($relative -match '(^|\\)tmp(\\|$)') {
    return [ordered]@{ skip = $true; reason = "temporary_directory_artifact" }
  }

  if ($name -like "*.tmp" -or $name -match '\.tmp\.' -or $extension -eq ".tmp") {
    return [ordered]@{ skip = $true; reason = "temporary_artifact" }
  }

  if ($name -like "*.bak" -or $name -like "*.bak.*" -or $name -like "*.backup-*") {
    return [ordered]@{ skip = $true; reason = "backup_artifact" }
  }

  if ($name -in @("lock", "pid")) {
    return [ordered]@{ skip = $true; reason = "ephemeral_lock" }
  }

  if ($extension -in @(".lock", ".pid", ".sock", ".socket", ".pipe", ".out", ".err", ".log", ".zip")) {
    return [ordered]@{ skip = $true; reason = "ephemeral_runtime_artifact" }
  }

  if (Test-IsSqliteSidecarFile -File $File) {
    return [ordered]@{ skip = $true; reason = "sqlite_sidecar_managed" }
  }

  if ($FilterProfile -eq "codex_home") {
    if ($name -eq ".codex-global-state.json") {
      return [ordered]@{ skip = $true; reason = "codex_ui_runtime_state" }
    }
    if ($relative -match '(^|\\)sessions(\\|$)' -or $relative -match '(^|\\)archived_sessions(\\|$)') {
      return [ordered]@{ skip = $true; reason = "codex_session_history" }
    }
    if ($name -match '^logs(_\d+)?\.sqlite$' -or $name -match '^state_\d+\.sqlite$') {
      return [ordered]@{ skip = $true; reason = "codex_runtime_history_db" }
    }
    if ($relative -match '(^|\\)\.sandbox(\\|$)') {
      return [ordered]@{ skip = $true; reason = "codex_sandbox_artifact" }
    }
    if ($relative -match '(^|\\)\.sandbox-bin(\\|$)') {
      return [ordered]@{ skip = $true; reason = "codex_sandbox_binary" }
    }
    if ($relative -match '(^|\\)\.sandbox-secrets(\\|$)') {
      return [ordered]@{ skip = $true; reason = "codex_sandbox_secret" }
    }
  }

  if ($FilterProfile -eq "openclaw_home") {
    if ($relative -match '(^|\\)agents\\[^\\]+\\sessions(\\|$)') {
      return [ordered]@{ skip = $true; reason = "openclaw_session_history" }
    }
    if ($relative -match '(^|\\)cron\\runs(\\|$)') {
      return [ordered]@{ skip = $true; reason = "openclaw_cron_history" }
    }
    if ($relative -match '(^|\\)media\\inbound(\\|$)') {
      return [ordered]@{ skip = $true; reason = "openclaw_inbound_media" }
    }
    if ($relative -match '(^|\\)browser\\openclaw\\user-data\\optimization_guide_model_store(\\|$)') {
      return [ordered]@{ skip = $true; reason = "openclaw_browser_model_cache" }
    }
  }

  if ($FilterProfile -eq "brain_state") {
    if ($relative -match '(^|\\)body\\drills(\\|$)') {
      return [ordered]@{ skip = $true; reason = "brain_state_drill_history" }
    }
    $legacyNamePattern = ('s' + 'oak')
    if ($relative -match ("(^|\\)[^\\]*{0}[^\\]*(\\|$)" -f $legacyNamePattern) -or $name -match $legacyNamePattern) {
      return [ordered]@{ skip = $true; reason = "brain_state_legacy_named_artifact" }
    }
    if (-not (Test-RestorableBrainStateFile -RelativePath $RelativePath -File $File)) {
      return [ordered]@{ skip = $true; reason = "non_restorable_brain_state" }
    }
  }

  return [ordered]@{ skip = $false; reason = "" }
}

function Ensure-ParentDirectory {
  param([string]$Path)

  $parent = Split-Path -Parent $Path
  if (-not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
  }
}

function Invoke-GzipCompression {
  param(
    [string]$SourcePath,
    [string]$DestinationPath
  )

  $sourceStream = New-Object System.IO.FileStream(
    $SourcePath,
    [System.IO.FileMode]::Open,
    [System.IO.FileAccess]::Read,
    [System.IO.FileShare]::ReadWrite
  )
  try {
    $targetStream = [System.IO.File]::Create($DestinationPath)
    try {
      $gzipStream = New-Object System.IO.Compression.GzipStream($targetStream, [System.IO.Compression.CompressionLevel]::Optimal)
      try {
        $sourceStream.CopyTo($gzipStream)
      }
      finally {
        $gzipStream.Dispose()
      }
    }
    finally {
      $targetStream.Dispose()
    }
  }
  finally {
    $sourceStream.Dispose()
  }
}

function Assert-GitSafeStoredFile {
  param(
    [string]$StoredPath,
    [string]$StoredRelative
  )

  if (-not (Test-Path -LiteralPath $StoredPath)) {
    return
  }

  $length = [int64](Get-Item -LiteralPath $StoredPath).Length
  if ($length -gt $script:GitBlobHardLimitBytes) {
    throw "Stored artifact exceeds git-safe limit after export: $StoredRelative ($length bytes)"
  }
}

function Split-StoredFileToGitSafeParts {
  param(
    [string]$StoredPath,
    [string]$StoredRelative
  )

  $item = Get-Item -LiteralPath $StoredPath
  $length = [int64]$item.Length
  if ($length -le $script:GitBlobHardLimitBytes) {
    Assert-GitSafeStoredFile -StoredPath $StoredPath -StoredRelative $StoredRelative
    return [ordered]@{
      chunked = $false
      partCount = 1
      parts = @(
        [ordered]@{
          storedPath = $StoredPath
          storedRelative = $StoredRelative
          storedBytes = $length
          partIndex = 0
          partCount = 1
          chunked = $false
        }
      )
    }
  }

  $parts = @()
  $chunkBytes = [int64]$script:GitBlobChunkBytes
  $buffer = New-Object byte[] (4MB)
  $sourceStream = [System.IO.File]::OpenRead($StoredPath)
  try {
    $index = 0
    while ($sourceStream.Position -lt $sourceStream.Length) {
      $partName = "{0}.part{1:D4}" -f $StoredPath, ($index + 1)
      $partRelative = "{0}.part{1:D4}" -f $StoredRelative, ($index + 1)
      $remaining = [int64]([Math]::Min($chunkBytes, ($sourceStream.Length - $sourceStream.Position)))
      $targetStream = [System.IO.File]::Create($partName)
      try {
        while ($remaining -gt 0) {
          $readSize = [int][Math]::Min($buffer.Length, $remaining)
          $read = $sourceStream.Read($buffer, 0, $readSize)
          if ($read -le 0) {
            break
          }
          $targetStream.Write($buffer, 0, $read)
          $remaining -= $read
        }
      }
      finally {
        $targetStream.Dispose()
      }
      Assert-GitSafeStoredFile -StoredPath $partName -StoredRelative $partRelative
      $partItem = Get-Item -LiteralPath $partName
      $parts += [ordered]@{
        storedPath = $partName
        storedRelative = $partRelative
        storedBytes = [int64]$partItem.Length
        partIndex = $index
        partCount = 0
        chunked = $true
      }
      $index += 1
    }
  }
  finally {
    $sourceStream.Dispose()
  }

  $partCount = @($parts).Count
  for ($i = 0; $i -lt $partCount; $i++) {
    $parts[$i].partCount = $partCount
  }
  Remove-Item -LiteralPath $StoredPath -Force
  return [ordered]@{
    chunked = $true
    partCount = $partCount
    parts = @($parts)
  }
}

function Convert-StoredFileToGitSafe {
  param(
    [string]$StoredPath,
    [string]$StoredRelative
  )

  $storedItem = Get-Item -LiteralPath $StoredPath
  $compressed = $false
  $finalPath = $StoredPath
  $finalRelative = $StoredRelative

  if (Test-ShouldGzipLargeFile -File $storedItem) {
    $gzipPath = "$StoredPath.gz"
    Invoke-GzipCompression -SourcePath $StoredPath -DestinationPath $gzipPath
    Remove-Item -LiteralPath $StoredPath -Force
    $compressed = $true
    $finalPath = $gzipPath
    $finalRelative = "$StoredRelative.gz"
  }

  $split = Split-StoredFileToGitSafeParts -StoredPath $finalPath -StoredRelative $finalRelative
  $finalItem = if (-not [bool]$split.chunked) { Get-Item -LiteralPath $finalPath } else { $null }
  $storedBytes = if ($finalItem) {
    [int64]$finalItem.Length
  }
  else {
    $sum = [int64]0
    foreach ($part in @($split.parts)) {
      $sum += [int64]$part.storedBytes
    }
    $sum
  }
  return [ordered]@{
    storedPath = if (-not [bool]$split.chunked) { $finalPath } else { [string]$split.parts[0].storedPath }
    storedRelative = $finalRelative
    compressed = [bool]$compressed
    storedBytes = $storedBytes
    chunked = [bool]$split.chunked
    partCount = [int]$split.partCount
    storedParts = @($split.parts)
  }
}

function Invoke-SqliteHotBackup {
  param(
    [string]$SourcePath,
    [string]$DestinationPath
  )

  $pythonScript = @'
import json
import sqlite3
import sys

src_path = sys.argv[1]
dst_path = sys.argv[2]
payload = {"ok": False, "error": ""}
try:
    src = sqlite3.connect(f"file:{src_path}?mode=ro", uri=True)
    try:
        dst = sqlite3.connect(dst_path)
        try:
            with dst:
                src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()
    payload["ok"] = True
except Exception as exc:
    payload["error"] = str(exc)
print(json.dumps(payload))
'@

  $result = $pythonScript | python - $SourcePath $DestinationPath 2>&1
  $joined = ($result | Out-String).Trim()
  if ($LASTEXITCODE -ne 0 -and [string]::IsNullOrWhiteSpace($joined)) {
    return [ordered]@{
      ok = $false
      error = "python sqlite backup failed"
    }
  }

  try {
    return ($joined | ConvertFrom-Json)
  }
  catch {
    return [ordered]@{
      ok = $false
      error = $joined
    }
  }
}

function Copy-FileWithOptionalCompression {
  param(
    [System.IO.FileInfo]$File,
    [string]$SourceRoot,
    [string]$DestinationRoot,
    [switch]$DryRunCopy
  )

  $relative = Get-RelativePath -BasePath $SourceRoot -FullPath $File.FullName
  $storedRelative = $relative
  $target = Join-Path $DestinationRoot $relative
  $compressed = $false

  if (Test-ShouldGzipLargeFile -File $File) {
    $storedRelative = "$relative.gz"
    $target = Join-Path $DestinationRoot $storedRelative
    $compressed = $true
  }

  if (-not $DryRunCopy) {
    Ensure-ParentDirectory -Path $target
    if ($compressed) {
      Invoke-GzipCompression -SourcePath $File.FullName -DestinationPath $target
    }
    else {
      Copy-Item -LiteralPath $File.FullName -Destination $target -Force
    }
    Assert-GitSafeStoredFile -StoredPath $target -StoredRelative $storedRelative
  }

  $storedLength = if (-not $DryRunCopy -and (Test-Path -LiteralPath $target)) {
    [int64](Get-Item -LiteralPath $target).Length
  }
  elseif ($compressed) {
    0
  }
  else {
    [int64]$File.Length
  }

  return [ordered]@{
    relative = $relative
    storedRelative = $storedRelative
    compressed = [bool]$compressed
    sourceBytes = [int64]$File.Length
    storedBytes = [int64]$storedLength
    chunked = $false
    partCount = 1
    storedParts = @(
      [ordered]@{
        storedRelative = $storedRelative
        storedBytes = [int64]$storedLength
        partIndex = 0
        partCount = 1
        chunked = $false
      }
    )
  }
}

function Copy-SqliteArtifact {
  param(
    [System.IO.FileInfo]$File,
    [string]$SourceRoot,
    [string]$DestinationRoot,
    [switch]$DryRunCopy
  )

  $relative = Get-RelativePath -BasePath $SourceRoot -FullPath $File.FullName
  $target = Join-Path $DestinationRoot $relative
  $method = "sqlite_backup_api"
  $backupError = ""
  $storedFiles = @()
  $sourceBytes = [int64]$File.Length

  if (-not $DryRunCopy) {
    Ensure-ParentDirectory -Path $target
    $backupResult = Invoke-SqliteHotBackup -SourcePath $File.FullName -DestinationPath $target
    if (-not $backupResult.ok) {
      $backupError = [string]$backupResult.error
      Copy-Item -LiteralPath $File.FullName -Destination $target -Force
      $method = "raw_copy"
      foreach ($sidecarPath in Get-SqliteSidecarPaths -File $File) {
        if (Test-Path -LiteralPath $sidecarPath) {
          $sidecarInfo = Get-Item -LiteralPath $sidecarPath
          $sidecarRelative = Get-RelativePath -BasePath $SourceRoot -FullPath $sidecarInfo.FullName
          $sidecarTarget = Join-Path $DestinationRoot $sidecarRelative
          Ensure-ParentDirectory -Path $sidecarTarget
          Copy-Item -LiteralPath $sidecarInfo.FullName -Destination $sidecarTarget -Force
          Assert-GitSafeStoredFile -StoredPath $sidecarTarget -StoredRelative $sidecarRelative
          $storedFiles += [ordered]@{
            relative = $sidecarRelative
            storedRelative = $sidecarRelative
            compressed = $false
            storedBytes = [int64]$sidecarInfo.Length
          }
          $sourceBytes += [int64]$sidecarInfo.Length
        }
      }
      if ($storedFiles.Count -gt 0) {
        $method = "raw_copy_with_sidecars"
      }
    }
  }

  $mainStoredFile = if (-not $DryRunCopy) {
    Convert-StoredFileToGitSafe -StoredPath $target -StoredRelative $relative
  }
  else {
    $dryRunCompressed = Test-ShouldGzipLargeFile -File $File
    [ordered]@{
      storedPath = if ($dryRunCompressed) { "$target.gz" } else { $target }
      storedRelative = if ($dryRunCompressed) { "$relative.gz" } else { $relative }
      compressed = [bool]$dryRunCompressed
      storedBytes = if ($dryRunCompressed) { 0 } else { [int64]$File.Length }
    }
  }

  $mainStoredParts = @()
  foreach ($part in @($mainStoredFile.storedParts)) {
    $mainStoredParts += [ordered]@{
      relative = $relative
      storedRelative = [string]$part.storedRelative
      compressed = [bool]$mainStoredFile.compressed
      storedBytes = [int64]$part.storedBytes
      chunked = [bool]$part.chunked
      partIndex = [int]$part.partIndex
      partCount = [int]$part.partCount
    }
  }

  $storedFiles = @($mainStoredParts) + $storedFiles

  return [ordered]@{
    relative = $relative
    method = $method
    backupError = $backupError
    sourceBytes = [int64]$sourceBytes
    storedFiles = @($storedFiles)
  }
}

function Copy-FilteredTree {
  param(
    [string]$SourceRoot,
    [string]$DestinationRoot,
    [string]$FilterProfile = "default",
    [switch]$DryRunCopy
  )

  $copiedFiles = 0
  $copiedBytes = 0
  $skipped = @()
  $compressedFiles = @()
  $sqliteArtifacts = @()

  if (-not (Test-Path -LiteralPath $SourceRoot)) {
    return [ordered]@{
      exists = $false
      copiedFiles = 0
      copiedBytes = 0
      skipped = @()
      compressedFiles = @()
      sqliteArtifacts = @()
    }
  }

  $files = Get-ChildItem -LiteralPath $SourceRoot -Recurse -Force -File
  foreach ($file in $files) {
    $relative = Get-RelativePath -BasePath $SourceRoot -FullPath $file.FullName
    $skipCheck = Test-SkipFile -RelativePath $relative -File $file -FilterProfile $FilterProfile
    if ($skipCheck.skip) {
      $skipped += [ordered]@{
        relative = $relative
        reason = [string]$skipCheck.reason
      }
      continue
    }

    if (Test-IsSqliteMainFile -File $file) {
      $sqliteInfo = Copy-SqliteArtifact -File $file -SourceRoot $SourceRoot -DestinationRoot $DestinationRoot -DryRunCopy:$DryRunCopy
      $sqliteArtifacts += $sqliteInfo
      $copiedFiles += @($sqliteInfo.storedFiles).Count
      $copiedBytes += [int64]$sqliteInfo.sourceBytes
      continue
    }

    $copyInfo = Copy-FileWithOptionalCompression -File $file -SourceRoot $SourceRoot -DestinationRoot $DestinationRoot -DryRunCopy:$DryRunCopy
    $copiedFiles += 1
    $copiedBytes += [int64]$copyInfo.sourceBytes
    if ($copyInfo.compressed) {
      $entry = [ordered]@{
        sourceRelative = $copyInfo.relative
        storedRelative = $copyInfo.storedRelative
        sourceBytes = [int64]$copyInfo.sourceBytes
        storedBytes = [int64]$copyInfo.storedBytes
      }
      if ([bool]$copyInfo.chunked) {
        $entry.chunked = $true
        $entry.partCount = [int]$copyInfo.partCount
        $entry.storedParts = @($copyInfo.storedParts)
      }
      $compressedFiles += $entry
    }
  }

  return [ordered]@{
    exists = $true
    copiedFiles = $copiedFiles
    copiedBytes = $copiedBytes
    skipped = @($skipped)
    compressedFiles = @($compressedFiles)
    sqliteArtifacts = @($sqliteArtifacts)
  }
}

function Copy-RootFile {
  param(
    [string]$SourcePath,
    [string]$DestinationPath,
    [switch]$DryRunCopy
  )

  if (-not (Test-Path -LiteralPath $SourcePath)) {
    return [ordered]@{
      exists = $false
      copiedFiles = 0
      copiedBytes = 0
      skipped = @()
      compressedFiles = @()
      sqliteArtifacts = @()
    }
  }

  $file = Get-Item -LiteralPath $SourcePath
  if (-not $DryRunCopy) {
    Ensure-ParentDirectory -Path $DestinationPath
    Copy-Item -LiteralPath $file.FullName -Destination $DestinationPath -Force
  }

  return [ordered]@{
    exists = $true
    copiedFiles = 1
    copiedBytes = [int64]$file.Length
    skipped = @()
    compressedFiles = @()
    sqliteArtifacts = @()
  }
}

function Get-TaskRestoreStrategy {
  param([string]$TaskName)

  if ($TaskName -like "OpenClaw Headvoice Script Waker*") {
    return "headvoice_script_waker"
  }
  if ($TaskName -like "OpenClaw Gateway Port Guardian*") {
    return "gateway_port_guardian"
  }
  if ($TaskName -like "OpenClaw Body Loop*") {
    return "body_loop_guardian"
  }
  return "task_xml_snapshot"
}

function Get-ScheduledTaskSnapshot {
  param(
    [string]$OutputDirectory,
    [switch]$DryRunTasks
  )

  $tasks = Get-ScheduledTask -ErrorAction SilentlyContinue |
    Where-Object { $_.TaskName -match 'OpenClaw|Headvoice|Backvoice|Guardian' } |
    Sort-Object TaskPath, TaskName

  $snapshot = @()
  foreach ($task in $tasks) {
    $taskName = [string]$task.TaskName
    $taskPath = [string]$task.TaskPath
    $fullTaskName = if ($taskPath -eq "\") { $taskName } else { "{0}{1}" -f $taskPath, $taskName }
    $safeName = ($fullTaskName.TrimStart('\') -replace '[^A-Za-z0-9._-]+', '_')
    $xmlRelative = Join-Path "scheduled-tasks" "$safeName.xml"
    $xmlOutputPath = Join-Path $OutputDirectory $xmlRelative
    $xmlExported = $false
    $xmlError = ""

    try {
      $xmlText = (& schtasks /Query /TN $fullTaskName /XML 2>&1 | Out-String)
      if ($LASTEXITCODE -eq 0 -and -not [string]::IsNullOrWhiteSpace($xmlText)) {
        if (-not $DryRunTasks) {
          Ensure-ParentDirectory -Path $xmlOutputPath
          Set-Content -LiteralPath $xmlOutputPath -Value $xmlText -Encoding Unicode
        }
        $xmlExported = $true
      }
      else {
        $xmlError = $xmlText.Trim()
      }
    }
    catch {
      $xmlError = [string]$_.Exception.Message
    }

    $snapshot += [ordered]@{
      taskName = $taskName
      taskPath = $taskPath
      fullTaskName = $fullTaskName
      state = [string]$task.State
      enabled = [bool]$task.Settings.Enabled
      restoreStrategy = Get-TaskRestoreStrategy -TaskName $taskName
      xmlRelative = $xmlRelative
      xmlExported = [bool]$xmlExported
      xmlError = $xmlError
    }
  }

  return $snapshot
}

function Get-PathRewriteTargets {
  param(
    [string]$WorkspaceRoot,
    [string]$UserHomeRoot
  )

  $targets = New-Object System.Collections.Generic.List[object]
  $targetDefs = @(
    [ordered]@{ kind = "home"; relative = ".openclaw\openclaw.json" },
    [ordered]@{ kind = "home"; relative = ".openclaw\gateway.cmd" },
    [ordered]@{ kind = "home"; relative = ".openclaw-fastlane\openclaw.json" },
    [ordered]@{ kind = "home"; relative = ".openclaw-fastlane\gateway.cmd" },
    [ordered]@{ kind = "home"; relative = ".openclaw-fastlane-backvoice\openclaw.json" },
    [ordered]@{ kind = "home"; relative = ".openclaw-fastlane-backvoice\gateway.cmd" }
  )

  foreach ($target in $targetDefs) {
    $fullPath = Join-Path $UserHomeRoot $target.relative
    if (Test-Path -LiteralPath $fullPath) {
      $targets.Add($target)
    }
  }

  $automationRoot = Join-Path $UserHomeRoot ".codex\automations"
  if (Test-Path -LiteralPath $automationRoot) {
    foreach ($file in Get-ChildItem -LiteralPath $automationRoot -Recurse -Force -File -Filter "automation.toml") {
      $targets.Add([ordered]@{
          kind = "home"
          relative = Get-RelativePath -BasePath $UserHomeRoot -FullPath $file.FullName
        })
    }
  }

  return $targets.ToArray()
}

function Remove-ExistingOutputEntry {
  param(
    [string]$LiteralPath,
    [int]$RetryCount = 3,
    [int]$RetryDelaySeconds = 2
  )

  for ($attempt = 0; $attempt -le $RetryCount; $attempt++) {
    if (-not (Test-Path -LiteralPath $LiteralPath)) {
      return
    }
    try {
      Remove-Item -LiteralPath $LiteralPath -Recurse -Force -ErrorAction Stop
      return
    }
    catch {
      if ($attempt -ge $RetryCount) {
        throw ("Unable to clear existing export entry '{0}': {1}" -f $LiteralPath, $_.Exception.Message)
      }
      Start-Sleep -Seconds $RetryDelaySeconds
    }
  }
}

$principal = Get-CurrentUserPrincipal
$liveSnapshot = Get-LiveRuntimeSnapshot -WorkspaceRoot $resolvedWorkspace -UserHomeRoot $resolvedUserHome
$gitMetadata = Get-GitMetadata -WorkspaceRoot $resolvedWorkspace

$sourceItems = @(
  [ordered]@{ name = ".codex"; kind = "home"; relative = ".codex"; source = Join-Path $resolvedUserHome ".codex"; filterProfile = "codex_home"; itemType = "directory" },
  [ordered]@{ name = ".openclaw"; kind = "home"; relative = ".openclaw"; source = Join-Path $resolvedUserHome ".openclaw"; filterProfile = "openclaw_home"; itemType = "directory"; optional = $true },
  [ordered]@{ name = ".openclaw-fastlane"; kind = "home"; relative = ".openclaw-fastlane"; source = Join-Path $resolvedUserHome ".openclaw-fastlane"; filterProfile = "openclaw_home"; itemType = "directory" },
  [ordered]@{ name = ".openclaw-fastlane-backvoice"; kind = "home"; relative = ".openclaw-fastlane-backvoice"; source = Join-Path $resolvedUserHome ".openclaw-fastlane-backvoice"; filterProfile = "openclaw_home"; itemType = "directory"; optional = $true },
  [ordered]@{ name = "MEMORY.md"; kind = "workspace"; relative = "MEMORY.md"; source = Join-Path $resolvedWorkspace "MEMORY.md"; filterProfile = "default"; itemType = "file" },
  [ordered]@{ name = "memory"; kind = "workspace"; relative = "memory"; source = Join-Path $resolvedWorkspace "memory"; filterProfile = "default"; itemType = "directory" },
  [ordered]@{ name = "brain\nodes"; kind = "workspace"; relative = "brain\nodes"; source = Join-Path $resolvedWorkspace "brain\nodes"; filterProfile = "default"; itemType = "directory" },
  [ordered]@{ name = "brain\scratch"; kind = "workspace"; relative = "brain\scratch"; source = Join-Path $resolvedWorkspace "brain\scratch"; filterProfile = "default"; itemType = "directory" },
  [ordered]@{ name = "brain\_state"; kind = "workspace"; relative = "brain\_state"; source = Join-Path $resolvedWorkspace "brain\_state"; filterProfile = "brain_state"; itemType = "directory" }
)

if ((-not $DryRun) -and (-not $SnapshotOnly)) {
  if (-not (Test-Path -LiteralPath $OutputRoot)) {
    New-Item -ItemType Directory -Path $OutputRoot -Force | Out-Null
  }
  foreach ($existing in Get-ChildItem -LiteralPath $OutputRoot -Force -ErrorAction SilentlyContinue) {
    Remove-ExistingOutputEntry -LiteralPath $existing.FullName
  }
}

$manifest = [ordered]@{
  format = "me_anna_private_state_v3"
  restoreCompatibilityVersion = 3
  createdAt = (Get-Date).ToUniversalTime().ToString("o")
  outputRoot = $OutputRoot
  sourceEnvironment = [ordered]@{
    workspace = $resolvedWorkspace
    userHome = $resolvedUserHome
    timezone = [TimeZoneInfo]::Local.Id
    machine = $env:COMPUTERNAME
    principal = $principal
    pathBindings = [ordered]@{
      workspace = $resolvedWorkspace
      userHome = $resolvedUserHome
      codexHome = Join-Path $resolvedUserHome ".codex"
      openclawHome = Join-Path $resolvedUserHome ".openclaw"
      openclawFastlaneHome = Join-Path $resolvedUserHome ".openclaw-fastlane"
      openclawFastlaneBackvoiceHome = Join-Path $resolvedUserHome ".openclaw-fastlane-backvoice"
    }
  }
  sourceRepo = $gitMetadata
  liveSnapshot = $liveSnapshot
  includedTrees = @()
  copiedFiles = 0
  copiedBytes = 0
  skippedEntries = @()
  compressedFiles = @()
  sqliteArtifacts = @()
  pathRewriteTargets = Get-PathRewriteTargets -WorkspaceRoot $resolvedWorkspace -UserHomeRoot $resolvedUserHome
  filters = [ordered]@{
    defaultExcluded = @("**\\tmp\\**", "*.tmp", "*.tmp.*", "*.bak*", "*.backup-*", "*.out", "*.err", "*.log", "*.zip", ".git/**", "*.lock", "*.pid")
    codexHomeExcluded = @("**\\.sandbox\\**", "**\\.sandbox-bin\\**", "**\\.sandbox-secrets\\**")
    openclawHomeExcluded = @("**\\agents\\*\\sessions\\**")
    codexHistoryExcluded = @("**\\sessions\\**", "**\\archived_sessions\\**", "logs*.sqlite", "state_*.sqlite", ".codex-global-state.json")
    openclawHistoryExcluded = @("**\\cron\\runs\\**", "**\\media\\inbound\\**", "**\\browser\\openclaw\\user-data\\optimization_guide_model_store\\**")
    brainStateIncluded = @("*.json", "*.jsonl", "*.md", "*.txt", "*.db", "*.sqlite")
    brainStateExcluded = @("**\\restore_snapshots\\**", "**\\body\\drills\\**", "**\\tmp\\**", "*.out", "*.err", "*.log", "*.zip", "*.tmp*", "*.bak*")
    sqliteHandling = "hot backup via sqlite backup API when possible; raw copy with sidecars on fallback"
    gitBlobSoftLimitBytes = $script:GitBlobSoftLimitBytes
    gitBlobHardLimitBytes = $script:GitBlobHardLimitBytes
    largeArtifactCompression = "gzip for compressible stored artifacts at or above the git blob soft limit"
  }
  scheduledTasksPath = Join-Path $OutputRoot "scheduled-tasks.json"
  scheduledTasks = @()
}

if (-not $SnapshotOnly) {
  foreach ($item in $sourceItems) {
    $destinationPath = Join-Path $OutputRoot $item.relative
    $copyResult = if ($item.itemType -eq "file") {
      Copy-RootFile -SourcePath $item.source -DestinationPath $destinationPath -DryRunCopy:$DryRun
    }
    else {
      Copy-FilteredTree -SourceRoot $item.source -DestinationRoot $destinationPath -FilterProfile ([string]$item.filterProfile) -DryRunCopy:$DryRun
    }

    $manifest.includedTrees += [ordered]@{
      name = [string]$item.name
      kind = [string]$item.kind
      relative = [string]$item.relative
      source = [string]$item.source
      exists = [bool]$copyResult.exists
      copiedFiles = [int]$copyResult.copiedFiles
      copiedBytes = [int64]$copyResult.copiedBytes
    }
    $manifest.copiedFiles += [int]$copyResult.copiedFiles
    $manifest.copiedBytes += [int64]$copyResult.copiedBytes

    foreach ($skipped in @($copyResult.skipped)) {
      $manifest.skippedEntries += [ordered]@{
        tree = [string]$item.name
        relative = [string]$skipped.relative
        reason = [string]$skipped.reason
      }
    }

    foreach ($compressed in @($copyResult.compressedFiles)) {
      $manifest.compressedFiles += [ordered]@{
        tree = [string]$item.name
        sourceRelative = [string]$compressed.sourceRelative
        storedRelative = [string]$compressed.storedRelative
        sourceBytes = [int64]$compressed.sourceBytes
        storedBytes = [int64]$compressed.storedBytes
      }
    }

    foreach ($sqlite in @($copyResult.sqliteArtifacts)) {
      $manifest.sqliteArtifacts += [ordered]@{
        tree = [string]$item.name
        relative = [string]$sqlite.relative
        method = [string]$sqlite.method
        backupError = [string]$sqlite.backupError
        sourceBytes = [int64]$sqlite.sourceBytes
        storedFiles = @($sqlite.storedFiles)
      }
    }
  }

  $scheduledTasks = Get-ScheduledTaskSnapshot -OutputDirectory $OutputRoot -DryRunTasks:$DryRun
  $manifest.scheduledTasks = @($scheduledTasks)
}

$manifestPath = Join-Path $OutputRoot "manifest.json"
if ((-not $DryRun) -and (-not $SnapshotOnly)) {
  $scheduledTasks | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $manifest.scheduledTasksPath -Encoding UTF8
  $manifest | ConvertTo-Json -Depth 16 | Set-Content -LiteralPath $manifestPath -Encoding UTF8
}

$manifestPreview = [ordered]@{
  format = $manifest.format
  restoreCompatibilityVersion = $manifest.restoreCompatibilityVersion
  sourceRepo = $manifest.sourceRepo
  liveSnapshot = $manifest.liveSnapshot
  includedTrees = $manifest.includedTrees
  sqliteArtifacts = $manifest.sqliteArtifacts
  pathRewriteTargets = $manifest.pathRewriteTargets
  filters = $manifest.filters
  scheduledTasks = $manifest.scheduledTasks
}

[ordered]@{
  status = "PASS"
  dryRun = [bool]$DryRun
  snapshotOnly = [bool]$SnapshotOnly
  outputRoot = $OutputRoot
  manifestPath = $manifestPath
  copiedFiles = $manifest.copiedFiles
  copiedBytes = $manifest.copiedBytes
  includedTrees = $manifest.includedTrees
  sqliteArtifacts = $manifest.sqliteArtifacts
  scheduledTasks = $manifest.scheduledTasks
  liveSnapshot = $manifest.liveSnapshot
  manifestPreview = $manifestPreview
} | ConvertTo-Json -Depth 16
