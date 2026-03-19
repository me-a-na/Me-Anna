param(
  [Parameter(ValueFromRemainingArguments = $true)]
  [string[]]$OpenClawArgs
)

$ErrorActionPreference = "Stop"

function Get-WorkspaceRoot {
  return (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
}

function Get-ConfiguredPrimaryModel {
  $configCandidates = @()

  if (-not [string]::IsNullOrWhiteSpace($env:OPENCLAW_CONFIG_PATH)) {
    $configCandidates += $env:OPENCLAW_CONFIG_PATH
  }

  if (-not [string]::IsNullOrWhiteSpace($env:OPENCLAW_STATE_DIR)) {
    $configCandidates += (Join-Path $env:OPENCLAW_STATE_DIR "openclaw.json")
  }

  if (-not [string]::IsNullOrWhiteSpace($HOME)) {
    $configCandidates += (Join-Path $HOME ".openclaw-fastlane\openclaw.json")
  }

  foreach ($configPath in ($configCandidates | Select-Object -Unique)) {
    if (-not (Test-Path -LiteralPath $configPath)) {
      continue
    }

    try {
      $config = Get-Content -LiteralPath $configPath -Raw | ConvertFrom-Json
      $primaryModel = [string]$config.agents.defaults.model.primary
      if (-not [string]::IsNullOrWhiteSpace($primaryModel)) {
        return $primaryModel
      }
    } catch {
      continue
    }
  }

  return ""
}

function Test-WorkspaceRuntimeSupportsModel {
  param(
    [Parameter(Mandatory = $true)]
    [string]$RuntimeRoot,

    [Parameter(Mandatory = $true)]
    [string]$ModelRef
  )

  if ([string]::IsNullOrWhiteSpace($ModelRef)) {
    return $true
  }

  $distPath = Join-Path $RuntimeRoot "node_modules\openclaw\dist"
  if (-not (Test-Path -LiteralPath $distPath)) {
    return $false
  }

  $patterns = @(
    "extensionAPI.js",
    "loader-*.js",
    "reply-*.js",
    "pi-embedded-helpers-*.js",
    "auth-profiles-*.js",
    "model-selection-*.js"
  )

  $candidateFiles = @()
  foreach ($pattern in $patterns) {
    $candidateFiles += Get-ChildItem -Path $distPath -Filter $pattern -File -ErrorAction SilentlyContinue
  }

  if ($candidateFiles.Count -eq 0) {
    return $false
  }

  return [bool](Select-String -Path ($candidateFiles.FullName | Select-Object -Unique) -SimpleMatch -Pattern $ModelRef -Quiet -ErrorAction SilentlyContinue)
}

function Get-PreferredCliPath {
  $workspaceRoot = Get-WorkspaceRoot
  $workspaceRuntimeRoot = Join-Path $workspaceRoot "vendor\openclaw-runtime"
  $workspaceCliPath = Join-Path (Get-WorkspaceRoot) "vendor\openclaw-runtime\node_modules\.bin\openclaw.cmd"
  $runtimePreference = [string]$env:OPENCLAW_FASTLANE_RUNTIME
  $primaryModel = Get-ConfiguredPrimaryModel
  $workspaceRuntimeUsable = $false

  if (Test-Path -LiteralPath $workspaceCliPath) {
    $workspaceRuntimeUsable = Test-WorkspaceRuntimeSupportsModel -RuntimeRoot $workspaceRuntimeRoot -ModelRef $primaryModel
  }

  if ($runtimePreference -eq "workspace") {
    if (-not (Test-Path -LiteralPath $workspaceCliPath)) {
      throw "Workspace runtime was requested explicitly, but '$workspaceCliPath' does not exist."
    }

    if (-not $workspaceRuntimeUsable) {
      throw "Workspace runtime was requested explicitly, but it does not support the configured primary model '$primaryModel'."
    }
  }

  if ($runtimePreference -ne "global" -and (Test-Path -LiteralPath $workspaceCliPath) -and $workspaceRuntimeUsable) {
    return [ordered]@{
      mode = "workspace_pinned"
      path = $workspaceCliPath
    }
  }

  if ([string]::IsNullOrWhiteSpace($env:APPDATA)) {
    throw "APPDATA is not set; cannot resolve the global OpenClaw CLI fallback."
  }

  $globalCliPath = Join-Path $env:APPDATA "npm\openclaw.cmd"
  if (Test-Path -LiteralPath $globalCliPath) {
    return [ordered]@{
      mode = if ($runtimePreference -eq "global") { "global_forced" } elseif (Test-Path -LiteralPath $workspaceCliPath) { "global_fallback_model_compat" } else { "global_fallback" }
      path = $globalCliPath
    }
  }

  throw "No usable OpenClaw CLI found. Expected workspace runtime at '$workspaceCliPath' or global fallback at '$globalCliPath'."
}

if ($OpenClawArgs -contains "--profile") {
  throw "openclaw-fastlane-cli.ps1 always uses --profile fastlane; do not pass --profile explicitly."
}

$cli = Get-PreferredCliPath
& $cli.path --profile fastlane @OpenClawArgs
$exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
exit $exitCode
