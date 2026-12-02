@echo off
rem Garage window. The console of the start stays minimized and closes again. Replaces Garage-Fenster.vbs (26.11.2026).
start "The Run Co-op - Garage" /min "%ComSpec%" /d /c call "%~dp0PowerShell7.cmd" -NoProfile -WindowStyle Minimized -File "%~dp0Start-GarageWindow.ps1"
exit /b
