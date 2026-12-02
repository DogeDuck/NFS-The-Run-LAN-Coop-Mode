@echo off
rem Without arguments the setup window opens (Windows PowerShell 5.1); the console of the start stays minimized and
rem closes again. Replaces Setup.vbs (26.11.2026). With arguments: Install-Coop.ps1 in PowerShell 7, e.g. -CheckOnly.
if not "%~1"=="" goto advanced
start "The Run Co-op - Setup" /min "%ComSpec%" /d /c call "%~dp0WindowsPowerShell.cmd" -WindowStyle Minimized -File "%~dp0Start-SetupWindow.ps1"
exit /b
:advanced
call "%~dp0PowerShell7.cmd" -NoProfile -File "%~dp0Install-Coop.ps1" %*
exit /b %errorlevel%
