@echo off
call "%~dp0PowerShell7.cmd" -NoProfile -File "%~dp0Start-Coop.ps1" -Role Host
if errorlevel 1 pause
