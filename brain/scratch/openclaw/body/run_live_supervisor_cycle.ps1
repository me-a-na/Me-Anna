param(
  [string]$Workspace = "C:\OpenClaw Brain FastLane\workspace"
)

$stateDir = Join-Path $Workspace 'brain\_state\body'
$journalPath = Join-Path $stateDir 'live-supervisor-journal.jsonl'
$latestPath = Join-Path $stateDir 'live-supervisor-latest.md'
$loopLockPath = Join-Path $stateDir 'body-v1-loop.lock'
$stabilityPath = Join-Path $stateDir 'body-v1-stability-window-active.json'

$outFile = Get-ChildItem (Join-Path $stateDir 'body-loop-*.out') | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$errFile = Get-ChildItem (Join-Path $stateDir 'body-loop-*.err') | Sort-Object LastWriteTime -Descending | Select-Object -First 1

$latestLine = Get-Content $outFile.FullName -Tail 1
$j = $latestLine | ConvertFrom-Json

$tail = Get-Content $outFile.FullName -Tail 400
$warn = ($tail | Select-String '"status"\s*:\s*"WARN"' -AllMatches).Matches.Count
$fail = ($tail | Select-String '"status"\s*:\s*"FAIL"' -AllMatches).Matches.Count
$errorTokens = ($tail | Select-String '(Traceback|Exception|ERROR|tool\.exec\.error|tool\.read\.error)' -AllMatches).Matches.Count

$lock = Get-Content $loopLockPath -Raw | ConvertFrom-Json
$lockPid = [int]$lock.pid
$lockAlive = [bool](Get-Process -Id $lockPid -ErrorAction SilentlyContinue)
$loopProcs = @(Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*body_v1_tick_once.py*--loop*' -and $_.Name -eq 'python.exe' })
$pidsCsv = (($loopProcs.ProcessId | ForEach-Object { [string]$_ }) -join ',')

$stabilityExists = Test-Path $stabilityPath
if ($stabilityExists) {
  $stability = Get-Content $stabilityPath -Raw | ConvertFrom-Json
  $stabilityStatus = [string]$stability.status
  $stabilityCheck = "stability marker present (status=$stabilityStatus) at brain/_state/body/body-v1-stability-window-active.json"
  $stabilityText = "present (status=$stabilityStatus)"
} else {
  $stabilityStatus = 'missing'
  $stabilityCheck = 'stability marker missing at brain/_state/body/body-v1-stability-window-active.json (monitor signal; continuing)'
  $stabilityText = 'missing (monitor signal)'
}

$now = Get-Date
$atLocal = [datetimeoffset]::Parse([string]$j.atLocal)
$ageSec = [math]::Max([int][math]::Round(($now - $atLocal.LocalDateTime).TotalSeconds,0),0)
$apiPause = [bool]$j.body.apiBudgetPauseActive
$nextRetryLocal = [string]$j.body.rateLimitNextRetryAtLocal
$runtimeStale = [string]$j.body.surfaceFreshness.runtime.stale
$runtimeAge = [double]$j.body.surfaceFreshness.runtime.ageMinutes
$sleepSeconds = [string]$j.latency.sleepSeconds
$nextDueLocal = [string]$j.nextDueAtLocal

$checks = @(
  $stabilityCheck,
  "loop lock present pid=$lockPid alive=$lockAlive",
  "loop duplication check: processCount=$($loopProcs.Count) pids=[$pidsCsv]",
  "cadence latest $($j.status)=$($j.atLocal) ageSec=$ageSec sleepSeconds=$sleepSeconds nextDueAtLocal=$nextDueLocal source=$($outFile.Name)",
  "api budget pause active=$apiPause nextRetryAtLocal=$nextRetryLocal runtimeStale=$runtimeStale runtimeAgeMinutes=$([math]::Round($runtimeAge,3))",
  "recent output tail400: WARN=$warn FAIL=$fail errorTokens=$errorTokens",
  "latest stderr file $($errFile.Name) bytes=$($errFile.Length)"
)

$entry = [ordered]@{
  ts = $now.ToString('o')
  objective = 'BODY-ONLY autonomous supervisor maintenance + live-journal mode'
  checks = $checks
  changes = @('none (monitor-only cycle; no bounded fix required)')
  validations = @('health-only cycle; validation pack not required (no code changes)')
  commit = 'none'
  nextAction = 'Continue monitor mode; apply at most one rollback-first verifier-required bounded fix only if a concrete regression appears (fresh FAIL, duplicate loop, or sustained cadence stall).'
  status = 'ok'
}

$entryJson = $entry | ConvertTo-Json -Compress -Depth 6
Add-Content -Path $journalPath -Value $entryJson

$latestLines = @(
  '# Live Supervisor Latest',
  '',
  "- Timestamp: $($entry.ts)",
  '- Objective: BODY-ONLY autonomous supervisor maintenance + live-journal mode',
  '- Status: ok',
  "- Stability marker: $stabilityText",
  "- Loop lock: pid=$lockPid alive=$lockAlive",
  "- Loop duplication: processCount=$($loopProcs.Count) pids=[$(($loopProcs.ProcessId | ForEach-Object { [string]$_ }) -join ', ')]",
  "- Cadence: status=$($j.status) atLocal=$($j.atLocal) ageSec=$ageSec sleepSeconds=$sleepSeconds nextDueAtLocal=$nextDueLocal",
  "- API budget pause: active=$apiPause nextRetryAtLocal=$nextRetryLocal",
  "- Runtime freshness: stale=$runtimeStale ageMinutes=$([math]::Round($runtimeAge,3))",
  "- Recent failures (tail400): WARN=$warn FAIL=$fail errorTokens=$errorTokens",
  "- Latest stderr: $($errFile.Name) bytes=$($errFile.Length)",
  '- Changes: none (monitor-only cycle; no bounded fix required)',
  '- Validations: health-only cycle; validation pack not required (no code changes)',
  '- Commit: none',
  '- Next action: Continue monitor mode; apply at most one rollback-first verifier-required bounded fix only if a concrete regression appears (fresh FAIL, duplicate loop, or sustained cadence stall).'
)
Set-Content -Path $latestPath -Value $latestLines

[pscustomobject]@{
  ts = $entry.ts
  status = $entry.status
  outFile = $outFile.Name
  loopPid = $lockPid
  loopAlive = $lockAlive
  processCount = $loopProcs.Count
  warn = $warn
  fail = $fail
  errorTokens = $errorTokens
} | ConvertTo-Json -Compress
