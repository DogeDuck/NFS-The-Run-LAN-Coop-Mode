@echo off
call "%~dp0PowerShell7.cmd" -STA -NoProfile -File "%~dp0Connect-Coop.ps1" -CarChoiceOnly
if errorlevel 1 pause
