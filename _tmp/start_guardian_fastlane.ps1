$scriptPath = 'C:\OpenClaw Brain FastLane\workspace\brain\tools\gateway-port-guardian.ps1'
$args = @(
  '-NoProfile',
  '-ExecutionPolicy', 'Bypass',
  '-WindowStyle', 'Hidden',
  '-File', $scriptPath,
  '-WorkspaceRoot', 'C:\OpenClaw Brain FastLane\workspace',
  '-Profile', 'fastlane',
  '-Port', '18790',
  '-Bind', 'loopback',
  '-TaskName', 'OpenClaw Gateway Port Guardian (fastlane)'
)
$p = Start-Process -FilePath 'powershell.exe' -ArgumentList $args -PassThru -WindowStyle Hidden
[ordered]@{ startedPid = [int]$p.Id; at = (Get-Date).ToString('o') } | ConvertTo-Json -Depth 4
