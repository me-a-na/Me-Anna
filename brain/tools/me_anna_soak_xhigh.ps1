param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$SessionKey = "me-anna-soak-xhigh",
  [string]$CheckpointPath = "",
  [switch]$Resume
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$controller = Join-Path $Workspace "brain\tools\me_anna_ctl.py"
$defaultCheckpointPath = Join-Path $Workspace "brain\_state\me_anna_soak_latest.json"
if ([string]::IsNullOrWhiteSpace($CheckpointPath)) {
  $CheckpointPath = $defaultCheckpointPath
}

function New-StageSummary {
  param(
    [pscustomobject]$Stage
  )

  $summary = [ordered]@{
    command = $Stage.command
    elapsedSeconds = $Stage.elapsedSeconds
    status = $Stage.result.status
    reason = $Stage.result.reason
    nextAction = $Stage.result.nextAction
    verificationState = $Stage.result.verificationState
  }

  if ($null -ne $Stage.result) {
    $resultSurface = [ordered]@{}
    foreach ($name in @(
      "activeRoot",
      "wrapperFocus",
      "rootSynthesisState",
      "wrapperResolutionStatus",
      "messageReadiness",
      "bodySignals",
      "awarenessSummary",
      "sensorPressure",
      "sensorRouting",
      "importantAwarenessChanges",
      "digestReadiness",
      "digestSummary",
      "evolutionFindings",
      "evolutionProposals",
      "capabilityGapFindings",
      "sensorClassCandidates",
      "evolutionDigest",
      "maintenanceFindings",
      "maintenanceActions",
      "maintenanceState",
      "uncertaintyProfile",
      "evalScorecard"
    )) {
      if ($null -ne $Stage.result.PSObject.Properties[$name]) {
        $resultSurface[$name] = $Stage.result.$name
      }
    }
    if ($resultSurface.Count -gt 0) {
      $summary.resultSurface = $resultSurface
    }
  }

  $summary
}

function ConvertTo-LoadedStage {
  param(
    [object]$Stage
  )

  $hasNestedResult = $null -ne $Stage -and $null -ne $Stage.PSObject.Properties['result']
  $result = if ($hasNestedResult -and $null -ne $Stage.result) {
    $Stage.result
  } else {
    $Stage
  }

  $loadedResult = [ordered]@{
    status = [string]($result.status)
    reason = [string]($result.reason)
    nextAction = [string]($result.nextAction)
    verificationState = [string]($result.verificationState)
  }

  if ($null -ne $Stage -and $null -ne $Stage.PSObject.Properties['resultSurface'] -and $null -ne $Stage.resultSurface) {
    foreach ($prop in $Stage.resultSurface.PSObject.Properties) {
      $loadedResult[$prop.Name] = $prop.Value
    }
  }

  [pscustomobject]@{
    command = [string]($Stage.command)
    elapsedSeconds = [double]($Stage.elapsedSeconds)
    result = [pscustomobject]$loadedResult
  }
}

function Resolve-StageRuntimeResult {
  param(
    [pscustomobject]$StageResult,
    [string]$CommandName,
    [hashtable]$Payload = @{}
  )

  if ($null -ne $StageResult -and $null -ne $StageResult.PSObject.Properties['activeRoot']) {
    return $StageResult
  }

  (Invoke-ControlPlaneJson -CommandArgs @($CommandName) -Payload $Payload).result
}

function Write-SoakCheckpoint {
  param(
    [string]$Phase,
    [string]$Note,
    [array]$Stages,
    [hashtable]$Extra = @{}
  )

  $checkpointDir = Split-Path -Parent $CheckpointPath
  if (-not [string]::IsNullOrWhiteSpace($checkpointDir)) {
    New-Item -ItemType Directory -Path $checkpointDir -Force | Out-Null
  }

  $payload = [ordered]@{
    sessionKey = $SessionKey
    phase = $Phase
    updatedAt = [DateTime]::UtcNow.ToString("o")
    checkpointPath = $CheckpointPath
    note = $Note
    stageCount = @($Stages).Count
    stages = @(
      @($Stages) | ForEach-Object { New-StageSummary $_ }
    )
  }

  foreach ($key in $Extra.Keys) {
    $payload[$key] = $Extra[$key]
  }

  ($payload | ConvertTo-Json -Depth 8) | Set-Content -Path $CheckpointPath -Encoding UTF8
}

function Write-SoakStagePending {
  param(
    [string]$CommandName,
    [string]$Note,
    [array]$Stages
  )

  Write-SoakCheckpoint -Phase "stage_pending" -Note $Note -Stages $Stages -Extra ([ordered]@{
    nextCommand = $CommandName
    nextStageNumber = @($Stages).Count + 1
  })
}

function Load-SoakCheckpoint {
  if (-not (Test-Path $CheckpointPath)) {
    return $null
  }

  $raw = Get-Content -Path $CheckpointPath -Raw -Encoding UTF8
  if ([string]::IsNullOrWhiteSpace($raw)) {
    return $null
  }

  try {
    return ($raw | ConvertFrom-Json)
  } catch {
    throw "Existing soak checkpoint is unreadable: $CheckpointPath"
  }
}

function Invoke-ControlPlaneJson {
  param(
    [string[]]$CommandArgs,
    [hashtable]$Payload = @{},
    [string[]]$AcceptStatus = @("PASS", "WARN", "SKIP")
  )

  $json = $Payload | ConvertTo-Json -Compress -Depth 12
  $sw = [System.Diagnostics.Stopwatch]::StartNew()
  $resultText = $json | python $controller @CommandArgs
  $sw.Stop()
  if ($LASTEXITCODE -ne 0) {
    throw "Controller command failed: $($CommandArgs -join ' ')"
  }

  $result = $resultText | ConvertFrom-Json
  if ($AcceptStatus -notcontains ([string]$result.status)) {
    throw "Unexpected status '$($result.status)' for command: $($CommandArgs -join ' ')"
  }

  [pscustomobject]@{
    command = ($CommandArgs -join " ")
    elapsedSeconds = [Math]::Round($sw.Elapsed.TotalSeconds, 2)
    result = $result
  }
}

function Invoke-ControlPlaneJsonWithLockRetry {
  param(
    [string[]]$CommandArgs,
    [hashtable]$Payload = @{},
    [int]$RetryCount = 1,
    [int]$RetryDelaySeconds = 20
  )

  $attempt = 0
  while ($true) {
    $stage = Invoke-ControlPlaneJson -CommandArgs $CommandArgs -Payload $Payload
    $status = [string]$stage.result.status
    $reason = [string]$stage.result.reason
    $isLockSkip = ($status -eq "SKIP") -and ($reason -like "deliberation lock active*")
    $idleDeliberation = $stage.result.idleDeliberation
    $staleLock = ($null -ne $idleDeliberation) -and [bool]$idleDeliberation.staleLock
    $staleReason = if ($null -ne $idleDeliberation) { [string]$idleDeliberation.staleReason } else { "" }
    $recoveryRecommended = if ($null -ne $idleDeliberation) { [string]$idleDeliberation.recoveryRecommended } else { "" }
    $canAutoRecover = $isLockSkip `
      -and $staleLock `
      -and ($recoveryRecommended -eq "clear_stale_lock") `
      -and ($staleReason -like "*message_delivery_only*") `
      -and ($attempt -lt $RetryCount)

    if ($canAutoRecover) {
      $clearResult = Invoke-ControlPlaneJson -CommandArgs @("idle-deliberation-lock-clear") -Payload @{}
      $clearStatus = [string]$clearResult.result.status
      if ($clearStatus -ne "PASS") {
        return $stage
      }
      Start-Sleep -Seconds 2
      $attempt += 1
      continue
    }

    if (-not $isLockSkip -or $attempt -ge $RetryCount) {
      return $stage
    }

    Start-Sleep -Seconds $RetryDelaySeconds
    $attempt += 1
  }
}

$stages = @()
$loadedCheckpoint = $null

if ($Resume) {
  $loadedCheckpoint = Load-SoakCheckpoint
  if ($loadedCheckpoint -and [string]($loadedCheckpoint.sessionKey) -eq $SessionKey -and $loadedCheckpoint.stages) {
    $stages = @(
      @($loadedCheckpoint.stages) | ForEach-Object { ConvertTo-LoadedStage $_ }
    )
    Write-SoakCheckpoint -Phase "resume" -Note ("Resuming long xhigh soak after {0} completed stages." -f @($stages).Count) -Stages $stages
  } else {
    Write-SoakCheckpoint -Phase "start" -Note "Long xhigh soak started." -Stages $stages
  }
} else {
  Write-SoakCheckpoint -Phase "start" -Note "Long xhigh soak started." -Stages $stages
}

try {
  if (@($stages).Count -lt 1) {
    Write-SoakStagePending -CommandName "backvoice-runtime-set" -Note "Running backvoice-runtime-set." -Stages $stages
    $stages += Invoke-ControlPlaneJson -CommandArgs @("backvoice-runtime-set") -Payload @{
      mode = "codex_only"
      activeProvider = "codex"
      shadowProvider = "openclaw"
      fallbackEnabled = $false
      openclawBackvoiceSuspended = $true
      shadowExecutionEnabled = $false
    }
    Write-SoakCheckpoint -Phase "stage" -Note "Backvoice runtime pinned to codex_only." -Stages $stages
  }

  if (@($stages).Count -lt 2) {
    Write-SoakStagePending -CommandName "status" -Note "Running initial status capture." -Stages $stages
    $stages += Invoke-ControlPlaneJson -CommandArgs @("status")
    Write-SoakCheckpoint -Phase "stage" -Note "Initial status captured." -Stages $stages
  }

  if (@($stages).Count -lt 3) {
    Write-SoakStagePending -CommandName "dream-cycle" -Note "Running dream cycle." -Stages $stages
    $stages += Invoke-ControlPlaneJson -CommandArgs @("dream-cycle") -Payload @{
      sessionKey = $SessionKey
      force = $true
      forceSurface = $true
    }
    Write-SoakCheckpoint -Phase "stage" -Note "Dream cycle completed." -Stages $stages
  }

  if (@($stages).Count -lt 4) {
    Write-SoakStagePending -CommandName "idle-deliberation-drain" -Note "Running first idle deliberation drain." -Stages $stages
    $stages += Invoke-ControlPlaneJsonWithLockRetry -CommandArgs @("idle-deliberation-drain") -Payload @{
      maxItems = 1
    }
    Write-SoakCheckpoint -Phase "stage" -Note "First idle deliberation drain completed." -Stages $stages
  }

  if (@($stages).Count -lt 5) {
    Write-SoakStagePending -CommandName "curiosity-cycle" -Note "Running curiosity cycle." -Stages $stages
    $stages += Invoke-ControlPlaneJson -CommandArgs @("curiosity-cycle") -Payload @{
      sessionKey = $SessionKey
      force = $true
      forceSurface = $true
    }
    Write-SoakCheckpoint -Phase "stage" -Note "Curiosity cycle completed." -Stages $stages
  }

  if (@($stages).Count -lt 6) {
    Write-SoakStagePending -CommandName "idle-deliberation-drain" -Note "Running second idle deliberation drain." -Stages $stages
    $stages += Invoke-ControlPlaneJsonWithLockRetry -CommandArgs @("idle-deliberation-drain") -Payload @{
      maxItems = 1
    }
    Write-SoakCheckpoint -Phase "stage" -Note "Second idle deliberation drain completed." -Stages $stages
  }

  if (@($stages).Count -lt 7) {
    Write-SoakStagePending -CommandName "identity-audit" -Note "Running identity audit." -Stages $stages
    $stages += Invoke-ControlPlaneJson -CommandArgs @("identity-audit") -Payload @{
      sessionKey = $SessionKey
    }
    Write-SoakCheckpoint -Phase "stage" -Note "Identity audit completed." -Stages $stages
  }

  if (@($stages).Count -lt 8) {
    Write-SoakStagePending -CommandName "deliver-operator-messages" -Note "Running dry-run operator delivery." -Stages $stages
    $stages += Invoke-ControlPlaneJson -CommandArgs @("deliver-operator-messages") -Payload @{
      dryRun = $true
      maxItems = 5
    }
    Write-SoakCheckpoint -Phase "stage" -Note "Dry-run operator delivery completed." -Stages $stages
  }

  if (@($stages).Count -lt 9) {
    Write-SoakStagePending -CommandName "recover" -Note "Running recovery pass." -Stages $stages
    $stages += Invoke-ControlPlaneJson -CommandArgs @("recover") -Payload @{
      sessionKey = $SessionKey
    }
    Write-SoakCheckpoint -Phase "stage" -Note "Recovery pass completed." -Stages $stages
  }

  if (@($stages).Count -lt 10) {
    Write-SoakStagePending -CommandName "status" -Note "Running final status capture." -Stages $stages
    $stages += Invoke-ControlPlaneJson -CommandArgs @("status")
    Write-SoakCheckpoint -Phase "stage" -Note "Final status captured." -Stages $stages
  }

  $recoverResult = Resolve-StageRuntimeResult -StageResult $stages[-2].result -CommandName "recover" -Payload @{
    sessionKey = $SessionKey
  }
  $finalStatus = Resolve-StageRuntimeResult -StageResult $stages[-1].result -CommandName "status"

  $finalPayload = [ordered]@{
    sessionKey = $SessionKey
    note = "Long xhigh soak completed. Long runtime is telemetry, not failure, unless a stage returned FAIL."
    stages = @(
      $stages | ForEach-Object { New-StageSummary $_ }
    )
    activeRoot = $finalStatus.activeRoot
    wrapperFocus = $finalStatus.wrapperFocus
    rootSynthesisState = $finalStatus.rootSynthesisState
    wrapperResolutionStatus = $finalStatus.wrapperResolutionStatus
    messageReadiness = $finalStatus.messageReadiness
    bodySignals = $finalStatus.bodySignals
    awarenessSummary = $finalStatus.awarenessSummary
    sensorPressure = [ordered]@{
      topActive = @(
        @($finalStatus.sensorPressure.topActive) | ForEach-Object {
          [ordered]@{
            sensorClass = $_.sensorClass
            label = $_.label
            signalStrength = $_.signalStrength
            usefulnessScore = $_.usefulnessScore
            evidenceStatus = $_.evidenceStatus
          }
        }
      )
      behaviorModifiers = $finalStatus.sensorPressure.behaviorModifiers
    }
    sensorRouting = [ordered]@{
      selectedCount = @($finalStatus.sensorRouting.selected).Count
      deprioritizedCount = @($finalStatus.sensorRouting.deprioritized).Count
      deprioritizedLabels = @(
        @($finalStatus.sensorRouting.deprioritized) | Select-Object -First 5 | ForEach-Object { $_.label }
      )
    }
    awarenessCompression = [ordered]@{
      compressionQuality = $finalStatus.awarenessSummary.compressionQuality
      evidenceStatus = $finalStatus.awarenessSummary.evidenceStatus
      uncertaintyClass = $finalStatus.awarenessSummary.uncertaintyClass
      provenanceSummary = $finalStatus.awarenessSummary.provenanceSummary
      focusNarrative = $finalStatus.awarenessSummary.focusNarrative
      currentFocusRationale = $finalStatus.awarenessSummary.currentFocusRationale
      focusDrivers = $finalStatus.awarenessSummary.focusDrivers
      deprioritizedReasons = $finalStatus.awarenessSummary.deprioritizedReasons
      blindSpots = $finalStatus.awarenessSummary.blindSpots
    }
    importantAwarenessChanges = $finalStatus.importantAwarenessChanges
    digestReadiness = $finalStatus.digestReadiness
    digestSummary = $finalStatus.digestSummary
    evolutionFindings = $finalStatus.evolutionFindings
    evolutionProposals = @(
      @($finalStatus.evolutionProposals) | ForEach-Object {
        [ordered]@{
          proposalClass = $_.proposalClass
          proposalPriority = $_.proposalPriority
          evidenceBasis = $_.evidenceBasis
          boundedNextAction = $_.boundedNextAction
          approvalRequired = $_.approvalRequired
          externalDependency = $_.externalDependency
        }
      }
    )
    capabilityGapFindings = $finalStatus.capabilityGapFindings
    sensorClassCandidates = $finalStatus.sensorClassCandidates
    evolutionDigest = $finalStatus.evolutionDigest
    evolutionProposalExplainability = [ordered]@{
      topProposalNarrative = $finalStatus.evolutionDigest.topProposalNarrative
      approvalBoundary = $finalStatus.evolutionDigest.approvalBoundary
      focusSelectionPolicy = $finalStatus.sensorPressure.behaviorModifiers.focusSelectionPolicy
      whyNow = $finalStatus.sensorPressure.behaviorModifiers.whyNow
    }
    maintenanceFindings = $finalStatus.maintenanceFindings
    maintenanceActions = $finalStatus.maintenanceActions
    maintenanceState = $finalStatus.maintenanceState
    uncertaintyProfile = $finalStatus.uncertaintyProfile
    evalScorecard = $finalStatus.evalScorecard
    recoveryAwareness = [ordered]@{
      awarenessSummary = $recoverResult.awarenessSummary
      digestSummary = $recoverResult.digestSummary
      evolutionDigest = $recoverResult.evolutionDigest
      sensorPressure = $recoverResult.sensorPressure
      evolutionProposals = $recoverResult.evolutionProposals
    }
  }

  Write-SoakCheckpoint -Phase "final" -Note "Long xhigh soak completed." -Stages $stages -Extra $finalPayload
  $finalPayload | ConvertTo-Json -Depth 8
} catch {
  Write-SoakCheckpoint -Phase "error" -Note $_.Exception.Message -Stages $stages -Extra @{ error = $_.Exception.Message }
  throw
}
