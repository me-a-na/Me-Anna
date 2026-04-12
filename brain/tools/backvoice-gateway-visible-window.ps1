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
$logDir = Join-Path $workspace "brain\_state\lifecycle\winsw\backvoice-gateway\logs"
$windowTitle = "OpenClaw Backvoice Gateway Live"
$taskName = "OpenClaw Backvoice Gateway Live Window"

if (-not (Test-Path -LiteralPath $tailScript)) {
  throw "Missing WinSW log window helper: $tailScript"
}

$argsList = @(
  "-NoProfile",
  "-ExecutionPolicy", "Bypass",
  "-File", $tailScript,
  "-LogDir", $logDir,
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
