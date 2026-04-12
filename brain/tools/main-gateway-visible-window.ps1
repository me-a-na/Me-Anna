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
$winswLogDir = Join-Path $workspace "brain\_state\lifecycle\winsw\main-gateway\logs"
$gatewayLogDir = "C:\tmp\openclaw"
$logDirCsv = [string]::Join('|', @($winswLogDir, $gatewayLogDir))
$windowTitle = "OpenClaw Main Gateway Live"
$taskName = "OpenClaw Main Gateway Live Window"

if (-not (Test-Path -LiteralPath $tailScript)) {
  throw "Missing WinSW log window helper: $tailScript"
}

$argsList = @(
  "-NoProfile",
  "-ExecutionPolicy", "Bypass",
  "-File", $tailScript,
  "-LogDirCsv", $logDirCsv,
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
