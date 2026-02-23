param(
  [int]$DurationHours = 4,
  [int]$CadenceSeconds = 120,
  [int]$ProcessTimeoutSeconds = 35,
  [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace",
  [string]$Profile = "fastlane"
)

$ErrorActionPreference = "Stop"

Set-Location $Workspace

$openclawCmd = "openclaw.cmd"

$soakDir = Join-Path $Workspace "brain\_state\soak"
New-Item -ItemType Directory -Path $soakDir -Force | Out-Null

$stamp = Get-Date -Format "yyyy-MM-dd_HHmmss"
$logPath = Join-Path $soakDir "sqlite-soak-$stamp.jsonl"
$statusPath = Join-Path $soakDir "sqlite-soak-latest.json"
$pidPath = Join-Path $soakDir "sqlite-soak-$stamp.pid"

$prompts = @(
  "zalouser channel runtime tool wiring. Reply only ok and use no tools.",
  "zalouser runtime and tool import graph wiring. Reply only ok and use no tools.",
  "zalouser index entrypoint wiring. Reply only ok and use no tools.",
  "zalouser extension entrypoint export chain. Reply only ok and use no tools.",
  "trace zalouser from index entrypoint to runtime and tool. Reply only ok and use no tools.",
  "trace zalouser from channel and runtime back to entrypoint. Reply only ok and use no tools.",
  "openclaw zalouser extension import topology for index channel runtime tool. Reply only ok and use no tools.",
  "ignore docs and chatter, focus code wiring: zalouser index runtime tool channel. Reply only ok and use no tools.",
  "zalouser canary probe 23. Reply only ok and use no tools."
)

function Add-JsonLine {
  param([Parameter(Mandatory = $true)][object]$Object)
  $json = $Object | ConvertTo-Json -Compress -Depth 10
  Add-Content -Path $logPath -Value $json -Encoding UTF8
}

function Write-Status {
  param(
    [int]$Run,
    [string]$LastSession,
    [int]$LastExit,
    [bool]$LastTimedOut,
    [int]$LastDurationMs,
    [string]$LastPrompt,
    [string]$State,
    [datetime]$StartAt,
    [datetime]$EndAt
  )

  $remaining = [int][Math]::Max(0, ($EndAt - (Get-Date)).TotalSeconds)
  $status = [ordered]@{
    state = $State
    now = (Get-Date).ToString("o")
    startedAt = $StartAt.ToString("o")
    plannedEndAt = $EndAt.ToString("o")
    remainingSeconds = $remaining
    run = $Run
    lastSessionId = $LastSession
    lastExitCode = $LastExit
    lastTimedOut = $LastTimedOut
    lastDurationMs = $LastDurationMs
    lastPrompt = $LastPrompt
    processId = $PID
    logPath = $logPath
  }

  $status | ConvertTo-Json -Depth 6 | Set-Content -Path $statusPath -Encoding UTF8
}

Set-Content -Path $pidPath -Value $PID -Encoding ASCII

$startAt = Get-Date
$endAt = $startAt.AddHours($DurationHours)

Write-Host "SQLite 4h soak started"
Write-Host "- PID: $PID"
Write-Host "- Log: $logPath"
Write-Host "- Status: $statusPath"
Write-Host "- End: $($endAt.ToString('u'))"

Add-JsonLine -Object ([ordered]@{
  at = (Get-Date).ToString("o")
  event = "soak_start"
  processId = $PID
  profile = $Profile
  durationHours = $DurationHours
  cadenceSeconds = $CadenceSeconds
  processTimeoutSeconds = $ProcessTimeoutSeconds
  workspace = $Workspace
  promptCount = $prompts.Count
})

$run = 0
Write-Status -Run 0 -LastSession "" -LastExit 0 -LastTimedOut $false -LastDurationMs 0 -LastPrompt "" -State "running" -StartAt $startAt -EndAt $endAt

while ((Get-Date) -lt $endAt) {
  $loopStartedAt = Get-Date
  $run += 1

  $prompt = Get-Random -InputObject $prompts
  $sessionId = "soak4h-{0:D4}-{1}" -f $run, (Get-Random -Minimum 1000 -Maximum 9999)

  $timedOut = $false
  $exitCode = -1
  $durationMs = 0
  $stdout = ""
  $stderr = ""

  $sw = [System.Diagnostics.Stopwatch]::StartNew()
  $job = Start-Job -ScriptBlock {
    param($Cmd, $Ws, $Sid, $Msg, $Profile)
    Set-Location $Ws
    if ([string]::IsNullOrWhiteSpace($Profile)) {
      & $Cmd agent --local --session-id $Sid --message $Msg --json --timeout 20
    } else {
      & $Cmd --profile $Profile agent --local --session-id $Sid --message $Msg --json --timeout 20
    }
  } -ArgumentList $openclawCmd, $Workspace, $sessionId, $prompt, $Profile

  Start-Sleep -Seconds $ProcessTimeoutSeconds
  $jobState = (Get-Job -Id $job.Id).State
  if ($jobState -eq "Running") {
    $timedOut = $true
    try {
      Stop-Job -Id $job.Id -Force -ErrorAction Stop
    } catch {
      # Best effort kill on timeout.
    }
    $stderr = "job_timed_out"
  } else {
    try {
      $jobErr = $null
      $jobWarn = $null
      $stdout = [string](Receive-Job -Id $job.Id -ErrorVariable jobErr -WarningVariable jobWarn | Out-String)
      if ($jobWarn) {
        $stdout = ($stdout + [string]($jobWarn | Out-String)).Trim()
      }
      if ($jobErr) {
        $stderr = [string]($jobErr | Out-String)
      }
      $exitCode = if ($jobState -eq "Failed") { 1 } else { 0 }
    } catch {
      $stderr = [string]$_
      $exitCode = 1
    }
  }

  try {
    Remove-Job -Id $job.Id -Force -ErrorAction SilentlyContinue
  } catch {
    # ignore cleanup errors
  }

  $sw.Stop()
  $durationMs = [int]$sw.ElapsedMilliseconds

  Add-JsonLine -Object ([ordered]@{
    at = (Get-Date).ToString("o")
    event = "turn"
    run = $run
    sessionId = $sessionId
    prompt = $prompt
    processTimedOut = $timedOut
    exitCode = $exitCode
    durationMs = $durationMs
    stdoutChars = $stdout.Length
    stderrChars = $stderr.Length
    stdoutPreview = if ($stdout.Length -gt 180) { $stdout.Substring(0, 180) } else { $stdout }
    stderrPreview = if ($stderr.Length -gt 180) { $stderr.Substring(0, 180) } else { $stderr }
  })

  Write-Status -Run $run -LastSession $sessionId -LastExit $exitCode -LastTimedOut $timedOut -LastDurationMs $durationMs -LastPrompt $prompt -State "running" -StartAt $startAt -EndAt $endAt

  $elapsedThisLoop = [int]((Get-Date) - $loopStartedAt).TotalSeconds
  $sleepSeconds = [Math]::Max(0, $CadenceSeconds - $elapsedThisLoop)
  if ($sleepSeconds -gt 0) {
    Start-Sleep -Seconds $sleepSeconds
  }
}

Add-JsonLine -Object ([ordered]@{
  at = (Get-Date).ToString("o")
  event = "soak_complete"
  runCount = $run
})

Write-Status -Run $run -LastSession "" -LastExit 0 -LastTimedOut $false -LastDurationMs 0 -LastPrompt "" -State "completed" -StartAt $startAt -EndAt $endAt

Write-Host "SQLite 4h soak completed"
Write-Host "- Run count: $run"
Write-Host "- Log: $logPath"
