param(
  [string]$Workspace = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$ManifestPath = "",
  [string]$UserHome = $env:USERPROFILE,
  [switch]$Apply,
  [switch]$InstallMissing,
  [switch]$RepairTasks,
  [switch]$IncludeOptional,
  [switch]$StartRequiredTasks,
  [string]$ReportPath = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $false

if ([string]::IsNullOrWhiteSpace($ManifestPath)) {
  $ManifestPath = Join-Path $Workspace "brain\config\me_anna_host_bootstrap_manifest.json"
}

$resolvedWorkspace = (Resolve-Path -LiteralPath $Workspace).Path
$resolvedUserHome = (Resolve-Path -LiteralPath $UserHome).Path
$resolvedManifestPath = (Resolve-Path -LiteralPath $ManifestPath).Path

function Get-CurrentPrincipal {
  $identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
  return [ordered]@{
    name = [string]$identity.Name
    sid = [string]$identity.User.Value
  }
}

function Normalize-VersionText {
  param([string]$VersionText)

  if ([string]::IsNullOrWhiteSpace($VersionText)) {
    return ""
  }

  $trimmed = $VersionText.Trim()
  if ($trimmed.StartsWith("v", [System.StringComparison]::OrdinalIgnoreCase)) {
    $trimmed = $trimmed.Substring(1)
  }
  return $trimmed
}

function ConvertTo-VersionParts {
  param([string]$VersionText)

  $normalized = Normalize-VersionText -VersionText $VersionText
  if ([string]::IsNullOrWhiteSpace($normalized)) {
    return @()
  }

  $match = [regex]::Match($normalized, "\d+(?:\.\d+){0,3}")
  if (-not $match.Success) {
    return @()
  }

  return @($match.Value.Split(".") | ForEach-Object { [int]$_ })
}

function Test-VersionAtLeast {
  param(
    [string]$Actual,
    [string]$Minimum
  )

  if ([string]::IsNullOrWhiteSpace($Minimum)) {
    return $true
  }

  $actualParts = ConvertTo-VersionParts -VersionText $Actual
  $minimumParts = ConvertTo-VersionParts -VersionText $Minimum
  if (@($actualParts).Count -eq 0 -or @($minimumParts).Count -eq 0) {
    return $false
  }

  $maxCount = [Math]::Max(@($actualParts).Count, @($minimumParts).Count)
  for ($i = 0; $i -lt $maxCount; $i++) {
    $left = if ($i -lt @($actualParts).Count) { [int]$actualParts[$i] } else { 0 }
    $right = if ($i -lt @($minimumParts).Count) { [int]$minimumParts[$i] } else { 0 }
    if ($left -gt $right) { return $true }
    if ($left -lt $right) { return $false }
  }
  return $true
}

function Invoke-NativeCommand {
  param(
    [string]$FilePath,
    [string[]]$Arguments = @()
  )

  $raw = & $FilePath @Arguments 2>&1
  $exitCode = $LASTEXITCODE
  return [ordered]@{
    exitCode = [int]$exitCode
    output = (($raw | Out-String).Trim())
  }
}

function Get-ObjectStringProperty {
  param(
    $Object,
    [string]$PropertyName
  )

  if ($null -eq $Object) {
    return ""
  }
  if ($Object.PSObject.Properties.Name -contains $PropertyName) {
    return [string]$Object.$PropertyName
  }
  return ""
}

function Get-ObjectProperty {
  param(
    $Object,
    [string]$PropertyName
  )

  if ($null -eq $Object) {
    return $null
  }
  if ($Object.PSObject.Properties.Name -contains $PropertyName) {
    return $Object.$PropertyName
  }
  return $null
}

function Get-DependencyObservation {
  param($Dependency)

  $path = Get-ObjectStringProperty -Object $Dependency -PropertyName "path"
  $kind = Get-ObjectStringProperty -Object $Dependency -PropertyName "kind"
  $present = Test-Path -LiteralPath $path
  $observedVersion = ""
  $details = ""

  if ($present) {
    switch ($kind) {
      "binary" {
        if ([string]$Dependency.id -eq "node_runtime") {
          $result = Invoke-NativeCommand -FilePath $path -Arguments @("-v")
          if ($result.exitCode -eq 0) {
            $observedVersion = $result.output
          }
          else {
            $details = $result.output
          }
        }
        elseif ([string]$Dependency.id -eq "cloudflared") {
          $result = Invoke-NativeCommand -FilePath $path -Arguments @("--version")
          if ($result.exitCode -eq 0) {
            $observedVersion = (($result.output -split "`r?`n" | Select-Object -First 1) | Out-String).Trim()
          }
          else {
            $details = $result.output
          }
        }
      }
      "global_package" {
        $packageJsonPath = Join-Path $path "package.json"
        if (Test-Path -LiteralPath $packageJsonPath) {
          try {
            $packageJson = Get-Content -LiteralPath $packageJsonPath -Raw -Encoding UTF8 | ConvertFrom-Json
            $observedVersion = [string]$packageJson.version
          }
          catch {
            $details = $_.Exception.Message
          }
        }
        $entryPath = Get-ObjectStringProperty -Object $Dependency -PropertyName "entryPath"
        if (-not [string]::IsNullOrWhiteSpace($entryPath) -and -not (Test-Path -LiteralPath $entryPath)) {
          $present = $false
          $details = "entry path missing"
        }
      }
      "workspace_package" {
        $packageJsonPath = Join-Path $path "package.json"
        if (Test-Path -LiteralPath $packageJsonPath) {
          try {
            $packageJson = Get-Content -LiteralPath $packageJsonPath -Raw -Encoding UTF8 | ConvertFrom-Json
            $observedVersion = [string]$packageJson.version
          }
          catch {
            $details = $_.Exception.Message
          }
        }
        $entryPath = Get-ObjectStringProperty -Object $Dependency -PropertyName "entryPath"
        $cliPath = Get-ObjectStringProperty -Object $Dependency -PropertyName "cliPath"
        if (-not [string]::IsNullOrWhiteSpace($entryPath) -and -not (Test-Path -LiteralPath $entryPath)) {
          $present = $false
          $details = "entry path missing"
        }
        if ($present -and -not [string]::IsNullOrWhiteSpace($cliPath) -and -not (Test-Path -LiteralPath $cliPath)) {
          $present = $false
          $details = "cli path missing"
        }
      }
      "python_package" {
        $pythonCommand = Get-ObjectStringProperty -Object $Dependency -PropertyName "pythonCommand"
        if ([string]::IsNullOrWhiteSpace($pythonCommand)) {
          $pythonCommand = "python"
        }
        $packageName = Get-ObjectStringProperty -Object $Dependency -PropertyName "packageName"
        $code = ("import importlib.metadata,sys; print(importlib.metadata.version('{0}'))" -f $packageName)
        $result = Invoke-NativeCommand -FilePath $pythonCommand -Arguments @("-c", $code)
        if ($result.exitCode -eq 0) {
          $observedVersion = $result.output
        }
        else {
          $present = $false
          $details = $result.output
        }
      }
    }
  }

  $minimumVersion = Get-ObjectStringProperty -Object $Dependency -PropertyName "minimumVersion"
  $expectedVersion = Get-ObjectStringProperty -Object $Dependency -PropertyName "version"
  $versionOk = if ($present) { Test-VersionAtLeast -Actual $observedVersion -Minimum $minimumVersion } else { $false }
  if ([string]::IsNullOrWhiteSpace($minimumVersion)) {
    if ([string]::IsNullOrWhiteSpace($expectedVersion)) {
      $versionOk = $present
    }
    elseif ([string]::IsNullOrWhiteSpace($observedVersion)) {
      $versionOk = $present
    }
    else {
      $expectedNormalized = Normalize-VersionText -VersionText $expectedVersion
      $observedNormalized = Normalize-VersionText -VersionText $observedVersion
      $versionOk = ($observedNormalized.IndexOf($expectedNormalized, [System.StringComparison]::OrdinalIgnoreCase) -ge 0)
    }
  }

  return [ordered]@{
    id = [string]$Dependency.id
    kind = $kind
    path = $path
    required = $true
    present = [bool]$present
    observedVersion = $observedVersion
    expectedVersion = $expectedVersion
    minimumVersion = $minimumVersion
    versionOk = [bool]$versionOk
    details = $details
  }
}

function Install-Dependency {
  param($Dependency)

  $install = Get-ObjectProperty -Object $Dependency -PropertyName "install"
  if ($null -eq $install) {
    throw ("No install metadata for dependency {0}" -f ([string]$Dependency.id))
  }

  $manager = [string]$install.manager
  switch ($manager) {
    "winget" {
      $packageId = [string]$install.packageId
      $args = @(
        "install",
        "--id", $packageId,
        "--exact",
        "--accept-package-agreements",
        "--accept-source-agreements",
        "--disable-interactivity"
      )
      $result = Invoke-NativeCommand -FilePath "winget" -Arguments $args
      if ($result.exitCode -ne 0) {
        throw ("winget install failed for {0}: {1}" -f $packageId, $result.output)
      }
      return $result.output
    }
    "npm" {
      $npmCommand = [string]$install.npmCommand
      $packageSpec = [string]$install.packageSpec
      if (-not (Test-Path -LiteralPath $npmCommand)) {
        throw ("npm command missing: {0}" -f $npmCommand)
      }
      $result = Invoke-NativeCommand -FilePath $npmCommand -Arguments @("install", "-g", $packageSpec)
      if ($result.exitCode -ne 0) {
        throw ("npm install failed for {0}: {1}" -f $packageSpec, $result.output)
      }
      return $result.output
    }
    "npm_local" {
      $npmCommand = [string]$install.npmCommand
      $workingDirectory = [string]$install.workingDirectory
      if (-not (Test-Path -LiteralPath $npmCommand)) {
        throw ("npm command missing: {0}" -f $npmCommand)
      }
      if (-not (Test-Path -LiteralPath $workingDirectory)) {
        throw ("working directory missing: {0}" -f $workingDirectory)
      }
      $originalLocation = Get-Location
      try {
        Set-Location -LiteralPath $workingDirectory
        $result = Invoke-NativeCommand -FilePath $npmCommand -Arguments @("install")
      }
      finally {
        Set-Location -LiteralPath $originalLocation
      }
      if ($result.exitCode -ne 0) {
        throw ("npm local install failed in {0}: {1}" -f $workingDirectory, $result.output)
      }
      return $result.output
    }
    "pip" {
      $pythonCommand = [string]$install.pythonCommand
      $packageSpec = [string]$install.packageSpec
      if ([string]::IsNullOrWhiteSpace($pythonCommand)) {
        $pythonCommand = "python"
      }
      $args = @("-m", "pip", "install", $packageSpec)
      if ([bool]$install.userScope) {
        $args += "--user"
      }
      $result = Invoke-NativeCommand -FilePath $pythonCommand -Arguments $args
      if ($result.exitCode -ne 0) {
        throw ("pip install failed for {0}: {1}" -f $packageSpec, $result.output)
      }
      return $result.output
    }
    default {
      throw ("Unsupported install manager: {0}" -f $manager)
    }
  }
}

function Invoke-RuntimePatchTool {
  param(
    [string]$WorkspaceRoot,
    $PatchSpec,
    [bool]$ApplyPatch
  )

  $scriptPath = Join-Path $WorkspaceRoot "brain\tools\manage_openclaw_runtime_patch.ps1"
  if (-not (Test-Path -LiteralPath $scriptPath)) {
    return [ordered]@{
      status = "FAIL"
      id = Get-ObjectStringProperty -Object $PatchSpec -PropertyName "id"
      patchId = Get-ObjectStringProperty -Object $PatchSpec -PropertyName "patchId"
      state = "tool_missing"
      patched = $false
      needsApply = $false
      canApply = $false
      applied = $false
      changed = $false
      summary = "Runtime patch tool missing."
      detail = $scriptPath
    }
  }

  $registryPath = Get-ObjectStringProperty -Object $PatchSpec -PropertyName "registryPath"
  if (-not [string]::IsNullOrWhiteSpace($registryPath) -and -not [System.IO.Path]::IsPathRooted($registryPath)) {
    $registryPath = Join-Path $WorkspaceRoot $registryPath
  }
  $runtimeRoot = Get-ObjectStringProperty -Object $PatchSpec -PropertyName "runtimeRoot"
  $patchId = Get-ObjectStringProperty -Object $PatchSpec -PropertyName "patchId"
  $arguments = @(
    "-NoProfile",
    "-ExecutionPolicy",
    "Bypass",
    "-File",
    $scriptPath,
    "-WorkspaceRoot",
    $WorkspaceRoot,
    "-PatchId",
    $patchId
  )
  if (-not [string]::IsNullOrWhiteSpace($registryPath)) {
    $arguments += @("-RegistryPath", $registryPath)
  }
  if (-not [string]::IsNullOrWhiteSpace($runtimeRoot)) {
    $arguments += @("-RuntimeRoot", $runtimeRoot)
  }
  if ($ApplyPatch) {
    $arguments += "-Apply"
  }

  $result = Invoke-NativeCommand -FilePath "powershell.exe" -Arguments $arguments
  $parsed = $null
  if (-not [string]::IsNullOrWhiteSpace($result.output)) {
    try {
      $parsed = $result.output | ConvertFrom-Json
    }
    catch {
      $parsed = $null
    }
  }
  if ($null -eq $parsed) {
    return [ordered]@{
      status = if ($result.exitCode -eq 0) { "PASS" } else { "FAIL" }
      id = Get-ObjectStringProperty -Object $PatchSpec -PropertyName "id"
      patchId = $patchId
      state = "tool_error"
      patched = $false
      needsApply = $false
      canApply = $false
      applied = $false
      changed = $false
      summary = "Runtime patch tool returned non-JSON output."
      detail = $result.output
    }
  }

  $observation = [ordered]@{
    status = Get-ObjectStringProperty -Object $parsed -PropertyName "status"
    id = Get-ObjectStringProperty -Object $PatchSpec -PropertyName "id"
    patchId = Get-ObjectStringProperty -Object $parsed -PropertyName "patchId"
    state = Get-ObjectStringProperty -Object $parsed -PropertyName "state"
    patched = [bool](Get-ObjectProperty -Object $parsed -PropertyName "patched")
    needsApply = [bool](Get-ObjectProperty -Object $parsed -PropertyName "needsApply")
    canApply = [bool](Get-ObjectProperty -Object $parsed -PropertyName "canApply")
    applied = [bool](Get-ObjectProperty -Object $parsed -PropertyName "applied")
    changed = [bool](Get-ObjectProperty -Object $parsed -PropertyName "changed")
    patchFingerprint = Get-ObjectStringProperty -Object $parsed -PropertyName "patchFingerprint"
    runtimeRoot = Get-ObjectStringProperty -Object $parsed -PropertyName "runtimeRoot"
    targetPath = Get-ObjectStringProperty -Object $parsed -PropertyName "targetPath"
    observedPackageVersion = Get-ObjectStringProperty -Object $parsed -PropertyName "observedPackageVersion"
    summary = Get-ObjectStringProperty -Object $parsed -PropertyName "summary"
    detail = Get-ObjectStringProperty -Object $parsed -PropertyName "detail"
  }
  if ([string]::IsNullOrWhiteSpace($observation.status)) {
    $observation.status = if ($result.exitCode -eq 0) { "PASS" } else { "FAIL" }
  }
  return $observation
}

function Get-TaskObservation {
  param($TaskSpec)

  $taskName = Get-ObjectStringProperty -Object $TaskSpec -PropertyName "taskName"
  $expectedExecute = Get-ObjectStringProperty -Object $TaskSpec -PropertyName "execute"
  $expectedArguments = Get-ObjectStringProperty -Object $TaskSpec -PropertyName "arguments"
  $expectedEnabled = [bool](Get-ObjectProperty -Object $TaskSpec -PropertyName "enabled")
  $preferScheduledTaskPrimary = [bool](Get-ObjectProperty -Object $TaskSpec -PropertyName "preferScheduledTaskPrimary")
  $allowStartupFolderFallback = [bool](Get-ObjectProperty -Object $TaskSpec -PropertyName "allowStartupFolderFallback")
  $startupCmdName = Get-ObjectStringProperty -Object $TaskSpec -PropertyName "startupCmdName"
  $startupDir = [Environment]::GetFolderPath([Environment+SpecialFolder]::Startup)
  $startupCmdPath = if (-not [string]::IsNullOrWhiteSpace($startupCmdName)) { Join-Path $startupDir $startupCmdName } else { "" }
  $startupCmdExists = (-not [string]::IsNullOrWhiteSpace($startupCmdPath)) -and (Test-Path -LiteralPath $startupCmdPath)
  $task = Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue
  if ($null -eq $task) {
    if ($allowStartupFolderFallback -and $startupCmdExists) {
      return [ordered]@{
        taskName = $taskName
        exists = $true
        state = "startup_folder"
        execute = ""
        arguments = ""
        enabled = $true
        matches = $true
        primaryModeSatisfied = (-not $preferScheduledTaskPrimary)
        scheduledTaskPrimaryPreferred = [bool]$preferScheduledTaskPrimary
        startupFallbackActive = $true
        promotionNeeded = [bool]$preferScheduledTaskPrimary
      }
    }
    return [ordered]@{
      taskName = $taskName
      exists = $false
      state = "missing"
      execute = ""
      arguments = ""
      enabled = $false
      matches = $false
      primaryModeSatisfied = $false
      scheduledTaskPrimaryPreferred = [bool]$preferScheduledTaskPrimary
      startupFallbackActive = $false
      promotionNeeded = $false
    }
  }

  $execute = (@($task.Actions | ForEach-Object { [string]$_.Execute }) -join "; ").Trim()
  $arguments = (@($task.Actions | ForEach-Object { [string]$_.Arguments }) -join "; ").Trim()
  $enabled = ([string]$task.State -ne "Disabled")
  $matches = ($execute -eq $expectedExecute) -and ($arguments -eq $expectedArguments) -and ($enabled -eq $expectedEnabled)

  return [ordered]@{
    taskName = $taskName
    exists = $true
    state = [string]$task.State
    execute = $execute
    arguments = $arguments
    enabled = [bool]$enabled
    matches = [bool]$matches
    primaryModeSatisfied = $true
    scheduledTaskPrimaryPreferred = [bool]$preferScheduledTaskPrimary
    startupFallbackActive = [bool]$startupCmdExists
    promotionNeeded = $false
  }
}

function Register-TaskFromTemplate {
  param(
    $TaskSpec,
    [string]$WorkspaceRoot,
    [string]$UserHomeRoot,
    $Principal
  )

  $templateRelativePath = Get-ObjectStringProperty -Object $TaskSpec -PropertyName "templatePath"
  if ([string]::IsNullOrWhiteSpace($templateRelativePath)) {
    throw ("Task template missing for {0}" -f ([string]$TaskSpec.taskName))
  }

  $templatePath = Join-Path $WorkspaceRoot $templateRelativePath
  if (-not (Test-Path -LiteralPath $templatePath)) {
    throw ("Task template not found: {0}" -f $templatePath)
  }

  $xml = Get-Content -LiteralPath $templatePath -Raw -Encoding UTF8
  $replacements = [ordered]@{
    "{{AUTHOR_NAME}}" = [string]$Principal.name
    "{{USER_SID}}" = [string]$Principal.sid
    "{{USER_HOME}}" = $UserHomeRoot
    "{{WORKSPACE_ROOT}}" = $WorkspaceRoot
  }
  foreach ($entry in $replacements.GetEnumerator()) {
    $xml = $xml.Replace([string]$entry.Key, [string]$entry.Value)
  }

  $taskName = Get-ObjectStringProperty -Object $TaskSpec -PropertyName "taskName"
  $taskEnabled = [bool](Get-ObjectProperty -Object $TaskSpec -PropertyName "enabled")

  Register-ScheduledTask -TaskName $taskName -Xml $xml -Force | Out-Null
  if ($taskEnabled) {
    Enable-ScheduledTask -TaskName $taskName | Out-Null
  }
  else {
    Disable-ScheduledTask -TaskName $taskName | Out-Null
  }
}

function Write-ReportIfRequested {
  param(
    [string]$DestinationPath,
    [string]$JsonText
  )

  if ([string]::IsNullOrWhiteSpace($DestinationPath)) {
    return
  }

  $parent = Split-Path -Parent $DestinationPath
  if (-not [string]::IsNullOrWhiteSpace($parent)) {
    New-Item -ItemType Directory -Path $parent -Force | Out-Null
  }
  Set-Content -LiteralPath $DestinationPath -Value $JsonText -Encoding UTF8
}

$manifest = Get-Content -LiteralPath $resolvedManifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
$principal = Get-CurrentPrincipal

$requiredDependencies = @($manifest.dependencies.required)
$optionalDependencies = if ($IncludeOptional) { @($manifest.dependencies.optionalOrScopeLimited) } else { @() }
$allDependencies = @($requiredDependencies + $optionalDependencies)

$dependencyResults = @()
$actionsTaken = @()

foreach ($dependency in $allDependencies) {
  $required = @($requiredDependencies | Where-Object { [string]$_.id -eq [string]$dependency.id }).Count -gt 0
  $observation = Get-DependencyObservation -Dependency $dependency
  $observation.required = [bool]$required

  $needsRepair = (-not $observation.present) -or (-not $observation.versionOk)
  if ($Apply -and $needsRepair) {
    if ([string]$dependency.kind -eq "state_directory" -and -not $observation.present) {
      New-Item -ItemType Directory -Path ([string]$dependency.path) -Force | Out-Null
      $actionsTaken += [ordered]@{
        type = "create_directory"
        target = [string]$dependency.id
        detail = [string]$dependency.path
      }
      $observation = Get-DependencyObservation -Dependency $dependency
      $observation.required = [bool]$required
      $needsRepair = (-not $observation.present) -or (-not $observation.versionOk)
    }

    if ($needsRepair -and $InstallMissing -and $dependency.install) {
      $installOutput = Install-Dependency -Dependency $dependency
      $actionsTaken += [ordered]@{
        type = "install_dependency"
        target = [string]$dependency.id
        detail = $installOutput
      }
      $observation = Get-DependencyObservation -Dependency $dependency
      $observation.required = [bool]$required
    }
  }

  $dependencyResults += $observation
}

$requiredTasks = @($manifest.scheduledTasks | Where-Object { [bool]$_.requiredForFastlane })
$optionalTasks = if ($IncludeOptional) { @($manifest.scheduledTasks | Where-Object { -not [bool]$_.requiredForFastlane }) } else { @() }
$allTasks = @($requiredTasks + $optionalTasks)

$taskResults = @()
$requiredTaskNames = @($requiredTasks | ForEach-Object { Get-ObjectStringProperty -Object $_ -PropertyName "taskName" })
foreach ($taskSpec in $allTasks) {
  $observation = Get-TaskObservation -TaskSpec $taskSpec
  $needsPromotion = [bool]$observation.promotionNeeded
  $needsRepair = (-not $observation.exists) -or (-not $observation.matches) -or $needsPromotion
  if ($Apply -and $RepairTasks -and $needsRepair) {
    $allowStartupFolderFallback = [bool](Get-ObjectProperty -Object $taskSpec -PropertyName "allowStartupFolderFallback")
    try {
      Register-TaskFromTemplate -TaskSpec $taskSpec -WorkspaceRoot $resolvedWorkspace -UserHomeRoot $resolvedUserHome -Principal $principal
      $actionsTaken += [ordered]@{
        type = if ($needsPromotion) { "promote_task_primary" } else { "register_task" }
        target = [string]$taskSpec.taskName
        detail = [string]$taskSpec.templatePath
      }
    }
    catch {
      if ($needsPromotion -and $allowStartupFolderFallback) {
        $actionsTaken += [ordered]@{
          type = "task_promotion_deferred"
          target = [string]$taskSpec.taskName
          detail = $_.Exception.Message
        }
      }
      else {
        throw
      }
    }
    $observation = Get-TaskObservation -TaskSpec $taskSpec
  }

  if ($Apply -and $StartRequiredTasks -and [bool]$taskSpec.requiredForFastlane -and $observation.exists -and [string]$observation.state -ne "startup_folder") {
    $taskEnabled = [bool](Get-ObjectProperty -Object $taskSpec -PropertyName "enabled")
    $taskName = Get-ObjectStringProperty -Object $taskSpec -PropertyName "taskName"
    if ($taskEnabled -and $taskName -ne "OpenClaw Headvoice Script Waker (fastlane)") {
      try {
        Start-ScheduledTask -TaskName $taskName | Out-Null
        $actionsTaken += [ordered]@{
          type = "start_task"
          target = $taskName
          detail = "requested start"
        }
      }
      catch {
        $actionsTaken += [ordered]@{
          type = "start_task_error"
          target = $taskName
          detail = $_.Exception.Message
        }
      }
    }
  }

  $taskResults += $observation
}

$requiredRuntimePatches = @()
$optionalRuntimePatches = @()
if ($manifest.PSObject.Properties.Name -contains "runtimePatches") {
  $runtimePatchRoot = Get-ObjectProperty -Object $manifest -PropertyName "runtimePatches"
  $requiredRuntimePatches = @((Get-ObjectProperty -Object $runtimePatchRoot -PropertyName "required"))
  if ($IncludeOptional) {
    $optionalRuntimePatches = @((Get-ObjectProperty -Object $runtimePatchRoot -PropertyName "optionalOrScopeLimited"))
  }
}
$allRuntimePatches = @($requiredRuntimePatches + $optionalRuntimePatches)
$runtimePatchResults = @()
foreach ($runtimePatch in $allRuntimePatches) {
  $required = @($requiredRuntimePatches | Where-Object { [string]$_.id -eq [string]$runtimePatch.id }).Count -gt 0
  $observation = Invoke-RuntimePatchTool -WorkspaceRoot $resolvedWorkspace -PatchSpec $runtimePatch -ApplyPatch $Apply.IsPresent
  $observation.required = [bool]$required
  if ($Apply -and [bool]$observation.applied) {
    $actionsTaken += [ordered]@{
      type = "runtime_patch"
      target = [string]$observation.id
      detail = [string]$observation.summary
    }
  }
  $runtimePatchResults += $observation
}

$missingRequiredDependencies = @($dependencyResults | Where-Object { $_.required -and ((-not $_.present) -or (-not $_.versionOk)) })
$missingRequiredTasks = @($taskResults | Where-Object { ($requiredTaskNames -contains $_.taskName) -and ((-not $_.exists) -or (-not $_.matches)) })
$missingRequiredRuntimePatches = @($runtimePatchResults | Where-Object { $_.required -and (-not $_.patched) })
$overallStatus = if ((@($missingRequiredDependencies).Count -eq 0) -and (@($missingRequiredTasks).Count -eq 0) -and (@($missingRequiredRuntimePatches).Count -eq 0)) { "PASS" } else { "PARTIAL" }
$runNote = if ($Apply) { "apply run complete" } else { "dry-run only" }

$payload = New-Object System.Collections.Specialized.OrderedDictionary
$payload["status"] = $overallStatus
$payload["applied"] = [bool]$Apply
$payload["installMissing"] = [bool]$InstallMissing
$payload["repairTasks"] = [bool]$RepairTasks
$payload["includeOptional"] = [bool]$IncludeOptional
$payload["startRequiredTasks"] = [bool]$StartRequiredTasks
$payload["workspace"] = $resolvedWorkspace
$payload["userHome"] = $resolvedUserHome
$payload["manifestPath"] = $resolvedManifestPath
$payload["currentGatewayRuntime"] = $manifest.currentGatewayRuntime
$payload["recommendedTargetRuntime"] = $manifest.recommendedTargetRuntime
$payload["principal"] = $principal
$payload["dependencies"] = @($dependencyResults)
$payload["tasks"] = @($taskResults)
$payload["runtimePatches"] = @($runtimePatchResults)
$payload["actionsTaken"] = @($actionsTaken)
$payload["remainingMissingRequiredDependencies"] = @($missingRequiredDependencies | ForEach-Object { $_.id })
$payload["remainingBrokenTasks"] = @($missingRequiredTasks | ForEach-Object { $_.taskName })
$payload["remainingBrokenRuntimePatches"] = @($missingRequiredRuntimePatches | ForEach-Object { $_.id })
$payload["note"] = $runNote

$json = $payload | ConvertTo-Json -Depth 10
Write-ReportIfRequested -DestinationPath $ReportPath -JsonText $json
$json
