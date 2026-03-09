param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$SessionKey = "me-anna-soak-xhigh"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$controller = Join-Path $Workspace "brain\tools\me_anna_ctl.py"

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

$stages = @()

$stages += Invoke-ControlPlaneJson -CommandArgs @("backvoice-runtime-set") -Payload @{
  mode = "codex_only"
  activeProvider = "codex"
  shadowProvider = "openclaw"
  fallbackEnabled = $false
  openclawBackvoiceSuspended = $true
  shadowExecutionEnabled = $false
}

$stages += Invoke-ControlPlaneJson -CommandArgs @("status")

$stages += Invoke-ControlPlaneJson -CommandArgs @("dream-cycle") -Payload @{
  sessionKey = $SessionKey
  force = $true
  forceSurface = $true
}

$stages += Invoke-ControlPlaneJson -CommandArgs @("idle-deliberation-drain") -Payload @{
  maxItems = 1
}

$stages += Invoke-ControlPlaneJson -CommandArgs @("curiosity-cycle") -Payload @{
  sessionKey = $SessionKey
  force = $true
  forceSurface = $true
}

$stages += Invoke-ControlPlaneJson -CommandArgs @("idle-deliberation-drain") -Payload @{
  maxItems = 1
}

$stages += Invoke-ControlPlaneJson -CommandArgs @("identity-audit") -Payload @{
  sessionKey = $SessionKey
}

$stages += Invoke-ControlPlaneJson -CommandArgs @("deliver-operator-messages") -Payload @{
  dryRun = $true
  maxItems = 5
}

$stages += Invoke-ControlPlaneJson -CommandArgs @("recover") -Payload @{
  sessionKey = $SessionKey
}

$stages += Invoke-ControlPlaneJson -CommandArgs @("status")

$recoverResult = $stages[-2].result
$finalStatus = $stages[-1].result

[ordered]@{
  sessionKey = $SessionKey
  note = "Long xhigh soak completed. Long runtime is telemetry, not failure, unless a stage returned FAIL."
  stages = @(
    $stages | ForEach-Object {
      [ordered]@{
        command = $_.command
        elapsedSeconds = $_.elapsedSeconds
        status = $_.result.status
        reason = $_.result.reason
        nextAction = $_.result.nextAction
        verificationState = $_.result.verificationState
      }
    }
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
} | ConvertTo-Json -Depth 8
