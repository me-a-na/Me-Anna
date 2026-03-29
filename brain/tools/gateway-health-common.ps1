function Try-ParseGatewayJsonAny {
  param([Parameter(Mandatory = $true)][string]$RawText)

  try {
    return [ordered]@{ ok = $true; value = ($RawText | ConvertFrom-Json) }
  }
  catch {
    $trim = $RawText.Trim()
    $start = $trim.IndexOf("{")
    $end = $trim.LastIndexOf("}")
    if ($start -ge 0 -and $end -gt $start) {
      $slice = $trim.Substring($start, $end - $start + 1)
      try {
        return [ordered]@{ ok = $true; value = ($slice | ConvertFrom-Json) }
      }
      catch {
        return [ordered]@{ ok = $false; value = $null }
      }
    }

    return [ordered]@{ ok = $false; value = $null }
  }
}

function Get-GatewayHealthPortOwnerSnapshot {
  param([Parameter(Mandatory = $true)][int]$PortNumber)

  $conn = Get-NetTCPConnection -LocalPort $PortNumber -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($null -eq $conn) {
    return [ordered]@{
      listening = $false
      port = $PortNumber
      processId = 0
      processName = ""
      processStart = ""
    }
  }

  $ownerProcessId = [int]$conn.OwningProcess
  $proc = Get-Process -Id $ownerProcessId -ErrorAction SilentlyContinue
  return [ordered]@{
    listening = $true
    port = $PortNumber
    processId = $ownerProcessId
    processName = if ($proc) { [string]$proc.ProcessName } else { "" }
    processStart = if ($proc) { $proc.StartTime.ToString("o") } else { "" }
  }
}

function Invoke-GatewayLoopbackHttpProbe {
  param(
    [Parameter(Mandatory = $true)][int]$PortNumber,
    [string]$BindMode = "loopback",
    [int]$TimeoutSeconds = 5
  )

  $loopbackHost = if ([string]::IsNullOrWhiteSpace($BindMode) -or $BindMode -eq "loopback") { "127.0.0.1" } else { "127.0.0.1" }
  $url = "http://$loopbackHost`:$PortNumber/"

  try {
    $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec $TimeoutSeconds
    $statusCode = if ($null -ne $response.StatusCode) { [int]$response.StatusCode } else { 0 }
    return [ordered]@{
      healthy = $true
      observed = $true
      statusCode = $statusCode
      reason = "http_status_$statusCode"
      responseClass = "http_response"
      url = $url
      error = ""
    }
  }
  catch {
    $statusCode = 0
    $responseObserved = $false
    try {
      if ($null -ne $_.Exception.Response -and $null -ne $_.Exception.Response.StatusCode) {
        $statusCode = [int]$_.Exception.Response.StatusCode
        $responseObserved = $true
      }
    }
    catch {
      $statusCode = 0
      $responseObserved = $false
    }

    $healthy = $false
    $reason = "http_request_exception"
    $responseClass = "transport_exception"
    if ($responseObserved -and $statusCode -ge 200 -and $statusCode -lt 500) {
      $healthy = $true
      $reason = "http_status_$statusCode"
      $responseClass = "http_error_response"
    }
    elseif ($responseObserved) {
      $reason = "http_status_$statusCode"
      $responseClass = "http_error_response"
    }

    return [ordered]@{
      healthy = $healthy
      observed = $responseObserved
      statusCode = $statusCode
      reason = $reason
      responseClass = $responseClass
      url = $url
      error = [string]$_.Exception.Message
    }
  }
}

function Invoke-GatewayStatusAdvisoryProbe {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [scriptblock]$CliStatusInvoker
  )

  $advisory = [ordered]@{
    attempted = $false
    exitCode = $null
    parsedOk = $false
    reachable = $null
    error = ""
    warning = ""
    rawPreview = ""
  }

  if ($null -eq $CliStatusInvoker) {
    return $advisory
  }

  $advisory.attempted = $true
  try {
    $cliResult = & $CliStatusInvoker $ProfileName
    $exitCode = $null
    $raw = ""
    if ($cliResult -is [System.Collections.IDictionary] -or $cliResult.PSObject.Properties.Name -contains "exitCode") {
      $exitCode = $cliResult.exitCode
      $raw = [string]$cliResult.raw
    }
    else {
      $raw = [string]($cliResult | Out-String)
    }

    $advisory.exitCode = $exitCode
    $advisory.rawPreview = if ([string]::IsNullOrWhiteSpace($raw)) { "" } else { ($raw.Trim() -replace "\s+", " ").Substring(0, [Math]::Min(220, ($raw.Trim() -replace "\s+", " ").Length)) }

    $parsed = $null
    if (-not [string]::IsNullOrWhiteSpace($raw)) {
      $parsed = Try-ParseGatewayJsonAny -RawText $raw
    }
    $advisory.parsedOk = [bool]($parsed -and $parsed.ok)

    if ($advisory.parsedOk -and $null -ne $parsed.value -and $null -ne $parsed.value.gateway) {
      $gateway = $parsed.value.gateway
      $advisory.reachable = [bool]$gateway.reachable
      $advisory.error = [string]$gateway.error
      if (-not [bool]$gateway.reachable) {
        if ([string]$gateway.error -match 'missing scope:\s*operator\.read') {
          $advisory.warning = "cli_unreachable_missing_scope_operator.read"
        }
        elseif (-not [string]::IsNullOrWhiteSpace([string]$gateway.error)) {
          $advisory.warning = "cli_unreachable_$([string]$gateway.error)"
        }
        else {
          $advisory.warning = "cli_unreachable_advisory"
        }
      }
    }
    elseif ($exitCode -ne 0) {
      $advisory.warning = "cli_status_nonzero_exit"
    }
    elseif (-not [string]::IsNullOrWhiteSpace($raw)) {
      $advisory.warning = "cli_status_parse_failed"
    }
  }
  catch {
    $advisory.warning = "cli_status_exception"
    $advisory.error = [string]$_.Exception.Message
  }

  return $advisory
}

function Invoke-CompositeGatewayHealthProbe {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber,
    [string]$BindMode = "loopback",
    [scriptblock]$CliStatusInvoker = $null
  )

  $owner = Get-GatewayHealthPortOwnerSnapshot -PortNumber $PortNumber
  $httpProbe = Invoke-GatewayLoopbackHttpProbe -PortNumber $PortNumber -BindMode $BindMode
  $advisory = Invoke-GatewayStatusAdvisoryProbe -ProfileName $ProfileName -CliStatusInvoker $CliStatusInvoker

  $healthy = ([bool]$owner.listening -and [bool]$httpProbe.healthy)
  $reason = if ($healthy) {
    "local_loopback_http_healthy"
  }
  elseif (-not [bool]$owner.listening) {
    "port_not_listening"
  }
  elseif (-not [bool]$httpProbe.healthy) {
    "local_loopback_http_unhealthy"
  }
  else {
    "gateway_unhealthy"
  }

  $warnings = @()
  if (-not [string]::IsNullOrWhiteSpace([string]$advisory.warning)) {
    $warnings += [string]$advisory.warning
  }

  return [ordered]@{
    healthy = $healthy
    reason = $reason
    owner = $owner
    portListening = [bool]$owner.listening
    localHttp = $httpProbe
    advisoryCli = $advisory
    warnings = $warnings
  }
}

function Wait-ForCompositeGatewayHealth {
  param(
    [Parameter(Mandatory = $true)][string]$ProfileName,
    [Parameter(Mandatory = $true)][int]$PortNumber,
    [string]$BindMode = "loopback",
    [Parameter(Mandatory = $true)][int]$TimeoutSeconds,
    [Parameter(Mandatory = $true)][int]$PollMilliseconds,
    [scriptblock]$CliStatusInvoker = $null
  )

  $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
  $latestProbe = $null

  while ((Get-Date) -lt $deadline) {
    $latestProbe = Invoke-CompositeGatewayHealthProbe -ProfileName $ProfileName -PortNumber $PortNumber -BindMode $BindMode -CliStatusInvoker $CliStatusInvoker
    if ([bool]$latestProbe.healthy) {
      return [ordered]@{
        healthy = $true
        probe = $latestProbe
      }
    }
    Start-Sleep -Milliseconds $PollMilliseconds
  }

  if ($null -eq $latestProbe) {
    $latestProbe = Invoke-CompositeGatewayHealthProbe -ProfileName $ProfileName -PortNumber $PortNumber -BindMode $BindMode -CliStatusInvoker $CliStatusInvoker
  }

  return [ordered]@{
    healthy = [bool]$latestProbe.healthy
    probe = $latestProbe
  }
}
