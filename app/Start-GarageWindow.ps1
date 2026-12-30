#requires -Version 7.0
param([int]$GamePid=0,[switch]$RelayOnly,[switch]$PassThru,[ValidateSet('auto','de','en','ru','es','pt')][string]$Language='auto')
$ErrorActionPreference='Stop'
$garage=Join-Path $PSScriptRoot 'Garage-Fenster.ps1'
if(!(Test-Path -LiteralPath $garage -PathType Leaf)){
    $translations=Join-Path $PSScriptRoot 'Coop-GarageLanguage.ps1'
    if(Test-Path -LiteralPath $translations -PathType Leaf){
        . $translations
        throw (Get-GarageUiText 'Garage-Fenster.ps1 fehlt.' (Get-CoopLanguage $Language))
    }
    throw 'Garage-Fenster.ps1 is missing / fehlt.'
}
$info=[Diagnostics.ProcessStartInfo]::new()
$info.FileName=Join-Path $PSHOME 'pwsh.exe'
$info.WorkingDirectory=$PSScriptRoot
$info.UseShellExecute=$false
# CREATE_NO_WINDOW: no console for this UI process (a hidden or minimized start would also apply to the first
# GUI window). The start console (Garage-Fenster.cmd) stays minimized; the execution policy is inherited.
$info.CreateNoWindow=$true
foreach($argument in @('-NoProfile','-STA','-File',$garage)){
    $info.ArgumentList.Add($argument)
}
if($GamePid -gt 0){$info.ArgumentList.Add('-GamePid');$info.ArgumentList.Add([string]$GamePid)}
if($RelayOnly){$info.ArgumentList.Add('-RelayOnly')}
if($Language -ne 'auto'){$info.ArgumentList.Add('-Language');$info.ArgumentList.Add($Language)}
$garageProcess=[Diagnostics.Process]::Start($info)
if($PassThru){return $garageProcess}
