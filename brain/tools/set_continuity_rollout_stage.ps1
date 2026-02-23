param(
  [ValidateSet("shadow", "canary10", "canary50", "active100")]
  [string]$Stage = "shadow",
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [string]$Profile = "fastlane",
  [switch]$RestartGateway
)

$ErrorActionPreference = "Stop"

Set-Location $WorkspaceRoot

$percent = switch ($Stage) {
  "shadow" { 0 }
  "canary10" { 10 }
  "canary50" { 50 }
  "active100" { 100 }
}

function Set-JsonConfig {
  param(
    [Parameter(Mandatory = $true)][string]$Path,
    [Parameter(Mandatory = $true)][string]$Value
  )
  if ([string]::IsNullOrWhiteSpace($Profile)) {
    & openclaw.cmd config set --json $Path $Value | Out-Null
  } else {
    & openclaw.cmd --profile $Profile config set --json $Path $Value | Out-Null
  }
}

if ([string]::IsNullOrWhiteSpace($Profile)) {
  & openclaw.cmd plugins enable brain-autorecall | Out-Null
} else {
  & openclaw.cmd --profile $Profile plugins enable brain-autorecall | Out-Null
}

Set-JsonConfig -Path "plugins.entries.brain-autorecall.config.continuitySqliteReadCanaryEnabled" -Value "true"
Set-JsonConfig -Path "plugins.entries.brain-autorecall.config.continuitySqliteReadCanaryPercent" -Value "$percent"
Set-JsonConfig -Path "plugins.entries.brain-autorecall.config.continuitySqliteReadFallbackOnZero" -Value "true"
Set-JsonConfig -Path "plugins.entries.brain-autorecall.config.continuitySqliteReadFallbackMinOverlap" -Value "1"
Set-JsonConfig -Path "plugins.entries.brain-autorecall.config.continuitySqliteReadFallbackMaxRunCountDrift" -Value "0"
Set-JsonConfig -Path "plugins.entries.brain-autorecall.config.continuitySqliteReadFallbackMaxMissingCritical" -Value "0"
Set-JsonConfig -Path "plugins.entries.brain-autorecall.config.runLogEnabled" -Value "true"

if ($RestartGateway.IsPresent) {
  if ([string]::IsNullOrWhiteSpace($Profile)) {
    & openclaw.cmd gateway restart | Out-Null
  } else {
    & openclaw.cmd --profile $Profile gateway restart | Out-Null
  }
}

if ([string]::IsNullOrWhiteSpace($Profile)) {
  $cfgRaw = & openclaw.cmd config get "plugins.entries.brain-autorecall.config"
} else {
  $cfgRaw = & openclaw.cmd --profile $Profile config get "plugins.entries.brain-autorecall.config"
}
$cfg = $cfgRaw | ConvertFrom-Json

[ordered]@{
  stage = $Stage
  continuitySqliteReadCanaryEnabled = $cfg.continuitySqliteReadCanaryEnabled
  continuitySqliteReadCanaryPercent = $cfg.continuitySqliteReadCanaryPercent
  continuitySqliteReadFallbackOnZero = $cfg.continuitySqliteReadFallbackOnZero
  continuitySqliteReadFallbackMinOverlap = $cfg.continuitySqliteReadFallbackMinOverlap
  continuitySqliteReadFallbackMaxRunCountDrift = $cfg.continuitySqliteReadFallbackMaxRunCountDrift
  continuitySqliteReadFallbackMaxMissingCritical = $cfg.continuitySqliteReadFallbackMaxMissingCritical
  runLogEnabled = $cfg.runLogEnabled
  profile = if ([string]::IsNullOrWhiteSpace($Profile)) { "default" } else { $Profile }
  gatewayRestarted = [bool]$RestartGateway.IsPresent
} | ConvertTo-Json -Depth 4
