param([string]$GameDirectory,[string]$LanPackageDirectory,[switch]$CheckOnly,[switch]$NonInteractive,[switch]$FreshBase)
. (Join-Path $PSScriptRoot 'Coop-Core.ps1')
$game=Get-CoopGameDirectory $GameDirectory
if(!$CheckOnly){Assert-CoopClosed}
$deltas=@(foreach($name in @('client.json','server.json')){Get-Content -LiteralPath (Join-Path (Split-Path -Parent $PSScriptRoot) "patches\$name") -Raw|ConvertFrom-Json})
if($deltas.Count -ne 2 -or $deltas[0].FileName -cne 'Need For Speed The Run.exe' -or $deltas[1].FileName -cne 'NFSTR_Server.exe'){
 throw 'Unexpected patch file list.'
}
# Accept upgrades from the previous release and the verified local test baseline.
$deltas=@(foreach($entry in $deltas){
    $selected=$entry
    $current=Join-Path $game $entry.FileName
    if(!$FreshBase -and (Test-Path -LiteralPath $current)){
        $hash=Get-CoopFileHash $current
        $stem=if($entry.FileName -eq 'NFSTR_Server.exe'){'server'}else{'client'}
        foreach($suffix in @('-upgrade','-research-upgrade','-v0_3-upgrade','-v0_4-upgrade','-v0_5-upgrade','-v0_6-upgrade','-v0_7_1-upgrade','-v0_7_2-upgrade','-v0_7_3-upgrade','-v0_7_3-marcus-upgrade','-v0_7_7-upgrade','-r2-upgrade','-native-r3-upgrade','-night-upgrade','-meme-upgrade','-handback-upgrade','-v0_7_23-upgrade','-v0_7_22-upgrade','-v0_7_21-upgrade','-v0_7_17-upgrade','-v0_7_16-upgrade','-v0_7_15-upgrade','-exp0715-upgrade','-r12b-upgrade')){
            $candidate=Join-Path (Split-Path -Parent $PSScriptRoot) ("patches\"+$stem+$suffix+'.json')
            if(Test-Path -LiteralPath $candidate){
                $upgrade=Get-Content -LiteralPath $candidate -Raw|ConvertFrom-Json
                if($hash -eq $upgrade.OriginalSha256){
                    if($upgrade.FileName -cne $entry.FileName -or $upgrade.PatchedLength -ne $entry.PatchedLength -or $upgrade.PatchedSha256 -ine $entry.PatchedSha256){
                        throw 'Wrong upgrade target.'
                    }
                    $selected=$upgrade;break
                }
            }
        }
    }
    $selected
})
$support=Get-Content -LiteralPath (Join-Path (Split-Path -Parent $PSScriptRoot) 'patches\support-files.json') -Raw|ConvertFrom-Json
if(@($support).Count -ne 2 -or 'dinput8.dll' -cnotin $support.RelativePath -or 'Scripts\NFSTR_LANOnlineHelper.asi' -cnotin $support.RelativePath){
 throw 'Unexpected LAN file list.'
}
if(!$LanPackageDirectory -and !$CheckOnly){
    $missingBase=$false
    foreach($delta in $deltas){
        $path=Join-Path $game $delta.FileName
        if(!(Test-Path -LiteralPath $path) -or (Get-CoopFileHash $path) -notin @($delta.OriginalSha256,$delta.PatchedSha256)){$missingBase=$true}
    }
    foreach($file in $support){$path=Join-Path $game $file.RelativePath;if(!(Test-Path -LiteralPath $path) -or (Get-CoopFileHash $path) -ne $file.Sha256){$missingBase=$true}}
    if($missingBase -and $NonInteractive){throw 'LAN_BASE_REQUIRED: run the setup (Setup.exe) for the LAN base.'}
    if($missingBase){$LanPackageDirectory=Read-Host 'Folder containing the extracted original LAN package v1 (May 29, 2024)'}
}
$addonRoot=Join-Path (Split-Path -Parent $PSScriptRoot) 'addons'
$addonManifest=Get-Content -LiteralPath (Join-Path $addonRoot 'manifest.json') -Raw|ConvertFrom-Json
foreach($item in $addonManifest.files.PSObject.Properties){
 $file=Join-Path $addonRoot $item.Name
 if((Get-CoopFileHash $file) -ne $item.Value){throw ('Add-on checksum mismatch: '+$item.Name)}
}
$music=Join-Path $addonRoot 'audio-slider\NFS-Audio-Patch.ps1'
function Get-CoopInstallMusicMode {
 $enabled=$true;$personal=Join-Path $script:CoopStateRoot 'launcher.json'
 if(Test-Path -LiteralPath $personal){try{$saved=Get-Content -LiteralPath $personal -Raw|ConvertFrom-Json;if($saved.MusicMix -is [bool]){$enabled=$saved.MusicMix}}catch{throw 'Personal settings damaged; original preserved.'}}
 if($enabled){return 'Apply'};return 'Restore'
}
. (Join-Path $PSScriptRoot 'Coop-ItalianStatus.ps1')
$italian=Get-CoopItalianStatus -GameDirectory $game
if($italian -cnotin 'base','it120'){throw 'Community Patch incomplete. Verify local game data first.'}
$installMusicMode=Get-CoopInstallMusicMode
if($italian -eq 'base'){& $music -GamePath $game -Mode $installMusicMode -CheckOnly -CheckInstallAccess:($FreshBase -or !$CheckOnly)}
$staged=@{}
function Read-BaseFile([string]$Relative,[string[]]$AllowedHashes){
    $candidates=@((Join-Path $game $Relative))
    if($LanPackageDirectory){
        $source=[IO.Path]::GetFullPath($LanPackageDirectory.Trim('"'))
        if($source.Split('\') -contains 'THERUNBACKUP'){throw 'THERUNBACKUP cannot be used as a source.'}
        $candidates+=Join-Path $source $Relative
    }
    if($FreshBase){if(!$LanPackageDirectory){throw 'Fresh setup needs the verified LAN base'};$candidates=@((Join-Path $source $Relative))}
    foreach($candidate in $candidates){
        if(Test-Path -LiteralPath $candidate -PathType Leaf){
            $bytes=[IO.File]::ReadAllBytes($candidate)
            if((Get-CoopHash $bytes) -in $AllowedHashes){return ,$bytes}
        }
    }
    throw "Matching LAN files not found: $Relative. Run Setup.exe to download the original LAN package or specify its extracted folder with -LanPackageDirectory."
}
foreach($delta in $deltas){
    $bytes=Read-BaseFile $delta.FileName @($delta.OriginalSha256,$delta.PatchedSha256)
    $staged[$delta.FileName]=New-CoopPatchedBytes $bytes $delta
}
foreach($file in $support){$staged[$file.RelativePath]=Read-BaseFile $file.RelativePath @($file.Sha256)}
$staged['Scripts\NFSTR_LANOnlineHelper.ini']=[IO.File]::ReadAllBytes((Join-Path (Split-Path -Parent $PSScriptRoot) 'config\NFSTR_LANOnlineHelper.ini'))
foreach($name in @('NFSTR_DefinitiveEdition.asi','NFSTR_DefinitiveEdition.ini')){
 $staged[('Scripts\'+$name)]=[IO.File]::ReadAllBytes((Join-Path $addonRoot $name))
}
# Personal INIs are preserved byte-exactly; defaults are used only when missing.
$iniBefore=@{}
foreach($relative in @('Scripts\NFSTR_LANOnlineHelper.ini','Scripts\NFSTR_DefinitiveEdition.ini')){
 $existing=Join-Path $game $relative
 $iniBefore[$relative]=$null
 if(Test-Path -LiteralPath $existing -PathType Leaf){
  $bytes=[IO.File]::ReadAllBytes($existing)
  $iniBefore[$relative]=Get-CoopHash $bytes
  if($FreshBase -and $relative -eq 'Scripts\NFSTR_LANOnlineHelper.ini'){continue}
  $staged.Remove($relative)
 }
}
$settingsData=[ordered]@{}
$settingsBefore=$null
foreach($name in @('launcher.json','settings.json')){
 $personal=Join-Path $script:CoopStateRoot $name
 if(Test-Path -LiteralPath $personal){
  if((Get-Item -LiteralPath $personal).Length -gt 262144){throw 'Personal settings too large.'}
  $bytes=[IO.File]::ReadAllBytes($personal)
  $reader=[IO.StreamReader]::new([IO.MemoryStream]::new($bytes),[Text.UTF8Encoding]::new($false,$true),$true)
  try{$raw=$reader.ReadToEnd()}finally{$reader.Dispose()}
  # ConvertFrom-Json otherwise unwraps a single-element array as a valid object.
  if(!$raw -or !$raw.TrimStart().StartsWith('{')){throw 'Expected a JSON object.'}
  $parsed=$raw|ConvertFrom-Json -ErrorAction Stop
  if($parsed -isnot [pscustomobject]){throw 'Personal settings must be an object.'}
  if($name -eq 'settings.json'){
   $settingsBefore=$bytes
   foreach($p in $parsed.PSObject.Properties){$settingsData[$p.Name]=$p.Value}
  }
 }
}
$sameGame=$settingsData.GameDirectory -is [string] -and $settingsData.GameDirectory -ceq $game
if($settingsBefore -and !$sameGame){
 $settingsPath=Join-Path $script:CoopStateRoot 'settings.json'
 if([IO.File]::GetAttributes($settingsPath) -band [IO.FileAttributes]::ReadOnly){throw ("COOP_SETTINGS_READONLY: "+$settingsPath)}
}
$specialK=Join-Path $game 'd3d11.dll'
$removeSpecialK=$false
if(Test-Path -LiteralPath $specialK){
    if((Get-CoopFileHash $specialK) -ne '97db9964b9a9bd7af12c885ee5d697b876f33c7753686feaa35b1f8893c8d398'){throw 'Unrecognized d3d11.dll. File left unchanged.'}
    $removeSpecialK=$true
}
$changes=@(foreach($relative in $staged.Keys|Sort-Object){
    $target=Join-Path $game $relative
    $after=Get-CoopHash $staged[$relative]
    if($FreshBase -or !(Test-Path -LiteralPath $target) -or (Get-CoopFileHash $target) -ne $after){[ordered]@{RelativePath=$relative;AfterSha256=$after;AfterExists=$true}}
})
if($removeSpecialK){$changes += [ordered]@{RelativePath='d3d11.dll';AfterSha256=$null;AfterExists=$false}}
# Recheck the committed pair and the generated starter at the actual target.
function Assert-CoopInstalledPair([string]$Game,[string]$Directory){
 $index=Get-Content -LiteralPath (Join-Path $Directory 'package-manifest.json') -Raw -Encoding utf8 -ErrorAction Stop|ConvertFrom-Json -ErrorAction Stop
 $items=@($index.files|Where-Object {$_.path -ceq 'app/TheRunCoop-Starter.exe.payload'})
 if($items.Count -ne 1){throw 'Starter missing from manifest.'}
 $expected=@{
  (Join-Path $Directory 'TheRunCoop-Starter.exe')=$items[0].sha256
  (Join-Path $Game 'Need For Speed The Run.exe')=$index.client_sha256
  (Join-Path $Game 'NFSTR_Server.exe')=$index.server_sha256
 }
 foreach($target in $expected.Keys){
  $file=Get-Item -LiteralPath $target -Force -ErrorAction SilentlyContinue
  if(!$file -or $file.PSIsContainer -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
     $expected[$target] -isnot [string] -or $expected[$target] -notmatch '^[0-9a-f]{64}\z' -or
     (Get-FileHash -LiteralPath $target -Algorithm SHA256 -ErrorAction Stop).Hash -ine $expected[$target]){
   throw ('Starter missing or installed file differs. '+[IO.Path]::GetFileName($target))
  }
 }
}
$ownPackage=Split-Path -Parent $PSScriptRoot
$requireStarter=$false
if([IO.Path]::GetDirectoryName($ownPackage) -ieq [IO.Path]::GetFullPath($game).TrimEnd('\')){
 . (Join-Path $PSScriptRoot 'Coop-PackageFolder.ps1')
 # Preflight remains read-only. Deployment must have a usable starter before the first binary write.
 $requireStarter=$true
 [void](Install-CoopStarterExe -PackageDirectory $ownPackage -CheckOnly:$CheckOnly)
 if(!$CheckOnly -and !(Install-CoopStarterExe -PackageDirectory $ownPackage -CheckOnly)){throw 'Starter missing.'}
}
if($CheckOnly){[ordered]@{Status='verified';GameDirectory=$game;Changes=$changes;ContainsGameExecutables=$false}|ConvertTo-Json -Depth 5;return}
. (Join-Path $PSScriptRoot 'Coop-PowerShellRuntime.ps1')
[void](Resolve-CoopPowerShell7)
function Invoke-CoopInstallMusic {
 if($requireStarter){Assert-CoopInstalledPair $game $ownPackage}
 if($italian -eq 'base'){& $music -GamePath $game -Mode $installMusicMode}
}
function Write-CoopInstallFile([string]$Path,[byte[]]$Bytes,[string]$Expected,[string]$Previous){
 $temporary=Join-Path ([IO.Path]::GetDirectoryName($Path)) ([IO.Path]::GetRandomFileName())
 try{
  [IO.File]::WriteAllBytes($temporary,$Bytes)
  if((Get-CoopFileHash $temporary) -ine $Expected){throw 'Staged file differs.'}
  if($PSBoundParameters.ContainsKey('Previous')){
   Assert-CoopInstallFile $Path $Previous
   if(!$Previous){[IO.File]::Move($temporary,$Path);return}
  }
  if(Test-Path -LiteralPath $Path){[IO.File]::Replace($temporary,$Path,[NullString]::Value)}else{[IO.File]::Move($temporary,$Path)}
 }finally{if(Test-Path -LiteralPath $temporary){Remove-Item -LiteralPath $temporary}}
}

function Write-CoopInstallText([string]$Path,[string]$Text){
 $bytes=[Text.UTF8Encoding]::new($false).GetBytes($Text+[Environment]::NewLine)
 Write-CoopInstallFile $Path $bytes (Get-CoopHash $bytes)
}
function Assert-CoopInstallFile([string]$Path,[string]$Expected){
 if($Expected){
  if((Get-CoopFileHash $Path) -ieq $Expected){return}
 }elseif(!(Test-Path -LiteralPath $Path)){return}
 throw ("File changed during setup: "+$Path)
}
function Undo-CoopInstallFiles($Writes){
 $count=0
 for($i=$Writes.Count-1;$i -ge 0;$i--){
  $item=$Writes[$i]
  try{
   Assert-CoopInstallFile $item.Path $item.Expected
   if($item.Hash){
    $bytes=$item.Bytes
    if($item.Source){Assert-CoopInstallFile $item.Source $item.Hash;$bytes=[IO.File]::ReadAllBytes($item.Source)}
    Write-CoopInstallFile $item.Path $bytes $item.Hash $item.Expected
   }else{Remove-Item -LiteralPath $item.Path}
   Assert-CoopInstallFile $item.Path $item.Hash
   if(!$item.Metadata){$count++}
  }catch{Write-Warning ("Rollback incomplete: "+$item.Path+" - "+$_.Exception.Message)}
 }
 return $count
}
function Invoke-CoopRetiredCleanupAfterSuccess {
    if([IO.Path]::GetDirectoryName([IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))) -ine [IO.Path]::GetFullPath($game).TrimEnd('\')){return}
    # v0.7.21 (package_tidy_edits): keine Stub-Bedingung mehr (es wird keine Batchdatei mehr geschrieben). Es bleibt die
    # Pruefung oben: das Paket liegt direkt im Spielordner; aufgerufen wird nur nach erfolgreicher Installation dieses Pakets.
    try{
        . (Join-Path $PSScriptRoot 'Coop-VersionCleanup.ps1')
        $report=@(Invoke-CoopRetiredPackageCleanup -GameDirectory $game -ActivePackage (Split-Path -Parent $PSScriptRoot) -Commit -NewInstallationVerified)
        $report|ConvertTo-Json -Depth 6|Set-Content -LiteralPath (Join-Path $script:CoopStateRoot 'cleanup-last.json') -Encoding utf8
    }catch{Write-Warning ('Old versions preserved / Alte Versionen erhalten: '+$_.Exception.Message)}
}
# 26.11.2026 (Virenschutz): after a successful installation of this package in the game folder: remove the download mark
# from the own package files, look for old .vbs shortcuts (v0.7.21: Coop-PackageFolder.ps1 points old shortcuts at the starter EXE) and remove the old .vbs next to this
# package (only byte-identical shipped versions). Coop-StarterMigration.ps1; failures only warn, the install stays.
function Invoke-CoopStarterMigrationAfterSuccess {
    if([IO.Path]::GetDirectoryName([IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))) -ine [IO.Path]::GetFullPath($game).TrimEnd('\')){return}
    $migration=Join-Path $PSScriptRoot 'Coop-StarterMigration.ps1'
    if(!(Test-Path -LiteralPath $migration -PathType Leaf)){return}
    try{
        . $migration
        $report=[ordered]@{Unblocked=(Unblock-CoopPackageFiles (Split-Path -Parent $PSScriptRoot));Links=@(Update-CoopStarterLinks -GameDirectory $game -PackageDirectory (Split-Path -Parent $PSScriptRoot));Removed=@(Remove-CoopRetiredStarters (Split-Path -Parent $PSScriptRoot))}
        $report|ConvertTo-Json -Depth 4|Set-Content -LiteralPath (Join-Path $script:CoopStateRoot 'starter-migration-last.json') -Encoding utf8
        foreach($row in $report.Links){Write-Output ('Shortcut updated: '+$row.Link)}
    }catch{Write-Warning ('Starter migration skipped: '+$_.Exception.Message)}
}
# 08.12.2026 (v0.7.19, docs/superpowers/specs/2026-12-08-paketordner-launcher-design.md): after the starter migration,
# TheRunCoop-Starter.exe from the payload, shortcuts to it, package root hidden except the shortcut and the guides.
function Invoke-CoopPackageFolderAfterSuccess {
    if([IO.Path]::GetDirectoryName([IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))) -ine [IO.Path]::GetFullPath($game).TrimEnd('\')){return}
    $folderSetup=Join-Path $PSScriptRoot 'Coop-PackageFolder.ps1'
    if(!(Test-Path -LiteralPath $folderSetup -PathType Leaf)){return}
    try{
        . $folderSetup
        $report=Invoke-CoopPackageFolderSetup -GameDirectory $game -PackageDirectory (Split-Path -Parent $PSScriptRoot)
        $report|ConvertTo-Json -Depth 4|Set-Content -LiteralPath (Join-Path $script:CoopStateRoot 'package-folder-last.json') -Encoding utf8
    }catch{Write-Warning ('Package folder setup skipped: '+$_.Exception.Message)}
}
$applied=[Collections.Generic.List[object]]::new()
function Save-CoopInstallState([string]$Name,[string]$Text,[byte[]]$Previous){
 [void][IO.Directory]::CreateDirectory($script:CoopStateRoot)
 $path=Join-Path $script:CoopStateRoot $Name
 if($Name -eq 'settings.json' -and $sameGame){
  Assert-CoopInstallFile $path (Get-CoopHash $Previous)
  return
 }
 if($Name -eq 'last-install.txt' -and (Test-Path -LiteralPath $path)){$Previous=[IO.File]::ReadAllBytes($path)}
 $bytes=[Text.UTF8Encoding]::new($false).GetBytes($Text)
 $record=@{Path=$path;Metadata=$true;Bytes=$Previous;Expected=(Get-CoopHash $bytes)}
 if($null -ne $Previous){$record.Hash=Get-CoopHash $Previous}
 Write-CoopInstallFile $path $bytes $record.Expected $record.Hash
 $applied.Add($record)
 Assert-CoopInstallFile $path $record.Expected
}
# As in Save-CoopSettings, merge GameDirectory with all existing properties.
# Settings for this directory need only be verified, never reserialized.
$settingsText=if(!$sameGame){$settingsData.GameDirectory=$game;$settingsData|ConvertTo-Json -Depth 100 -WarningAction Stop}
if(!$changes.Count){
 try{
  Save-CoopInstallState 'settings.json' $settingsText $settingsBefore
  Invoke-CoopInstallMusic
 }catch{
  $failure=$_
  [void](Undo-CoopInstallFiles $applied)
  throw $failure
 }
 Invoke-CoopRetiredCleanupAfterSuccess
 Invoke-CoopStarterMigrationAfterSuccess
 Invoke-CoopPackageFolderAfterSuccess
 Write-Output 'Co-op files are already up to date.'
 return
}
$stamp=(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,8)
$backup=Join-Path $script:CoopStateRoot "InstallBackups\$stamp"
New-Item -Path $backup -ItemType Directory -Force|Out-Null
foreach($entry in $changes){
    $target=Join-Path $game $entry.RelativePath
    $entry.BeforeExists=Test-Path -LiteralPath $target -PathType Leaf
    $entry.BeforeSha256=$null
    if($entry.BeforeExists){
        $entry.BeforeSha256=Get-CoopFileHash $target
    }
    if($iniBefore.ContainsKey($entry.RelativePath) -and $entry.BeforeSha256 -ne $iniBefore[$entry.RelativePath]){
        throw 'Personal settings changed. Retry setup.'
    }
    if($entry.BeforeExists){
        $copy=Join-Path $backup $entry.RelativePath
        New-Item -Path (Split-Path -Parent $copy) -ItemType Directory -Force|Out-Null
        Copy-Item -LiteralPath $target -Destination $copy
        if((Get-CoopFileHash $copy) -ne $entry.BeforeSha256){throw 'Could not verify the backup of the original files.'}
    }
}
$manifest=[ordered]@{Version='0.7.24-TEST';GameDirectory=$game;BackupDirectory=$backup;Timestamp=(Get-Date).ToString('o');Status='backed-up';Files=$changes}
$manifestPath=Join-Path $backup 'install-manifest.json'
$manifest|ConvertTo-Json -Depth 6|Set-Content -LiteralPath $manifestPath -Encoding utf8
try{
 foreach($entry in $changes){
  $target=Join-Path $game $entry.RelativePath
  Assert-CoopInstallFile $target $entry.BeforeSha256
  if($entry.AfterExists){
   New-Item -Path (Split-Path -Parent $target) -ItemType Directory -Force|Out-Null
   Write-CoopInstallFile $target $staged[$entry.RelativePath] $entry.AfterSha256 $entry.BeforeSha256
  }else{Remove-Item -LiteralPath $target}
  $applied.Add(@{Path=$target;Expected=$entry.AfterSha256;Hash=$entry.BeforeSha256;Source=(Join-Path $backup $entry.RelativePath)})
  Assert-CoopInstallFile $target $entry.AfterSha256
 }
 $manifest.Status='installed'
 Write-CoopInstallText $manifestPath ($manifest|ConvertTo-Json -Depth 6)
 Save-CoopInstallState 'settings.json' $settingsText $settingsBefore
 Save-CoopInstallState 'last-install.txt' ($manifestPath+[Environment]::NewLine)
 # The audio helper has its own rollback. No mandatory file writes after it.
 Invoke-CoopInstallMusic
}catch{
 $failure=$_
 $manifest.RollbackFiles=Undo-CoopInstallFiles $applied
 $manifest.Status='failed-rollback-attempted'
 try{Write-CoopInstallText $manifestPath ($manifest|ConvertTo-Json -Depth 6)}
 catch{Write-Warning ("Check backup: "+$backup+" - "+$_.Exception.Message)}
 throw $failure
}
Invoke-CoopRetiredCleanupAfterSuccess
Invoke-CoopStarterMigrationAfterSuccess
Invoke-CoopPackageFolderAfterSuccess
Write-Output 'Co-op installed. Start The Run Co-op from the Start menu or the game folder.'
Write-Output "Original files: $backup"
