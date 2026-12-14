# Stage and verify a complete package before replacing its directory. No deletion.
# 26.11.2026: besides a published *-TEST release also a local *-EXPERIMENT package (Setup.exe or Install.cmd of a private
# test build that is never published; Update-Coop.ps1 still offers only *-TEST releases). Same checks for both. An
# experiment is rebuilt under the same version, so an existing experiment folder is reused only when its manifest is
# byte-identical to the source; otherwise it is moved aside (TheRun-Incomplete-*) like an unusable target, never deleted.
function Publish-CoopUpdatePackage {
 param([Parameter(Mandatory)][string]$GameDirectory,[Parameter(Mandatory)][string]$SourcePackage,[Parameter(Mandatory)][string]$Version,[Parameter(Mandatory)][string]$CurrentPackageDirectory,[Parameter(Mandatory)][scriptblock]$VerifyPackage)
 $experiment=$Version -cmatch '^\d+\.\d+(?:\.\d+)?-EXPERIMENT\z'
 if(!$experiment -and $Version -notmatch '^\d+\.\d+(?:\.\d+)?-TEST$'){throw 'Invalid published version / Ungueltige Releaseversion.'}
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
  if($reuse -and $experiment){
   $hashes=@(foreach($folder in @($source,$target)){$manifestPath=Join-Path $folder 'package-manifest.json';if(Test-Path -LiteralPath $manifestPath -PathType Leaf){(Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash}})
   $reuse=$hashes.Count -eq 2 -and $hashes[0] -ceq $hashes[1]
  }
 }
 if($reuse){return [pscustomobject]@{PackageDirectory=$target;Reused=$true;QuarantinedDirectory=$null}}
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
 try{
  if(Test-Path -LiteralPath $target){Move-Item -LiteralPath $target -Destination $quarantine -ErrorAction Stop;$moved=$true}
  Move-Item -LiteralPath $working -Destination $target -ErrorAction Stop
  & $VerifyPackage $target
 }catch{
  # Existing private content was preserved, never recursively deleted.
  if($moved -and !(Test-Path -LiteralPath $target)){Move-Item -LiteralPath $quarantine -Destination $target -ErrorAction Stop}
  throw
 }
 [pscustomobject]@{PackageDirectory=$target;Reused=$false;QuarantinedDirectory=$(if($moved){$quarantine}else{$null})}
}
