#requires -Version 7.0
# Partner display in its own UI process, like Start-GarageWindow.ps1 (26.11.2026, replaces Partner-Fenster.vbs).
# The start console (Partner-Fenster.cmd) stays minimized and closes; the window itself opens normally.
param([switch]$PassThru,[ValidateSet('auto','de','en','ru','es','pt')][string]$Language='auto')
$ErrorActionPreference='Stop'
$partner=Join-Path $PSScriptRoot 'Partner-Fenster.ps1'
if(!(Test-Path -LiteralPath $partner -PathType Leaf)){throw 'Partner-Fenster.ps1 is missing / fehlt.'}
$info=[Diagnostics.ProcessStartInfo]::new()
$info.FileName=Join-Path $PSHOME 'pwsh.exe'
$info.WorkingDirectory=$PSScriptRoot
$info.UseShellExecute=$false
# No console for the window process itself; the execution policy of the start is inherited.
$info.CreateNoWindow=$true
foreach($argument in @('-NoProfile','-STA','-File',$partner)){$info.ArgumentList.Add($argument)}
if($Language -ne 'auto'){$info.ArgumentList.Add('-Language');$info.ArgumentList.Add($Language)}
$partnerProcess=[Diagnostics.Process]::Start($info)
if($PassThru){return $partnerProcess}
