@echo off
call "%~dp0WindowsPowerShell.cmd" -File "%~dp0Start-CrashDiagnostics.ps1" -Action Export %*
pause
