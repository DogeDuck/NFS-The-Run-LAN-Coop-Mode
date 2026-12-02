@echo off
call "%~dp0WindowsPowerShell.cmd" -File "%~dp0Start-Diagnostics.ps1" -Action Record %*
pause
