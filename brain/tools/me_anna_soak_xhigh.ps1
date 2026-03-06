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
} | ConvertTo-Json -Depth 8
