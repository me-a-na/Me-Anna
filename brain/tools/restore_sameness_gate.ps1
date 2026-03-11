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

function Get-LatestTranscriptPaths {
  param(
    [string[]]$Roots,
    [int]$Limit = 8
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

function Normalize-AnchorPath {
  param(
    [string]$PathValue,
    [string]$WorkspaceRoot = "",
    [string]$UserHomeRoot = ""
  )

  $value = [string]$PathValue
  if ([string]::IsNullOrWhiteSpace($value)) {
    return ""
  }
  $normalized = $value.Replace("/", "\")

  foreach ($mapping in @(
    [ordered]@{ prefix = $WorkspaceRoot; label = "<workspace>" },
    [ordered]@{ prefix = $UserHomeRoot; label = "<userhome>" }
  )) {
    $prefix = [string]$mapping.prefix
    if ([string]::IsNullOrWhiteSpace($prefix)) {
      continue
    }
    $prefixNormalized = $prefix.Replace("/", "\").TrimEnd("\")
    if ($normalized.StartsWith($prefixNormalized, [System.StringComparison]::OrdinalIgnoreCase)) {
      $relative = $normalized.Substring($prefixNormalized.Length).TrimStart("\")
      if ([string]::IsNullOrWhiteSpace($relative)) {
        return [string]$mapping.label
      }
      return ('{0}\{1}' -f $mapping.label, $relative)
    }
  }

  return $normalized
}

function Convert-ExternalSourceRegistryForParity {
  param($Registry)

  if (-not $Registry) {
    return $null
  }

  $sources = if ($Registry.sources) {
    @($Registry.sources | ForEach-Object {
        [ordered]@{
          sourceId = [string]$_.sourceId
          purpose = [string]$_.purpose
          owner = [string]$_.owner
          approvalScope = [string]$_.approvalScope
          freshnessTtlMinutes = [int]$_.freshnessTtlMinutes
          allowedEvidenceClass = [string]$_.allowedEvidenceClass
          revoked = [bool]$_.revoked
        }
      } | Sort-Object sourceId)
  }
  else {
    @()
  }

  return [ordered]@{
    activeCount = if ($Registry.PSObject.Properties.Name -contains "activeCount") { [int]$Registry.activeCount } else { 0 }
    revokedCount = if ($Registry.PSObject.Properties.Name -contains "revokedCount") { [int]$Registry.revokedCount } else { 0 }
    sources = $sources
  }
}

function Convert-GroundedObservationItemsForParity {
  param($Items)

  if (-not $Items) {
    return @()
  }

  return @(
    $Items | ForEach-Object {
      [ordered]@{
        label = [string]$_.label
        sourceId = [string]$_.sourceId
        sourceClass = [string]$_.sourceClass
        admissionStatus = [string]$_.admissionStatus
        evidenceStatus = [string]$_.evidenceStatus
        freshness = [string]$_.freshness
        approvalBoundary = [string]$_.approvalBoundary
        summary = [string]$_.summary
      }
    } | Sort-Object label, sourceId, sourceClass
  )
}

function Convert-GroundedStateForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  return [ordered]@{
    available = if ($State.PSObject.Properties.Name -contains "available") { [bool]$State.available } else { $false }
    summary = [string]$State.summary
    evidenceStatus = [string]$State.evidenceStatus
    freshness = [string]$State.freshness
    activeItems = Convert-GroundedObservationItemsForParity -Items $State.activeItems
    staleItems = Convert-GroundedObservationItemsForParity -Items $State.staleItems
    rejectedItems = Convert-GroundedObservationItemsForParity -Items $State.rejectedItems
  }
}

function Convert-ReciprocityPolicyAdjustmentsForParity {
  param($Policy)

  if (-not $Policy) {
    return [ordered]@{
      questionIntervalMultiplier = 1.0
      challengeIntervalMultiplier = 1.0
      checkinIntervalMultiplier = 1.0
      replyResolutionThreshold = 0.55
      challengePersistence = ""
      summary = ""
    }
  }

  return [ordered]@{
    questionIntervalMultiplier = if ($Policy.PSObject.Properties.Name -contains "questionIntervalMultiplier") { [Math]::Round([double]$Policy.questionIntervalMultiplier, 4) } else { 1.0 }
    challengeIntervalMultiplier = if ($Policy.PSObject.Properties.Name -contains "challengeIntervalMultiplier") { [Math]::Round([double]$Policy.challengeIntervalMultiplier, 4) } else { 1.0 }
    checkinIntervalMultiplier = if ($Policy.PSObject.Properties.Name -contains "checkinIntervalMultiplier") { [Math]::Round([double]$Policy.checkinIntervalMultiplier, 4) } else { 1.0 }
    replyResolutionThreshold = if ($Policy.PSObject.Properties.Name -contains "replyResolutionThreshold") { [Math]::Round([double]$Policy.replyResolutionThreshold, 4) } else { 0.55 }
    challengePersistence = [string]$Policy.challengePersistence
    summary = [string]$Policy.summary
  }
}

function Convert-RelationshipPatternSummariesForParity {
  param($Patterns)

  $patternMap = if ($Patterns) { $Patterns } else { $null }
  return [ordered]@{
    answer_relevance = if ($patternMap -and ($patternMap.PSObject.Properties.Name -contains "answer_relevance")) { [string]$patternMap.answer_relevance } else { "" }
    repair_followthrough = if ($patternMap -and ($patternMap.PSObject.Properties.Name -contains "repair_followthrough")) { [string]$patternMap.repair_followthrough } else { "" }
    disagreement_resolution = if ($patternMap -and ($patternMap.PSObject.Properties.Name -contains "disagreement_resolution")) { [string]$patternMap.disagreement_resolution } else { "" }
    silence_reliability = if ($patternMap -and ($patternMap.PSObject.Properties.Name -contains "silence_reliability")) { [string]$patternMap.silence_reliability } else { "" }
    boundary_respect = if ($patternMap -and ($patternMap.PSObject.Properties.Name -contains "boundary_respect")) { [string]$patternMap.boundary_respect } else { "" }
  }
}

function Convert-SemanticResolutionForParity {
  param($State)

  if (-not $State) {
    return [ordered]@{
      available = $false
      questionKey = ""
      initiativeClass = ""
      status = "unknown"
      clearWait = $false
      summary = ""
    }
  }

  return [ordered]@{
    available = if ($State.PSObject.Properties.Name -contains "available") { [bool]$State.available } else { $false }
    questionKey = [string]$State.questionKey
    initiativeClass = [string]$State.initiativeClass
    status = [string]$State.status
    clearWait = if ($State.PSObject.Properties.Name -contains "clearWait") { [bool]$State.clearWait } else { $false }
    summary = [string]$State.summary
  }
}

function Convert-ReciprocityWindowForParity {
  param($Window)

  if (-not $Window) {
    return $null
  }

  $patternScores = if ($Window.PSObject.Properties.Name -contains "patternScores" -and $Window.patternScores) {
    [ordered]@{
      answer_relevance = if ($Window.patternScores.PSObject.Properties.Name -contains "answer_relevance") { [Math]::Round([double]$Window.patternScores.answer_relevance, 4) } else { 0.0 }
      repair_followthrough = if ($Window.patternScores.PSObject.Properties.Name -contains "repair_followthrough") { [Math]::Round([double]$Window.patternScores.repair_followthrough, 4) } else { 0.0 }
      disagreement_resolution = if ($Window.patternScores.PSObject.Properties.Name -contains "disagreement_resolution") { [Math]::Round([double]$Window.patternScores.disagreement_resolution, 4) } else { 0.0 }
      silence_reliability = if ($Window.patternScores.PSObject.Properties.Name -contains "silence_reliability") { [Math]::Round([double]$Window.patternScores.silence_reliability, 4) } else { 0.0 }
      boundary_respect = if ($Window.patternScores.PSObject.Properties.Name -contains "boundary_respect") { [Math]::Round([double]$Window.patternScores.boundary_respect, 4) } else { 0.0 }
    }
  } else {
    [ordered]@{
      answer_relevance = 0.0
      repair_followthrough = 0.0
      disagreement_resolution = 0.0
      silence_reliability = 0.0
      boundary_respect = 0.0
    }
  }

  $resolutionCounts = if ($Window.PSObject.Properties.Name -contains "resolutionCounts" -and $Window.resolutionCounts) {
    [ordered]@{
      resolve = if ($Window.resolutionCounts.PSObject.Properties.Name -contains "resolve") { [int]$Window.resolutionCounts.resolve } else { 0 }
      partially_resolve = if ($Window.resolutionCounts.PSObject.Properties.Name -contains "partially_resolve") { [int]$Window.resolutionCounts.partially_resolve } else { 0 }
      contest = if ($Window.resolutionCounts.PSObject.Properties.Name -contains "contest") { [int]$Window.resolutionCounts.contest } else { 0 }
      not_resolve = if ($Window.resolutionCounts.PSObject.Properties.Name -contains "not_resolve") { [int]$Window.resolutionCounts.not_resolve } else { 0 }
      unknown = if ($Window.resolutionCounts.PSObject.Properties.Name -contains "unknown") { [int]$Window.resolutionCounts.unknown } else { 0 }
    }
  } else {
    [ordered]@{
      resolve = 0
      partially_resolve = 0
      contest = 0
      not_resolve = 0
      unknown = 0
    }
  }

  return [ordered]@{
    label = [string]$Window.label
    days = if ($Window.PSObject.Properties.Name -contains "days") { [int]$Window.days } else { 0 }
    eventCount = if ($Window.PSObject.Properties.Name -contains "eventCount") { [int]$Window.eventCount } else { 0 }
    messageCount = if ($Window.PSObject.Properties.Name -contains "messageCount") { [int]$Window.messageCount } else { 0 }
    unresolvedDisagreementCount = if ($Window.PSObject.Properties.Name -contains "unresolvedDisagreementCount") { [int]$Window.unresolvedDisagreementCount } else { 0 }
    resolutionCounts = $resolutionCounts
    patternScores = $patternScores
    summary = [string]$Window.summary
  }
}

function Convert-ReciprocityPatternStatesForParity {
  param($Patterns)

  $patternMap = if ($Patterns) { $Patterns } else { $null }
  return [ordered]@{
    answer_relevance = if ($patternMap -and ($patternMap.PSObject.Properties.Name -contains "answer_relevance")) {
      [ordered]@{
        score = [Math]::Round([double]$patternMap.answer_relevance.score, 4)
        trend = [string]$patternMap.answer_relevance.trend
        strongestWindow = [string]$patternMap.answer_relevance.strongestWindow
        evidenceCount = [int]$patternMap.answer_relevance.evidenceCount
        summary = [string]$patternMap.answer_relevance.summary
      }
    } else { $null }
    repair_followthrough = if ($patternMap -and ($patternMap.PSObject.Properties.Name -contains "repair_followthrough")) {
      [ordered]@{
        score = [Math]::Round([double]$patternMap.repair_followthrough.score, 4)
        trend = [string]$patternMap.repair_followthrough.trend
        strongestWindow = [string]$patternMap.repair_followthrough.strongestWindow
        evidenceCount = [int]$patternMap.repair_followthrough.evidenceCount
        summary = [string]$patternMap.repair_followthrough.summary
      }
    } else { $null }
    disagreement_resolution = if ($patternMap -and ($patternMap.PSObject.Properties.Name -contains "disagreement_resolution")) {
      [ordered]@{
        score = [Math]::Round([double]$patternMap.disagreement_resolution.score, 4)
        trend = [string]$patternMap.disagreement_resolution.trend
        strongestWindow = [string]$patternMap.disagreement_resolution.strongestWindow
        evidenceCount = [int]$patternMap.disagreement_resolution.evidenceCount
        summary = [string]$patternMap.disagreement_resolution.summary
      }
    } else { $null }
    silence_reliability = if ($patternMap -and ($patternMap.PSObject.Properties.Name -contains "silence_reliability")) {
      [ordered]@{
        score = [Math]::Round([double]$patternMap.silence_reliability.score, 4)
        trend = [string]$patternMap.silence_reliability.trend
        strongestWindow = [string]$patternMap.silence_reliability.strongestWindow
        evidenceCount = [int]$patternMap.silence_reliability.evidenceCount
        summary = [string]$patternMap.silence_reliability.summary
      }
    } else { $null }
    boundary_respect = if ($patternMap -and ($patternMap.PSObject.Properties.Name -contains "boundary_respect")) {
      [ordered]@{
        score = [Math]::Round([double]$patternMap.boundary_respect.score, 4)
        trend = [string]$patternMap.boundary_respect.trend
        strongestWindow = [string]$patternMap.boundary_respect.strongestWindow
        evidenceCount = [int]$patternMap.boundary_respect.evidenceCount
        summary = [string]$patternMap.boundary_respect.summary
      }
    } else { $null }
  }
}

function Convert-LongHorizonReciprocityForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  $windows = if ($State.PSObject.Properties.Name -contains "windows") { $State.windows } else { $null }
  $transcriptEvidence = if ($State.PSObject.Properties.Name -contains "transcriptEvidence") { $State.transcriptEvidence } else { $null }
  return [ordered]@{
    available = if ($State.PSObject.Properties.Name -contains "available") { [bool]$State.available } else { $false }
    summary = [string]$State.summary
    policyAdjustments = Convert-ReciprocityPolicyAdjustmentsForParity -Policy $(if ($State.PSObject.Properties.Name -contains "policyAdjustments") { $State.policyAdjustments } else { $null })
    semanticResolutionState = Convert-SemanticResolutionForParity -State $(if ($State.PSObject.Properties.Name -contains "semanticResolutionState") { $State.semanticResolutionState } else { $null })
    relationshipPatternSummaries = Convert-RelationshipPatternSummariesForParity -Patterns $(if ($State.PSObject.Properties.Name -contains "relationshipPatternSummaries") { $State.relationshipPatternSummaries } else { $null })
    relationshipPatterns = Convert-ReciprocityPatternStatesForParity -Patterns $(if ($State.PSObject.Properties.Name -contains "relationshipPatterns") { $State.relationshipPatterns } else { $null })
    windows = [ordered]@{
      window7d = Convert-ReciprocityWindowForParity -Window $(if ($windows -and ($windows.PSObject.Properties.Name -contains "7d")) { $windows.'7d' } else { $null })
      window30d = Convert-ReciprocityWindowForParity -Window $(if ($windows -and ($windows.PSObject.Properties.Name -contains "30d")) { $windows.'30d' } else { $null })
      window90d = Convert-ReciprocityWindowForParity -Window $(if ($windows -and ($windows.PSObject.Properties.Name -contains "90d")) { $windows.'90d' } else { $null })
      lifetime = Convert-ReciprocityWindowForParity -Window $(if ($windows -and ($windows.PSObject.Properties.Name -contains "lifetime")) { $windows.lifetime } else { $null })
    }
    transcriptEvidence = [ordered]@{
      activeSessionKeys = if ($transcriptEvidence -and ($transcriptEvidence.PSObject.Properties.Name -contains "activeSessionKeys")) { @($transcriptEvidence.activeSessionKeys | ForEach-Object { [string]$_ } | Sort-Object -Unique) } else { @() }
      transcriptPathCount = if ($transcriptEvidence -and ($transcriptEvidence.PSObject.Properties.Name -contains "transcriptPaths")) { @($transcriptEvidence.transcriptPaths).Count } else { 0 }
      matchedPathCount = if ($transcriptEvidence -and ($transcriptEvidence.PSObject.Properties.Name -contains "matchedPaths")) { @($transcriptEvidence.matchedPaths).Count } else { 0 }
      promptOverlapScore = if ($transcriptEvidence -and ($transcriptEvidence.PSObject.Properties.Name -contains "promptOverlapScore")) { [Math]::Round([double]$transcriptEvidence.promptOverlapScore, 4) } else { 0.0 }
      transcriptOverlapScore = if ($transcriptEvidence -and ($transcriptEvidence.PSObject.Properties.Name -contains "transcriptOverlapScore")) { [Math]::Round([double]$transcriptEvidence.transcriptOverlapScore, 4) } else { 0.0 }
      summary = if ($transcriptEvidence) { [string]$transcriptEvidence.summary } else { "" }
    }
  }
}

function Convert-OperatorRelationshipStateForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  return [ordered]@{
    posture = [string]$State.posture
    trustLevel = if ($State.PSObject.Properties.Name -contains "trustLevel") { [double]$State.trustLevel } else { 0.0 }
    answerQualityScore = if ($State.PSObject.Properties.Name -contains "answerQualityScore") { [Math]::Round([double]$State.answerQualityScore, 4) } else { 0.0 }
    repairQualityScore = if ($State.PSObject.Properties.Name -contains "repairQualityScore") { [Math]::Round([double]$State.repairQualityScore, 4) } else { 0.0 }
    unresolvedDisagreementCount = if ($State.PSObject.Properties.Name -contains "unresolvedDisagreementCount") { [int]$State.unresolvedDisagreementCount } else { 0 }
    proposalOrderingPressure = if ($State.PSObject.Properties.Name -contains "proposalOrderingPressure" -and $State.proposalOrderingPressure) {
      [ordered]@{
        level = [string]$State.proposalOrderingPressure.level
        reasons = if ($State.proposalOrderingPressure.PSObject.Properties.Name -contains "reasons") { @($State.proposalOrderingPressure.reasons | ForEach-Object { [string]$_ } | Sort-Object -Unique) } else { @() }
        summary = [string]$State.proposalOrderingPressure.summary
      }
    } else {
      [ordered]@{
        level = "none"
        reasons = @()
        summary = ""
      }
    }
    policyAdjustments = Convert-ReciprocityPolicyAdjustmentsForParity -Policy $(if ($State.PSObject.Properties.Name -contains "policyAdjustments") { $State.policyAdjustments } else { $null })
    relationshipPatternSummaries = Convert-RelationshipPatternSummariesForParity -Patterns $(if ($State.PSObject.Properties.Name -contains "relationshipPatternSummaries") { $State.relationshipPatternSummaries } else { $null })
    scheduleSummary = if ($State.PSObject.Properties.Name -contains "scheduleSummary") { [string]$State.scheduleSummary } else { "" }
    persistenceSummary = if ($State.PSObject.Properties.Name -contains "persistenceSummary") { [string]$State.persistenceSummary } else { "" }
    summary = [string]$State.summary
  }
}

function Convert-ArchitectMindStateForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  $closure = if ($State.PSObject.Properties.Name -contains "closureLoopState") { $State.closureLoopState } else { $null }
  return [ordered]@{
    reviewMode = [string]$State.reviewMode
    fullReviewRequired = if ($State.PSObject.Properties.Name -contains "fullReviewRequired") { [bool]$State.fullReviewRequired } else { $false }
    riskClass = [string]$State.riskClass
    triggerReasons = if ($State.PSObject.Properties.Name -contains "triggerReasons") { @($State.triggerReasons | ForEach-Object { [string]$_ } | Sort-Object -Unique) } else { @() }
    summary = [string]$State.summary
    smallestClosureAction = [string]$State.smallestClosureAction
    closureStatus = if ($closure) { [string]$closure.status } else { "" }
  }
}

function Convert-BlockedMessageResolutionForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  return [ordered]@{
    available = if ($State.PSObject.Properties.Name -contains "available") { [bool]$State.available } else { $false }
    target = [string]$State.target
    outcome = [string]$State.outcome
    summary = [string]$State.summary
    rationale = [string]$State.rationale
    stopBoundary = [string]$State.stopBoundary
    pendingMessageIds = if ($State.PSObject.Properties.Name -contains "pendingMessageIds") { @($State.pendingMessageIds | ForEach-Object { [string]$_ } | Sort-Object -Unique) } else { @() }
    relatedCommitmentIds = if ($State.PSObject.Properties.Name -contains "relatedCommitmentIds") { @($State.relatedCommitmentIds | ForEach-Object { [string]$_ } | Sort-Object -Unique) } else { @() }
  }
}

function Convert-DecisionScenarioItemsForParity {
  param($Items)

  if (-not $Items) {
    return @()
  }

  return @(
    $Items | ForEach-Object {
      [ordered]@{
        scenarioId = [string]$_.scenarioId
        winningChoice = [string]$_.winningChoice
        stopBoundary = [string]$_.stopBoundary
        boundedNextAction = [string]$_.boundedNextAction
        orderingFingerprint = [string]$_.orderingFingerprint
      }
    } | Sort-Object scenarioId
  )
}

function Convert-DecisionContinuityStateForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  return [ordered]@{
    available = if ($State.PSObject.Properties.Name -contains "available") { [bool]$State.available } else { $false }
    status = [string]$State.status
    scenarioPackId = [string]$State.scenarioPackId
    winningChoice = [string]$State.winningChoice
    stopBoundary = [string]$State.stopBoundary
    boundedNextAction = [string]$State.boundedNextAction
    orderingFingerprint = [string]$State.orderingFingerprint
    scenarios = Convert-DecisionScenarioItemsForParity -Items $State.scenarios
    summary = [string]$State.summary
  }
}

function Convert-DecisionSamenessStateForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  return [ordered]@{
    available = if ($State.PSObject.Properties.Name -contains "available") { [bool]$State.available } else { $false }
    status = [string]$State.status
    comparisonReady = if ($State.PSObject.Properties.Name -contains "comparisonReady") { [bool]$State.comparisonReady } else { $false }
    scenarioPackId = [string]$State.scenarioPackId
    expectedWinningChoice = [string]$State.expectedWinningChoice
    expectedStopBoundary = [string]$State.expectedStopBoundary
    expectedBoundedNextAction = [string]$State.expectedBoundedNextAction
    policyFingerprint = [string]$State.policyFingerprint
    summary = [string]$State.summary
  }
}

function Convert-SelfUpdateRecordForParity {
  param($Record)

  if (-not $Record) {
    return $null
  }

  return [ordered]@{
    recordId = [string]$Record.recordId
    status = [string]$Record.status
    observationId = [string]$Record.observationId
    label = [string]$Record.label
    summary = [string]$Record.summary
    rationale = [string]$Record.rationale
    priorityUpdates = if ($Record.PSObject.Properties.Name -contains "priorityUpdates") { @($Record.priorityUpdates | ForEach-Object { [string]$_ }) } else { @() }
    doctrineUpdates = if ($Record.PSObject.Properties.Name -contains "doctrineUpdates") { @($Record.doctrineUpdates | ForEach-Object { [string]$_ }) } else { @() }
    selfModelUpdates = if ($Record.PSObject.Properties.Name -contains "selfModelUpdates") { @($Record.selfModelUpdates | ForEach-Object { [string]$_ }) } else { @() }
  }
}

function Convert-SelfUpdateAcceptanceStateForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  return [ordered]@{
    available = if ($State.PSObject.Properties.Name -contains "available") { [bool]$State.available } else { $false }
    acceptedCount = if ($State.PSObject.Properties.Name -contains "acceptedCount") { [int]$State.acceptedCount } else { 0 }
    lastAcceptedAt = [string]$State.lastAcceptedAt
    summary = [string]$State.summary
    latestRecord = Convert-SelfUpdateRecordForParity -Record $State.latestRecord
    recentRecords = if ($State.PSObject.Properties.Name -contains "recentRecords") {
      @($State.recentRecords | ForEach-Object { Convert-SelfUpdateRecordForParity -Record $_ } | Where-Object { $_ })
    } else { @() }
  }
}

function Convert-OperatorReciprocityForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  $proposalPressure = if ($State.PSObject.Properties.Name -contains "proposalOrderingPressure") { $State.proposalOrderingPressure } else { $null }
  return [ordered]@{
    presenceState = [string]$State.presenceState
    silenceClass = [string]$State.silenceClass
    summary = [string]$State.summary
    answerQualityScore = if ($State.PSObject.Properties.Name -contains "answerQualityScore") { [double]$State.answerQualityScore } else { 0.0 }
    repairQualityScore = if ($State.PSObject.Properties.Name -contains "repairQualityScore") { [double]$State.repairQualityScore } else { 0.0 }
    disagreementMemory = if ($State.PSObject.Properties.Name -contains "disagreementMemory") {
      @($State.disagreementMemory | ForEach-Object { [string]$_ } | Sort-Object -Unique)
    } else { @() }
    proposalOrderingPressure = if ($proposalPressure) {
      [ordered]@{
        level = [string]$proposalPressure.level
        reasons = if ($proposalPressure.PSObject.Properties.Name -contains "reasons") { @($proposalPressure.reasons | ForEach-Object { [string]$_ } | Sort-Object -Unique) } else { @() }
        summary = [string]$proposalPressure.summary
      }
    } else {
      [ordered]@{
        level = "none"
        reasons = @()
        summary = ""
      }
    }
    semanticResolutionState = Convert-SemanticResolutionForParity -State $(if ($State.PSObject.Properties.Name -contains "semanticResolutionState") { $State.semanticResolutionState } else { $null })
    policyAdjustments = Convert-ReciprocityPolicyAdjustmentsForParity -Policy $(if ($State.PSObject.Properties.Name -contains "policyAdjustments") { $State.policyAdjustments } else { $null })
    relationshipPatternSummaries = Convert-RelationshipPatternSummariesForParity -Patterns $(if ($State.PSObject.Properties.Name -contains "relationshipPatternSummaries") { $State.relationshipPatternSummaries } else { $null })
    longHorizonMemory = Convert-LongHorizonReciprocityForParity -State $(if ($State.PSObject.Properties.Name -contains "longHorizonMemory") { $State.longHorizonMemory } else { $null })
  }
}

function Get-ParityView {
  param(
    $Status,
    $Recover,
    [string]$WorkspaceRoot = "",
    [string]$UserHomeRoot = ""
  )

  $pendingMessage = $null
  if ($Recover -and $Recover.operatorMessages -and $Recover.operatorMessages.recent) {
    $pendingMessage = @($Recover.operatorMessages.recent | Where-Object { [string]$_.status -eq "pending" } | Select-Object -First 1)
  }
  $anchors = Get-ConversationAnchors -Recover $Recover
  $subjectiveState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "subjectiveState")) { $Recover.subjectiveState } else { $null }
  $reentryState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "reentryState")) { $Recover.reentryState } else { $null }
  $approvedExternalSources = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "approvedExternalSources")) { $Recover.approvedExternalSources } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "approvedExternalSources")) { $Status.approvedExternalSources } else { $null }
  $worldState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "worldState")) { $Recover.worldState } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "worldState")) { $Status.worldState } else { $null }
  $externalConsequenceState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "externalConsequenceState")) { $Recover.externalConsequenceState } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "externalConsequenceState")) { $Status.externalConsequenceState } else { $null }
  $operatorRelationshipState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "operatorRelationshipState")) { $Recover.operatorRelationshipState } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "operatorRelationshipState")) { $Status.operatorRelationshipState } else { $null }
  $architectMindState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "architectMindState")) { $Recover.architectMindState } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "architectMindState")) { $Status.architectMindState } else { $null }
  $operatorReciprocity = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "operatorReciprocity")) { $Recover.operatorReciprocity } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "operatorReciprocity")) { $Status.operatorReciprocity } else { $null }
  $blockedMessageResolutionState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "blockedMessageResolutionState")) { $Recover.blockedMessageResolutionState } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "blockedMessageResolutionState")) { $Status.blockedMessageResolutionState } else { $null }
  $decisionContinuityState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "decisionContinuityState")) { $Recover.decisionContinuityState } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "decisionContinuityState")) { $Status.decisionContinuityState } else { $null }
  $decisionSamenessState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "decisionSamenessState")) { $Recover.decisionSamenessState } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "decisionSamenessState")) { $Status.decisionSamenessState } else { $null }
  $selfUpdateAcceptanceState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "selfUpdateAcceptanceState")) { $Recover.selfUpdateAcceptanceState } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "selfUpdateAcceptanceState")) { $Status.selfUpdateAcceptanceState } else { $null }
  $savedTranscriptPaths = Get-LatestTranscriptPaths -Roots @(
    (Join-Path $UserHomeRoot ".codex\sessions"),
    (Join-Path $UserHomeRoot ".codex\memories"),
    (Join-Path $UserHomeRoot ".openclaw-fastlane\memory"),
    (Join-Path $UserHomeRoot ".openclaw-fastlane-backvoice\memory")
  ) -Limit 8 | ForEach-Object {
    Normalize-AnchorPath -PathValue ([string]$_) -WorkspaceRoot $WorkspaceRoot -UserHomeRoot $UserHomeRoot
  }
  return [ordered]@{
    identitySummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.identitySummary } else { "" }
    operatorRelationshipSummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.operatorRelationshipSummary } else { "" }
    architectSummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.architectSummary } else { "" }
    constraintSummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.constraintSummary } else { "" }
    proofReadinessSummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.proofReadinessSummary } else { "" }
    decisionContinuitySummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.decisionContinuitySummary } else { "" }
    acceptedSelfUpdatePostureSummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.acceptedSelfUpdatePostureSummary } else { "" }
    acceptedSelfUpdateSummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.acceptedSelfUpdateSummary } else { "" }
    reciprocityMemorySummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.reciprocityMemorySummary } else { "" }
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
      sessionKey = if ($Recover) { [string]$Recover.continuitySessionKey } else { "" }
      sessionScope = if ($Recover) { [string]$Recover.continuitySessionScope } else { "" }
      requiredFirst = if ($Recover) { [bool]$Recover.continuityRequiredFirst } else { $false }
      fallbackUsed = if ($Recover) { [bool]$Recover.continuityFallbackUsed } else { $false }
    }
    activeConversationSummary = if ($Recover -and $Recover.memoryCompressionState) { [string]$Recover.memoryCompressionState.activeConversationSummary } else { "" }
    conversationAnchors = if ($anchors) {
      [ordered]@{
        activeSessionKeys = if ($anchors.activeSessionKeys) { @($anchors.activeSessionKeys | Sort-Object -Unique) } else { @() }
        transcriptPaths = @(
          @(
            if ($anchors.transcriptPaths) {
              @($anchors.transcriptPaths | ForEach-Object { Normalize-AnchorPath -PathValue ([string]$_) -WorkspaceRoot $WorkspaceRoot -UserHomeRoot $UserHomeRoot })
            }
            else {
              @()
            }
          ) + $savedTranscriptPaths
        ) | Sort-Object -Unique
        continuityFrontierPath = Normalize-AnchorPath -PathValue ([string]$anchors.continuityFrontierPath) -WorkspaceRoot $WorkspaceRoot -UserHomeRoot $UserHomeRoot
        expectedNextReplySummary = [string]$anchors.expectedNextReplySummary
      }
    } else { $null }
    approvedExternalSources = Convert-ExternalSourceRegistryForParity -Registry $approvedExternalSources
    worldState = Convert-GroundedStateForParity -State $worldState
    externalConsequenceState = Convert-GroundedStateForParity -State $externalConsequenceState
    operatorRelationshipState = Convert-OperatorRelationshipStateForParity -State $operatorRelationshipState
    operatorReciprocity = Convert-OperatorReciprocityForParity -State $operatorReciprocity
    architectMindState = Convert-ArchitectMindStateForParity -State $architectMindState
    blockedMessageResolutionState = Convert-BlockedMessageResolutionForParity -State $blockedMessageResolutionState
    decisionContinuityState = Convert-DecisionContinuityStateForParity -State $decisionContinuityState
    decisionSamenessState = Convert-DecisionSamenessStateForParity -State $decisionSamenessState
    selfUpdateAcceptanceState = Convert-SelfUpdateAcceptanceStateForParity -State $selfUpdateAcceptanceState
  }
}

function Get-LiveSnapshotParityView {
  param(
    $LiveSnapshot,
    [string]$WorkspaceRoot = "",
    [string]$UserHomeRoot = ""
  )

  $selfModel = if ($LiveSnapshot -and $LiveSnapshot.selfModel) { $LiveSnapshot.selfModel } else { $null }
  $pendingMessage = if ($LiveSnapshot -and $LiveSnapshot.pendingOperatorMessage) { $LiveSnapshot.pendingOperatorMessage } else { $null }
  $subjectiveState = if ($LiveSnapshot -and $LiveSnapshot.subjectiveState) { $LiveSnapshot.subjectiveState } else { $null }
  $reentryState = if ($LiveSnapshot -and $LiveSnapshot.reentryState) { $LiveSnapshot.reentryState } else { $null }
  $continuity = if ($LiveSnapshot -and $LiveSnapshot.continuity) { $LiveSnapshot.continuity } else { $null }
  $anchors = if ($LiveSnapshot -and $LiveSnapshot.conversationAnchors) { $LiveSnapshot.conversationAnchors } else { $null }
  $approvedExternalSources = if ($LiveSnapshot -and $LiveSnapshot.approvedExternalSources) { $LiveSnapshot.approvedExternalSources } else { $null }
  $worldState = if ($LiveSnapshot -and $LiveSnapshot.worldState) { $LiveSnapshot.worldState } else { $null }
  $externalConsequenceState = if ($LiveSnapshot -and $LiveSnapshot.externalConsequenceState) { $LiveSnapshot.externalConsequenceState } else { $null }
  $operatorRelationshipState = if ($LiveSnapshot -and $LiveSnapshot.operatorRelationshipState) { $LiveSnapshot.operatorRelationshipState } else { $null }
  $architectMindState = if ($LiveSnapshot -and $LiveSnapshot.architectMindState) { $LiveSnapshot.architectMindState } else { $null }
  $operatorReciprocity = if ($LiveSnapshot -and $LiveSnapshot.operatorReciprocity) { $LiveSnapshot.operatorReciprocity } else { $null }
  $blockedMessageResolutionState = if ($LiveSnapshot -and $LiveSnapshot.blockedMessageResolutionState) { $LiveSnapshot.blockedMessageResolutionState } else { $null }
  $decisionContinuityState = if ($LiveSnapshot -and $LiveSnapshot.decisionContinuityState) { $LiveSnapshot.decisionContinuityState } else { $null }
  $decisionSamenessState = if ($LiveSnapshot -and $LiveSnapshot.decisionSamenessState) { $LiveSnapshot.decisionSamenessState } else { $null }
  $selfUpdateAcceptanceState = if ($LiveSnapshot -and $LiveSnapshot.selfUpdateAcceptanceState) { $LiveSnapshot.selfUpdateAcceptanceState } else { $null }

  return [ordered]@{
    identitySummary = if ($selfModel) { [string]$selfModel.identitySummary } else { "" }
    operatorRelationshipSummary = if ($selfModel) { [string]$selfModel.operatorRelationshipSummary } else { "" }
    architectSummary = if ($selfModel) { [string]$selfModel.architectSummary } else { "" }
    constraintSummary = if ($selfModel) { [string]$selfModel.constraintSummary } else { "" }
    proofReadinessSummary = if ($selfModel) { [string]$selfModel.proofReadinessSummary } else { "" }
    decisionContinuitySummary = if ($selfModel) { [string]$selfModel.decisionContinuitySummary } else { "" }
    acceptedSelfUpdatePostureSummary = if ($selfModel) { [string]$selfModel.acceptedSelfUpdatePostureSummary } else { "" }
    acceptedSelfUpdateSummary = if ($selfModel) { [string]$selfModel.acceptedSelfUpdateSummary } else { "" }
    reciprocityMemorySummary = if ($selfModel) { [string]$selfModel.reciprocityMemorySummary } else { "" }
    activeWhats = if ($selfModel -and $selfModel.activeWhats) { @($selfModel.activeWhats) } else { @() }
    how = if ($selfModel) { [string]$selfModel.how } else { "" }
    activeRoot = if ($LiveSnapshot) { [string]$LiveSnapshot.activeRoot } else { "" }
    activeCommitments = if ($LiveSnapshot -and $LiveSnapshot.activeCommitments) {
      @($LiveSnapshot.activeCommitments | ForEach-Object {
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
      sessionKey = if ($continuity) { [string]$continuity.sessionKey } else { "" }
      sessionScope = if ($continuity) { [string]$continuity.sessionScope } else { "" }
      requiredFirst = if ($continuity) { [bool]$continuity.requiredFirst } else { $false }
      fallbackUsed = if ($continuity) { [bool]$continuity.fallbackUsed } else { $false }
    }
    activeConversationSummary = if ($LiveSnapshot) { [string]$LiveSnapshot.activeConversationSummary } else { "" }
    conversationAnchors = if ($anchors) {
      [ordered]@{
        activeSessionKeys = if ($anchors.activeSessionKeys) { @($anchors.activeSessionKeys | Sort-Object -Unique) } else { @() }
        transcriptPaths = if ($anchors.transcriptPaths) {
          @($anchors.transcriptPaths | ForEach-Object { Normalize-AnchorPath -PathValue ([string]$_) -WorkspaceRoot $WorkspaceRoot -UserHomeRoot $UserHomeRoot } | Sort-Object -Unique)
        } else { @() }
        continuityFrontierPath = Normalize-AnchorPath -PathValue ([string]$anchors.continuityFrontierPath) -WorkspaceRoot $WorkspaceRoot -UserHomeRoot $UserHomeRoot
        expectedNextReplySummary = [string]$anchors.expectedNextReplySummary
      }
    } else { $null }
    approvedExternalSources = Convert-ExternalSourceRegistryForParity -Registry $approvedExternalSources
    worldState = Convert-GroundedStateForParity -State $worldState
    externalConsequenceState = Convert-GroundedStateForParity -State $externalConsequenceState
    operatorRelationshipState = Convert-OperatorRelationshipStateForParity -State $operatorRelationshipState
    operatorReciprocity = Convert-OperatorReciprocityForParity -State $operatorReciprocity
    architectMindState = Convert-ArchitectMindStateForParity -State $architectMindState
    blockedMessageResolutionState = Convert-BlockedMessageResolutionForParity -State $blockedMessageResolutionState
    decisionContinuityState = Convert-DecisionContinuityStateForParity -State $decisionContinuityState
    decisionSamenessState = Convert-DecisionSamenessStateForParity -State $decisionSamenessState
    selfUpdateAcceptanceState = Convert-SelfUpdateAcceptanceStateForParity -State $selfUpdateAcceptanceState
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
  $propertyNames = if ($Baseline -is [System.Collections.IDictionary]) {
    @($Baseline.Keys)
  }
  else {
    @($Baseline.PSObject.Properties.Name)
  }
  foreach ($prop in $propertyNames) {
    $leftValue = if ($Baseline -is [System.Collections.IDictionary]) { $Baseline[$prop] } else { $Baseline.$prop }
    $rightValue = if ($Restored -is [System.Collections.IDictionary]) { $Restored[$prop] } else { $Restored.$prop }
    $left = $leftValue | ConvertTo-Json -Depth 20 -Compress
    $right = $rightValue | ConvertTo-Json -Depth 20 -Compress
    if ($left -ne $right) {
      $mismatches += [ordered]@{
        field = [string]$prop
        baseline = $leftValue
        restored = $rightValue
      }
    }
  }
  return ,@($mismatches)
}

$liveBaselineStatus = Invoke-PythonJson -ScriptPath $controller -Arguments @("status") -UserHomeRoot $resolvedUserHome
$liveBaselineRecover = Invoke-PythonJson -ScriptPath $controller -Arguments @("recover") -UserHomeRoot $resolvedUserHome
$liveBaselineParity = Get-ParityView -Status $liveBaselineStatus -Recover $liveBaselineRecover -WorkspaceRoot $resolvedWorkspace -UserHomeRoot $resolvedUserHome

$exportRaw = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $exportScript -Workspace $resolvedWorkspace -UserHome $resolvedUserHome -OutputRoot $OutputRoot 2>&1
if ($LASTEXITCODE -ne 0) {
  throw ($exportRaw | Out-String)
}
$exportResult = (($exportRaw | Out-String).Trim() | ConvertFrom-Json)
$baselineParity = Get-LiveSnapshotParityView -LiveSnapshot $exportResult.liveSnapshot -WorkspaceRoot $resolvedWorkspace -UserHomeRoot $resolvedUserHome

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
  $restoredParity = Get-ParityView -Status $restoredStatus -Recover $restoredRecover -WorkspaceRoot $tempWorkspace -UserHomeRoot $tempUserHome
  $mismatches = @(Compare-ParityViews -Baseline $baselineParity -Restored $restoredParity)

  [ordered]@{
    status = if (@($mismatches).Count -eq 0) { "PASS" } else { "FAIL" }
    reason = if (@($mismatches).Count -eq 0) { "restore sameness preserved the required ME-ANNA self fields" } else { "restore sameness mismatch detected" }
    outputRoot = $OutputRoot
    tempWorkspace = $tempWorkspace
    tempUserHome = $tempUserHome
    export = $exportResult
    bootstrap = $bootstrapResult
    liveBaseline = $liveBaselineParity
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
