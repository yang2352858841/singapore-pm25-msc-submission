@echo off
rem Both user entry points share one environment, preflight and instance controller.
call "%~dp0..\START_PM25.bat" %*
exit /b %ERRORLEVEL%
