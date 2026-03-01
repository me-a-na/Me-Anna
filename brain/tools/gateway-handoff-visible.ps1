param(
  [string]$Profile = "fastlane",
  [int]$Port = 18790,
  [string]$Bind = "loopback",
  [int]$CutoverDelayMs = 1000,
  [int]$RetryDelayMs = 250,
  [switch]$DryRun
)

$ErrorActionPreference = "Stop"

function Escape-SingleQuoted {
  param([Parameter(Mandatory = $true)][string]$Value)
  return ($Value -replace "'", "''")
}

function Get-GatewayRunProcessSnapshot {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber,
    [Parameter(Mandatory = $true)][string]$BindMode
  )

  $profileRx = "--profile\s+$([regex]::Escape($ProfileName))"
  $portRx = "--port\s+$PortNumber"
  $bindRx = "--bind\s+$([regex]::Escape($BindMode))"
  $gatewayRx = "gateway\s+run"

  Get-CimInstance Win32_Process |
    Where-Object {
      $cmd = $_.CommandLine
      $cmd -and
      $cmd -match $gatewayRx -and
      $cmd -match $profileRx -and
      $cmd -match $portRx -and
      $cmd -match $bindRx -and
      $cmd -match "openclaw(\\.cmd)?|openclaw\\.mjs"
    } |
    Select-Object ProcessId, ParentProcessId, CreationDate, Name, CommandLine
}

function Get-RootPidsFromSnapshot {
  param([Parameter(Mandatory = $true)]$Snapshot)

  $pidSet = @{}
  foreach ($proc in $Snapshot) {
    $pidSet[[int]$proc.ProcessId] = $true
  }

  $roots = New-Object System.Collections.Generic.List[int]
  foreach ($proc in $Snapshot) {
    $procId = [int]$proc.ProcessId
    $parent = [int]$proc.ParentProcessId
    if (-not $pidSet.ContainsKey($parent)) {
      $roots.Add($procId)
    }
  }

  if ($roots.Count -eq 0) {
    foreach ($proc in $Snapshot) {
      $roots.Add([int]$proc.ProcessId)
    }
  }

  return $roots | Sort-Object -Unique
}

$openclawCmd = (Get-Command openclaw.cmd -ErrorAction Stop).Source
$oldSnapshot = Get-GatewayRunProcessSnapshot -ProfileName $Profile -PortNumber $Port -BindMode $Bind
$oldRootPids = @()
if ($oldSnapshot) {
  $oldRootPids = @(Get-RootPidsFromSnapshot -Snapshot $oldSnapshot)
}

Write-Host "[gateway-handoff] old matching process count: $($oldSnapshot.Count)"
if ($oldRootPids.Count -gt 0) {
  Write-Host "[gateway-handoff] old root pids: $($oldRootPids -join ', ')"
}
else {
  Write-Host "[gateway-handoff] no old gateway roots found for profile=$Profile port=$Port bind=$Bind"
}

$openclawEsc = Escape-SingleQuoted -Value $openclawCmd
$profileEsc = Escape-SingleQuoted -Value $Profile
$bindEsc = Escape-SingleQuoted -Value $Bind

if ($DryRun.IsPresent) {
  [ordered]@{
    status = "DRY_RUN"
    oldMatchCount = @($oldSnapshot).Count
    oldRootPids = $oldRootPids
    profile = $Profile
    port = $Port
    bind = $Bind
    cutoverDelayMs = $CutoverDelayMs
    retryDelayMs = $RetryDelayMs
    wouldLaunchCommand = "`"$openclawCmd`" --profile $Profile gateway run --port $Port --bind $Bind"
    at = (Get-Date).ToString("o")
  } | ConvertTo-Json -Depth 10
  return
}

$launcherScript = @"
`$ErrorActionPreference = 'Continue'
Write-Host '[gateway-handoff] visible launcher started (profile=$Profile, port=$Port, bind=$Bind).'
Write-Host '[gateway-handoff] will auto-retry until port becomes free.'
while (`$true) {
  & '$openclawEsc' --profile '$profileEsc' gateway run --port $Port --bind '$bindEsc'
  `$code = `$LASTEXITCODE
  if (`$code -eq 0) {
    Write-Host '[gateway-handoff] gateway exited with code 0. stopping launcher loop.'
    break
  }
  Write-Host "[gateway-handoff] gateway exited code `$code; retrying in $RetryDelayMs ms..."
  Start-Sleep -Milliseconds $RetryDelayMs
}
"@

$encodedLauncher = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($launcherScript))
$newWindow = Start-Process -FilePath "powershell.exe" -ArgumentList @(
    "-NoExit",
    "-NoProfile",
    "-ExecutionPolicy", "Bypass",
    "-EncodedCommand", $encodedLauncher
  ) -PassThru

Start-Sleep -Milliseconds 250
$windowCheck = Get-Process -Id $newWindow.Id -ErrorAction SilentlyContinue
if (-not $windowCheck) {
  throw "Failed to create visible gateway launcher window."
}

Write-Host "[gateway-handoff] new visible launcher pid: $($newWindow.Id)"

Start-Sleep -Milliseconds $CutoverDelayMs

$killedRoots = @()
foreach ($rootPid in $oldRootPids) {
  if ($rootPid -eq $newWindow.Id) {
    continue
  }

  if (Get-Process -Id $rootPid -ErrorAction SilentlyContinue) {
    & taskkill /PID $rootPid /T /F | Out-Null
    $killedRoots += $rootPid
  }
}

[ordered]@{
  status = "PASS"
  launchedWindowPid = $newWindow.Id
  oldMatchCount = @($oldSnapshot).Count
  killedOldRootPids = $killedRoots
  profile = $Profile
  port = $Port
  bind = $Bind
  cutoverDelayMs = $CutoverDelayMs
  retryDelayMs = $RetryDelayMs
  at = (Get-Date).ToString("o")
} | ConvertTo-Json -Depth 10
