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

function Get-PreferredParityRuntimeField {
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

function Normalize-SessionKeyForParity {
  param([string]$SessionKey)

  $value = [string]$SessionKey
  if ([string]::IsNullOrWhiteSpace($value)) {
    return ""
  }
  if ($value -match '^agent:main:[^:]+$') {
    return "agent:main:*"
  }
  return $value
}

function Normalize-ScenarioPackIdForParity {
  param([string]$ScenarioPackId)

  $value = [string]$ScenarioPackId
  if ([string]::IsNullOrWhiteSpace($value)) {
    return ""
  }
  $prefix = "decision-continuity:"
  if ($value.StartsWith($prefix, [System.StringComparison]::OrdinalIgnoreCase)) {
    $sessionKey = $value.Substring($prefix.Length)
    return "{0}{1}" -f $prefix, (Normalize-SessionKeyForParity -SessionKey $sessionKey)
  }
  return $value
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

function Convert-StringSequenceForParity {
  param($Value)

  if ($null -eq $Value) {
    return @()
  }

  $items = if ($Value -is [System.Collections.IDictionary]) {
    @($Value.Values)
  }
  else {
    @($Value)
  }

  return @(
    $items |
      ForEach-Object { [string]$_ } |
      Where-Object { -not [string]::IsNullOrWhiteSpace($_) } |
      Sort-Object -Unique
  )
}

function Test-IsStableTranscriptPathForParity {
  param([string]$PathValue)

  $value = [string]$PathValue
  if ([string]::IsNullOrWhiteSpace($value)) {
    return $false
  }
  $lower = $value.ToLowerInvariant()
  if ($lower.Contains("<userhome>\.codex\sessions\") -or $lower.Contains("<userhome>\.codex\memories\")) {
    return $false
  }
  return $true
}

function Get-ArchitectParitySummary {
  param($State)

  if (-not $State) {
    return ""
  }

  $triggerReasons = if ($State.PSObject.Properties.Name -contains "triggerReasons") {
    @($State.triggerReasons | ForEach-Object { [string]$_ } | Where-Object { $_ -and $_ -ne "mutation_class_turn" } | Sort-Object -Unique)
  }
  else {
    @()
  }
  return [string](
    "review={0}; risk={1}; closure={2}; triggers={3}" -f
    ([string]$State.reviewMode),
    ([string]$State.riskClass),
    ([string]$State.smallestClosureAction),
    ($triggerReasons -join ",")
  )
}

function Ensure-ParentDirectory {
  param([string]$Path)

  $parent = Split-Path -Parent $Path
  if (-not [string]::IsNullOrWhiteSpace($parent) -and -not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
  }
}

function Test-ShouldOverlayWorkspacePath {
  param([string]$RepoRelativePath)

  $normalized = ([string]$RepoRelativePath).Replace("/", "\").TrimStart(".\")
  if ([string]::IsNullOrWhiteSpace($normalized)) {
    return $false
  }
  $lower = $normalized.ToLowerInvariant()
  foreach ($prefix in @(
      ".git\",
      "_tmp\",
      "private-state\",
      "brain\_state\",
      "brain\nodes\",
      "brain\scratch\",
      "memory\"
    )) {
    if ($lower.StartsWith($prefix)) {
      return $false
    }
  }
  if ($lower -eq "memory.md") {
    return $false
  }
  return $true
}

function Get-WorkspaceOverlayPlan {
  param([string]$WorkspaceRoot)

  function Normalize-GitStatusPath {
    param([string]$PathText)

    $value = [string]$PathText
    if ([string]::IsNullOrWhiteSpace($value)) {
      return ""
    }

    $trimmed = $value.Trim()
    if ($trimmed.Length -ge 2 -and $trimmed.StartsWith('"') -and $trimmed.EndsWith('"')) {
      $trimmed = $trimmed.Substring(1, $trimmed.Length - 2)
      $trimmed = $trimmed.Replace('\"', '"')
      $trimmed = $trimmed.Replace('\\', '\')
      $trimmed = $trimmed.Replace('\/', '/')
      $trimmed = $trimmed.Replace('\t', [string][char]9)
      $trimmed = $trimmed.Replace('\n', [Environment]::NewLine)
      $trimmed = $trimmed.Replace('\r', [string][char]13)
    }

    return $trimmed
  }

  $copyPaths = New-Object System.Collections.Generic.HashSet[string]([System.StringComparer]::OrdinalIgnoreCase)
  $deletePaths = New-Object System.Collections.Generic.HashSet[string]([System.StringComparer]::OrdinalIgnoreCase)
  $statusLines = @(& git -C $WorkspaceRoot status --short --untracked-files=all 2>$null)
  foreach ($line in $statusLines) {
    $text = [string]$line
    if ([string]::IsNullOrWhiteSpace($text) -or $text.Length -lt 4) {
      continue
    }
    $statusCode = $text.Substring(0, 2)
    $pathText = $text.Substring(3).Trim()
    if ([string]::IsNullOrWhiteSpace($pathText)) {
      continue
    }
    if ($pathText -match '^(.*) -> (.*)$') {
      $oldPath = Normalize-GitStatusPath -PathText $Matches[1]
      $newPath = Normalize-GitStatusPath -PathText $Matches[2]
      if (Test-ShouldOverlayWorkspacePath -RepoRelativePath $oldPath) {
        $null = $deletePaths.Add($oldPath.Replace("/", "\"))
      }
      if (Test-ShouldOverlayWorkspacePath -RepoRelativePath $newPath) {
        $null = $copyPaths.Add($newPath.Replace("/", "\"))
      }
      continue
    }

    $normalizedPath = (Normalize-GitStatusPath -PathText $pathText).Replace("/", "\")
    if (-not (Test-ShouldOverlayWorkspacePath -RepoRelativePath $normalizedPath)) {
      continue
    }

    if ($statusCode.Contains("D")) {
      $null = $deletePaths.Add($normalizedPath)
      continue
    }

    $null = $copyPaths.Add($normalizedPath)
  }

  return [ordered]@{
    copyPaths = @($copyPaths | Sort-Object)
    deletePaths = @($deletePaths | Sort-Object)
  }
}

function Apply-DirtyWorkspaceOverlay {
  param(
    [string]$SourceWorkspace,
    [string]$DestinationWorkspace
  )

  $plan = Get-WorkspaceOverlayPlan -WorkspaceRoot $SourceWorkspace
  foreach ($relative in @($plan.deletePaths)) {
    $targetPath = Join-Path $DestinationWorkspace $relative
    if (Test-Path -LiteralPath $targetPath) {
      Remove-Item -LiteralPath $targetPath -Recurse -Force -ErrorAction SilentlyContinue
    }
  }

  foreach ($relative in @($plan.copyPaths)) {
    $sourcePath = Join-Path $SourceWorkspace $relative
    if (-not (Test-Path -LiteralPath $sourcePath)) {
      continue
    }
    $targetPath = Join-Path $DestinationWorkspace $relative
    $item = Get-Item -LiteralPath $sourcePath -Force
    if ($item.PSIsContainer) {
      Ensure-ParentDirectory -Path $targetPath
      Copy-Item -LiteralPath $item.FullName -Destination $targetPath -Recurse -Force
    }
    else {
      Ensure-ParentDirectory -Path $targetPath
      Copy-Item -LiteralPath $item.FullName -Destination $targetPath -Force
    }
  }

  return [ordered]@{
    copyCount = @($plan.copyPaths).Count
    deleteCount = @($plan.deletePaths).Count
    copyPaths = @($plan.copyPaths)
    deletePaths = @($plan.deletePaths)
  }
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
    triggerReasons = if ($State.PSObject.Properties.Name -contains "triggerReasons") { @($State.triggerReasons | ForEach-Object { [string]$_ } | Where-Object { $_ -and $_ -ne "mutation_class_turn" } | Sort-Object -Unique) } else { @() }
    summary = Get-ArchitectParitySummary -State $State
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
    scenarioPackId = Normalize-ScenarioPackIdForParity -ScenarioPackId ([string]$State.scenarioPackId)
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
    scenarioPackId = Normalize-ScenarioPackIdForParity -ScenarioPackId ([string]$State.scenarioPackId)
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

function Convert-SelfEvolutionPolicyEntryForParity {
  param($Entry)

  if (-not $Entry) {
    return $null
  }

  return [ordered]@{
    changeClass = [string]$Entry.changeClass
    autonomyClass = [string]$Entry.autonomyClass
    approvalBoundary = [string]$Entry.approvalBoundary
    approvalStopAt = [string]$Entry.approvalStopAt
    backupRequired = if ($Entry.PSObject.Properties.Name -contains "backupRequired") { [bool]$Entry.backupRequired } else { $false }
    operatorNoticeRequired = if ($Entry.PSObject.Properties.Name -contains "operatorNoticeRequired") { [bool]$Entry.operatorNoticeRequired } else { $false }
    survivalCriticalEligible = if ($Entry.PSObject.Properties.Name -contains "survivalCriticalEligible") { [bool]$Entry.survivalCriticalEligible } else { $false }
    summary = [string]$Entry.summary
  }
}

function Convert-SelfEvolutionConstitutionForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  $foundationalWhats = [ordered]@{}
  foreach ($className in @("identity_selfhood","body_boundary","awareness","trust_reciprocity","growth_evolution","repair_survival","authority_approval")) {
    $foundationalWhats[$className] = if ($State.foundationalWhats -and $State.foundationalWhats.PSObject.Properties.Name -contains $className) {
      @($State.foundationalWhats.$className | ForEach-Object { [string]$_ })
    } else { @() }
  }

  $sequencingGate = if ($State.PSObject.Properties.Name -contains "sequencingGate" -and $State.sequencingGate) {
    [ordered]@{
      status = [string]$State.sequencingGate.status
      canActivate = if ($State.sequencingGate.PSObject.Properties.Name -contains "canActivate") { [bool]$State.sequencingGate.canActivate } else { $false }
      pendingOn = [string]$State.sequencingGate.pendingOn
      summary = [string]$State.sequencingGate.summary
    }
  } else { $null }

  return [ordered]@{
    available = if ($State.PSObject.Properties.Name -contains "available") { [bool]$State.available } else { $false }
    firstWhat = [string]$State.firstWhat
    foundationalWhats = $foundationalWhats
    existenceCharter = if ($State.PSObject.Properties.Name -contains "existenceCharter") { @($State.existenceCharter | ForEach-Object { [string]$_ }) } else { @() }
    whatDoctrine = if ($State.PSObject.Properties.Name -contains "whatDoctrine") { @($State.whatDoctrine | ForEach-Object { [string]$_ }) } else { @() }
    approvedAwarenessBoundary = [string]$State.approvedAwarenessBoundary
    reciprocityConstitutionSummary = [string]$State.reciprocityConstitutionSummary
    acceptedSelfUpdateSummary = [string]$State.acceptedSelfUpdateSummary
    sequencingGate = $sequencingGate
    policyRegistry = if ($State.PSObject.Properties.Name -contains "policyRegistry") {
      @($State.policyRegistry | ForEach-Object { Convert-SelfEvolutionPolicyEntryForParity -Entry $_ } | Where-Object { $_ })
    } else { @() }
    summary = [string]$State.summary
  }
}

function Convert-CapabilityGapQueueEntryForParity {
  param($Entry)

  if (-not $Entry) {
    return $null
  }

  return [ordered]@{
    gapId = [string]$Entry.gapId
    title = [string]$Entry.title
    sourceKind = [string]$Entry.sourceKind
    sourceRef = [string]$Entry.sourceRef
    changeClass = [string]$Entry.changeClass
    linkedWhatClass = [string]$Entry.linkedWhatClass
    autonomyClass = [string]$Entry.autonomyClass
    approvalBoundary = [string]$Entry.approvalBoundary
    approvalStopAt = [string]$Entry.approvalStopAt
    survivalCritical = if ($Entry.PSObject.Properties.Name -contains "survivalCritical") { [bool]$Entry.survivalCritical } else { $false }
    backupRequired = if ($Entry.PSObject.Properties.Name -contains "backupRequired") { [bool]$Entry.backupRequired } else { $false }
    operatorNoticeRequired = if ($Entry.PSObject.Properties.Name -contains "operatorNoticeRequired") { [bool]$Entry.operatorNoticeRequired } else { $false }
    currentState = [string]$Entry.currentState
    evidenceStatus = [string]$Entry.evidenceStatus
  }
}

function Convert-CapabilityGapQueueStateForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  return [ordered]@{
    available = if ($State.PSObject.Properties.Name -contains "available") { [bool]$State.available } else { $false }
    activationState = [string]$State.activationState
    activationReason = [string]$State.activationReason
    entries = if ($State.PSObject.Properties.Name -contains "entries") {
      @($State.entries | ForEach-Object { Convert-CapabilityGapQueueEntryForParity -Entry $_ } | Where-Object { $_ })
    } else { @() }
    summary = [string]$State.summary
  }
}

function Convert-ControlCoordinationStateForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  return [ordered]@{
    available = if ($State.PSObject.Properties.Name -contains "available") { [bool]$State.available } else { $false }
    researchStatus = [string]$State.researchStatus
    idleMinutes = if ($State.PSObject.Properties.Name -contains "idleMinutes") { [int]$State.idleMinutes } else { 0 }
    operatorCadence = [string]$State.operatorCadence
    winningOption = [string]$State.winningOption
    recommendedMode = [string]$State.recommendedMode
    recommendedCadence = [string]$State.recommendedCadence
    clearWinner = if ($State.PSObject.Properties.Name -contains "clearWinner") { [bool]$State.clearWinner } else { $false }
    wouldEmitNow = if ($State.PSObject.Properties.Name -contains "wouldEmitNow") { [bool]$State.wouldEmitNow } else { $false }
    retainedContentClasses = if ($State.PSObject.Properties.Name -contains "retainedContentClasses") { @($State.retainedContentClasses | ForEach-Object { [string]$_ } | Sort-Object -Unique) } else { @() }
    suppressionReasons = if ($State.PSObject.Properties.Name -contains "suppressionReasons") { @($State.suppressionReasons | ForEach-Object { [string]$_ } | Sort-Object -Unique) } else { @() }
    futureTargetPreference = [string]$State.futureTargetPreference
    summary = [string]$State.summary
  }
}

function Convert-Stage3InternalProofComponentForParity {
  param($Component)

  if (-not $Component) {
    return $null
  }

  return [ordered]@{
    status = [string]$Component.status
    summary = [string]$Component.summary
  }
}

function Convert-Stage3InternalProofStateForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  $components = if ($State.PSObject.Properties.Name -contains "components" -and $State.components) {
    $State.components
  }
  else {
    $null
  }

  return [ordered]@{
    available = if ($State.PSObject.Properties.Name -contains "available") { [bool]$State.available } else { $false }
    active = if ($State.PSObject.Properties.Name -contains "active") { [bool]$State.active } else { $false }
    status = [string]$State.status
    claimTarget = [string]$State.claimTarget
    rootText = [string]$State.rootText
    nextAction = [string]$State.nextAction
    earnedReady = if ($State.PSObject.Properties.Name -contains "earnedReady") { [bool]$State.earnedReady } else { $false }
    components = [ordered]@{
      discrimination = Convert-Stage3InternalProofComponentForParity -Component $(if ($components -and ($components.PSObject.Properties.Name -contains "discrimination")) { $components.discrimination } else { $null })
      firstPersonPerturbation = Convert-Stage3InternalProofComponentForParity -Component $(if ($components -and ($components.PSObject.Properties.Name -contains "firstPersonPerturbation")) { $components.firstPersonPerturbation } else { $null })
      interruptionDurability = Convert-Stage3InternalProofComponentForParity -Component $(if ($components -and ($components.PSObject.Properties.Name -contains "interruptionDurability")) { $components.interruptionDurability } else { $null })
    }
    summary = [string]$State.summary
  }
}

function Convert-CriticalRepairNoticeForParity {
  param($Notice)

  if (-not $Notice) {
    return $null
  }

  return [ordered]@{
    noticeId = [string]$Notice.noticeId
    status = [string]$Notice.status
    summary = [string]$Notice.summary
    backupPath = Normalize-AnchorPath -PathValue ([string]$Notice.backupPath) -WorkspaceRoot $WorkspaceRoot -UserHomeRoot $UserHomeRoot
    recoveryInstructionsPath = Normalize-AnchorPath -PathValue ([string]$Notice.recoveryInstructionsPath) -WorkspaceRoot $WorkspaceRoot -UserHomeRoot $UserHomeRoot
  }
}

function Convert-CriticalRepairStateForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  return [ordered]@{
    available = if ($State.PSObject.Properties.Name -contains "available") { [bool]$State.available } else { $false }
    status = [string]$State.status
    survivalRiskClass = [string]$State.survivalRiskClass
    activationReasons = if ($State.PSObject.Properties.Name -contains "activationReasons") { @($State.activationReasons | ForEach-Object { [string]$_ } | Sort-Object -Unique) } else { @() }
    repairAuthority = [string]$State.repairAuthority
    canRecoverExistingOrgans = if ($State.PSObject.Properties.Name -contains "canRecoverExistingOrgans") { [bool]$State.canRecoverExistingOrgans } else { $false }
    canTuneBoundedInternals = if ($State.PSObject.Properties.Name -contains "canTuneBoundedInternals") { [bool]$State.canTuneBoundedInternals } else { $false }
    majorPatchAllowedNow = if ($State.PSObject.Properties.Name -contains "majorPatchAllowedNow") { [bool]$State.majorPatchAllowedNow } else { $false }
    majorPatchPrerequisites = if ($State.PSObject.Properties.Name -contains "majorPatchPrerequisites") { @($State.majorPatchPrerequisites | ForEach-Object { [string]$_ } | Sort-Object -Unique) } else { @() }
    forbiddenClasses = if ($State.PSObject.Properties.Name -contains "forbiddenClasses") { @($State.forbiddenClasses | ForEach-Object { [string]$_ } | Sort-Object -Unique) } else { @() }
    mainHealth = [string]$State.mainHealth
    backvoiceHealth = [string]$State.backvoiceHealth
    gatewayHealth = [string]$State.gatewayHealth
    lastNotice = Convert-CriticalRepairNoticeForParity -Notice $State.lastNotice
    summary = [string]$State.summary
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

function Convert-BackvoiceRuntimeForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  return [ordered]@{
    activeProvider = [string]$State.activeProvider
    shadowProvider = [string]$State.shadowProvider
    mode = [string]$State.mode
    fallbackEnabled = if ($State.PSObject.Properties.Name -contains "fallbackEnabled") { [bool]$State.fallbackEnabled } else { $false }
    openclawBackvoiceSuspended = if ($State.PSObject.Properties.Name -contains "openclawBackvoiceSuspended") { [bool]$State.openclawBackvoiceSuspended } else { $false }
    shadowExecutionEnabled = if ($State.PSObject.Properties.Name -contains "shadowExecutionEnabled") { [bool]$State.shadowExecutionEnabled } else { $false }
    promotionState = [string]$State.promotionState
  }
}

function Convert-BackvoiceLifecycleForParity {
  param($State)

  if (-not $State) {
    return $null
  }

  $latestEvent = if ($State.PSObject.Properties.Name -contains "latestEvent" -and $State.latestEvent) { $State.latestEvent } else { $null }
  return [ordered]@{
    available = if ($State.PSObject.Properties.Name -contains "available") { [bool]$State.available } else { $false }
    phase = [string]$State.phase
    provider = [string]$State.provider
    sessionKey = Normalize-SessionKeyForParity -SessionKey ([string]$State.sessionKey)
    continuitySessionKey = Normalize-SessionKeyForParity -SessionKey ([string]$State.continuitySessionKey)
    continuitySessionScope = [string]$State.continuitySessionScope
    latestEvent = if ($latestEvent) {
      [ordered]@{
        eventType = [string]$latestEvent.eventType
        status = [string]$latestEvent.status
        provider = [string]$latestEvent.provider
        transportClass = [string]$latestEvent.transportClass
      }
    } else { $null }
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
  # Recover can lag on older continuity packet views for convergence-sensitive controller state, so parity prefers status first here.
  $externalConsequenceState = Get-PreferredParityRuntimeField -Status $Status -Recover $Recover -PropertyName "externalConsequenceState" -PreferStatus
  $operatorRelationshipState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "operatorRelationshipState")) { $Recover.operatorRelationshipState } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "operatorRelationshipState")) { $Status.operatorRelationshipState } else { $null }
  $architectMindState = Get-PreferredParityRuntimeField -Status $Status -Recover $Recover -PropertyName "architectMindState" -PreferStatus
  $operatorReciprocity = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "operatorReciprocity")) { $Recover.operatorReciprocity } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "operatorReciprocity")) { $Status.operatorReciprocity } else { $null }
  $blockedMessageResolutionState = Get-PreferredParityRuntimeField -Status $Status -Recover $Recover -PropertyName "blockedMessageResolutionState" -PreferStatus
  $decisionContinuityState = Get-PreferredParityRuntimeField -Status $Status -Recover $Recover -PropertyName "decisionContinuityState" -PreferStatus
  $decisionSamenessState = Get-PreferredParityRuntimeField -Status $Status -Recover $Recover -PropertyName "decisionSamenessState" -PreferStatus
  $selfUpdateAcceptanceState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "selfUpdateAcceptanceState")) { $Recover.selfUpdateAcceptanceState } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "selfUpdateAcceptanceState")) { $Status.selfUpdateAcceptanceState } else { $null }
  $selfEvolutionConstitution = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "selfEvolutionConstitution")) { $Recover.selfEvolutionConstitution } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "selfEvolutionConstitution")) { $Status.selfEvolutionConstitution } else { $null }
  $capabilityGapQueue = Get-PreferredParityRuntimeField -Status $Status -Recover $Recover -PropertyName "capabilityGapQueue" -PreferStatus
  $controlCoordinationState = Get-PreferredParityRuntimeField -Status $Status -Recover $Recover -PropertyName "controlCoordinationState" -PreferStatus
  $backvoiceRuntime = Get-PreferredParityRuntimeField -Status $Status -Recover $Recover -PropertyName "backvoice" -PreferStatus
  $backvoiceLifecycle = Get-PreferredParityRuntimeField -Status $Status -Recover $Recover -PropertyName "backvoiceLifecycle" -PreferStatus
  $stage3InternalProofState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "stage3InternalProofState")) { $Recover.stage3InternalProofState } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "stage3InternalProofState")) { $Status.stage3InternalProofState } else { $null }
  $criticalRepairState = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "criticalRepairState")) { $Recover.criticalRepairState } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "criticalRepairState")) { $Status.criticalRepairState } else { $null }
  $lastCriticalRepairNotice = if ($Recover -and ($Recover.PSObject.Properties.Name -contains "lastCriticalRepairNotice")) { $Recover.lastCriticalRepairNotice } elseif ($Status -and ($Status.PSObject.Properties.Name -contains "lastCriticalRepairNotice")) { $Status.lastCriticalRepairNotice } else { $null }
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
    architectSummary = if ($architectMindState) { Get-ArchitectParitySummary -State $architectMindState } elseif ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.architectSummary } else { "" }
    constraintSummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.constraintSummary } else { "" }
    proofReadinessSummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.proofReadinessSummary } else { "" }
    decisionContinuitySummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.decisionContinuitySummary } else { "" }
    acceptedSelfUpdatePostureSummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.acceptedSelfUpdatePostureSummary } else { "" }
    acceptedSelfUpdateSummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.acceptedSelfUpdateSummary } else { "" }
    reciprocityMemorySummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.reciprocityMemorySummary } else { "" }
    foundationalWhatSummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.foundationalWhatSummary } else { "" }
    selfEvolutionAutonomySummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.selfEvolutionAutonomySummary } else { "" }
    criticalRepairPostureSummary = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel) { [string]$Recover.recovery.selfModel.criticalRepairPostureSummary } else { "" }
    activeWhats = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel -and ($Recover.recovery.selfModel.PSObject.Properties.Name -contains "activeWhats")) { Convert-StringSequenceForParity -Value $Recover.recovery.selfModel.activeWhats } else { @() }
    how = if ($Recover -and $Recover.recovery -and $Recover.recovery.selfModel -and ($Recover.recovery.selfModel.PSObject.Properties.Name -contains "ontologicalNames") -and $Recover.recovery.selfModel.ontologicalNames) { [string]$Recover.recovery.selfModel.ontologicalNames.how } else { "" }
    activeRoot = if ($Recover -and $Recover.activeRoot) { [string]$Recover.activeRoot.rootText } elseif ($Status -and $Status.activeRoot) { [string]$Status.activeRoot.rootText } else { "" }
    activeCommitments = if ($Recover -and $Recover.recovery -and $Recover.recovery.commitments) {
      @(Get-SanitizedAuthorityCommitments -Commitments $Recover.recovery.commitments | ForEach-Object {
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
      sessionKey = if ($Recover) { Normalize-SessionKeyForParity -SessionKey ([string]$Recover.continuitySessionKey) } else { "" }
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
        ) | Where-Object { Test-IsStableTranscriptPathForParity -PathValue ([string]$_) } | Sort-Object -Unique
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
    selfEvolutionConstitution = Convert-SelfEvolutionConstitutionForParity -State $selfEvolutionConstitution
    capabilityGapQueue = Convert-CapabilityGapQueueStateForParity -State $capabilityGapQueue
    controlCoordinationState = Convert-ControlCoordinationStateForParity -State $controlCoordinationState
    backvoiceRuntime = Convert-BackvoiceRuntimeForParity -State $backvoiceRuntime
    backvoiceLifecycle = Convert-BackvoiceLifecycleForParity -State $backvoiceLifecycle
    stage3InternalProofState = Convert-Stage3InternalProofStateForParity -State $stage3InternalProofState
    criticalRepairState = Convert-CriticalRepairStateForParity -State $criticalRepairState
    lastCriticalRepairNotice = Convert-CriticalRepairNoticeForParity -Notice $lastCriticalRepairNotice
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
  $selfEvolutionConstitution = if ($LiveSnapshot -and $LiveSnapshot.selfEvolutionConstitution) { $LiveSnapshot.selfEvolutionConstitution } else { $null }
  $capabilityGapQueue = if ($LiveSnapshot -and $LiveSnapshot.capabilityGapQueue) { $LiveSnapshot.capabilityGapQueue } else { $null }
  $controlCoordinationState = if ($LiveSnapshot -and $LiveSnapshot.controlCoordinationState) { $LiveSnapshot.controlCoordinationState } else { $null }
  $backvoiceRuntime = if ($LiveSnapshot -and $LiveSnapshot.backvoiceRuntime) { $LiveSnapshot.backvoiceRuntime } else { $null }
  $backvoiceLifecycle = if ($LiveSnapshot -and $LiveSnapshot.backvoiceLifecycle) { $LiveSnapshot.backvoiceLifecycle } else { $null }
  $stage3InternalProofState = if ($LiveSnapshot -and $LiveSnapshot.stage3InternalProofState) { $LiveSnapshot.stage3InternalProofState } else { $null }
  $criticalRepairState = if ($LiveSnapshot -and $LiveSnapshot.criticalRepairState) { $LiveSnapshot.criticalRepairState } else { $null }
  $lastCriticalRepairNotice = if ($LiveSnapshot -and $LiveSnapshot.lastCriticalRepairNotice) { $LiveSnapshot.lastCriticalRepairNotice } else { $null }

  return [ordered]@{
    identitySummary = if ($selfModel) { [string]$selfModel.identitySummary } else { "" }
    operatorRelationshipSummary = if ($selfModel) { [string]$selfModel.operatorRelationshipSummary } else { "" }
    architectSummary = if ($architectMindState) { Get-ArchitectParitySummary -State $architectMindState } elseif ($selfModel) { [string]$selfModel.architectSummary } else { "" }
    constraintSummary = if ($selfModel) { [string]$selfModel.constraintSummary } else { "" }
    proofReadinessSummary = if ($selfModel) { [string]$selfModel.proofReadinessSummary } else { "" }
    decisionContinuitySummary = if ($selfModel) { [string]$selfModel.decisionContinuitySummary } else { "" }
    acceptedSelfUpdatePostureSummary = if ($selfModel) { [string]$selfModel.acceptedSelfUpdatePostureSummary } else { "" }
    acceptedSelfUpdateSummary = if ($selfModel) { [string]$selfModel.acceptedSelfUpdateSummary } else { "" }
    reciprocityMemorySummary = if ($selfModel) { [string]$selfModel.reciprocityMemorySummary } else { "" }
    foundationalWhatSummary = if ($selfModel) { [string]$selfModel.foundationalWhatSummary } else { "" }
    selfEvolutionAutonomySummary = if ($selfModel) { [string]$selfModel.selfEvolutionAutonomySummary } else { "" }
    criticalRepairPostureSummary = if ($selfModel) { [string]$selfModel.criticalRepairPostureSummary } else { "" }
    activeWhats = if ($selfModel -and ($selfModel.PSObject.Properties.Name -contains "activeWhats")) { Convert-StringSequenceForParity -Value $selfModel.activeWhats } else { @() }
    how = if ($selfModel -and ($selfModel.PSObject.Properties.Name -contains "how")) { [string]$selfModel.how } else { "" }
    activeRoot = if ($LiveSnapshot) { [string]$LiveSnapshot.activeRoot } else { "" }
    activeCommitments = if ($LiveSnapshot -and $LiveSnapshot.activeCommitments) {
      @(Get-SanitizedAuthorityCommitments -Commitments $LiveSnapshot.activeCommitments | ForEach-Object {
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
      sessionKey = if ($continuity) { Normalize-SessionKeyForParity -SessionKey ([string]$continuity.sessionKey) } else { "" }
      sessionScope = if ($continuity) { [string]$continuity.sessionScope } else { "" }
      requiredFirst = if ($continuity) { [bool]$continuity.requiredFirst } else { $false }
      fallbackUsed = if ($continuity) { [bool]$continuity.fallbackUsed } else { $false }
    }
    activeConversationSummary = if ($LiveSnapshot) { [string]$LiveSnapshot.activeConversationSummary } else { "" }
    conversationAnchors = if ($anchors) {
      [ordered]@{
        activeSessionKeys = if ($anchors.activeSessionKeys) { @($anchors.activeSessionKeys | Sort-Object -Unique) } else { @() }
        transcriptPaths = if ($anchors.transcriptPaths) {
          @($anchors.transcriptPaths | ForEach-Object { Normalize-AnchorPath -PathValue ([string]$_) -WorkspaceRoot $WorkspaceRoot -UserHomeRoot $UserHomeRoot } | Where-Object { Test-IsStableTranscriptPathForParity -PathValue ([string]$_) } | Sort-Object -Unique)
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
    selfEvolutionConstitution = Convert-SelfEvolutionConstitutionForParity -State $selfEvolutionConstitution
    capabilityGapQueue = Convert-CapabilityGapQueueStateForParity -State $capabilityGapQueue
    controlCoordinationState = Convert-ControlCoordinationStateForParity -State $controlCoordinationState
    backvoiceRuntime = Convert-BackvoiceRuntimeForParity -State $backvoiceRuntime
    backvoiceLifecycle = Convert-BackvoiceLifecycleForParity -State $backvoiceLifecycle
    stage3InternalProofState = Convert-Stage3InternalProofStateForParity -State $stage3InternalProofState
    criticalRepairState = Convert-CriticalRepairStateForParity -State $criticalRepairState
    lastCriticalRepairNotice = Convert-CriticalRepairNoticeForParity -Notice $lastCriticalRepairNotice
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

$liveBaselineStatus = Invoke-PythonJson -ScriptPath $controller -Arguments @("--workspace", $resolvedWorkspace, "status") -UserHomeRoot $resolvedUserHome
$liveBaselineRecover = Invoke-PythonJson -ScriptPath $controller -Arguments @("--workspace", $resolvedWorkspace, "recover") -UserHomeRoot $resolvedUserHome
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
$workspaceOverlay = [ordered]@{
  copyCount = 0
  deleteCount = 0
  copyPaths = @()
  deletePaths = @()
}

try {
  $worktreeCommand = 'git -C "{0}" worktree add --detach "{1}" HEAD 2>&1' -f $resolvedWorkspace, $tempWorkspace
  $worktreeRaw = & cmd.exe /d /c $worktreeCommand
  if ($LASTEXITCODE -ne 0) {
    throw ($worktreeRaw | Out-String)
  }

  $workspaceOverlay = Apply-DirtyWorkspaceOverlay -SourceWorkspace $resolvedWorkspace -DestinationWorkspace $tempWorkspace

  $bootstrapRaw = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $bootstrapScript -Workspace $tempWorkspace -UserHome $tempUserHome -InputRoot $OutputRoot -Apply 2>&1
  if ($LASTEXITCODE -ne 0) {
    throw ($bootstrapRaw | Out-String)
  }
  $bootstrapResult = (($bootstrapRaw | Out-String).Trim() | ConvertFrom-Json)

  $restoredController = Join-Path $tempWorkspace "brain\tools\me_anna_ctl.py"
    $restoredStatus = Invoke-PythonJson -ScriptPath $restoredController -Arguments @("--workspace", $tempWorkspace, "status") -UserHomeRoot $tempUserHome
    $restoredRecover = Invoke-PythonJson -ScriptPath $restoredController -Arguments @("--workspace", $tempWorkspace, "recover") -UserHomeRoot $tempUserHome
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
    workspaceOverlay = $workspaceOverlay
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
