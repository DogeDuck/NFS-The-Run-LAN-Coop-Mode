# Stage and verify a complete package before replacing its directory. No deletion.
function Publish-CoopUpdatePackage {
 param([Parameter(Mandatory)][string]$GameDirectory,[Parameter(Mandatory)][string]$SourcePackage,[Parameter(Mandatory)][string]$Version,[Parameter(Mandatory)][string]$CurrentPackageDirectory,[Parameter(Mandatory)][scriptblock]$VerifyPackage,[scriptblock]$InstallPackage)
 if($Version -cnotmatch '^\d+\.\d+(?:\.\d+)?-TEST\z'){throw 'Invalid published version / Ungueltige Releaseversion.'}
 $game=[IO.Path]::GetFullPath($GameDirectory).TrimEnd('\')
 $source=[IO.Path]::GetFullPath($SourcePackage).TrimEnd('\')
 $current=[IO.Path]::GetFullPath($CurrentPackageDirectory).TrimEnd('\')
 $target=[IO.Path]::GetFullPath((Join-Path $game ('TheRun-Coop-v'+$Version)))
 if($target -ieq $current -or $game.StartsWith($source+'\',[StringComparison]::OrdinalIgnoreCase) -or $game -ieq $source){throw 'Unsafe update layout / Unsichere Updatepfade.'}
 if($game -match '(?i)(^|\\)THERUNBACKUP(\\|$)'){throw 'Protected backup / Geschuetzte Sicherung.'}
 & $VerifyPackage $source
 $reuse=$false
 if(Test-Path -LiteralPath $target){
  $item=Get-Item -LiteralPath $target -Force
  if(!$item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Target is a link/file / Ziel ist eine Verknuepfung oder Datei.'}
  try{& $VerifyPackage $target;$reuse=$true}catch{}
  if($reuse){
   $hashes=@(foreach($folder in @($source,$target)){$manifestPath=Join-Path $folder 'package-manifest.json';if(Test-Path -LiteralPath $manifestPath -PathType Leaf){(Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash}})
   $reuse=$hashes.Count -eq 2 -and $hashes[0] -ceq $hashes[1]
  }
 }
 if($reuse){if($InstallPackage){& $InstallPackage $target};return [pscustomobject]@{PackageDirectory=$target;Reused=$true;QuarantinedDirectory=$null}}
 $id=[Guid]::NewGuid().ToString('N')
 $working=[IO.Path]::GetFullPath((Join-Path $game ('TheRun-UpdateWork-'+$id)))
 $quarantine=[IO.Path]::GetFullPath((Join-Path $game ('TheRun-Incomplete-'+$id)))
 # Verify the resolved absolute targets before any directory move.
 foreach($path in @($target,$working,$quarantine)){
  if([IO.Path]::GetDirectoryName($path) -ine $game){throw 'Update path escapes game folder / Updatepfad ausserhalb des Spielordners.'}
 }
 Copy-Item -LiteralPath $source -Destination $working -Recurse -ErrorAction Stop
 & $VerifyPackage $working
 if(@(Get-Process -Name 'Need For Speed The Run','NFSTR_Server' -ErrorAction SilentlyContinue).Count){throw 'Close game/server first / Spiel und Server zuerst schliessen.'}
 $moved=$false
 $promoted=$false
 try{
  if(Test-Path -LiteralPath $target){[IO.Directory]::Move($target,$quarantine);$moved=$true}
  [IO.Directory]::Move($working,$target)
  $promoted=$true
  & $VerifyPackage $target
  if($InstallPackage){& $InstallPackage $target}
 }catch{
  $failure=$_.Exception.Message
  try{
   if($promoted){
    $item=Get-Item -LiteralPath $target -Force -ErrorAction Stop
    if(!$item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Package folder changed.'}
    [IO.Directory]::Move($target,$working)
   }
   if($moved){[IO.Directory]::Move($quarantine,$target)}
  }catch{
   throw ($failure+" / Package rollback failed (Paketordner): "+$_.Exception.Message+" [$quarantine, $working]")
  }
  throw ($failure+" / Staging: "+$working)
 }
 [pscustomobject]@{PackageDirectory=$target;Reused=$false;QuarantinedDirectory=$(if($moved){$quarantine}else{$null})}
}
