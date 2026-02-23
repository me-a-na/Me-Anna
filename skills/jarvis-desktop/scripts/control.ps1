param(
  [Parameter(Mandatory = $true)][string]$Command,
  [string[]]$CommandArgs
)

$scriptPath = Join-Path $PSScriptRoot "control.ahk"
$ahk = $null

$cmd = Get-Command AutoHotkey.exe -ErrorAction SilentlyContinue
if ($cmd) {
  $ahk = $cmd.Source
}

if (-not $ahk) {
  $candidates = @(
    "$env:LocalAppData\Programs\AutoHotkey\v2\AutoHotkey64.exe",
    "$env:LocalAppData\Programs\AutoHotkey\v2\AutoHotkey32.exe",
    "$env:ProgramFiles\AutoHotkey\v2\AutoHotkey64.exe",
    "$env:ProgramFiles\AutoHotkey\v2\AutoHotkey.exe",
    "$env:ProgramFiles(x86)\AutoHotkey\v2\AutoHotkey32.exe"
  )
  foreach ($c in $candidates) {
    if (Test-Path $c) { $ahk = $c; break }
  }
}

if (-not $ahk) {
  Write-Error "AutoHotkey v2 not found. Install AutoHotkey v2 and retry."
  exit 1
}

$argList = @($scriptPath, $Command)
if ($CommandArgs) {
  $argList += $CommandArgs
}

& $ahk @argList
exit $LASTEXITCODE
