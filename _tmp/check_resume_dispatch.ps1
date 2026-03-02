Start-Sleep -Seconds 4
$req='C:\OpenClaw Brain FastLane\workspace\brain\_state\lifecycle\gateway-resume-request.json'
$dispatch='C:\OpenClaw Brain FastLane\workspace\brain\_state\lifecycle\gateway-resume-dispatch-last.json'
[ordered]@{
  requestExists = (Test-Path $req)
  dispatchExists = (Test-Path $dispatch)
} | ConvertTo-Json -Depth 4
