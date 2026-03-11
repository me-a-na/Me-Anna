param(
  [Parameter(ValueFromRemainingArguments = $true)]
  [string[]]$OpenClawArgs
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($env:APPDATA)) {
  throw "APPDATA is not set; cannot resolve the installed global OpenClaw CLI."
}

$globalCliPath = Join-Path $env:APPDATA "npm\openclaw.cmd"
if (-not (Test-Path -LiteralPath $globalCliPath)) {
  throw "Global OpenClaw CLI not found at '$globalCliPath'."
}

if ($OpenClawArgs -contains "--profile") {
  throw "openclaw-fastlane-cli.ps1 always uses --profile fastlane; do not pass --profile explicitly."
}

& $globalCliPath --profile fastlane @OpenClawArgs
$exitCode = if ($null -ne $LASTEXITCODE) { [int]$LASTEXITCODE } else { 0 }
exit $exitCode
