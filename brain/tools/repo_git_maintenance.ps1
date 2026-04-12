[CmdletBinding()]
param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [switch]$Apply,
  [switch]$Json
)

$ErrorActionPreference = "Stop"

function Get-GitPath {
  $git = (Get-Command git.exe -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  if ([string]::IsNullOrWhiteSpace($git)) {
    $git = (Get-Command git -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  }
  if ([string]::IsNullOrWhiteSpace($git)) {
    throw "git executable not found on PATH"
  }
  return $git
}

function Get-DirectorySizeBytes {
  param([string]$Path)
  if (-not (Test-Path -LiteralPath $Path)) {
    return [int64]0
  }
  $files = Get-ChildItem -LiteralPath $Path -Force -Recurse -File -ErrorAction SilentlyContinue
  $sum = ($files | Measure-Object -Property Length -Sum).Sum
  if ($null -eq $sum) {
    return [int64]0
  }
  return [int64]$sum
}

function Format-Size {
  param([int64]$Bytes)
  if ($Bytes -ge 1GB) {
    return ("{0:N2} GB" -f ($Bytes / 1GB))
  }
  if ($Bytes -ge 1MB) {
    return ("{0:N2} MB" -f ($Bytes / 1MB))
  }
  if ($Bytes -ge 1KB) {
    return ("{0:N2} KB" -f ($Bytes / 1KB))
  }
  return ("{0} B" -f $Bytes)
}

function Invoke-GitCapture {
  param(
    [string]$GitExe,
    [string[]]$Arguments
  )
  $output = & $GitExe -C $WorkspaceRoot @Arguments 2>&1
  return [pscustomobject]@{
    ExitCode = $LASTEXITCODE
    Output = @($output)
  }
}

function Get-RepoSnapshot {
  param([string]$GitExe)

  $gitDir = Join-Path $WorkspaceRoot ".git"
  if (-not (Test-Path -LiteralPath $gitDir)) {
    throw "No .git directory found at $gitDir"
  }
  $lfsDir = Join-Path $gitDir "lfs"
  $objectsDir = Join-Path $gitDir "objects"
  $worktreesDir = Join-Path $gitDir "worktrees"

  $countObjects = Invoke-GitCapture -GitExe $GitExe -Arguments @("count-objects", "-vH")
  $lfsDryRun = $null
  if (Test-Path -LiteralPath $lfsDir) {
    $lfsDryRun = Invoke-GitCapture -GitExe $GitExe -Arguments @("lfs", "prune", "--dry-run")
  }

  return [ordered]@{
    workspaceRoot = $WorkspaceRoot
    gitDir = $gitDir
    applyMode = [bool]$Apply
    sizes = [ordered]@{
      gitDirBytes = (Get-DirectorySizeBytes -Path $gitDir)
      gitDir = (Format-Size (Get-DirectorySizeBytes -Path $gitDir))
      lfsDirBytes = (Get-DirectorySizeBytes -Path $lfsDir)
      lfsDir = (Format-Size (Get-DirectorySizeBytes -Path $lfsDir))
      objectsDirBytes = (Get-DirectorySizeBytes -Path $objectsDir)
      objectsDir = (Format-Size (Get-DirectorySizeBytes -Path $objectsDir))
      worktreesDirBytes = (Get-DirectorySizeBytes -Path $worktreesDir)
      worktreesDir = (Format-Size (Get-DirectorySizeBytes -Path $worktreesDir))
    }
    gitCountObjects = [ordered]@{
      exitCode = $countObjects.ExitCode
      lines = @($countObjects.Output)
    }
    lfsPruneDryRun = if ($lfsDryRun) {
      [ordered]@{
        exitCode = $lfsDryRun.ExitCode
        lines = @($lfsDryRun.Output)
      }
    } else {
      [ordered]@{
        exitCode = -1
        lines = @("git lfs directory not present")
      }
    }
  }
}

function Write-HumanSnapshot {
  param($Snapshot, [string]$Label)
  Write-Output ("[{0}]" -f $Label)
  Write-Output ("workspace: {0}" -f $Snapshot.workspaceRoot)
  Write-Output ("git dir:   {0}" -f $Snapshot.sizes.gitDir)
  Write-Output ("lfs dir:   {0}" -f $Snapshot.sizes.lfsDir)
  Write-Output ("objects:   {0}" -f $Snapshot.sizes.objectsDir)
  Write-Output ("worktrees: {0}" -f $Snapshot.sizes.worktreesDir)
  Write-Output ""
  Write-Output "git count-objects -vH:"
  foreach ($line in @($Snapshot.gitCountObjects.lines)) {
    Write-Output ("  {0}" -f $line)
  }
  Write-Output ""
  Write-Output "git lfs prune --dry-run:"
  foreach ($line in @($Snapshot.lfsPruneDryRun.lines)) {
    Write-Output ("  {0}" -f $line)
  }
}

$gitExe = Get-GitPath
$before = Get-RepoSnapshot -GitExe $gitExe

if (-not $Apply) {
  if ($Json) {
    Write-Output ($before | ConvertTo-Json -Depth 8)
  } else {
    Write-HumanSnapshot -Snapshot $before -Label "report"
    Write-Output ""
    Write-Output "No cleanup was applied. Re-run with -Apply to execute:"
    Write-Output "  git lfs prune"
    Write-Output "  git worktree prune --expire now"
    Write-Output "  git gc --prune=now"
    Write-Output ""
    Write-Output "Never delete .git directly."
  }
  exit 0
}

$steps = @()
$lfsPrune = Invoke-GitCapture -GitExe $gitExe -Arguments @("lfs", "prune")
$steps += [pscustomobject]@{ step = "git lfs prune"; exitCode = $lfsPrune.ExitCode; lines = @($lfsPrune.Output) }
$worktreePrune = Invoke-GitCapture -GitExe $gitExe -Arguments @("worktree", "prune", "--expire", "now")
$steps += [pscustomobject]@{ step = "git worktree prune --expire now"; exitCode = $worktreePrune.ExitCode; lines = @($worktreePrune.Output) }
$gc = Invoke-GitCapture -GitExe $gitExe -Arguments @("gc", "--prune=now")
$steps += [pscustomobject]@{ step = "git gc --prune=now"; exitCode = $gc.ExitCode; lines = @($gc.Output) }

$after = Get-RepoSnapshot -GitExe $gitExe
$bytesRecovered = [int64]$before.sizes.gitDirBytes - [int64]$after.sizes.gitDirBytes

$result = [ordered]@{
  workspaceRoot = $WorkspaceRoot
  before = $before
  after = $after
  bytesRecovered = $bytesRecovered
  recovered = (Format-Size $bytesRecovered)
  steps = $steps
}

if ($Json) {
  Write-Output ($result | ConvertTo-Json -Depth 10)
} else {
  Write-HumanSnapshot -Snapshot $before -Label "before"
  Write-Output ""
  foreach ($step in $steps) {
    Write-Output ("[{0}] exit={1}" -f $step.step, $step.exitCode)
    foreach ($line in @($step.lines)) {
      if (-not [string]::IsNullOrWhiteSpace([string]$line)) {
        Write-Output ("  {0}" -f $line)
      }
    }
  }
  Write-Output ""
  Write-HumanSnapshot -Snapshot $after -Label "after"
  Write-Output ""
  Write-Output ("Recovered: {0}" -f (Format-Size $bytesRecovered))
}
