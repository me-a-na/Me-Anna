function Read-GuardianCommonJsonFile {
  param([Parameter(Mandatory = $true)][string]$Path)

  if (-not (Test-Path -LiteralPath $Path)) {
    return $null
  }
  try {
    $raw = Get-Content -LiteralPath $Path -Raw -Encoding UTF8
    if ([string]::IsNullOrWhiteSpace($raw)) {
      return $null
    }
    return $raw | ConvertFrom-Json
  }
  catch {
    return $null
  }
}

function Remove-CanonicalGuardianLock {
  param(
    [Parameter(Mandatory = $true)][string]$LockPath,
    [Parameter(Mandatory = $true)][scriptblock]$IsPidAlive,
    [int]$CurrentPid = 0
  )

  if (-not (Test-Path -LiteralPath $LockPath)) {
    return $false
  }

  try {
    $lockState = Read-GuardianCommonJsonFile -Path $LockPath
    $lockPid = 0
    if ($lockState -and $lockState.PSObject.Properties.Name -contains "pid") {
      try { $lockPid = [int]$lockState.pid } catch { $lockPid = 0 }
    }
    if ($lockPid -gt 0 -and $lockPid -ne $CurrentPid -and (& $IsPidAlive $lockPid)) {
      return $false
    }
    Remove-Item -LiteralPath $LockPath -Force -ErrorAction Stop
    return $true
  }
  catch {
    return $false
  }
}

function Acquire-CanonicalGuardianLock {
  param(
    [Parameter(Mandatory = $true)][string]$LockPath,
    [Parameter(Mandatory = $true)][string]$WorkspaceRoot,
    [Parameter(Mandatory = $true)][string]$TaskName,
    [Parameter(Mandatory = $true)][scriptblock]$IsPidAlive,
    [int]$CurrentPid = 0
  )

  $token = [guid]::NewGuid().ToString()
  $payload = [ordered]@{
    pid = $CurrentPid
    token = $token
    acquiredAt = (Get-Date).ToUniversalTime().ToString("o")
    workspace = $WorkspaceRoot
    taskName = $TaskName
  }
  $json = $payload | ConvertTo-Json -Depth 6
  $encoding = [System.Text.Encoding]::UTF8

  for ($attempt = 0; $attempt -lt 2; $attempt++) {
    try {
      $parent = Split-Path -Parent $LockPath
      if (-not [string]::IsNullOrWhiteSpace($parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
      }
      $stream = [System.IO.File]::Open($LockPath, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
      try {
        $bytes = $encoding.GetBytes($json)
        $stream.Write($bytes, 0, $bytes.Length)
      }
      finally {
        $stream.Dispose()
      }
      return [ordered]@{
        acquired = $true
        reason = ""
        token = $token
      }
    }
    catch [System.IO.IOException] {
      $lockState = Read-GuardianCommonJsonFile -Path $LockPath
      $lockPid = 0
      if ($lockState -and $lockState.PSObject.Properties.Name -contains "pid") {
        try { $lockPid = [int]$lockState.pid } catch { $lockPid = 0 }
      }
      if ($lockPid -gt 0 -and (& $IsPidAlive $lockPid)) {
        return [ordered]@{
          acquired = $false
          reason = "guardian lock active pid=$lockPid"
          token = ""
        }
      }
      [void](Remove-CanonicalGuardianLock -LockPath $LockPath -IsPidAlive $IsPidAlive -CurrentPid $CurrentPid)
      Start-Sleep -Milliseconds 150
    }
    catch {
      return [ordered]@{
        acquired = $false
        reason = $_.Exception.Message
        token = ""
      }
    }
  }

  return [ordered]@{
    acquired = $false
    reason = "guardian lock acquisition failed"
    token = ""
  }
}

function Release-CanonicalGuardianLock {
  param(
    [Parameter(Mandatory = $true)][string]$LockPath,
    [string]$Token
  )

  if (-not (Test-Path -LiteralPath $LockPath)) {
    return
  }

  $current = Read-GuardianCommonJsonFile -Path $LockPath
  if ($current -and $current.PSObject.Properties.Name -contains "token") {
    if ([string]$current.token -ne [string]$Token) {
      return
    }
  }
  Remove-Item -LiteralPath $LockPath -Force -ErrorAction SilentlyContinue
}
