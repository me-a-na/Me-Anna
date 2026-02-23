param(
  [Parameter(Mandatory = $true)][string]$ShotPath,
  [Parameter(Mandatory = $true)][double]$ShotX,
  [Parameter(Mandatory = $true)][double]$ShotY,
  [string]$Button = 'Left',
  [int]$Count = 1
)

if (-not (Test-Path $ShotPath)) {
  Write-Error "Screenshot not found: $ShotPath"
  exit 1
}

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$vs = [System.Windows.Forms.SystemInformation]::VirtualScreen
$img = [System.Drawing.Image]::FromFile($ShotPath)
try {
  if ($img.Width -le 0 -or $img.Height -le 0) {
    Write-Error "Invalid screenshot dimensions: $($img.Width)x$($img.Height)"
    exit 1
  }

  $realX = [int][Math]::Round($ShotX * ($vs.Width / [double]$img.Width))
  $realY = [int][Math]::Round($ShotY * ($vs.Height / [double]$img.Height))

  $control = Join-Path $PSScriptRoot 'control.ps1'
  & $control -Command click -CommandArgs @($realX, $realY, $Button, $Count)
  if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

  Write-Output ("clicked real=({0},{1}) from shot=({2},{3}) image={4}x{5} virtual={6}x{7}" -f $realX,$realY,$ShotX,$ShotY,$img.Width,$img.Height,$vs.Width,$vs.Height)
}
finally {
  $img.Dispose()
}
