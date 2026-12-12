@echo off
setlocal
title Dream Environment Check
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Check-UE5Environment.ps1" %*
echo.
echo Press any key to close this window...
pause >nul
