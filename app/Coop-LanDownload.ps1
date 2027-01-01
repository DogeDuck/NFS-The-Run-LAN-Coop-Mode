# Download the user-provided original LAN archive. Never execute its scripts.
$script:CoopLanArchiveSha='785524270197f92cf2438b600f83a610dde7dbfe0c91372de343abd095bbc44d'
function Get-CoopCachedLanArchive {
 # 05.12.: verified archive of an earlier download, without network (SETUP-LAN-MOD-INTEGRIERT-2026-12-05.md).
 param([Parameter(Mandatory)][string]$CacheDirectory)
 $output=Join-Path $CacheDirectory 'NFSTR_LANScript_v1_May292024.7z'
 if((Test-Path -LiteralPath $output -PathType Leaf) -and (Get-FileHash -LiteralPath $output).Hash -ieq $script:CoopLanArchiveSha){return $output}
 return $null
}
function Get-CoopOriginalLanArchive {
 param([Parameter(Mandatory,Position=0)][string]$CacheDirectory,[switch]$AllowMega,[string]$GameDirectory)
 if(!$AllowMega){
  # The published updaters pass only CacheDirectory. Their next call to Expand
  # passes this result unchanged. No caller other than Setup may opt in implicitly.
  if(!$GameDirectory -and [IO.Path]::GetFileName($MyInvocation.ScriptName) -ieq 'Update-Coop.ps1'){
   $GameDirectory=Get-Variable -Name game -Scope 1 -ValueOnly -ErrorAction SilentlyContinue
  }
  if($GameDirectory -and [IO.Path]::IsPathRooted($GameDirectory)){
   return [pscustomobject]@{PSTypeName='TheRun.LocalLanBase';GameDirectory=$GameDirectory;CacheDirectory=$CacheDirectory}
  }
 }
 $cached=Get-CoopCachedLanArchive $CacheDirectory
 if($cached){return $cached}
 if(!$AllowMega){throw 'LAN_BASE_REQUIRED: Run Setup.exe and select your LAN files or explicitly allow a MEGA download.'}
 [void][IO.Directory]::CreateDirectory($CacheDirectory)
 $output=Join-Path $CacheDirectory 'NFSTR_LANScript_v1_May292024.7z'
 $response=Invoke-RestMethod -Uri 'https://g.api.mega.co.nz/cs?id=2061115' -Method Post -Body '[{"a":"g","g":1,"ssl":1,"p":"C9xEUY4I"}]' -ContentType 'application/json' -TimeoutSec 30
 $meta=@($response)[0]
 if(!$meta.g -or [long]$meta.s -ne 16271509){throw 'LAN download unavailable.'}
 $url=[Uri]$meta.g
 if($url.Scheme -ne 'https' -or !$url.Host.EndsWith('.userstorage.mega.co.nz',[StringComparison]::OrdinalIgnoreCase)){throw 'Unexpected LAN download source.'}
 $encrypted=Join-Path $CacheDirectory ('encrypted-'+[Guid]::NewGuid().ToString('N'))
 $temporary=Join-Path $CacheDirectory ('archive-'+[Guid]::NewGuid().ToString('N'))
 try{
  Invoke-WebRequest -Uri $url.AbsoluteUri -OutFile $encrypted -TimeoutSec 180
  if((Get-Item -LiteralPath $encrypted).Length -ne 16271509){throw 'Incomplete LAN download.'}
  if(!('CoopLanCrypto' -as [type])){
   Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Security.Cryptography;
public static class CoopLanCrypto {
 public static void Decrypt(string source, string destination) {
  byte[] full=Convert.FromBase64String("-6Dnmu4kfHJr4D-E-5JiOEHa2vlVfj_eNjiMcxW6cC8".Replace('-','+').Replace('_','/')+"=");
  byte[] key=new byte[16],counter=new byte[16],stream=new byte[16],block=new byte[16];
  for(int i=0;i<16;i++)key[i]=(byte)(full[i]^full[i+16]);
  Array.Copy(full,16,counter,0,8);
  using(Aes aes=Aes.Create()) {
   aes.Key=key;aes.Mode=CipherMode.ECB;aes.Padding=PaddingMode.None;
   using(ICryptoTransform transform=aes.CreateEncryptor())
   using(FileStream input=File.OpenRead(source))
   using(FileStream output=new FileStream(destination,FileMode.CreateNew,FileAccess.Write)) {
    while(true) {
     int count=0,n;
     while(count<16 && (n=input.Read(block,count,16-count))>0)count+=n;
     if(count==0)break;
     transform.TransformBlock(counter,0,16,stream,0);
     for(int i=0;i<count;i++)block[i]^=stream[i];
     output.Write(block,0,count);
     for(int i=15;i>=0;i--){counter[i]++;if(counter[i]!=0)break;}
    }
   }
  }
 }
}
'@
  }
  [CoopLanCrypto]::Decrypt($encrypted,$temporary)
  if((Get-FileHash -LiteralPath $temporary).Hash -ine $script:CoopLanArchiveSha){throw 'LAN archive checksum mismatch.'}
  [IO.File]::Move($temporary,$output,$true)
  return $output
 }finally{foreach($path in @($encrypted,$temporary)){if(Test-Path -LiteralPath $path){Remove-Item -LiteralPath $path}}}
}
function Expand-CoopOriginalLanArchive {
 param($Archive,[string]$Destination)
 $localBase=$null
 if($Archive -is [pscustomobject] -and $Archive.PSObject.TypeNames[0] -ceq 'TheRun.LocalLanBase'){
  if(Test-Path -LiteralPath $Destination){throw 'Import destination already exists'}
  . (Join-Path $PSScriptRoot 'Coop-LanBase.ps1')
  $localBase=New-CoopIntegratedLanBase -PackageDirectory (Split-Path -Parent $PSScriptRoot) -Destination $Destination -GameDirectory $Archive.GameDirectory
  if($localBase.Complete){return}
  $Archive=Get-CoopCachedLanArchive $Archive.CacheDirectory
  if(!$Archive){throw 'LAN_BASE_REQUIRED: Run Setup.exe and select your LAN files or explicitly allow a MEGA download.'}
 }
 if((Get-FileHash -LiteralPath $Archive).Hash -ine $script:CoopLanArchiveSha){throw 'Only the verified original 7z archive is accepted. Extract other archives yourself.'}
 if(!$localBase -and (Test-Path -LiteralPath $Destination)){throw 'Import destination already exists'}
 $tar=Join-Path $env:WINDIR 'System32\tar.exe'
 if(!(Test-Path -LiteralPath $tar)){throw 'Windows tar missing. Extract the LAN archive and select its folder.'}
 # Use only relative ASCII arguments to Windows tar, including the extraction target.
 $Destination=[IO.Path]::GetFullPath($Destination)
 $parent=[IO.Path]::GetDirectoryName($Destination)
 $work=Join-Path $parent ('lan-archive-'+[Guid]::NewGuid().ToString('N'))
 $copy=Join-Path $work 'source.7z'
 $base=Join-Path $work 'base'
 $required=@('Need For Speed The Run.exe','NFSTR_Server.exe','dinput8.dll','Scripts/NFSTR_LANOnlineHelper.asi')
 [void](New-Item -ItemType Directory -Path $work -ErrorAction Stop)
 try{
  # Copy only the bytes, not a read-only attribute from the user's archive.
  $stream=[IO.File]::Open($copy,[IO.FileMode]::CreateNew,[IO.FileAccess]::ReadWrite,[IO.FileShare]::Read)
  try{
   $sourceStream=[IO.File]::OpenRead($Archive)
   try{$sourceStream.CopyTo($stream)}finally{$sourceStream.Dispose()}
   # Verify the exact bytes tar will open and prevent changes through both calls.
   $stream.Position=0
   if((Get-FileHash -InputStream $stream -Algorithm SHA256).Hash -ine $script:CoopLanArchiveSha){throw 'LAN archive checksum mismatch'}
   Push-Location -LiteralPath $work -ErrorAction Stop
   try{
    $names=@(& $tar -tf source.7z 2>&1)
    if($LASTEXITCODE -ne 0 -or !$names.Count -or $names.Count -gt 100){throw "Original LAN archive listing failed (tar $LASTEXITCODE, entries $($names.Count))"}
    foreach($name in $names){
     if([IO.Path]::IsPathRooted([string]$name) -or [string]$name -match '(^|[\\/])\.\.([\\/]|$)' -or [string]$name -match ':'){throw 'Unsafe LAN archive path'}
    }
    foreach($name in $required){if($name -cnotin $names){throw "Matching LAN files not found: $name"}}
    [void][IO.Directory]::CreateDirectory($base)
    & $tar -xf source.7z -C base @required
    if($LASTEXITCODE -ne 0){throw "LAN extraction failed (tar $LASTEXITCODE)"}
   }finally{Pop-Location}
  }finally{$stream.Dispose()}
  if($localBase){
   $filled=New-CoopIntegratedLanBase -PackageDirectory (Split-Path -Parent $PSScriptRoot) -Destination $Destination -ExtraDirectory @($base)
   if(!$filled.Complete){throw 'LAN_BASE_REQUIRED: Matching LAN files not found in the local archive. Run Setup.exe.'}
  }else{[IO.Directory]::Move($base,$Destination)}
 }finally{
  # Remove only this import's working files, never the source or destination.
  [IO.File]::Delete($copy)
  if([IO.Directory]::Exists($base)){
   foreach($name in $required){[IO.File]::Delete((Join-Path $base $name))}
   $scripts=Join-Path $base 'Scripts'
   if([IO.Directory]::Exists($scripts)){[IO.Directory]::Delete($scripts)}
   [IO.Directory]::Delete($base)
  }
  [IO.Directory]::Delete($work)
 }
}
