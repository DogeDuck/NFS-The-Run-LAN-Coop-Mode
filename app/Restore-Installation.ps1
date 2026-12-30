. (Join-Path $PSScriptRoot 'Coop-Core.ps1')
Assert-CoopClosed
$last=Join-Path $script:CoopStateRoot 'last-install.txt'
if(!(Test-Path -LiteralPath $last)){throw 'Keine mit diesem Installer gesicherte Installation gefunden.'}
$manifestPath=[IO.Path]::GetFullPath((Get-Content -LiteralPath $last -Raw -Encoding utf8).Trim())
$backupRoot=[IO.Path]::GetFullPath((Join-Path $script:CoopStateRoot 'InstallBackups')).TrimEnd('\')+'\'
if(!$manifestPath.StartsWith($backupRoot,[StringComparison]::OrdinalIgnoreCase)){throw 'Sicherungsmanifest liegt ausserhalb des Sicherungsordners.'}
$manifest=Get-Content -LiteralPath $manifestPath -Raw -Encoding utf8|ConvertFrom-Json
$backup=[IO.Path]::GetFullPath($manifest.BackupDirectory).TrimEnd('\')
if((Split-Path -Parent $manifestPath) -ne $backup){throw 'Sicherungsordner stimmt nicht mit Manifest ueberein.'}
$folder=$manifest.GameDirectory
if($folder -isnot [string] -or !$folder -or ![IO.Path]::IsPathRooted($folder) -or [IO.Path]::GetFullPath($folder) -ine $folder -or
   $manifest.Files -isnot [array] -or !$manifest.Files.Count){
 throw 'Incomplete backup manifest / Sicherungsmanifest unvollstaendig.'
}
$game=Get-CoopGameDirectory $folder
function Write-CoopInstallFile([string]$Path,[byte[]]$Bytes,[string]$Expected,[string]$Previous){
 $temporary=Join-Path ([IO.Path]::GetDirectoryName($Path)) ([IO.Path]::GetRandomFileName())
 try{
  [IO.File]::WriteAllBytes($temporary,$Bytes)
  if((Get-CoopFileHash $temporary) -ine $Expected){throw 'Staged file differs / Vorbereitete Datei weicht ab.'}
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
 throw ("File changed during setup / Datei wurde waehrend der Installation geaendert. "+$Path)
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
  }catch{Write-Warning ("Rollback incomplete / Ruecknahme unvollstaendig. "+$item.Path+" - "+$_.Exception.Message)}
 }
 return $count
}
$allowed=@('Scripts\NFSTR_DefinitiveEdition.asi','Scripts\NFSTR_DefinitiveEdition.ini','Need For Speed The Run.exe','NFSTR_Server.exe','dinput8.dll','Scripts\NFSTR_LANOnlineHelper.asi','Scripts\NFSTR_LANOnlineHelper.ini','d3d11.dll')
$seen=@{}
foreach($entry in $manifest.Files){
 if($entry.RelativePath -isnot [string] -or $entry.RelativePath -notin $allowed -or $seen.ContainsKey($entry.RelativePath)){
  throw 'Unexpected or duplicate backup entry / Unerwarteter oder doppelter Sicherungseintrag.'
 }
 $seen[$entry.RelativePath]=$true
 foreach($when in 'Before','After'){
  $exists=$entry.($when+'Exists')
  $digest=$entry.($when+'Sha256')
  if($exists -isnot [bool] -or ($exists -and $digest -notmatch '^[0-9a-f]{64}$') -or (!$exists -and $digest)){
   throw 'Invalid backup entry / Fehlerhafter Sicherungseintrag.'
  }
 }
}
. (Join-Path $PSScriptRoot 'Coop-SoloExe.ps1')
$soloMarker=Join-Path $game $script:SoloMarkerName
$pendingSolo=Test-Path -LiteralPath $soloMarker -PathType Leaf
if($pendingSolo){
 $soloPath=Join-Path (Split-Path -Parent $PSScriptRoot) 'patches\client.json'
 $soloDelta=Read-SoloDelta $soloPath
}
$restore=@()
foreach($entry in $manifest.Files){
    $target=Join-Path $game $entry.RelativePath
    $exists=Test-Path -LiteralPath $target -PathType Leaf
    $hash=if($exists){Get-CoopFileHash $target}else{$null}
    # Check the expected result without running the independent solo repair yet.
    if($pendingSolo -and $entry.RelativePath -eq $script:SoloExeName -and $hash -eq $soloDelta.OriginalSha256){
        $hash=$soloDelta.PatchedSha256
    }
    $already=($exists -eq $entry.BeforeExists) -and (!$exists -or $hash -eq $entry.BeforeSha256)
    if($already){continue}
    if($entry.RelativePath -in @('Scripts\NFSTR_DefinitiveEdition.ini','Scripts\NFSTR_LANOnlineHelper.ini') -and $exists -and $hash -ne $entry.AfterSha256){
        Write-Output ('Kept personal settings / Persoenliche Einstellungen beibehalten. '+$entry.RelativePath)
        continue
    }
    if($exists -ne $entry.AfterExists -or ($exists -and $hash -ne $entry.AfterSha256)){throw ('Datei wurde seit Installation geaendert: '+$entry.RelativePath)}
    if($entry.BeforeExists -and (Get-CoopFileHash (Join-Path $backup $entry.RelativePath)) -ne $entry.BeforeSha256){throw 'Originalsicherung stimmt nicht.'}
    $restore+=$entry
}
$applied=[Collections.Generic.List[object]]::new()
try{
 if($pendingSolo){
  # Validate all required backups first. Keep both prior files for a later write error.
  $markerBytes=[IO.File]::ReadAllBytes($soloMarker)
  $clientPath=Join-Path $game $script:SoloExeName
  $clientBytes=[IO.File]::ReadAllBytes($clientPath)
  $before=Get-CoopHash $clientBytes
  $repair='error'
  try{$repair=Restore-SoloCoopExe $game $soloPath}
  finally{
   # The repair can also throw after replacing the client if the marker is locked.
   if($before -eq $soloDelta.OriginalSha256 -and $repair -in 'restored','error'){
    $applied.Add(@{Path=$clientPath;Expected=$soloDelta.PatchedSha256;Hash=$before;Bytes=$clientBytes})
   }
  }
  if($repair -notin 'restored','already-coop'){throw 'Solo repair unavailable / Solo-Reparatur nicht moeglich.'}
  $applied.Add(@{Path=$soloMarker;Expected=$null;Hash=(Get-CoopHash $markerBytes);Bytes=$markerBytes;Metadata=$true})
  Assert-CoopInstallFile $clientPath $soloDelta.PatchedSha256
  Assert-CoopInstallFile $soloMarker $null
 }
 foreach($entry in $restore){
  $target=Join-Path $game $entry.RelativePath
  $record=@{Path=$target;Expected=$entry.BeforeSha256;Hash=$entry.AfterSha256}
  if($entry.AfterExists){
   $record.Bytes=[IO.File]::ReadAllBytes($target)
   if((Get-CoopHash $record.Bytes) -ine $entry.AfterSha256){throw 'File changed / Datei wurde geaendert.'}
  }
  Assert-CoopInstallFile $target $entry.AfterSha256
  if($entry.BeforeExists){
   $source=Join-Path $backup $entry.RelativePath
   Write-CoopInstallFile $target ([IO.File]::ReadAllBytes($source)) $entry.BeforeSha256 $entry.AfterSha256
  }else{Remove-Item -LiteralPath $target}
  $applied.Add($record)
  Assert-CoopInstallFile $target $entry.BeforeSha256
 }
 $manifest.Status='restored'
 Write-CoopInstallText $manifestPath ($manifest|ConvertTo-Json -Depth 6)
}catch{
 $failure=$_
 [void](Undo-CoopInstallFiles $applied)
 throw $failure
}
# Existing links and launchers can belong to a different installation. Keep them.
Write-Output 'Previous mod files restored. Save games were left untouched. / Vorherige Mod-Dateien wiederhergestellt. Spielstaende blieben unveraendert.'
