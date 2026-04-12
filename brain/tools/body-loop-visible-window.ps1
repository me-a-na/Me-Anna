param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [switch]$Start,
  [switch]$Stop,
  [switch]$Status,
  [switch]$InstallStartup,
  [switch]$RemoveStartup,
  [switch]$StartTaskNow
)

$ErrorActionPreference = "Stop"

$workspace = [System.IO.Path]::GetFullPath($WorkspaceRoot)
$tailScript = Join-Path $workspace "brain\tools\winsw-log-persistent-window.ps1"
$bodyLogDir = Join-Path $workspace "brain\_state\body"
$winswLogDir = Join-Path $workspace "brain\_state\lifecycle\winsw\body-loop\logs"
$bodyService = Get-Service -Name "MEAnnaBodyLoop" -ErrorAction SilentlyContinue
if ($null -ne $bodyService) {
  # Once the body loop is WinSW-managed, keep the live window on current service logs
  # instead of replaying stale legacy guardian/body stdout residue from the old path.
  $logDirCsv = [string]::Join('|', @($winswLogDir))
  $patternCsv = [string]::Join('|', @("*.log"))
}
else {
  $logDirCsv = [string]::Join('|', @($bodyLogDir))
  $patternCsv = [string]::Join('|', @("body-loop-*.out", "body-loop-*.err", "*.log"))
}
$windowTitle = "OpenClaw Body Loop Live"
$taskName = "OpenClaw Body Loop Live Window"

if (-not (Test-Path -LiteralPath $tailScript)) {
  throw "Missing WinSW log window helper: $tailScript"
}

$argsList = @(
  "-NoProfile",
  "-ExecutionPolicy", "Bypass",
  "-File", $tailScript,
  "-LogDirCsv", $logDirCsv,
  "-PatternCsv", $patternCsv,
  "-WindowTitle", $windowTitle,
  "-TaskName", $taskName
)
if ($Start) { $argsList += "-Start" }
elseif ($InstallStartup) {
  $argsList += "-InstallStartup"
  if ($StartTaskNow) { $argsList += "-StartTaskNow" }
}
elseif ($RemoveStartup) { $argsList += "-RemoveStartup" }
elseif ($Stop) { $argsList += "-Stop" }
else { $argsList += "-Status" }

& "powershell.exe" @argsList
