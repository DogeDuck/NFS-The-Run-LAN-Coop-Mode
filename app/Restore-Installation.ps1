. (Join-Path $PSScriptRoot 'Coop-Core.ps1')
Assert-CoopClosed
$last=Join-Path $script:CoopStateRoot 'last-install.txt'
if(!(Test-Path -LiteralPath $last)){throw 'Keine mit diesem Installer gesicherte Installation gefunden.'}
$manifestPath=[IO.Path]::GetFullPath((Get-Content -LiteralPath $last -Raw).Trim())
$backupRoot=[IO.Path]::GetFullPath((Join-Path $script:CoopStateRoot 'InstallBackups')).TrimEnd('\')+'\'
if(!$manifestPath.StartsWith($backupRoot,[StringComparison]::OrdinalIgnoreCase)){throw 'Sicherungsmanifest liegt ausserhalb des Sicherungsordners.'}
$manifest=Get-Content -LiteralPath $manifestPath -Raw|ConvertFrom-Json
$backup=[IO.Path]::GetFullPath($manifest.BackupDirectory).TrimEnd('\')
if((Split-Path -Parent $manifestPath) -ne $backup){throw 'Sicherungsordner stimmt nicht mit Manifest ueberein.'}
$game=Get-CoopGameDirectory $manifest.GameDirectory
# Abgebrochene Solo-Sitzung: erst die installierte Koop-EXE zuruecksetzen, damit der Vergleich unten passt.
. (Join-Path $PSScriptRoot 'Coop-SoloExe.ps1')
[void](Restore-SoloCoopExe $game (Join-Path (Split-Path -Parent $PSScriptRoot) 'patches\client.json'))
$allowed=@('Scripts\NFSTR_DefinitiveEdition.asi','Scripts\NFSTR_DefinitiveEdition.ini','Need For Speed The Run.exe','NFSTR_Server.exe','dinput8.dll','Scripts\NFSTR_LANOnlineHelper.asi','Scripts\NFSTR_LANOnlineHelper.ini','d3d11.dll')
$restore=@()
foreach($entry in $manifest.Files){
    if($entry.RelativePath -notin $allowed){throw 'Unerwarteter Dateipfad in Sicherungsmanifest.'}
    $target=Join-Path $game $entry.RelativePath
    $exists=Test-Path -LiteralPath $target -PathType Leaf
    $hash=if($exists){Get-CoopFileHash $target}else{$null}
    $already=($exists -eq $entry.BeforeExists) -and (!$exists -or $hash -eq $entry.BeforeSha256)
    if($already){continue}
    if($entry.RelativePath -eq 'Scripts\NFSTR_DefinitiveEdition.ini' -and $exists -and $hash -ne $entry.AfterSha256){continue}   # 10.12.2026 (v0.7.20, launcher_settings_edits): persoenliche DE-INI bleibt
    if($exists -ne $entry.AfterExists -or ($exists -and $hash -ne $entry.AfterSha256)){throw ('Datei wurde seit Installation geaendert: '+$entry.RelativePath)}
    if($entry.BeforeExists -and (Get-CoopFileHash (Join-Path $backup $entry.RelativePath)) -ne $entry.BeforeSha256){throw 'Originalsicherung stimmt nicht.'}
    $restore+=$entry
}
foreach($entry in $restore){
    $target=Join-Path $game $entry.RelativePath
    if($entry.BeforeExists){
        Copy-Item -LiteralPath (Join-Path $backup $entry.RelativePath) -Destination $target -Force
        if((Get-CoopFileHash $target) -ne $entry.BeforeSha256){throw 'Wiederherstellung konnte nicht verifiziert werden.'}
    }elseif(Test-Path -LiteralPath $target){Remove-Item -LiteralPath $target}
}
$stub=Join-Path $game 'The Run starten (Koop + Solo).cmd'
if((Test-Path -LiteralPath $stub) -and ((Get-Content -LiteralPath $stub -Raw) -match 'TheRunStoryCoop-Starter')){Remove-Item -LiteralPath $stub}
# 08.12.2026 (v0.7.19): the shortcuts of Coop-PackageFolder.ps1 go with the stub (game folder: only with the starter mark;
# both: only when they open a co-op package folder of this game folder). Foreign shortcuts stay.
function Remove-CoopLauncherShortcuts([string]$GameDirectory,[string]$StartMenuDirectory){
    $root=[IO.Path]::GetFullPath($GameDirectory).TrimEnd('\')
    $shell=New-Object -ComObject WScript.Shell
    $links=[ordered]@{(Join-Path $root 'The Run starten (Koop + Solo).lnk')='TheRunStoryCoop-Starter'}
    if($StartMenuDirectory){$links[(Join-Path $StartMenuDirectory 'The Run Co-op.lnk')]=$null}
    foreach($path in $links.Keys){
        try{
            if(!(Test-Path -LiteralPath $path -PathType Leaf)){continue}
            $link=$shell.CreateShortcut($path)
            if($links[$path] -and [string]$link.Description -cne $links[$path]){continue}
            $target=[string]$link.TargetPath
            if(!$target){continue}
            $folder=[IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($target))
            if([IO.Path]::GetDirectoryName($folder) -ine $root -or [IO.Path]::GetFileName($folder) -notmatch '^TheRun-Coop-v[A-Za-z0-9][A-Za-z0-9._-]*$'){continue}
            Remove-Item -LiteralPath $path -Force
        }catch{Write-Warning ('Shortcut kept / Verknuepfung bleibt: '+$path+': '+$_.Exception.Message)}
    }
}
Remove-CoopLauncherShortcuts -GameDirectory $game -StartMenuDirectory ([Environment]::GetFolderPath('Programs'))
$manifest.Status='restored'
$manifest|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $manifestPath -Encoding utf8
Write-Output 'Der Zustand vor dieser Paketinstallation wurde wiederhergestellt. Spielstaende wurden nicht veraendert.'
