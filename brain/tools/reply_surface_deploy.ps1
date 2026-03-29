param(
  [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace",
  [switch]$SkipRestart
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$scriptPath = Join-Path $Workspace "brain\tools\reply_surface_tools.py"
$argsList = @($scriptPath, "--workspace", $Workspace, "deploy")
if ($SkipRestart) {
  $argsList += "--skip-restart"
}
& python @argsList
exit $LASTEXITCODE
