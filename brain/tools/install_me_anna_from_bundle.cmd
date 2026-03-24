@echo off
setlocal
set "BUNDLE_ROOT=%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%BUNDLE_ROOT%install_me_anna_from_bundle.ps1" -BundleRoot "%BUNDLE_ROOT%" %*
exit /b %ERRORLEVEL%
