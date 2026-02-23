param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain\workspace",
  [string]$FullBackupRoot = "C:\OpenClaw Brain Backups"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $WorkspaceRoot)) {
  throw "Workspace root not found: $WorkspaceRoot"
}

$stateRoot = Join-Path $WorkspaceRoot "brain\_state"
if (-not (Test-Path $stateRoot)) {
  throw "State root not found: $stateRoot"
}

$workspaceBackups = Join-Path $WorkspaceRoot "brain\_backups"
New-Item -ItemType Directory -Path $workspaceBackups -Force | Out-Null
New-Item -ItemType Directory -Path $FullBackupRoot -Force | Out-Null

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$evidenceZip = Join-Path $workspaceBackups "control-soak-evidence-$stamp.zip"
$fullZip = Join-Path $FullBackupRoot "control-workspace-premerge-$stamp.zip"

$stageRoot = Join-Path $env:TEMP "control-soak-evidence-$stamp"
if (Test-Path $stageRoot) {
  Remove-Item -Path $stageRoot -Recurse -Force -ErrorAction SilentlyContinue
}
New-Item -ItemType Directory -Path $stageRoot -Force | Out-Null

function Copy-StatePath {
  param([Parameter(Mandatory = $true)][string]$RelativePath)

  $source = Join-Path $stateRoot $RelativePath
  if (-not (Test-Path $source)) {
    return
  }

  $target = Join-Path $stageRoot $RelativePath
  $targetParent = Split-Path -Path $target -Parent
  if ($targetParent) {
    New-Item -ItemType Directory -Path $targetParent -Force | Out-Null
  }

  if ((Get-Item $source).PSIsContainer) {
    Copy-Item -Path $source -Destination $target -Recurse -Force
  } else {
    Copy-Item -Path $source -Destination $target -Force
  }
}

$evidencePaths = @(
  "soak",
  "runs",
  "reports",
  "sqlite-soak-latest.json",
  "sqlite-shadow-parity.json",
  "session-continuity.json",
  "error-events.jsonl",
  "error-signatures.json",
  "error-policy-transitions.jsonl"
)

foreach ($rel in $evidencePaths) {
  Copy-StatePath -RelativePath $rel
}

if (Test-Path $evidenceZip) {
  Remove-Item -Path $evidenceZip -Force -ErrorAction SilentlyContinue
}
Compress-Archive -Path (Join-Path $stageRoot "*") -DestinationPath $evidenceZip -Force

if (Test-Path $fullZip) {
  Remove-Item -Path $fullZip -Force -ErrorAction SilentlyContinue
}
Compress-Archive -Path (Join-Path $WorkspaceRoot "*") -DestinationPath $fullZip -Force

Remove-Item -Path $stageRoot -Recurse -Force -ErrorAction SilentlyContinue

$result = [ordered]@{
  createdAt = (Get-Date).ToString("o")
  workspaceRoot = $WorkspaceRoot
  fullBackupRoot = $FullBackupRoot
  evidenceZip = $evidenceZip
  evidenceBytes = if (Test-Path $evidenceZip) { (Get-Item $evidenceZip).Length } else { 0 }
  fullWorkspaceZip = $fullZip
  fullWorkspaceBytes = if (Test-Path $fullZip) { (Get-Item $fullZip).Length } else { 0 }
}

$result | ConvertTo-Json -Depth 4
