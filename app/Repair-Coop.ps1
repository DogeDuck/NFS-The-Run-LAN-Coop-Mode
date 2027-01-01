#requires -Version 7.0
param([string]$GameDirectory='',[string]$PackageDirectory=(Split-Path -Parent $PSScriptRoot),[switch]$Apply,[ValidateSet('auto','de','en','ru','es','pt')][string]$Language='auto',[switch]$AsText)
$ErrorActionPreference='Stop'
function New-CoopRepairReport {
 param([string]$Status,[string]$Issue='',[array]$Confirmed=@(),[array]$Pending=@(),[array]$Blocked=@(),
       [string]$BackupDirectory='',[switch]$Verified,[switch]$Attempted)
 $preview=$Status -eq 'repair-check-only'
 [pscustomobject]@{
  Status=$Status;Issue=$Issue;Ready=($Verified -and !$Blocked.Count -and $Status -in 'healthy','repaired','repair-check-only')
  Verified=[bool]$Verified;Files=@(if($preview){$Pending}else{$Confirmed})
  Confirmed=$Confirmed;Pending=$Pending;Blocked=$Blocked
  Expected=($Confirmed.Count+$Pending.Count+$Blocked.Count)
  BackupDirectory=$BackupDirectory;Attempted=[bool]$Attempted
  WritesGame=$(if(!$Attempted){$false}elseif($Confirmed.Count){$true}else{$null})
  SaveRestore=$false;PersonalIniPreserved=$true
 }
}

function Assert-CoopRepairIndex {
 param([string]$PackageDirectory)
 # Require the files actually read by the plan to be covered by the manifest.
 # The unchanged engine checks the complete manifest against disk.
 $manifest=Read-CoopJsonObject (Resolve-CoopRepairChild $PackageDirectory 'package-manifest.json') 4MB
 $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
 foreach($entry in $manifest.files){
  if(!$seen.Add(([string]$entry.path).Replace('\','/'))){throw 'package'}
 }
 foreach($name in 'client.json','server.json','support-files.json'){
  if(!$seen.Contains('patches/'+$name)){throw 'package'}
 }
 $patches=Resolve-CoopRepairChild $PackageDirectory 'patches'
 foreach($file in Get-ChildItem -LiteralPath $patches -File){
  if($file.Name -match '^(client|server).*\.json$' -and !$seen.Contains('patches/'+$file.Name)){throw 'package'}
 }
 $targets=@{client='Need For Speed The Run.exe';server='NFSTR_Server.exe'}
 foreach($stem in $targets.Keys){
  $delta=Read-CoopJsonObject (Resolve-CoopRepairChild $patches ($stem+'.json')) 16MB
  if($delta.FileName -ine $targets[$stem]){throw 'package'}
 }
 $list=Resolve-CoopRepairChild $patches 'support-files.json'
 $rows=Get-Content -LiteralPath $list -Raw -Encoding UTF8|ConvertFrom-Json -NoEnumerate -Depth 32
 if($rows -isnot [array]){throw 'package'}
 $known=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
 foreach($target in $targets.Values){[void]$known.Add($target)}
 foreach($row in $rows){
  if([IO.Path]::GetExtension([string]$row.RelativePath) -ieq '.ini'){continue}
  if(!$row.RelativePath -or [string]$row.Sha256 -notmatch '^[a-fA-F0-9]{64}$' -or
     !$known.Add(([string]$row.RelativePath).Replace('\','/'))){throw 'package'}
 }
}

# One writer per local game directory across launcher, updater and setup.
function Enter-CoopGameWrite([string]$GameDirectory) {
 $path=[IO.Path]::GetFullPath($GameDirectory.Trim().Trim('"')).TrimEnd('\').ToUpperInvariant()
 $sha=[Security.Cryptography.SHA256]::Create()
 try{$id=[BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($path))).Replace('-','')}
 finally{$sha.Dispose()}
 # Fail immediately if another writer is active. Reclaim an abandoned mutex.
 $mutex=[Threading.Mutex]::new($false,'Local\TheRunCoop-Write-'+$id)
 $locked=$false
 try{
  try{$locked=$mutex.WaitOne(0)}catch [Threading.AbandonedMutexException]{$locked=$true}
  if(!$locked){throw 'COOP_WRITE_BUSY'}
  return $mutex
 }finally{if(!$locked){$mutex.Dispose()}}
}
function Exit-CoopGameWrite($Lock){
 if($null -ne $Lock){try{$Lock.ReleaseMutex()}finally{$Lock.Dispose()}}
}
function Get-CoopRepairReport {
 param([string]$GameDirectory,[string]$PackageDirectory,[switch]$Apply)
 if(!$Apply){return Get-CoopLockedRepairReport $GameDirectory $PackageDirectory}
 try{$lock=Enter-CoopGameWrite $GameDirectory}
 catch{
  if($_.Exception.Message -eq 'COOP_WRITE_BUSY'){return New-CoopRepairReport failed busy}
  return New-CoopRepairReport failed game
 }
 try{return Get-CoopLockedRepairReport $GameDirectory $PackageDirectory -Apply}
 finally{Exit-CoopGameWrite $lock}
}
function Get-CoopLockedRepairReport {
 param([string]$GameDirectory,[string]$PackageDirectory,[switch]$Apply)
 $ErrorActionPreference='Stop'
 try{
  $game=$GameDirectory.Trim().Trim('"')
  if(!$game -or !(Test-Path -LiteralPath $game -PathType Container) -or
     [IO.Path]::GetFullPath($game).Split('\') -contains 'THERUNBACKUP'){throw 'game'}
 }catch{return New-CoopRepairReport failed game}
 try{
  $index=Resolve-CoopRepairChild $PackageDirectory 'package-manifest.json'
  $initialHash=Get-CoopFileHash $index
  Assert-CoopRepairIndex $PackageDirectory
 }catch{return New-CoopRepairReport failed package}
 try{
  $plan=Get-CoopRepairPlan $game $PackageDirectory
  if($null -eq $plan.Changes -or $null -eq $plan.Blocked -or (Get-CoopFileHash $index) -cne $initialHash){throw 'package'}
  $names=@($plan.Changes|ForEach-Object RelativePath)
  $missing=@($plan.Blocked)
  if($plan.Ready -isnot [bool] -or ($plan.Ready -ne ($missing.Count -eq 0))){throw 'package'}
 }catch{
  $reason=switch -Regex ($_.Exception.Message){
   '^(Unsafe repair|Repair path|Repair links|Backup links|Protected backup)' {'game';break}
   '^(Incomplete package|Duplicate package|Package damaged|Unexpected native|Personal settings|Manifest/|Ungueltig|Patchsignatur|Pruefsumme|package)|JSON' {'package';break}
   default {'read'}
  }
  return New-CoopRepairReport failed $reason
 }
 if(!$Apply){return New-CoopRepairReport repair-check-only -Pending $names -Blocked $missing -Verified}
 if(!$plan.Ready){return New-CoopRepairReport blocked -Pending $names -Blocked $missing -Verified}
 if(!$names.Count){return New-CoopRepairReport healthy -Verified}
 $destination=Join-Path $env:LOCALAPPDATA ('TheRunStoryCoop\RepairBackups\'+[Guid]::NewGuid().ToString('N'))
 $issue='';$validReply=$false
 try{
  $result=Invoke-CoopRepairPlan $plan $destination
  $validReply=($result -isnot [array] -and $result.Status -ceq 'repaired' -and
               @($result.Files).Count -eq $names.Count -and !(Compare-Object $names @($result.Files) -CaseSensitive))
 }catch{
  $issue=if($_.Exception.Message -eq 'Bitte Spiel und Testserver zuerst schliessen.'){'busy'}else{'write'}
 }
 # A completion string alone never proves that the expected files are present.
 $confirmed=@()
 $backup=''
 $checked=$false
 try{
  $backupsOk=$true
  foreach($row in $plan.Changes){
   $target=Resolve-CoopRepairChild $plan.GameDirectory $row.RelativePath
   if($target -ine $row.Path){throw 'target'}
   if((Test-Path -LiteralPath $target -PathType Leaf) -and (Get-CoopFileHash $target) -ieq $row.AfterSha256){
    $confirmed+=$row.RelativePath
   }
   if($null -ne $row.BeforeSha256){
    $copy=Resolve-CoopRepairChild $destination $row.RelativePath
    if((Test-Path -LiteralPath $copy -PathType Leaf) -and (Get-CoopFileHash $copy) -ieq $row.BeforeSha256){
     $backup=$destination
    }else{$backupsOk=$false}
   }
  }
  if($validReply -and $backupsOk -and $confirmed.Count -eq $names.Count){
   $after=Get-CoopRepairPlan $game $PackageDirectory
   $checked=($null -ne $after.Changes -and $null -ne $after.Blocked -and
             $after.Ready -is [bool] -and $after.Ready -and !$after.Changes.Count -and
             !$after.Blocked.Count -and (Get-CoopFileHash $index) -ceq $initialHash)
  }
 }catch{$issue='verify'}
 $remaining=@($names|Where-Object {$_ -notin $confirmed})
 if($checked){return New-CoopRepairReport repaired -Confirmed $confirmed -BackupDirectory $backup -Verified -Attempted}
 if(!$issue){$issue='verify'}
 $state=if($confirmed.Count){'incomplete'}else{'failed'}
 New-CoopRepairReport $state $issue -Confirmed $confirmed -Pending $remaining -BackupDirectory $backup -Attempted
}

try{
 . (Join-Path $PSScriptRoot 'Coop-Language.ps1')
 $script:CoopLanguage=Get-CoopLanguage $Language
 . (Join-Path $PSScriptRoot 'Coop-Repair.ps1')
 . (Join-Path $PSScriptRoot 'Coop-RepairDialog.ps1')
 $report=Get-CoopRepairReport -GameDirectory $GameDirectory -PackageDirectory $PackageDirectory -Apply:$Apply
 $notice=Get-CoopRepairPresentation -Result $report -Language $script:CoopLanguage
 if($AsText){return $notice.Details}
 $report|Add-Member -NotePropertyName Message -NotePropertyValue $notice.Details
 $labels=if($script:CoopLanguage -eq 'de'){
  'Ergebnis','Zusammenfassung','Hinweis','Betroffene Dateien','Sicherungsordner'
 }elseif($script:CoopLanguage -eq 'ru'){
  'Результат','Сводка','Примечание','Затронутые файлы','Папка резервной копии'
 }elseif($script:CoopLanguage -eq 'es'){
  'Resultado','Resumen','Nota','Archivos afectados','Carpeta de copia de seguridad'
 }elseif($script:CoopLanguage -eq 'pt'){
  'Resultado','Resumo','Nota','Arquivos afetados','Pasta de backup'
 }else{
  'Outcome','Summary','Note','Affected files','Backup folder'
 }
 $displayValues=@($notice.Heading,$notice.Summary,$notice.Preservation,($notice.Affected -join ', '),$notice.BackupDirectory)
 for($i=0;$i -lt $labels.Count;$i++){
  $displayValue=if($displayValues[$i]){$displayValues[$i]}else{'—'}
  $report|Add-Member -NotePropertyName $labels[$i] -NotePropertyValue $displayValue
 }
 $display=[Management.Automation.PSPropertySet]::new('DefaultDisplayPropertySet',[string[]]$labels)
 $report|Add-Member -MemberType MemberSet -Name PSStandardMembers -Value ([Management.Automation.PSMemberInfo[]]@($display))
 return $report
}catch{
 $message=if($Language -eq 'de' -or ($Language -eq 'auto' -and $script:CoopLanguage -eq 'de')){
  'Die Prüfung konnte nicht abgeschlossen werden. Prüfe den Spielordner und das vollständige Paket.'
 }elseif($script:CoopLanguage -eq 'ru'){
  'Проверка не завершена. Проверьте папку игры и комплектность мода.'
 }elseif($script:CoopLanguage -eq 'es'){
  'No se pudo completar la comprobación. Revisa la carpeta del juego y el paquete del mod.'
 }elseif($script:CoopLanguage -eq 'pt'){
  'A verificação não foi concluída. Confira a pasta do jogo e o pacote do mod.'
 }else{'The check could not finish. Check the game folder and the complete package.'}
 if($AsText){return $message}
 return [pscustomobject]@{Status='failed';Issue='verify';Ready=$false;Verified=$false;Message=$message}
}
