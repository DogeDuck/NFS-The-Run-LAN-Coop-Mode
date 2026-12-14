#requires -Version 7.0
param([switch]$PassThru)
$ErrorActionPreference='Stop'
$launcher=Join-Path $PSScriptRoot 'Connect-Coop.ps1'
if(!(Test-Path -LiteralPath $launcher -PathType Leaf)){throw 'Connect-Coop.ps1 is missing / fehlt.'}
$info=[Diagnostics.ProcessStartInfo]::new()
$info.FileName=Join-Path $PSHOME 'pwsh.exe'
$info.WorkingDirectory=$PSScriptRoot
$info.UseShellExecute=$false
# Separate UI process: the start console (Launch-Coop.cmd) stays minimized and closes, the launcher window opens
# normally. CREATE_NO_WINDOW: no console for this UI process; the execution policy of the start is inherited.
$info.CreateNoWindow=$true
foreach($argument in @('-NoProfile','-STA','-File',$launcher)){
    $info.ArgumentList.Add($argument)
}
$launcherProcess=[Diagnostics.Process]::Start($info)
if($PassThru){return $launcherProcess}
