param(
  [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$scriptPath = Join-Path $Workspace "brain\tools\reply_surface_tools.py"
& python $scriptPath --workspace $Workspace smoke
exit $LASTEXITCODE
