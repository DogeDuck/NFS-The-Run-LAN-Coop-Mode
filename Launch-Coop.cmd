@echo off
rem The Run Co-op launcher. Without arguments the launcher window opens; the console of the start stays minimized
rem and closes again. Replaces Launch-Coop.vbs (26.11.2026, VIRENSCHUTZ-FEHLALARME-2026-11-26.md).
if not "%~1"=="" goto advanced
start "The Run Co-op" /min "%ComSpec%" /d /c call "%~dp0PowerShell7.cmd" -STA -NoProfile -WindowStyle Minimized -File "%~dp0Start-CoopWindow.ps1"
exit /b
:advanced
call "%~dp0PowerShell7.cmd" -STA -NoProfile -File "%~dp0Connect-Coop.ps1" %*
exit /b %errorlevel%
