@echo off
rem NonnaHub installer for Windows. Double-click it, or run: INSTALL.bat [step NAME|password NAME|status|update|links|logs|stop|ha-token]
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer\install.ps1" %*
rem Keep the window open when double-clicked.
if "%~1"=="" pause
