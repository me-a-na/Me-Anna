$profile='fastlane'
$port=18790
$profileRx = ('-Profile\s+"?{0}"?' -f [regex]::Escape($profile))
$portRx = ('-Port\s+{0}' -f $port)
$rows = Get-CimInstance Win32_Process | Where-Object {
  $cmd = $_.CommandLine
  $cmd -and $cmd -match 'gateway-port-guardian\.ps1' -and $cmd -match $profileRx -and $cmd -match $portRx
} | Select-Object ProcessId, ParentProcessId, Name, CommandLine
$rows | ConvertTo-Json -Depth 6
