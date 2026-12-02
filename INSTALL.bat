@echo off
rem NonnaHub installer for Windows. Double-click it, or run: INSTALL.bat [step NAME|gui|status|update|links|logs|stop|ha-token|immich-key]
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0installer\install.ps1" %*
rem Keep the window open when double-clicked.
if "%~1"=="" pause
