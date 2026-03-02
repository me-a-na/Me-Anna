Get-CimInstance Win32_Process |
  Where-Object { $_.Name -eq 'powershell.exe' -and $_.CommandLine } |
  Select-Object ProcessId, ParentProcessId, CommandLine |
  Sort-Object ProcessId |
  ConvertTo-Json -Depth 4
