# Verified retired packages only. No recursive delete, no game/save file deletion.
function Get-CoopCleanupVersion {
 param([string]$Text)
 if($Text -notmatch '^(\d+)\.(\d+)(?:\.(\d+))?(?:-[A-Za-z0-9._-]+)?$'){throw 'unknown package version'}
 $patch=if($Matches[3]){[int]$Matches[3]}else{0}
 return [Version]::new([int]$Matches[1],[int]$Matches[2],$patch)
}
function Get-CoopRetiredPackagePlan {
 param([Parameter(Mandatory)][string]$GameDirectory,[Parameter(Mandatory)][string]$ActivePackage)
 $game=[IO.Path]::GetFullPath($GameDirectory).TrimEnd('\')
 $active=[IO.Path]::GetFullPath($ActivePackage).TrimEnd('\')
 if([IO.Path]::GetDirectoryName($active) -ine $game){throw 'Active package must be a direct game-folder child / Aktives Paket muss direkt im Spielordner liegen.'}
 if(!(Test-Path -LiteralPath (Join-Path $active 'package-manifest.json') -PathType Leaf)){throw 'Active package missing / Aktives Paket fehlt.'}
 $activeManifest=Get-Content -LiteralPath (Join-Path $active 'package-manifest.json') -Raw|ConvertFrom-Json
 if([IO.Path]::GetFileName($active) -cne ('TheRun-Coop-v'+[string]$activeManifest.version)){throw 'Active package identity differs / Identitaet des aktiven Pakets weicht ab.'}
 if($activeManifest.private_offline_candidate -isnot [bool] -or $activeManifest.private_offline_candidate -or [string]$activeManifest.version -cnotmatch '^\d+\.\d+\.\d+-TEST$'){return}
 $activeVersion=Get-CoopCleanupVersion ([string]$activeManifest.version)
 if($game -match '(?i)(^|\\)THERUNBACKUP(\\|$)'){throw 'Protected backup / Geschuetzte Sicherung.'}
 foreach($folder in @(Get-ChildItem -LiteralPath $game -Directory -Force)){
  if($folder.FullName -ieq $active -or $folder.Name -notmatch '^TheRun-Coop-v[A-Za-z0-9][A-Za-z0-9._-]*$'){continue}
  $row=[ordered]@{Path=$folder.FullName;Status='preserved';Reason='unverified';Files=@();Directories=@()}
  try{
   if($folder.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'link'}
   $manifestPath=Join-Path $folder.FullName 'package-manifest.json'
   $manifest=Get-Content -LiteralPath $manifestPath -Raw|ConvertFrom-Json
   if($folder.Name -cne ('TheRun-Coop-v'+[string]$manifest.version)){throw 'version/name mismatch'}
   if([string]$manifest.version -cnotmatch '^\d+\.\d+(?:\.\d+)?-TEST\z' -or
      $manifest.private_offline_candidate -or (Get-CoopCleanupVersion ([string]$manifest.version)) -ge $activeVersion){throw 'newer package version'}
   $allowed=New-Object 'System.Collections.Generic.Dictionary[string,string]' ([StringComparer]::OrdinalIgnoreCase)
   foreach($entry in @($manifest.files)){
    $name=[string]$entry.path;$hash=[string]$entry.sha256
    if(!$name -or $hash -notmatch '^[0-9a-fA-F]{64}$' -or [IO.Path]::IsPathRooted($name)){throw 'invalid manifest entry'}
    $target=[IO.Path]::GetFullPath((Join-Path $folder.FullName $name))
    if(!$target.StartsWith($folder.FullName+'\',[StringComparison]::OrdinalIgnoreCase) -or $target -ieq $manifestPath){throw 'path escape'}
    $allowed.Add($target,$hash)
   }
   if(!$allowed.Count){throw 'empty manifest'}
   $allowed.Add($manifestPath,(Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash)
   # 08.12.2026 (v0.7.19): what Install-Coop.ps1 created in the package folder (manifest 'generated'): the starter EXE
   # with the recorded SHA-256, the package shortcut by its exact name. Optional; removed with the package.
   $generated=New-Object 'System.Collections.Generic.Dictionary[string,object]' ([StringComparer]::OrdinalIgnoreCase)
   foreach($entry in @($manifest.generated)){
    if($null -eq $entry){continue}
    $name=[string]$entry.path;$kind=[string]$entry.kind
    if(!$name -or [IO.Path]::GetFileName($name) -cne $name -or ($kind -cne 'file' -and $kind -cne 'shortcut')){throw 'invalid generated entry'}
    if(($kind -ceq 'file' -and [string]$entry.sha256 -notmatch '^[0-9a-fA-F]{64}$') -or ($kind -ceq 'shortcut' -and [IO.Path]::GetExtension($name) -ine '.lnk')){throw 'invalid generated entry'}
    $target=Join-Path $folder.FullName $name
    if($allowed.ContainsKey($target) -or $generated.ContainsKey($target)){throw 'invalid generated entry'}
    $generated.Add($target,$entry)
   }
   $extra=0
   $queue=New-Object 'System.Collections.Generic.Queue[string]';$queue.Enqueue($folder.FullName)
   $files=New-Object 'System.Collections.Generic.List[object]';$dirs=New-Object 'System.Collections.Generic.List[string]'
   while($queue.Count){
    $directory=$queue.Dequeue();$dirs.Add($directory)
    foreach($item in @(Get-ChildItem -LiteralPath $directory -Force)){
     if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'link inside package'}
     if($item.PSIsContainer){$queue.Enqueue($item.FullName);continue}
     if(!$allowed.ContainsKey($item.FullName) -and !$generated.ContainsKey($item.FullName)){throw 'personal/unlisted file'}
     $hash=(Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash
     if($allowed.ContainsKey($item.FullName)){if($hash -ine $allowed[$item.FullName]){throw 'modified file'}}
     else{
      $entry=$generated[$item.FullName]
      if(([string]$entry.kind -ceq 'file' -and $hash -ine [string]$entry.sha256) -or ([string]$entry.kind -ceq 'shortcut' -and $item.Name -cne [string]$entry.path)){throw 'modified file'}
      $extra++
     }
     $files.Add([pscustomobject]@{Path=$item.FullName;Sha256=$hash})
    }
    if($files.Count+$dirs.Count -gt 10000){throw 'package exceeds bound'}
   }
   if($files.Count-$extra -ne $allowed.Count){throw 'missing package files'}
   $row.Status='eligible';$row.Reason='exact manifest';$row.Files=@($files.ToArray());$row.Directories=@($dirs.ToArray())
  }catch{$row.Reason=$_.Exception.Message}
  [pscustomobject]$row
 }
}

function Invoke-CoopRetiredPackageCleanup {
 param([Parameter(Mandatory)][string]$GameDirectory,[Parameter(Mandatory)][string]$ActivePackage,[switch]$Commit,[switch]$NewInstallationVerified)
 $plan=@(Get-CoopRetiredPackagePlan -GameDirectory $GameDirectory -ActivePackage $ActivePackage)
 if(!$Commit){return $plan}
 if(!$NewInstallationVerified){throw 'Verify the new installation first / Neue Installation zuerst pruefen.'}
 if(@(Get-Process -Name 'Need For Speed The Run','NFSTR_Server' -ErrorAction SilentlyContinue).Count){throw 'Close game/server first / Spiel und Server zuerst schliessen.'}
 foreach($row in $plan){
  if($row.Status -ne 'eligible'){$row;continue}
  # No recursive operations: only exact manifest files, then empty directories.
  foreach($file in $row.Files){
   if((Get-FileHash -LiteralPath $file.Path -Algorithm SHA256).Hash -ine $file.Sha256){throw 'Package changed during cleanup / Paket wurde zwischenzeitlich geaendert.'}
   Remove-Item -LiteralPath $file.Path -Force -ErrorAction Stop
  }
  foreach($directory in @($row.Directories|Sort-Object Length -Descending)){
   $item=Get-Item -LiteralPath $directory -Force
   if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Directory changed into link / Ordner wurde zu Verknuepfung.'}
   if(@(Get-ChildItem -LiteralPath $directory -Force).Count){throw 'Directory no longer empty / Ordner nicht mehr leer.'}
   Remove-Item -LiteralPath $directory -Force -ErrorAction Stop
  }
  $row.Status='removed';$row
 }
}
