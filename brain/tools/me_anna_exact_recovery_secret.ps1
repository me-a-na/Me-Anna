param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [ValidateSet("set", "status", "clear", "get")]
  [string]$Action = "status",
  [string]$Passphrase = "",
  [switch]$ReadFromStdin,
  [switch]$Reveal
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Security

$resolvedWorkspace = (Resolve-Path -LiteralPath $Workspace).Path
$policyPath = Join-Path $resolvedWorkspace "brain\config\me_anna_exact_recovery_policy.json"
if (-not (Test-Path -LiteralPath $policyPath)) {
  throw "Exact recovery policy missing: $policyPath"
}

$policy = Get-Content -LiteralPath $policyPath -Raw -Encoding UTF8 | ConvertFrom-Json
$dpapi = $policy.dpapiSecret
$relativePath = [string]$dpapi.relativePath
$entropyLabel = [string]$dpapi.entropyLabel
$secretPath = Join-Path $env:USERPROFILE $relativePath

function Ensure-ParentDirectory {
  param([string]$Path)
  $parent = Split-Path -Parent $Path
  if (-not (Test-Path -LiteralPath $parent)) {
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
  }
}

function Get-EntropyBytes {
  param([string]$Text)
  return [System.Text.Encoding]::UTF8.GetBytes([string]$Text)
}

function Protect-SecretText {
  param(
    [string]$Plaintext,
    [string]$Entropy
  )
  $plainBytes = [System.Text.Encoding]::UTF8.GetBytes($Plaintext)
  $entropyBytes = Get-EntropyBytes -Text $Entropy
  $cipherBytes = [System.Security.Cryptography.ProtectedData]::Protect(
    $plainBytes,
    $entropyBytes,
    [System.Security.Cryptography.DataProtectionScope]::CurrentUser
  )
  return [Convert]::ToBase64String($cipherBytes)
}

function Unprotect-SecretText {
  param(
    [string]$Ciphertext,
    [string]$Entropy
  )
  $cipherBytes = [Convert]::FromBase64String($Ciphertext)
  $entropyBytes = Get-EntropyBytes -Text $Entropy
  $plainBytes = [System.Security.Cryptography.ProtectedData]::Unprotect(
    $cipherBytes,
    $entropyBytes,
    [System.Security.Cryptography.DataProtectionScope]::CurrentUser
  )
  return [System.Text.Encoding]::UTF8.GetString($plainBytes)
}

function Read-SecretPayload {
  if (-not (Test-Path -LiteralPath $secretPath)) {
    return $null
  }
  return (Get-Content -LiteralPath $secretPath -Raw -Encoding UTF8 | ConvertFrom-Json)
}

function Resolve-PassphraseText {
  if (-not [string]::IsNullOrWhiteSpace($Passphrase)) {
    return $Passphrase
  }
  if ($ReadFromStdin.IsPresent) {
    return [string]::Join("", [Console]::In.ReadToEnd())
  }
  return ""
}

$now = [DateTimeOffset]::UtcNow.ToString("o")

switch ($Action) {
  "set" {
    $resolvedPassphrase = Resolve-PassphraseText
    if ([string]::IsNullOrWhiteSpace($resolvedPassphrase)) {
      throw "Passphrase is required for action=set."
    }
    Ensure-ParentDirectory -Path $secretPath
    $payload = [ordered]@{
      kind = "me_anna_exact_recovery_dpapi_secret_v1"
      secretPath = $secretPath
      entropyLabel = $entropyLabel
      protectedPassphrase = Protect-SecretText -Plaintext $resolvedPassphrase -Entropy $entropyLabel
      updatedAt = $now
    }
    $payload | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $secretPath -Encoding UTF8
    [ordered]@{
      status = "PASS"
      action = "set"
      available = $true
      secretPath = $secretPath
      updatedAt = $now
    } | ConvertTo-Json -Depth 6
    break
  }
  "status" {
    $payload = Read-SecretPayload
    [ordered]@{
      status = "PASS"
      action = "status"
      available = [bool]($payload -and [string]$payload.protectedPassphrase)
      secretPath = $secretPath
      updatedAt = if ($payload) { [string]$payload.updatedAt } else { "" }
    } | ConvertTo-Json -Depth 6
    break
  }
  "clear" {
    if (Test-Path -LiteralPath $secretPath) {
      Remove-Item -LiteralPath $secretPath -Force
    }
    [ordered]@{
      status = "PASS"
      action = "clear"
      available = $false
      secretPath = $secretPath
      clearedAt = $now
    } | ConvertTo-Json -Depth 6
    break
  }
  "get" {
    $payload = Read-SecretPayload
    if (-not $payload) {
      [ordered]@{
        status = "FAIL"
        action = "get"
        reason = "exact recovery passphrase is not stored locally"
        available = $false
        secretPath = $secretPath
      } | ConvertTo-Json -Depth 6
      exit 1
    }
    $plain = Unprotect-SecretText -Ciphertext ([string]$payload.protectedPassphrase) -Entropy $entropyLabel
    [ordered]@{
      status = "PASS"
      action = "get"
      available = $true
      secretPath = $secretPath
      updatedAt = [string]$payload.updatedAt
      passphrase = if ($Reveal.IsPresent) { $plain } else { "" }
    } | ConvertTo-Json -Depth 6
    break
  }
}
