$lockPath = 'C:\Users\Ceausexu\.openclaw-fastlane\agents\main\sessions\f41a15ac-b83c-4f45-9302-3a77b04167e5.jsonl.lock'
if (-not (Test-Path $lockPath)) {
  [ordered]@{ exists = $false } | ConvertTo-Json -Depth 6
  exit 0
}
$meta = Get-Item $lockPath | Select-Object FullName, LastWriteTime, Length
$raw = Get-Content $lockPath -Raw -Encoding UTF8
$lockPid = $null
try {
  $obj = $raw | ConvertFrom-Json
  if ($obj.PSObject.Properties.Name -contains 'pid') { $lockPid = [int]$obj.pid }
} catch {}
$procAlive = $false
if ($null -ne $lockPid) {
  $procAlive = [bool](Get-Process -Id $lockPid -ErrorAction SilentlyContinue)
}
[ordered]@{
  exists = $true
  meta = $meta
  lockPid = $lockPid
  lockPidAlive = $procAlive
  raw = $raw
} | ConvertTo-Json -Depth 8
