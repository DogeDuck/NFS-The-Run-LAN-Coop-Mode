@echo off
rem Central Windows PowerShell 5.1 starter of the co-op package (setup window, diagnostics, stop, restore). Those tools
rem run without PowerShell 7 and without Python on purpose. -ExecutionPolicy Bypass for the same reason as in
rem PowerShell7.cmd: only for this process and its PowerShell children; the system policy is not changed.
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass %*
exit /b %errorlevel%
