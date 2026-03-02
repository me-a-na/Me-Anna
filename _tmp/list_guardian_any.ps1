$rows = Get-CimInstance Win32_Process | Where-Object {
  $_.CommandLine -and $_.CommandLine -match 'gateway-port-guardian\.ps1'
} | Select-Object ProcessId, ParentProcessId, Name, CommandLine
$rows | ConvertTo-Json -Depth 8
