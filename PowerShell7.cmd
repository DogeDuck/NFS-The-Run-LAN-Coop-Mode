@echo off
rem Central PowerShell 7 starter of the co-op package. All PowerShell 7 entry points (.cmd) go through this file.
rem -ExecutionPolicy Bypass is needed here once: Windows PowerShell 5.1 runs no script at all under the Windows default
rem policy (Restricted), and an unpacked ZIP still carries the download mark until the installer removes it. The
rem setting applies to this process only and is inherited by its PowerShell children (PSExecutionPolicyPreference),
rem so no other script of the package passes it again. Nothing is changed in the system policy.
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "%~dp0Bootstrap-PowerShell7.ps1" %*
exit /b %errorlevel%
