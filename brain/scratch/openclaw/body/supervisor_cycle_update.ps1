$ErrorActionPreference = 'Stop'

$bodyDir = 'C:\OpenClaw Brain FastLane\workspace\brain\_state\body'
$journalPath = Join-Path $bodyDir 'live-supervisor-journal.jsonl'
$latestMdPath = Join-Path $bodyDir 'live-supervisor-latest.md'
$lockPath = Join-Path $bodyDir 'body-v1-loop.lock'
$markerPath = Join-Path $bodyDir 'body-v1-stability-window-active.json'

$now = Get-Date

# Loop lock + pid health
$lockPid = $null
$lockAlive = $false
if (Test-Path $lockPath) {
  try {
    $lockObj = Get-Content -Path $lockPath -Raw | ConvertFrom-Json
    $lockPid = [int]$lockObj.pid
    try {
      Get-Process -Id $lockPid -ErrorAction Stop | Out-Null
      $lockAlive = $true
    } catch {
      $lockAlive = $false
    }
  } catch {
    $lockPid = $null
    $lockAlive = $false
  }
}

# Stability marker
$markerCheck = 'stability marker missing (monitor signal only)'
if (Test-Path $markerPath) {
  try {
    $markerObj = Get-Content -Path $markerPath -Raw | ConvertFrom-Json
    $markerCheck = "stability marker present status=$($markerObj.status) durationHours=$($markerObj.durationHours)"
  } catch {
    $markerCheck = 'stability marker present (parse warning)'
  }
}

# Latest body-loop logs
$latestOut = Get-ChildItem -Path $bodyDir -Filter 'body-loop-*.out' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$latestErrBytes = $null
$cadenceCheck = 'cadence unknown'
$freshnessCheck = 'freshness unknown'

if ($latestOut) {
  $errPath = Join-Path $bodyDir ($latestOut.BaseName + '.err')
  if (Test-Path $errPath) {
    $latestErrBytes = (Get-Item $errPath).Length
  } else {
    $latestErrBytes = -1
  }

  $lastLine = Get-Content -Path $latestOut.FullName -Tail 1
  try {
    $loopObj = $lastLine | ConvertFrom-Json
    $cadenceCheck = "cadence active status=$($loopObj.status) sleepSeconds=$($loopObj.latency.sleepSeconds) wakePolicy=$($loopObj.latency.wakePolicy) atLocal=$($loopObj.atLocal) nextDue=$($loopObj.nextDueAtLocal)"

    $runtimeAge = $loopObj.body.surfaceFreshness.runtime.ageMinutes
    $soakAge = $loopObj.body.surfaceFreshness.soak.ageMinutes
    $integrityAge = $loopObj.body.surfaceFreshness.integrity.ageMinutes
    $runtimeStale = $loopObj.body.surfaceFreshness.runtime.stale
    $soakStale = $loopObj.body.surfaceFreshness.soak.stale
    $integrityStale = $loopObj.body.surfaceFreshness.integrity.stale

    $freshnessCheck = "freshness runtime(stale=$runtimeStale ageMin=$runtimeAge) soak(stale=$soakStale ageMin=$soakAge) integrity(stale=$integrityStale ageMin=$integrityAge)"
  } catch {
    $cadenceCheck = "cadence parse warning on $($latestOut.Name)"
  }
}

# Recent failure markers from journal tail
$tailFailureMarkers = 0
if (Test-Path $journalPath) {
  $tailEntries = Get-Content -Path $journalPath -Tail 20 | ForEach-Object {
    try { $_ | ConvertFrom-Json } catch { $null }
  } | Where-Object { $_ -ne $null }

  $tailFailureMarkers = ($tailEntries | Where-Object { ($_.status + '') -match '(?i)fail|blocked' }).Count
}

$checks = @(
  "loop lock present pid=$lockPid alive=$lockAlive",
  $markerCheck,
  $cadenceCheck,
  $freshnessCheck,
  "recent journal failure markers tail20=$tailFailureMarkers",
  "latest stderr bytes=$latestErrBytes"
)

$entry = [ordered]@{
  ts = $now.ToString('o')
  objective = 'BODY-ONLY autonomous supervisor maintenance + live-journal'
  checks = $checks
  changes = @('none (monitor-only cycle; no bounded fix required)')
  validations = @('health-only cycle; validation pack not required (no code changes)')
  commit = 'none'
  nextAction = 'Continue scheduler monitoring. If stale freshness persists with concrete missed objectives or errors after retry windows, apply one rollback-first verifier-required bounded fix.'
  status = 'ok-monitoring'
}

$entryJson = $entry | ConvertTo-Json -Compress -Depth 8
Add-Content -Path $journalPath -Value $entryJson -Encoding UTF8

$latestMd = @"
# Live Supervisor Latest
- ts: $($entry.ts)
- objective: BODY-ONLY autonomous supervisor maintenance + live-journal
- status: ok-monitoring

## Checks
- $($checks[0])
- $($checks[1])
- $($checks[2])
- $($checks[3])
- $($checks[4])
- $($checks[5])

## Changes
- none (monitor-only cycle; no bounded fix required)

## Validations
- health-only cycle; validation pack not required (no code changes)

## Commit
- none

## Next action
- Continue scheduler monitoring. If stale freshness persists with concrete missed objectives or errors after retry windows, apply one rollback-first verifier-required bounded fix.
"@

Set-Content -Path $latestMdPath -Value $latestMd -Encoding UTF8

Write-Output $entryJson
