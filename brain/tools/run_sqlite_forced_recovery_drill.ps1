param(
  [string]$Profile = "fastlane",
  [string]$Token = "sqlite-priority-s3",
  [string]$SessionId = "sqlite-sovereignty-drill",
  [int]$TimeoutSeconds = 120,
  [switch]$Local,
  [switch]$AllowMainSession
)

$ErrorActionPreference = "Stop"

$prompt = "sqlite sovereignty drill ${Token}: reply only ok and use no tools"

if (-not $AllowMainSession.IsPresent) {
  try {
    $statusRaw = & openclaw.cmd --profile $Profile status --json
    if ($LASTEXITCODE -eq 0 -and $statusRaw) {
      $statusObj = $statusRaw | ConvertFrom-Json
      $mainSession = $statusObj.sessions.recent | Where-Object { $_.key -eq "agent:main:main" } | Select-Object -First 1
      $mainSessionId = [string]($mainSession.sessionId)
      if ($mainSessionId -and ($SessionId -eq $mainSessionId)) {
        throw "Refusing to run sovereignty drill against active main session '$SessionId'. Use a dedicated -SessionId or pass -AllowMainSession to override."
      }
    }
  }
  catch {
    throw
  }
}

function Invoke-AgentTurn {
  param(
    [Parameter(Mandatory = $true)][string]$Message,
    [switch]$ForceFallback
  )

  if ($ForceFallback.IsPresent) {
    $env:BRAIN_SQLITE_FORCE_FALLBACK = "1"
  }
  else {
    Remove-Item Env:BRAIN_SQLITE_FORCE_FALLBACK -ErrorAction SilentlyContinue
  }

  try {
    $agentArgs = @("--profile", $Profile, "agent")
    if ($Local.IsPresent) {
      $agentArgs += "--local"
    }
    $agentArgs += @("--session-id", $SessionId, "--message", $Message, "--timeout", $TimeoutSeconds, "--json")
    & openclaw.cmd @agentArgs
    if ($LASTEXITCODE -ne 0) {
      throw "openclaw agent failed with code $LASTEXITCODE"
    }
  }
  finally {
    if ($ForceFallback.IsPresent) {
      Remove-Item Env:BRAIN_SQLITE_FORCE_FALLBACK -ErrorAction SilentlyContinue
    }
  }
}

$forcedRaw = Invoke-AgentTurn -Message $prompt -ForceFallback
$recoveryRaw = Invoke-AgentTurn -Message $prompt

$forcedObj = $forcedRaw | ConvertFrom-Json
$recoveryObj = $recoveryRaw | ConvertFrom-Json

[ordered]@{
  status = "PASS"
  token = $Token
  sessionId = $SessionId
  prompt = $prompt
  forcedRunId = $forcedObj.runId
  recoveryRunId = $recoveryObj.runId
} | ConvertTo-Json -Depth 8
