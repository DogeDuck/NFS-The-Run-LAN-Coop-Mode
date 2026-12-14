# Integrated LAN base for the setup (SETUP-LAN-MOD-INTEGRIERT-2026-12-05.md).
# Builds the four files of the original LAN script v1 (May 29 2024) in a staging folder, without a download if possible:
# - dinput8.dll (Ultimate ASI Loader, MIT) and Scripts\NFSTR_LANOnlineHelper.asi (MIT) come with the package
#   (addons/lan-base, listed in patches/lan-base.json);
# - Need For Speed The Run.exe (EA code, never shipped) comes from an existing LAN or co-op installation: the game folder or
#   an install backup, turned back into the LAN original with the package's own co-op deltas (reverse delta);
# - NFSTR_Server.exe comes from the same places, or is derived from the LAN client (3 bytes, patches/lan-base.json).
# What is still missing is reported; the caller then falls back to the original LAN archive (cache, MEGA, own file).
# Reads only; writes only below -Destination. Every result is checked by SHA-256. Windows PowerShell 5.1 and PowerShell 7.

function Get-CoopLanBaseHash([byte[]]$Bytes){
 $algorithm=[Security.Cryptography.SHA256]::Create()
 try{return ([BitConverter]::ToString($algorithm.ComputeHash($Bytes))).Replace('-','')}finally{$algorithm.Dispose()}
}
function ConvertFrom-CoopLanBase64([string]$Text){
 if([string]::IsNullOrEmpty($Text)){return ,(New-Object byte[] 0)}
 return ,([Convert]::FromBase64String($Text))
}
function Test-CoopLanBytesAt([byte[]]$Data,[long]$Offset,[byte[]]$Expected){
 if($Offset -lt 0 -or $Offset+$Expected.Length -gt $Data.Length){return $false}
 $slice=New-Object byte[] $Expected.Length
 [Array]::Copy($Data,$Offset,$slice,0,$Expected.Length)
 return [Collections.StructuralComparisons]::StructuralEqualityComparer.Equals($slice,$Expected)
}
function Invoke-CoopLanDeltaForward([byte[]]$Bytes,$Delta){
 # Same format and rules as New-CoopPatchedBytes (Coop-Core.ps1) and build_test_package.apply.
 if($Bytes.Length -ne [long]$Delta.OriginalLength -or (Get-CoopLanBaseHash $Bytes) -ine [string]$Delta.OriginalSha256){throw ('LAN delta: wrong source / falsche Quelle: '+$Delta.FileName)}
 $append=ConvertFrom-CoopLanBase64 ([string]$Delta.Append)
 if($Bytes.Length+$append.Length -ne [long]$Delta.PatchedLength){throw 'LAN delta: bad length / falsche Laenge.'}
 $result=New-Object byte[] ([int]$Delta.PatchedLength)
 [Array]::Copy($Bytes,$result,$Bytes.Length)
 foreach($run in @($Delta.Changes)){
  $before=ConvertFrom-CoopLanBase64 ([string]$run.Before);$after=ConvertFrom-CoopLanBase64 ([string]$run.After);$offset=[long]$run.Offset
  if($before.Length -ne $after.Length -or !(Test-CoopLanBytesAt $Bytes $offset $before)){throw 'LAN delta: signature mismatch / Patchsignatur stimmt nicht.'}
  [Array]::Copy($after,0,$result,$offset,$after.Length)
 }
 [Array]::Copy($append,0,$result,$Bytes.Length,$append.Length)
 if((Get-CoopLanBaseHash $result) -ine [string]$Delta.PatchedSha256){throw 'LAN delta: result checksum mismatch / Ergebnis-Pruefsumme falsch.'}
 return ,$result
}
function Invoke-CoopLanDeltaReverse([byte[]]$Bytes,$Delta){
 # Inverse of Invoke-CoopLanDeltaForward (build_test_package.reverse_apply): patched bytes back to the delta's source.
 if($Bytes.Length -ne [long]$Delta.PatchedLength -or (Get-CoopLanBaseHash $Bytes) -ine [string]$Delta.PatchedSha256){throw ('LAN delta: wrong patched input / falsche Eingabe: '+$Delta.FileName)}
 $length=[long]$Delta.OriginalLength
 $append=ConvertFrom-CoopLanBase64 ([string]$Delta.Append)
 if($length -lt 0 -or $length+$append.Length -ne $Bytes.Length -or !(Test-CoopLanBytesAt $Bytes $length $append)){throw 'LAN delta: append mismatch / Anhang stimmt nicht.'}
 $result=New-Object byte[] ([int]$length)
 [Array]::Copy($Bytes,$result,$length)
 foreach($run in @($Delta.Changes)){
  $before=ConvertFrom-CoopLanBase64 ([string]$run.Before);$after=ConvertFrom-CoopLanBase64 ([string]$run.After);$offset=[long]$run.Offset
  if($before.Length -ne $after.Length -or $offset+$before.Length -gt $length -or !(Test-CoopLanBytesAt $Bytes $offset $after)){throw 'LAN delta: reverse signature mismatch / Rueckwaerts-Signatur stimmt nicht.'}
  [Array]::Copy($before,0,$result,$offset,$before.Length)
 }
 if((Get-CoopLanBaseHash $result) -ine [string]$Delta.OriginalSha256){throw 'LAN delta: reverse checksum mismatch / Rueckwaerts-Pruefsumme falsch.'}
 return ,$result
}
function Read-CoopLanBaseJson([string]$Path,[long]$Limit=67108864){
 if((Get-Item -LiteralPath $Path -Force).Length -gt $Limit){throw ('LAN base: file too large / Datei zu gross: '+$Path)}
 return (Get-Content -LiteralPath $Path -Raw -Encoding UTF8|ConvertFrom-Json)
}
function Test-CoopLanBaseLink($Item){
 # Same rule as Test-CoopSetupFilesystemLink: cloud placeholders are fine, symlinks/junctions are not.
 return ($Item.LinkType -in @('SymbolicLink','Junction') -or ![string]::IsNullOrEmpty([string]$Item.LinkTarget))
}
function Get-CoopLanBaseChain {
 # The package's own co-op deltas of one EXE: patches\<stem>.json (LAN original -> this build) plus every
 # patches\<stem>-*.json that leads from an older build to this build. Together they turn any known co-op EXE back
 # into the LAN original.
 param([Parameter(Mandatory)][string]$PackageDirectory,[Parameter(Mandatory)][ValidateSet('client','server')][string]$Stem)
 $patches=Join-Path $PackageDirectory 'patches'
 $main=Read-CoopLanBaseJson (Join-Path $patches ($Stem+'.json'))
 $upgrades=@(foreach($file in @(Get-ChildItem -LiteralPath $patches -Filter ($Stem+'-*.json') -File|Sort-Object Name)){
  $delta=Read-CoopLanBaseJson $file.FullName
  if([string]$delta.FileName -ne [string]$main.FileName -or [string]$delta.PatchedSha256 -ine [string]$main.PatchedSha256){continue}
  if([string]$delta.OriginalSha256 -in @([string]$main.OriginalSha256,[string]$main.PatchedSha256)){continue}
  $delta
 })
 $hashes=@(@([string]$main.OriginalSha256,[string]$main.PatchedSha256)+@($upgrades|ForEach-Object{[string]$_.OriginalSha256})|ForEach-Object{$_.ToUpperInvariant()}|Select-Object -Unique)
 $lengths=@(@([long]$main.OriginalLength,[long]$main.PatchedLength)+@($upgrades|ForEach-Object{[long]$_.OriginalLength})|Select-Object -Unique)
 [pscustomobject]@{Stem=$Stem;FileName=[string]$main.FileName;OriginalSha256=([string]$main.OriginalSha256).ToUpperInvariant();Main=$main;Upgrades=$upgrades;AcceptedHashes=$hashes;Lengths=$lengths}
}
function ConvertTo-CoopLanOriginal([byte[]]$Bytes,$Chain){
 # LAN original from a known LAN/co-op EXE, or $null. Route: original | reverse | upgrade+reverse.
 $hash=Get-CoopLanBaseHash $Bytes
 if($hash -ieq $Chain.OriginalSha256){return [pscustomobject]@{Bytes=$Bytes;Route='original'}}
 if($hash -ieq [string]$Chain.Main.PatchedSha256){return [pscustomobject]@{Bytes=(Invoke-CoopLanDeltaReverse $Bytes $Chain.Main);Route='reverse'}}
 foreach($upgrade in @($Chain.Upgrades)){
  if($hash -ieq [string]$upgrade.OriginalSha256){
   $current=Invoke-CoopLanDeltaForward $Bytes $upgrade
   return [pscustomobject]@{Bytes=(Invoke-CoopLanDeltaReverse $current $Chain.Main);Route='upgrade+reverse'}
  }
 }
 return $null
}
function Get-CoopLanBaseManifest([string]$PackageDirectory){
 $path=Join-Path $PackageDirectory 'patches\lan-base.json'
 if(!(Test-Path -LiteralPath $path -PathType Leaf)){return $null}
 $manifest=Read-CoopLanBaseJson $path 4194304
 if([int]$manifest.format -ne 1){throw 'Unsupported lan-base.json / Unbekanntes lan-base.json.'}
 return $manifest
}
function Resolve-CoopLanBaseChild([string]$Root,[string]$Relative){
 $base=[IO.Path]::GetFullPath($Root).TrimEnd('\')
 if([string]::IsNullOrWhiteSpace($Relative) -or [IO.Path]::IsPathRooted($Relative) -or $Relative.Contains(':') -or $Relative -match '(^|[\\/])\.\.([\\/]|$)'){throw ('Invalid LAN base path / Ungueltiger Pfad: '+$Relative)}
 $path=[IO.Path]::GetFullPath((Join-Path $base $Relative))
 if(!$path.StartsWith($base+'\',[StringComparison]::OrdinalIgnoreCase)){throw ('Invalid LAN base path / Ungueltiger Pfad: '+$Relative)}
 return $path
}
function Get-CoopLanBaseRequirements([string]$PackageDirectory){
 # Same four files as Get-CoopSetupBaseRequirements (client/server: LAN original only).
 $rows=[Collections.Generic.List[object]]::new()
 foreach($stem in 'client','server'){
  $chain=Get-CoopLanBaseChain -PackageDirectory $PackageDirectory -Stem $stem
  $rows.Add([pscustomobject]@{RelativePath=$chain.FileName;Sha256=$chain.OriginalSha256;Kind=$stem;Chain=$chain})
 }
 foreach($row in @(Read-CoopLanBaseJson (Join-Path $PackageDirectory 'patches\support-files.json')|ForEach-Object{$_})){
  if([string]::IsNullOrWhiteSpace([string]$row.RelativePath)){continue}
  $rows.Add([pscustomobject]@{RelativePath=[string]$row.RelativePath;Sha256=([string]$row.Sha256).ToUpperInvariant();Kind='support';Chain=$null})
 }
 return $rows.ToArray()
}
function Get-CoopLanBaseSearchDirectories {
 # Game folder, the newest 24 install backups (like Coop-Repair), then explicit imports. Never THERUNBACKUP or links.
 param([string]$GameDirectory,[string]$BackupRoot,[string[]]$ExtraDirectory=@())
 $list=[Collections.Generic.List[object]]::new()
 if($GameDirectory){$list.Add([pscustomobject]@{Path=$GameDirectory;Source='game'})}
 if($BackupRoot -and (Test-Path -LiteralPath $BackupRoot -PathType Container) -and !(Test-CoopLanBaseLink (Get-Item -LiteralPath $BackupRoot -Force))){
  foreach($folder in @(Get-ChildItem -LiteralPath $BackupRoot -Directory -Force|Where-Object{!(Test-CoopLanBaseLink $_)}|Sort-Object Name -Descending|Select-Object -First 24)){
   $list.Add([pscustomobject]@{Path=$folder.FullName;Source='backup:'+$folder.Name})
  }
 }
 foreach($extra in @($ExtraDirectory|Where-Object{$_})){$list.Add([pscustomobject]@{Path=[string]$extra;Source='import'})}
 foreach($entry in $list){
  $full=[IO.Path]::GetFullPath([string]$entry.Path).TrimEnd('\')
  if($full.Split('\') -contains 'THERUNBACKUP' -or !(Test-Path -LiteralPath $full -PathType Container)){continue}
  if(Test-CoopLanBaseLink (Get-Item -LiteralPath $full -Force)){continue}
  [pscustomobject]@{Path=$full;Source=$entry.Source}
 }
}
function Read-CoopLanBaseCandidate([string]$Directory,[string]$Relative,[long[]]$Lengths=@()){
 $path=Resolve-CoopLanBaseChild $Directory $Relative
 if(!(Test-Path -LiteralPath $path -PathType Leaf)){return $null}
 $item=Get-Item -LiteralPath $path -Force
 if((Test-CoopLanBaseLink $item) -or $item.Length -gt 268435456){return $null}
 if($Lengths.Count -and ($item.Length -notin $Lengths)){return $null}
 return ,([IO.File]::ReadAllBytes($path))
}
function Write-CoopLanBaseFile([string]$Destination,[string]$Relative,[byte[]]$Bytes,[string]$Sha256){
 if((Get-CoopLanBaseHash $Bytes) -ine $Sha256){throw ('LAN base checksum mismatch / LAN-Basis-Pruefsumme falsch: '+$Relative)}
 $path=Resolve-CoopLanBaseChild $Destination $Relative
 [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($path))
 $temp=$path+'.'+[Guid]::NewGuid().ToString('N')+'.tmp'
 try{
  [IO.File]::WriteAllBytes($temp,$Bytes)
  if((Get-FileHash -LiteralPath $temp -Algorithm SHA256).Hash -ine $Sha256){throw ('LAN base write check failed / Schreibpruefung fehlgeschlagen: '+$Relative)}
  if(Test-Path -LiteralPath $path){Remove-Item -LiteralPath $path -Force}
  [IO.File]::Move($temp,$path)
 }finally{if(Test-Path -LiteralPath $temp){Remove-Item -LiteralPath $temp -Force}}
}
function New-CoopIntegratedLanBase {
 # Result: Directory, Complete, Files (RelativePath, Kind, Source, Route), Missing (RelativePath, Kind, Hashes accepted
 # in an import folder), Pending (the server while the client it is derived from is still missing), Warnings. Missing
 # rows fit Find-CoopSetupBaseFolder; call again with -ExtraDirectory after an import (files already in -Destination
 # with the right hash are kept).
 param(
  [Parameter(Mandatory)][string]$PackageDirectory,
  [Parameter(Mandatory)][string]$Destination,
  [string]$GameDirectory,
  [string]$BackupRoot=$(if($env:LOCALAPPDATA){Join-Path $env:LOCALAPPDATA 'TheRunStoryCoop\InstallBackups'}else{''}),
  [string[]]$ExtraDirectory=@()
 )
 $package=[IO.Path]::GetFullPath($PackageDirectory).TrimEnd('\')
 $target=[IO.Path]::GetFullPath($Destination).TrimEnd('\')
 if($target.Split('\') -contains 'THERUNBACKUP'){throw 'THERUNBACKUP is never used / THERUNBACKUP wird nicht verwendet.'}
 foreach($protected in @($package,$GameDirectory)){
  if(!$protected){continue}
  $full=[IO.Path]::GetFullPath($protected).TrimEnd('\')
  if($target -ieq $full -or $target.StartsWith($full+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'LAN base staging must be outside game and package / Arbeitsordner ausserhalb von Spiel und Paket.'}
 }
 $manifest=Get-CoopLanBaseManifest $package
 $requirements=Get-CoopLanBaseRequirements $package
 $directories=@(Get-CoopLanBaseSearchDirectories -GameDirectory $GameDirectory -BackupRoot $BackupRoot -ExtraDirectory $ExtraDirectory)
 [void][IO.Directory]::CreateDirectory($target)
 $files=[Collections.Generic.List[object]]::new();$missing=[Collections.Generic.List[object]]::new();$pending=[Collections.Generic.List[object]]::new()
 $warnings=[Collections.Generic.List[string]]::new()
 $clientBytes=$null;$clientHash=''
 foreach($row in $requirements){
  $bytes=$null;$source='';$route=''
  $staged=Resolve-CoopLanBaseChild $target $row.RelativePath
  if((Test-Path -LiteralPath $staged -PathType Leaf) -and (Get-FileHash -LiteralPath $staged -Algorithm SHA256).Hash -ieq $row.Sha256){
   $source='staged';$route='original'
   if($row.Kind -eq 'client'){$clientBytes=[IO.File]::ReadAllBytes($staged);$clientHash=$row.Sha256}
  }
  if(!$source -and $row.Kind -eq 'support' -and $manifest){
   foreach($entry in @($manifest.files)){
    if([string]$entry.RelativePath -ine $row.RelativePath -or [string]$entry.Sha256 -ine $row.Sha256){continue}
    $path=Resolve-CoopLanBaseChild $package ([string]$entry.PackagePath)
    if(!(Test-Path -LiteralPath $path -PathType Leaf)){$warnings.Add('bundled file missing: '+$entry.PackagePath);continue}
    $candidate=[IO.File]::ReadAllBytes($path)
    if((Get-CoopLanBaseHash $candidate) -ieq $row.Sha256){$bytes=$candidate;$source='bundled';$route='original';break}
    $warnings.Add('bundled file damaged: '+$entry.PackagePath)
   }
  }
  if(!$source -and $null -eq $bytes){
   foreach($directory in $directories){
    if($row.Kind -eq 'support'){
     $candidate=Read-CoopLanBaseCandidate $directory.Path $row.RelativePath
     if($null -ne $candidate -and (Get-CoopLanBaseHash $candidate) -ieq $row.Sha256){$bytes=$candidate;$source=$directory.Source;$route='original';break}
     continue
    }
    $candidate=Read-CoopLanBaseCandidate $directory.Path $row.RelativePath ([long[]]$row.Chain.Lengths)
    if($null -eq $candidate){continue}
    try{$converted=ConvertTo-CoopLanOriginal $candidate $row.Chain}catch{$converted=$null;$warnings.Add($directory.Source+' '+$row.RelativePath+': '+$_.Exception.Message)}
    if($converted){$bytes=$converted.Bytes;$source=$directory.Source;$route=$converted.Route;break}
   }
  }
  if(!$source -and $null -eq $bytes -and $row.Kind -eq 'server' -and $null -ne $clientBytes -and $manifest){
   foreach($entry in @($manifest.derived)){
    $delta=$entry.Delta
    if([string]$entry.RelativePath -ine $row.RelativePath -or [string]$delta.PatchedSha256 -ine $row.Sha256 -or [string]$delta.OriginalSha256 -ine $clientHash){continue}
    try{$bytes=Invoke-CoopLanDeltaForward $clientBytes $delta;$source='derived:'+[string]$entry.From;$route='lan-base-delta';break}
    catch{$bytes=$null;$warnings.Add('derived '+$row.RelativePath+': '+$_.Exception.Message)}
   }
  }
  if($null -ne $bytes){
   Write-CoopLanBaseFile $target $row.RelativePath $bytes $row.Sha256
   if($row.Kind -eq 'client'){$clientBytes=$bytes;$clientHash=$row.Sha256}
  }
  $gap=[pscustomobject]@{RelativePath=$row.RelativePath;Kind=$row.Kind;Hashes=@($(if($row.Chain){$row.Chain.AcceptedHashes}else{$row.Sha256}))}
  if($source){$files.Add([pscustomobject]@{RelativePath=$row.RelativePath;Kind=$row.Kind;Sha256=$row.Sha256;Source=$source;Route=$route})}
  elseif($row.Kind -eq 'server' -and $null -eq $clientBytes -and $manifest -and @(@($manifest.derived)|Where-Object{[string]$_.RelativePath -ieq $row.RelativePath -and [string]$_.Delta.PatchedSha256 -ieq $row.Sha256}).Count){$pending.Add($gap)}
  else{$missing.Add($gap)}
 }
 [pscustomobject]@{Directory=$target;Complete=($missing.Count -eq 0 -and $pending.Count -eq 0);Files=$files.ToArray();Missing=$missing.ToArray();Pending=$pending.ToArray();Warnings=$warnings.ToArray()}
}
