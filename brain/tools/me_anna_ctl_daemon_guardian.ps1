param(
  [string]$WorkspaceRoot = "C:\OpenClaw Brain FastLane\workspace",
  [int]$PollMilliseconds = 5000,
  [string]$TaskName = "OpenClaw Controller Daemon (fastlane)",
  [switch]$InstallStartup,
  [switch]$RemoveStartup,
  [switch]$StartTaskNow,
  [switch]$Status,
  [switch]$Once
)

$ErrorActionPreference = "Stop"

$stateDir = Join-Path $WorkspaceRoot "brain\_state\lifecycle"
$statePath = Join-Path $stateDir "controller-daemon-state.json"
$tokenPath = Join-Path $stateDir "controller-daemon-token.txt"
$daemonScriptPath = Join-Path $WorkspaceRoot "brain\tools\me_anna_ctl_daemon.py"
$templatePath = Join-Path $WorkspaceRoot "brain\config\windows_task_templates\openclaw-controller-daemon-fastlane.task.xml"
$logPath = Join-Path $stateDir "controller-daemon-guardian.log"

New-Item -ItemType Directory -Path $stateDir -Force | Out-Null

function Write-Log {
  param(
    [Parameter(Mandatory = $true)][string]$Message,
    [string]$Level = "INFO"
  )
  $line = "{0} [{1}] {2}" -f (Get-Date).ToString("o"), $Level, $Message
  Add-Content -Path $logPath -Value $line -Encoding UTF8
}

function Read-JsonFile {
  param([Parameter(Mandatory = $true)][string]$Path)
  if (-not (Test-Path -LiteralPath $Path)) {
    return $null
  }
  try {
    $raw = Get-Content -LiteralPath $Path -Raw -Encoding UTF8
    if ([string]::IsNullOrWhiteSpace($raw)) {
      return $null
    }
    return $raw | ConvertFrom-Json
  }
  catch {
    return $null
  }
}

function Test-DaemonHealthy {
  $state = Read-JsonFile -Path $statePath
  $token = ""
  if (Test-Path -LiteralPath $tokenPath) {
    $token = [string](Get-Content -LiteralPath $tokenPath -Raw -Encoding UTF8).Trim()
  }
  $daemonPid = 0
  if ($state -and $state.PSObject.Properties.Name -contains "pid") {
    try { $daemonPid = [int]$state.pid } catch { $daemonPid = 0 }
  }
  $port = 0
  if ($state -and $state.PSObject.Properties.Name -contains "port") {
    try { $port = [int]$state.port } catch { $port = 0 }
  }
  $running = $false
  if ($daemonPid -gt 0) {
    $running = $null -ne (Get-Process -Id $daemonPid -ErrorAction SilentlyContinue)
  }
  $daemonProcesses = Get-RunningDaemonProcesses
  if (-not $running -and $daemonProcesses.Count -gt 0) {
    $running = $true
    $daemonPid = [int]$daemonProcesses[0].ProcessId
  }
  $ready = $false
  if ($running -and $port -gt 0 -and -not [string]::IsNullOrWhiteSpace($token)) {
    try {
      $headers = @{ Authorization = "Bearer $token" }
      $response = Invoke-RestMethod -Uri ("http://127.0.0.1:{0}/health" -f $port) -Headers $headers -Method Get -TimeoutSec 5
      if ($response -and $response.controllerDaemonReady) {
        $ready = $true
      }
    }
    catch {
      $ready = $false
    }
  }
  return [ordered]@{
    available = ($null -ne $state)
    running = $running
    ready = $ready
    pid = $daemonPid
    port = $port
    state = $state
    runningDaemonCount = $daemonProcesses.Count
  }
}

function Get-RunningDaemonProcesses {
  $escapedScriptPath = [regex]::Escape($daemonScriptPath)
  $items = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object {
      ($_.Name -match '^python(w)?\.exe$') -and
      ($_.CommandLine -match $escapedScriptPath)
    } |
    Sort-Object CreationDate
  return @($items)
}

function Start-DaemonProcess {
  $existing = Get-RunningDaemonProcesses
  if ($existing.Count -gt 0) {
    $existingPid = [int]$existing[0].ProcessId
    Write-Log -Message ("Controller daemon already running as pid {0}; skipping duplicate start." -f $existingPid)
    return $existingPid
  }
  if (-not (Test-Path -LiteralPath $daemonScriptPath)) {
    throw "Controller daemon script missing: $daemonScriptPath"
  }
  $python = (Get-Command pythonw.exe -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  if ([string]::IsNullOrWhiteSpace($python)) {
    $python = (Get-Command python.exe -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  }
  if ([string]::IsNullOrWhiteSpace($python)) {
    $python = (Get-Command python -ErrorAction SilentlyContinue | Select-Object -First 1).Source
  }
  if ([string]::IsNullOrWhiteSpace($python)) {
    throw "python was not found on PATH"
  }
  $argLine = ('"{0}" --workspace "{1}"' -f $daemonScriptPath, $WorkspaceRoot)
  $proc = Start-Process -FilePath $python -ArgumentList $argLine -PassThru -WindowStyle Hidden
  Write-Log -Message ("Started controller daemon pid {0}" -f $proc.Id)
  return $proc.Id
}

function Register-TaskFromTemplate {
  if (-not (Test-Path -LiteralPath $templatePath)) {
    throw "Task template missing: $templatePath"
  }
  $identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
  $xml = Get-Content -LiteralPath $templatePath -Raw -Encoding UTF8
  $xml = $xml.Replace("{{AUTHOR_NAME}}", [string]$identity.Name)
  $xml = $xml.Replace("{{USER_SID}}", [string]$identity.User.Value)
  $xml = $xml.Replace("{{WORKSPACE_ROOT}}", $WorkspaceRoot)
  Register-ScheduledTask -TaskName $TaskName -Xml $xml -Force | Out-Null
  Enable-ScheduledTask -TaskName $TaskName | Out-Null
}

function Invoke-GuardianPass {
  $health = Test-DaemonHealthy
  if (-not $health.running) {
    Start-DaemonProcess | Out-Null
    Start-Sleep -Milliseconds 1500
    $health = Test-DaemonHealthy
  }
  elseif (-not $health.ready -and [int]($health.runningDaemonCount) -gt 0) {
    Write-Log -Message ("Controller daemon pid {0} is already running; waiting for readiness before any restart." -f [int]$health.pid)
  }
  return $health
}

if ($InstallStartup) {
  Register-TaskFromTemplate
  Write-Output (@{
    status = "PASS"
    taskName = $TaskName
    templatePath = $templatePath
  } | ConvertTo-Json -Depth 6)
  exit 0
}

if ($RemoveStartup) {
  Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
  Write-Output (@{
    status = "PASS"
    taskName = $TaskName
    removed = $true
  } | ConvertTo-Json -Depth 6)
  exit 0
}

if ($StartTaskNow) {
  Start-ScheduledTask -TaskName $TaskName | Out-Null
  Write-Output (@{
    status = "PASS"
    taskName = $TaskName
    started = $true
  } | ConvertTo-Json -Depth 6)
  exit 0
}

if ($Status) {
  $health = Test-DaemonHealthy
  Write-Output (@{
    status = "PASS"
    taskName = $TaskName
    health = $health
    statePath = $statePath
  } | ConvertTo-Json -Depth 8)
  exit 0
}

if ($Once) {
  $health = Invoke-GuardianPass
  Write-Output (@{
    status = "PASS"
    taskName = $TaskName
    health = $health
    statePath = $statePath
  } | ConvertTo-Json -Depth 8)
  exit 0
}

while ($true) {
  try {
    Invoke-GuardianPass | Out-Null
  }
  catch {
    Write-Log -Level "WARN" -Message $_.Exception.Message
  }
  Start-Sleep -Milliseconds ([Math]::Max(500, $PollMilliseconds))
}
