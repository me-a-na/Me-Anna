param(
  [string[]]$LogDir = @(),
  [string]$LogDirCsv = "",
  [string[]]$Pattern = @("*.log"),
  [string]$PatternCsv = "",
  [Parameter(Mandatory = $true)]
  [string]$WindowTitle,
  [string]$TaskName = "",
  [switch]$Start,
  [switch]$Stop,
  [switch]$Status,
  [switch]$InstallStartup,
  [switch]$RemoveStartup,
  [switch]$StartTaskNow,
  [switch]$RunTail
)

$ErrorActionPreference = "Stop"

function Escape-SingleQuoted {
  param([string]$Value)
  return ($Value -replace "'", "''")
}

function Normalize-Token {
  param([string]$Value)
  $chars = ($Value -replace '[^A-Za-z0-9._-]', '-')
  if ([string]::IsNullOrWhiteSpace($chars)) {
    return "winsw-log-window"
  }
  return $chars
}

$rawLogDirs = @()
if (-not [string]::IsNullOrWhiteSpace($LogDirCsv)) {
  $rawLogDirs += @($LogDirCsv -split '\|')
}
$rawLogDirs += @($LogDir)
$resolvedLogDirs = @(
  $rawLogDirs |
    Where-Object { -not [string]::IsNullOrWhiteSpace([string]$_) } |
    ForEach-Object { [System.IO.Path]::GetFullPath([string]$_) } |
    Select-Object -Unique
)
if ($resolvedLogDirs.Count -eq 0) {
  throw "At least one log directory is required."
}
$rawPatterns = @()
if (-not [string]::IsNullOrWhiteSpace($PatternCsv)) {
  $rawPatterns += @($PatternCsv -split '\|')
}
$rawPatterns += @($Pattern)
$resolvedPatterns = @(
  $rawPatterns |
    Where-Object { -not [string]::IsNullOrWhiteSpace([string]$_) } |
    ForEach-Object { [string]$_ } |
    Select-Object -Unique
)
if ($resolvedPatterns.Count -eq 0) {
  $resolvedPatterns = @("*.log")
}
$resolvedPrimaryLogDir = [string]$resolvedLogDirs[0]
$resolvedLogDirCsv = [string]::Join('|', $resolvedLogDirs)
$resolvedPatternCsv = [string]::Join('|', $resolvedPatterns)
$selfPath = if ([string]::IsNullOrWhiteSpace($PSCommandPath)) { $MyInvocation.MyCommand.Path } else { $PSCommandPath }
$token = Normalize-Token $WindowTitle
$runnerScript = Join-Path "C:\tmp\openclaw" ("winsw-log-window-{0}.ps1" -f $token)
$effectiveTaskName = if ([string]::IsNullOrWhiteSpace($TaskName)) { "OpenClaw $WindowTitle" } else { $TaskName }
$startupCmdPath = Join-Path ([Environment]::GetFolderPath("Startup")) ("{0}.cmd" -f $token)

function Get-RunnerProcesses {
  $escapedRunner = [regex]::Escape($runnerScript)
  return @(
    Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
      Where-Object {
        (($_.Name -eq 'powershell.exe') -or ($_.Name -eq 'pwsh.exe')) -and
        ([string]$_.CommandLine -match $escapedRunner)
      } |
      Sort-Object CreationDate
  )
}

function Emit-Status {
  $processes = @(Get-RunnerProcesses)
  $task = Get-ScheduledTask -TaskName $effectiveTaskName -ErrorAction SilentlyContinue
  $taskInfo = if ($task) { Get-ScheduledTaskInfo -TaskName $effectiveTaskName -ErrorAction SilentlyContinue } else { $null }
  [ordered]@{
    taskName = $effectiveTaskName
    windowTitle = $WindowTitle
    logDir = $resolvedPrimaryLogDir
    logDirs = @($resolvedLogDirs)
    patterns = @($resolvedPatterns)
    runnerScript = $runnerScript
    startupCmdPath = $startupCmdPath
    startupCmdExists = (Test-Path -LiteralPath $startupCmdPath)
    scheduledTaskExists = [bool]($null -ne $task)
    scheduledTaskState = if ($taskInfo -and $null -ne $taskInfo.State) { $taskInfo.State.ToString() } else { "" }
    running = ($processes.Count -gt 0)
    processCount = $processes.Count
    processIds = @($processes | Select-Object -ExpandProperty ProcessId)
  } | ConvertTo-Json -Depth 4
}

function Write-RunnerScript {
  $selfSq = Escape-SingleQuoted $selfPath
  $logDirCsvSq = Escape-SingleQuoted $resolvedLogDirCsv
  $patternCsvSq = Escape-SingleQuoted $resolvedPatternCsv
  $titleSq = Escape-SingleQuoted $WindowTitle
  $runnerLines = @(
    '$ErrorActionPreference = "Continue"',
    "& '$selfSq' -RunTail -LogDirCsv '$logDirCsvSq' -PatternCsv '$patternCsvSq' -WindowTitle '$titleSq'"
  )
  $null = New-Item -ItemType Directory -Path (Split-Path -Parent $runnerScript) -Force
  Set-Content -LiteralPath $runnerScript -Value ($runnerLines -join "`r`n") -Encoding UTF8
}

function Build-ActionArguments {
  $selfSq = '"{0}"' -f $selfPath
  $logSq = '"{0}"' -f $resolvedLogDirCsv
  $patternSq = '"{0}"' -f $resolvedPatternCsv
  $titleSq = '"{0}"' -f $WindowTitle
  $taskSq = '"{0}"' -f $effectiveTaskName
  return "-NoProfile -ExecutionPolicy Bypass -File $selfSq -LogDirCsv $logSq -PatternCsv $patternSq -WindowTitle $titleSq -TaskName $taskSq -Start"
}

function Install-StartupTask {
  param([switch]$StartNowLocal)
  $actionArgs = Build-ActionArguments
  $scheduledTaskInstalled = $false
  $scheduledTaskError = ""
  try {
    Import-Module ScheduledTasks -ErrorAction Stop | Out-Null
    $action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $actionArgs
    $trigger = New-ScheduledTaskTrigger -AtLogOn
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew
    $userId = "$env:USERDOMAIN\$env:USERNAME"
    $principal = New-ScheduledTaskPrincipal -UserId $userId -LogonType Interactive -RunLevel Limited
    Register-ScheduledTask -TaskName $effectiveTaskName -Description "Opens the persistent WinSW log window for $WindowTitle" -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force | Out-Null
    if ($StartNowLocal.IsPresent) {
      Start-ScheduledTask -TaskName $effectiveTaskName | Out-Null
    }
    $scheduledTaskInstalled = $true
  }
  catch {
    $scheduledTaskError = $_.Exception.Message
  }
  if ($scheduledTaskInstalled) {
    if (Test-Path -LiteralPath $startupCmdPath) {
      Remove-Item -LiteralPath $startupCmdPath -Force -ErrorAction SilentlyContinue
    }
    return ([ordered]@{
      status = "INSTALLED_SCHEDULED_TASK"
      taskName = $effectiveTaskName
      startNow = [bool]$StartNowLocal.IsPresent
      startupCmdPath = $startupCmdPath
      at = (Get-Date).ToString("o")
    } | ConvertTo-Json -Depth 6)
  }
  $cmdLines = @(
    "@echo off",
    "powershell.exe $actionArgs"
  )
  Set-Content -LiteralPath $startupCmdPath -Value ($cmdLines -join "`r`n") -Encoding ASCII
  if ($StartNowLocal.IsPresent) {
    & "powershell.exe" -NoProfile -ExecutionPolicy Bypass -File $selfPath -LogDirCsv $resolvedLogDirCsv -PatternCsv $resolvedPatternCsv -WindowTitle $WindowTitle -TaskName $effectiveTaskName -Start | Out-Null
  }
  return ([ordered]@{
    status = "INSTALLED_STARTUP_FOLDER"
    taskName = $effectiveTaskName
    startNow = [bool]$StartNowLocal.IsPresent
    startupCmdPath = $startupCmdPath
    scheduledTaskError = $scheduledTaskError
    at = (Get-Date).ToString("o")
  } | ConvertTo-Json -Depth 6)
}

function Remove-StartupTask {
  $removedScheduledTask = $false
  $removedStartupFile = $false
  try {
    Import-Module ScheduledTasks -ErrorAction Stop | Out-Null
    $task = Get-ScheduledTask -TaskName $effectiveTaskName -ErrorAction SilentlyContinue
    if ($null -ne $task) {
      Unregister-ScheduledTask -TaskName $effectiveTaskName -Confirm:$false
      $removedScheduledTask = $true
    }
  }
  catch {
  }
  if (Test-Path -LiteralPath $startupCmdPath) {
    Remove-Item -LiteralPath $startupCmdPath -Force -ErrorAction SilentlyContinue
    $removedStartupFile = $true
  }
  return ([ordered]@{
    status = if ($removedScheduledTask -or $removedStartupFile) { "REMOVED" } else { "NOT_FOUND" }
    taskName = $effectiveTaskName
    removedScheduledTask = $removedScheduledTask
    removedStartupFile = $removedStartupFile
    startupCmdPath = $startupCmdPath
    at = (Get-Date).ToString("o")
  } | ConvertTo-Json -Depth 6)
}

if ($RunTail) {
  [Console]::Title = $WindowTitle
  Write-Host ("[{0}] tailing logs from {1} using {2}" -f (Get-Date).ToString("o"), ($resolvedLogDirs -join ", "), ($resolvedPatterns -join ", "))
  $tracked = @{}
  while ($true) {
    foreach ($logDirPath in $resolvedLogDirs) {
      if (-not (Test-Path -LiteralPath $logDirPath)) {
        continue
      }
      $files = @()
      foreach ($patternText in $resolvedPatterns) {
        $files += Get-ChildItem -LiteralPath $logDirPath -Filter $patternText -File -ErrorAction SilentlyContinue
      }
      $files = @($files | Sort-Object FullName -Unique)
      foreach ($file in $files) {
        $full = $file.FullName
        $info = if ($tracked.ContainsKey($full)) {
          $tracked[$full]
        } else {
          @{ Position = [Math]::Max(0L, [int64]$file.Length - 16384L); Primed = $false }
        }
        if ($file.Length -lt [long]$info.Position) {
          $info.Position = 0L
        }
        if ($file.Length -gt [long]$info.Position) {
          $stream = [System.IO.File]::Open($full, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::ReadWrite)
          try {
            $stream.Seek([long]$info.Position, [System.IO.SeekOrigin]::Begin) | Out-Null
            $reader = New-Object System.IO.StreamReader($stream, [System.Text.Encoding]::UTF8, $true, 1024, $true)
            try {
              $text = $reader.ReadToEnd()
            }
            finally {
              $reader.Dispose()
            }
            $info.Position = $stream.Position
        }
        finally {
          $stream.Dispose()
        }
        $tracked[$full] = $info
        $lineSet = @($text -split "`r?`n")
        if (-not [bool]$info.Primed -and [long]$info.Position -gt 0 -and $lineSet.Count -gt 1) {
          $lineSet = @($lineSet[1..($lineSet.Count - 1)])
        }
        $info.Primed = $true
        foreach ($line in $lineSet) {
          if ([string]::IsNullOrWhiteSpace($line)) { continue }
          Write-Host ("[{0}] {1}" -f $file.Name, $line)
        }
        }
        else {
          $tracked[$full] = $info
        }
      }
    }
    Start-Sleep -Seconds 1
  }
}

if ($InstallStartup) {
  Install-StartupTask -StartNowLocal:$StartTaskNow
  return
}

if ($RemoveStartup) {
  Remove-StartupTask
  return
}

if ($Stop) {
  foreach ($proc in @(Get-RunnerProcesses)) {
    Stop-Process -Id $proc.ProcessId -Force -ErrorAction SilentlyContinue
  }
  Start-Sleep -Seconds 1
  Emit-Status
  return
}

if ($Start) {
  Write-RunnerScript
  if ((Get-RunnerProcesses).Count -eq 0) {
    Start-Process -FilePath "powershell.exe" -ArgumentList @(
      "-NoProfile",
      "-ExecutionPolicy", "Bypass",
      "-NoExit",
      "-File", $runnerScript
    ) -WindowStyle Normal
    Start-Sleep -Seconds 1
  }
  Emit-Status
  return
}

Emit-Status
