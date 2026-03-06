param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$controller = Join-Path $Workspace "brain\tools\me_anna_ctl.py"
$codexBridge = Join-Path $Workspace "brain\tools\codex_backvoice_query.py"
$codexIdleBridge = Join-Path $Workspace "brain\tools\codex_idle_query.py"
$notifyHelper = Join-Path $Workspace "brain\tools\me_anna_notify.py"
$fastRegression = Join-Path $Workspace "brain\tools\me_anna_regression.ps1"
$soakRegression = Join-Path $Workspace "brain\tools\me_anna_soak_xhigh.ps1"
$exportPrivateState = Join-Path $Workspace "brain\tools\export_private_state.ps1"
$restorePrivateState = Join-Path $Workspace "brain\tools\restore_private_state.ps1"
$tsconfig = Join-Path $Workspace ".openclaw\extensions\brain-autorecall\tsconfig.validate.json"
$vendorRoot = Join-Path $Workspace "vendor\openclaw-src"
$skillValidator = "C:\Users\Ceausexu\.codex\skills\.system\skill-creator\scripts\quick_validate.py"
$skillPath = Join-Path $Workspace "skills\me-anna-backvoice"
$idleSkillPath = Join-Path $Workspace "skills\me-anna-idle-cognition"
$installedIdleSkillPath = "C:\Users\Ceausexu\.codex\skills\me-anna-idle-cognition"
$curiosityAutomation = "C:\Users\Ceausexu\.codex\automations\me-anna-curiosity-cycle\automation.toml"
$dreamAutomation = "C:\Users\Ceausexu\.codex\automations\me-anna-dream-cycle\automation.toml"

function Invoke-Step {
  param(
    [string]$Name,
    [scriptblock]$Action
  )

  Write-Host "== $Name =="
  & $Action
  if ($LASTEXITCODE -ne 0) {
    throw "$Name failed with exit code $LASTEXITCODE"
  }
}

Invoke-Step "Python syntax" { python -m py_compile $controller }
Invoke-Step "Codex bridge syntax" { python -m py_compile $codexBridge }
Invoke-Step "Codex idle bridge syntax" { python -m py_compile $codexIdleBridge }
Invoke-Step "Notify helper syntax" { python -m py_compile $notifyHelper }
Invoke-Step "Regression and backup scripts exist" {
  foreach ($path in @($fastRegression, $soakRegression, $exportPrivateState, $restorePrivateState)) {
    if (-not (Test-Path $path)) { throw "Missing script: $path" }
  }
}
Invoke-Step "Control plane status" { python $controller status | Out-Host }
Invoke-Step "Backvoice skill validate" { python $skillValidator $skillPath }
Invoke-Step "Idle cognition skill validate" { python $skillValidator $idleSkillPath }
Invoke-Step "Installed idle skill exists" { if (-not (Test-Path $installedIdleSkillPath)) { throw "Installed idle skill missing: $installedIdleSkillPath" } }
Invoke-Step "Idle automations exist" {
  if (-not (Test-Path $curiosityAutomation)) { throw "Missing automation: $curiosityAutomation" }
  if (-not (Test-Path $dreamAutomation)) { throw "Missing automation: $dreamAutomation" }
}

Push-Location $vendorRoot
try {
  Invoke-Step "Plugin TypeScript compile" { corepack pnpm exec tsc -p $tsconfig }
} finally {
  Pop-Location
}

Write-Host "Validation passed."
