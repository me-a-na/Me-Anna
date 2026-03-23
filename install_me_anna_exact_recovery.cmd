@echo off
setlocal
set "WORKSPACE_ROOT=%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%WORKSPACE_ROOT%brain\tools\install_exact_recovery_bundle.ps1" -Workspace "%WORKSPACE_ROOT%" %*
exit /b %ERRORLEVEL%
