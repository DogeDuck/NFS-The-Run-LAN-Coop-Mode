# Windows PowerShell5.1: separate UI process, so the minimized start console (Install.cmd, Setup.exe) does not
# minimize the setup window. The execution policy of the start is inherited.
$ErrorActionPreference='Stop'
$info=New-Object Diagnostics.ProcessStartInfo
$info.FileName=Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
$info.Arguments='-STA -NoProfile -File "'+(Join-Path $PSScriptRoot 'Setup-Coop.ps1')+'"'
$info.WorkingDirectory=$PSScriptRoot;$info.UseShellExecute=$false;$info.CreateNoWindow=$true
[void][Diagnostics.Process]::Start($info)
