param(
  [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace",
  [switch]$RunSmoke
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$scriptPath = Join-Path $Workspace "brain\tools\reply_surface_tools.py"
$argsList = @($scriptPath, "--workspace", $Workspace, "review")
if ($RunSmoke) {
  $argsList += "--run-smoke"
}
& python @argsList
exit $LASTEXITCODE
