param([int]$RootPid)
$rows = Get-CimInstance Win32_Process | Where-Object {
  $_.ProcessId -eq $RootPid -or $_.ParentProcessId -eq $RootPid
} | Select-Object ProcessId, ParentProcessId, Name, CommandLine
$rows | ConvertTo-Json -Depth 6
