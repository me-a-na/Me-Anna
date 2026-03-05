[CmdletBinding(PositionalBinding=$false)]
param(
    [Parameter(Mandatory=$true)]
    [string]$Exe,

    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$CommandArgs,

    [string]$LogPath = "C:\OpenClaw Brain FastLane\workspace\commands log"
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $LogPath)) {
    New-Item -ItemType File -Path $LogPath -Force | Out-Null
}

$displayParts = @($Exe) + @($CommandArgs)
$displayCmd = ($displayParts | ForEach-Object {
    if ($_ -match '\s') { '"' + $_ + '"' } else { $_ }
}) -join ' '

$tsStart = Get-Date -Format "yyyy-MM-dd HH:mm:ss zzz"
Add-Content -LiteralPath $LogPath -Value "[$tsStart] $displayCmd"

$exitCode = 0
try {
    & $Exe @CommandArgs
    if ($null -ne $LASTEXITCODE) {
        $exitCode = [int]$LASTEXITCODE
    }
}
catch {
    $exitCode = 1
    throw
}
finally {
    $tsEnd = Get-Date -Format "yyyy-MM-dd HH:mm:ss zzz"
    Add-Content -LiteralPath $LogPath -Value "[$tsEnd] EXIT $exitCode"
}

exit $exitCode
