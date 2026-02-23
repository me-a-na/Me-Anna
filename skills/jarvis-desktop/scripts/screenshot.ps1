param(
  [string]$OutPath = (Join-Path $env:TEMP ("jarvis-shot-" + (Get-Date -Format "yyyyMMdd-HHmmss-fff") + ".png")),
  [int]$MaxWidth = 1280
)

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$bounds = [System.Windows.Forms.SystemInformation]::VirtualScreen
$bitmap = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$resized = $null

try {
  $graphics.CopyFromScreen($bounds.X, $bounds.Y, 0, 0, $bounds.Size)

  $finalImage = $bitmap
  if ($MaxWidth -gt 0 -and $bitmap.Width -gt $MaxWidth) {
    $scale = $MaxWidth / [double]$bitmap.Width
    $newWidth = [int][Math]::Round($bitmap.Width * $scale)
    $newHeight = [int][Math]::Round($bitmap.Height * $scale)

    $resized = New-Object System.Drawing.Bitmap $newWidth, $newHeight
    $g2 = [System.Drawing.Graphics]::FromImage($resized)
    try {
      $g2.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
      $g2.DrawImage($bitmap, 0, 0, $newWidth, $newHeight)
    }
    finally {
      $g2.Dispose()
    }
    $finalImage = $resized
  }

  $dir = Split-Path -Parent $OutPath
  if (-not [string]::IsNullOrWhiteSpace($dir)) {
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
  }

  if ([System.IO.Path]::GetExtension($OutPath).ToLowerInvariant() -ne '.png') {
    $OutPath = [System.IO.Path]::ChangeExtension($OutPath, '.png')
  }

  $finalImage.Save($OutPath, [System.Drawing.Imaging.ImageFormat]::Png)
  Write-Output $OutPath
}
finally {
  $graphics.Dispose()
  $bitmap.Dispose()
  if ($resized) { $resized.Dispose() }
}
