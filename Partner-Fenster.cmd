@echo off
rem Partner display (read-only). The console of the start stays minimized and closes again. Replaces Partner-Fenster.vbs (26.11.2026).
start "The Run Co-op - Partner" /min "%ComSpec%" /d /c call "%~dp0PowerShell7.cmd" -NoProfile -WindowStyle Minimized -File "%~dp0Start-PartnerWindow.ps1"
exit /b
