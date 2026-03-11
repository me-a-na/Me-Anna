param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$UserHome = $env:USERPROFILE,
  [switch]$Cleanup = $true
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false

$resolvedWorkspace = (Resolve-Path -LiteralPath $Workspace).Path
$resolvedUserHome = (Resolve-Path -LiteralPath $UserHome).Path
$restoreGate = Join-Path $resolvedWorkspace "brain\tools\restore_sameness_gate.ps1"
$bootstrap = Join-Path $resolvedWorkspace "brain\tools\bootstrap_me_anna_from_repo.ps1"
$drillScript = Join-Path $resolvedWorkspace "brain\tools\me_anna_subjective_state_drill.py"
$soakScript = Join-Path $resolvedWorkspace "brain\tools\me_anna_soak_xhigh.ps1"
$closeoutScript = Join-Path $resolvedWorkspace "brain\tools\control_post_soak_closeout.py"
$reportsRoot = Join-Path $resolvedWorkspace "brain\_state\reports"
New-Item -ItemType Directory -Path $reportsRoot -Force | Out-Null

function Convert-ToJsonResult {
  param(
    [object]$RawValue
  )

  $text = ($RawValue | Out-String).Trim()
  if ([string]::IsNullOrWhiteSpace($text)) {
    throw "JSON command returned no output."
  }

  try {
    return ($text | ConvertFrom-Json)
  }
  catch {
    $candidate = @(
      $text -split "`r?`n" |
        Where-Object { -not [string]::IsNullOrWhiteSpace($_) } |
        Where-Object { ($_.TrimStart()).StartsWith("{") -or ($_.TrimStart()).StartsWith("[") }
    ) | Select-Object -Last 1
    if (-not $candidate) {
      throw
    }
    return ($candidate | ConvertFrom-Json)
  }
}

function Get-ResultStatus {
  param(
    [AllowNull()]
    [object]$Value,
    [string]$Label = "result"
  )

  $candidate = $Value
  while ($candidate -is [System.Array]) {
    $items = @($candidate)
    if ($items.Count -eq 0) {
      throw ("{0} returned an empty array." -f $Label)
    }
    $withStatus = @(
      $items |
        Where-Object {
          $item = $_
          $null -ne $item -and
          $null -ne $item.PSObject -and
          ($item.PSObject.Properties.Name -contains "status")
        }
    )
    if ($withStatus.Count -gt 0) {
      $candidate = $withStatus[-1]
    }
    else {
      $candidate = $items[-1]
    }
  }

  if ($null -eq $candidate) {
    throw ("{0} returned null." -f $Label)
  }
  if ($candidate -is [string]) {
    $candidate = Convert-ToJsonResult -RawValue $candidate
  }

  $properties = @()
  if ($null -ne $candidate.PSObject) {
    $properties = @($candidate.PSObject.Properties.Name)
  }
  if ($properties -contains "status") {
    return [string]$candidate.status
  }
  if ($properties -contains "stages") {
    $phase = ""
    if ($properties -contains "phase") {
      $phase = [string]$candidate.phase
    }
    $stageStatuses = @(
      @($candidate.stages) |
        ForEach-Object {
          if ($null -ne $_) {
            $stage = $_
            if ($null -ne $stage.PSObject.Properties["status"]) {
              [string]$stage.status
            }
            elseif ($null -ne $stage.PSObject.Properties["result"] -and $null -ne $stage.result -and $null -ne $stage.result.PSObject.Properties["status"]) {
              [string]$stage.result.status
            }
          }
        } |
        Where-Object { -not [string]::IsNullOrWhiteSpace($_) }
    )
    if ($stageStatuses -contains "FAIL" -or $phase -eq "error") {
      return "FAIL"
    }
    if ($stageStatuses.Count -gt 0 -and ($phase -eq "final" -or [string]::IsNullOrWhiteSpace($phase))) {
      return "PASS"
    }
  }

  $shape = if ($properties.Count -gt 0) {
    $properties -join ", "
  }
  elseif ($null -ne $candidate.GetType()) {
    $candidate.GetType().FullName
  }
  else {
    "<unknown>"
  }
  throw ('{0} did not expose a status property. Shape: {1}' -f $Label, $shape)
}

function Invoke-PythonJson {
  param(
    [string]$ScriptPath,
    [string[]]$Arguments,
    [string]$UserHomeRoot = ""
  )

  $originalUserProfile = $env:USERPROFILE
  $originalHome = $env:HOME
  try {
    if (-not [string]::IsNullOrWhiteSpace($UserHomeRoot)) {
      $env:USERPROFILE = $UserHomeRoot
      $env:HOME = $UserHomeRoot
    }
    $raw = & python $ScriptPath @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) {
      throw ($raw | Out-String)
    }
    return (Convert-ToJsonResult -RawValue $raw)
  }
  finally {
    $env:USERPROFILE = $originalUserProfile
    $env:HOME = $originalHome
  }
}

function Invoke-PowerShellJson {
  param(
    [string]$ScriptPath,
    [string[]]$Arguments,
    [string]$UserHomeRoot = ""
  )

  $originalUserProfile = $env:USERPROFILE
  $originalHome = $env:HOME
  try {
    if (-not [string]::IsNullOrWhiteSpace($UserHomeRoot)) {
      $env:USERPROFILE = $UserHomeRoot
      $env:HOME = $UserHomeRoot
    }
    $raw = & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $ScriptPath @Arguments 2>&1
    if ($LASTEXITCODE -ne 0) {
      throw ($raw | Out-String)
    }
    return (Convert-ToJsonResult -RawValue $raw)
  }
  finally {
    $env:USERPROFILE = $originalUserProfile
    $env:HOME = $originalHome
  }
}

function Invoke-VerifiedTurnEndProof {
  param(
    [string]$WorkspaceRoot,
    [string]$UserHomeRoot
  )

  $controller = Join-Path $WorkspaceRoot "brain\tools\me_anna_ctl.py"
  $script = @'
import argparse
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import uuid
from datetime import datetime, timezone

parser = argparse.ArgumentParser()
parser.add_argument("--workspace", required=True)
parser.add_argument("--user-home", required=True)
args = parser.parse_args()

workspace = pathlib.Path(args.workspace).resolve()
module_path = workspace / "brain" / "tools" / "me_anna_ctl.py"
spec = importlib.util.spec_from_file_location("me_anna_ctl", module_path)
if spec is None or spec.loader is None:
    raise SystemExit("Unable to load me_anna_ctl.py")
ctl = importlib.util.module_from_spec(spec)
sys.modules["me_anna_ctl"] = ctl
spec.loader.exec_module(ctl)

conn = ctl.connect_db(workspace)
policy = ctl.load_policy(workspace)
runtime = ctl.ensure_runtime_defaults(ctl.load_runtime_state(conn, policy))
turn_id = f"subjective-proof-turn-end-{uuid.uuid4().hex[:12]}"
session_key = "me-anna-subjective-proof-turn-end"
created_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
plan = {
    "turnId": turn_id,
    "sessionKey": session_key,
    "agentId": "main",
    "turnMode": "analysis",
    "authorityClass": "safe_prepare",
    "verificationState": "pending",
    "promptHash": ctl.text_hash("Subjective-state proof frontier refresh"),
    "promptPreview": "Subjective-state proof frontier refresh",
    "planSummary": "Refresh the frontier after subjective-state proof",
    "nextAction": "refresh the live continuity frontier after the proof",
    "recoveryMode": False,
    "createdAt": created_at,
    "updatedAt": created_at,
}
ctl.upsert_turn_plan(conn, plan)
ctl.save_runtime_state(conn, runtime)
conn.close()

payload = {
    "turnId": turn_id,
    "sessionKey": session_key,
    "success": True,
    "toolNames": ["subjective_state_proof"],
    "assistantText": "Subjective-state proof verified turn end.",
    "prompt": "Refresh the live continuity frontier after the subjective-state proof.",
}
env = {**os.environ, "USERPROFILE": args.user_home, "HOME": args.user_home}
proc = subprocess.run(
    [sys.executable, str(module_path), "--workspace", str(workspace), "turn-end"],
    input=json.dumps(payload, ensure_ascii=True),
    capture_output=True,
    text=True,
    encoding="utf-8",
    errors="replace",
    env=env,
)
if proc.returncode != 0:
    raise SystemExit(proc.stderr or proc.stdout)
print(proc.stdout.strip())
'@
  $originalUserProfile = $env:USERPROFILE
  $originalHome = $env:HOME
  try {
    $env:USERPROFILE = $UserHomeRoot
    $env:HOME = $UserHomeRoot
    $raw = $script | python - --workspace $WorkspaceRoot --user-home $UserHomeRoot 2>&1
    if ($LASTEXITCODE -ne 0) {
      throw ($raw | Out-String)
    }
    return (Convert-ToJsonResult -RawValue $raw)
  }
  finally {
    $env:USERPROFILE = $originalUserProfile
    $env:HOME = $originalHome
  }
}

$tempRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("me-anna-subjective-proof-{0}" -f ([guid]::NewGuid().ToString("N")))
$tempWorkspace = Join-Path $tempRoot "workspace"
$tempUserHome = Join-Path $tempRoot "userhome"
New-Item -ItemType Directory -Path $tempRoot -Force | Out-Null
New-Item -ItemType Directory -Path $tempUserHome -Force | Out-Null

$drills = $null
$turnEndProof = $null
$restoreResult = $null
$soakResult = $null
$closeoutResult = $null
$reportPath = $null

try {
  $worktreeCommand = 'git -C "{0}" worktree add --detach "{1}" HEAD 2>&1' -f $resolvedWorkspace, $tempWorkspace
  $worktreeRaw = & cmd.exe /d /c $worktreeCommand
  if ($LASTEXITCODE -ne 0) {
    throw ($worktreeRaw | Out-String)
  }

  foreach ($relative in @(
    "brain\tools\me_anna_ctl.py",
    "brain\tools\me_anna_subjective_state_drill.py",
    "brain\tools\run_me_anna_subjective_state_proof.ps1",
    "brain\tools\create_machine_forensic_backup.ps1",
    "brain\tools\restore_sameness_gate.ps1",
    "brain\tools\export_private_state.ps1",
    "brain\tools\bootstrap_me_anna_from_repo.ps1",
    "brain\tools\me_anna_soak_xhigh.ps1",
    "brain\tools\control_post_soak_closeout.py"
  )) {
    $sourcePath = Join-Path $resolvedWorkspace $relative
    if (-not (Test-Path -LiteralPath $sourcePath)) {
      continue
    }
    $targetPath = Join-Path $tempWorkspace $relative
    $targetDir = Split-Path -Parent $targetPath
    if (-not (Test-Path -LiteralPath $targetDir)) {
      New-Item -ItemType Directory -Path $targetDir -Force | Out-Null
    }
    Copy-Item -LiteralPath $sourcePath -Destination $targetPath -Force
  }

  Invoke-PowerShellJson -ScriptPath $bootstrap -Arguments @("-Workspace", $tempWorkspace, "-UserHome", $tempUserHome, "-InputRoot", (Join-Path $tempWorkspace "private-state\full-save"), "-Apply") -UserHomeRoot $tempUserHome | Out-Null
  $drills = Invoke-PythonJson -ScriptPath (Join-Path $tempWorkspace "brain\tools\me_anna_subjective_state_drill.py") -Arguments @("--workspace", $tempWorkspace, "--user-home", $tempUserHome) -UserHomeRoot $tempUserHome

  Invoke-PowerShellJson -ScriptPath $bootstrap -Arguments @("-Workspace", $tempWorkspace, "-UserHome", $tempUserHome, "-InputRoot", (Join-Path $tempWorkspace "private-state\full-save"), "-Apply") -UserHomeRoot $tempUserHome | Out-Null
  $turnEndProof = Invoke-VerifiedTurnEndProof -WorkspaceRoot $tempWorkspace -UserHomeRoot $tempUserHome
  $restoreResult = Invoke-PowerShellJson -ScriptPath (Join-Path $tempWorkspace "brain\tools\restore_sameness_gate.ps1") -Arguments @("-Workspace", $tempWorkspace, "-UserHome", $tempUserHome) -UserHomeRoot $tempUserHome
  $soakResult = Invoke-PowerShellJson -ScriptPath (Join-Path $tempWorkspace "brain\tools\me_anna_soak_xhigh.ps1") -Arguments @("-Workspace", $tempWorkspace, "-SessionKey", "me-anna-subjective-state-proof-soak") -UserHomeRoot $tempUserHome
  $closeoutResult = Invoke-PythonJson -ScriptPath (Join-Path $tempWorkspace "brain\tools\control_post_soak_closeout.py") -Arguments @("--control-workspace", $tempWorkspace, "--tools-workspace", $tempWorkspace, "--stage", "active", "--write-report") -UserHomeRoot $tempUserHome

  $drillsStatus = Get-ResultStatus -Value $drills -Label "drills"
  $turnEndStatus = Get-ResultStatus -Value $turnEndProof -Label "turnEndProof"
  $restoreStatus = Get-ResultStatus -Value $restoreResult -Label "restoreSameness"
  $soakStatus = Get-ResultStatus -Value $soakResult -Label "soak"
  $closeoutStatus = Get-ResultStatus -Value $closeoutResult -Label "closeout"

  $status = if (
    $drillsStatus -eq "PASS" -and
    $turnEndStatus -eq "PASS" -and
    $restoreStatus -eq "PASS" -and
    $soakStatus -eq "PASS" -and
    $closeoutStatus -eq "PASS"
  ) { "PASS" } else { "FAIL" }

  $reportPath = Join-Path $reportsRoot ("subjective-state-proof-{0}.json" -f ([DateTime]::UtcNow.ToString("yyyyMMdd-HHmmss")))
  $payload = [ordered]@{
    status = $status
    generatedAt = [DateTime]::UtcNow.ToString("o")
    sourceWorkspace = $resolvedWorkspace
    tempWorkspace = $tempWorkspace
    tempUserHome = $tempUserHome
    drills = $drills
    turnEndProof = $turnEndProof
    restoreSameness = $restoreResult
    soak = $soakResult
    closeout = $closeoutResult
    componentStatuses = [ordered]@{
      drills = $drillsStatus
      turnEndProof = $turnEndStatus
      restoreSameness = $restoreStatus
      soak = $soakStatus
      closeout = $closeoutStatus
    }
  }
  ($payload | ConvertTo-Json -Depth 30) | Set-Content -Path $reportPath -Encoding UTF8
  $payload["reportPath"] = $reportPath
  $payload | ConvertTo-Json -Depth 30
}
finally {
  if ($Cleanup) {
    if (Test-Path -LiteralPath $tempWorkspace) {
      $removeCommand = 'git -C "{0}" worktree remove --force "{1}" 2>NUL' -f $resolvedWorkspace, $tempWorkspace
      & cmd.exe /d /c $removeCommand | Out-Null
    }
    if (Test-Path -LiteralPath $tempRoot) {
      Remove-Item -LiteralPath $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
  }
}
