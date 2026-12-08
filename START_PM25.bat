@echo off
setlocal
chcp 65001 >nul
title PM2.5 - Windows Launcher
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\windows_launcher\start.ps1" %*
set "PM25_EXIT=%ERRORLEVEL%"
if not "%PM25_EXIT%"=="0" (
  echo.
  echo 启动未完成。请查看上方提示和 scripts\windows_launcher\README_ZH.md。
  pause
)
exit /b %PM25_EXIT%
