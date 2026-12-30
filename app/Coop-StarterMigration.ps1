# Starter migration after a successful installation (26.11.2026, VIRENSCHUTZ-FEHLALARME-2026-11-26.md).
# Windows PowerShell 5.1 and PowerShell 7.
# - Unblock-CoopPackageFiles: removes the download mark (Zone.Identifier) once, only from the files this package's
#   manifest lists, only inside this package folder; no links are followed.
# - Update-CoopStarterLinks: shortcuts (.lnk) on the desktop and in the start menu that still start an old co-op .vbs of
#   this game folder through wscript now start the matching .cmd of the new package. Foreign shortcuts stay untouched.
#   06.12.2026: the same for shortcuts straight to a .cmd starter of an older package folder of this game folder.
# - Remove-CoopRetiredStarters: removes the four old .vbs starters next to this package, but only files the manifest no
#   longer lists and that are byte-identical to a version the mod shipped. Anything else stays.
$script:CoopRetiredStarters=[ordered]@{'Launch-Coop.vbs'='Launch-Coop.cmd';'Garage-Fenster.vbs'='Garage-Fenster.cmd';'Partner-Fenster.vbs'='Partner-Fenster.cmd';'Setup.vbs'='Install.cmd'}
# SHA-256 of every shipped version of the four .vbs (0.7.x releases and candidates, CRLF and LF).
$script:CoopRetiredStarterHashes=@(
 '3bc1bc653a0226bf991a1aad6389a6bb503c2edef980247c386c27ee0e1a8ad7','46633986a3ff6ae1dc544451121e78ac7d0ed2313c7c841ba6afcf5634d9bc09',
 '4e9481a10f3e98fbf71a2a1c3e5b7e0d0a0b195cd864c331e7d12564a2d1cc57','57972d17822f6e2538b21cb4c323f691c03ed60cee0f5aff3cc7597356789136',
 '4c22737e968f80ba4fc5886594d75ee8600c97bd5684d73949a2233d91c05a46','668a1e27605a0b44aa4b38fe6b6e417fa35cefa5fb3f3501587a61c53a0ac385',
 '762930deb0144d652850b9667d2b4bd7bdc9e566f901deb9878ce741620ba089','ce9f63c40f68d1fae2d65d9d29862c4e05ec9a26d8fb5a76ebe1dde118a85cb7',
 'e86fef05fe342d8abdec956c72f1c1eeeb2ea9f1686c65cd21e6c6b28cadfa07','f066eb68e028850334ecda02f0ba78e418487ba8004725ea44ea4c182c42c260',
 'dd6319a9f7fa6f1fb9b61be22044ff9b23e67fe15c8ff3cd2787b84a29a09497','0b1bc44e631afbbc216dca9e33381edb205a9ffceb1e9b30fc055026f793c711',
 '325aab1099a1e65353ea743f3702027bece9dbb1720003a546a2cbb19d9f0737','de1aea3bbb55baa6e7fefa6ce943aa70360368e7eb910a8340fe77e6ede87901')

function Test-CoopStarterPathInside([string]$Path,[string]$Root){
 # True if $Path lies below $Root and no folder on the way (including $Path) is a link/junction.
 $root=[IO.Path]::GetFullPath($Root).TrimEnd('\')
 $full=[IO.Path]::GetFullPath($Path)
 if(!$full.StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){return $false}
 $current=$full
 while($current.Length -gt $root.Length){
  $item=Get-Item -LiteralPath $current -Force -ErrorAction SilentlyContinue
  if(!$item -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)){return $false}
  $current=[IO.Path]::GetDirectoryName($current)
 }
 return $true
}

function Get-CoopPackageManifestPaths([string]$PackageDirectory){
 $manifest=Get-Content -LiteralPath (Join-Path $PackageDirectory 'package-manifest.json') -Raw|ConvertFrom-Json
 $paths=New-Object 'System.Collections.Generic.List[string]'
 foreach($row in @($manifest.files)){
  $relative=[string]$row.path
  if(!$relative -or [IO.Path]::IsPathRooted($relative) -or $relative -match '(^|[\\/])\.\.([\\/]|$)' -or $relative.Contains(':')){continue}
  $paths.Add($relative.Replace('/','\'))
 }
 $paths.Add('package-manifest.json')
 return ,$paths
}

function Unblock-CoopPackageFiles {
 param([Parameter(Mandatory)][string]$PackageDirectory)
 $root=[IO.Path]::GetFullPath($PackageDirectory).TrimEnd('\')
 $count=0
 foreach($relative in (Get-CoopPackageManifestPaths $root)){
  $path=Join-Path $root $relative
  if(!(Test-Path -LiteralPath $path -PathType Leaf) -or !(Test-CoopStarterPathInside $path $root)){continue}
  if(Get-Item -LiteralPath $path -Stream 'Zone.Identifier' -ErrorAction SilentlyContinue){Unblock-File -LiteralPath $path;$count++}
 }
 return $count
}

function Get-CoopStarterLinkFolders {
 # v0.7.21 (package_tidy_edits): the tests name both folders (THERUN_TEST_DESKTOP, THERUN_TEST_PROGRAMS), as in Coop-PackageFolder.ps1
 $folders=@($(if($env:THERUN_TEST_DESKTOP){$env:THERUN_TEST_DESKTOP}else{[Environment]::GetFolderPath('Desktop')}),$(if($env:THERUN_TEST_PROGRAMS){$env:THERUN_TEST_PROGRAMS}else{[Environment]::GetFolderPath('Programs')}))
 return @($folders|Where-Object {$_ -and (Test-Path -LiteralPath $_ -PathType Container)})
}

function Get-CoopLinkVbsPath($Link){
 # The .vbs a shortcut starts: wscript/cscript "<x.vbs>" or the .vbs itself as target. $null otherwise.
 $target=[string]$Link.TargetPath
 if($target -match '(?i)\.vbs$'){return $target}
 if([IO.Path]::GetFileName($target) -notmatch '^(?i)(wscript|cscript)\.exe$'){return $null}
 $arguments=[string]$Link.Arguments
 foreach($match in [regex]::Matches($arguments,'"([^"]+\.vbs)"|(\S+\.vbs)(?=\s|$)','IgnoreCase')){
  $value=if($match.Groups[1].Success){$match.Groups[1].Value}else{$match.Groups[2].Value}
  return $value
 }
 return $null
}

function Update-CoopStarterLinks {
 param([Parameter(Mandatory)][string]$GameDirectory,[Parameter(Mandatory)][string]$PackageDirectory,[string[]]$Folders=(Get-CoopStarterLinkFolders))
 $game=[IO.Path]::GetFullPath($GameDirectory).TrimEnd('\')
 $package=[IO.Path]::GetFullPath($PackageDirectory).TrimEnd('\')
 $shell=New-Object -ComObject WScript.Shell
 foreach($folder in $Folders){
  foreach($file in @(Get-ChildItem -LiteralPath $folder -Filter '*.lnk' -File -Force -ErrorAction SilentlyContinue)){
   try{
    $link=$shell.CreateShortcut($file.FullName)
    $old=Get-CoopLinkVbsPath $link
    $new=$null
    if($old){
     $name=[IO.Path]::GetFileName($old)
     foreach($key in $script:CoopRetiredStarters.Keys){if($key -ieq $name){$new=$script:CoopRetiredStarters[$key]}}
    }else{
     # 06.12.2026: a link straight to one of the .cmd starters of an older package folder (left there by every launcher
     # update so far: old launcher, old version, 'incompatible') follows the update, even if that folder is gone.
     $cmd=[string]$link.TargetPath
     if($cmd -notmatch '(?i)\.cmd$'){continue}
     foreach($value in $script:CoopRetiredStarters.Values){if($value -ieq [IO.Path]::GetFileName($cmd)){$new=$value;$old=$cmd}}
    }
    if(!$new){continue}
    $oldFolder=[IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($old))
    # Only links into a co-op package folder of this game folder, and not already into this package.
    if([IO.Path]::GetDirectoryName($oldFolder) -ine $game -or [IO.Path]::GetFileName($oldFolder) -notmatch '^TheRun-Coop-v[A-Za-z0-9][A-Za-z0-9._-]*$'){continue}
    if($oldFolder -ieq $package -and $old -match '(?i)\.cmd$'){continue}
    $target=Join-Path $package $new
    if(!(Test-Path -LiteralPath $target -PathType Leaf)){continue}
    $link.TargetPath=$target;$link.Arguments='';$link.WorkingDirectory=$package;$link.WindowStyle=7
    if([string]$link.IconLocation -match '(?i)(wscript|cscript)\.exe' -or [string]$link.IconLocation -match '^\s*,'){
     $icon=Join-Path $game 'Need For Speed The Run.exe';if(Test-Path -LiteralPath $icon -PathType Leaf){$link.IconLocation=$icon+',0'}
    }
    $link.Save()
    [pscustomobject]@{Link=$file.FullName;From=$old;To=$target}
   }catch{Write-Warning ('Shortcut unchanged / Verknuepfung unveraendert: '+$file.FullName+': '+$_.Exception.Message)}
  }
 }
}

function Remove-CoopRetiredStarters {
 param([Parameter(Mandatory)][string]$PackageDirectory)
 $root=[IO.Path]::GetFullPath($PackageDirectory).TrimEnd('\')
 $listed=New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
 foreach($relative in (Get-CoopPackageManifestPaths $root)){[void]$listed.Add($relative)}
 foreach($name in $script:CoopRetiredStarters.Keys){
  $path=Join-Path $root $name
  if($listed.Contains($name) -or !(Test-Path -LiteralPath $path -PathType Leaf)){continue}
  $item=Get-Item -LiteralPath $path -Force
  if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){continue}
  # Check the shipped bytes even if Windows PowerShell inherited a PS7-only module path.
  $algorithm=[Security.Cryptography.SHA256]::Create()
  try{
   $stream=[IO.File]::OpenRead($path)
   try{$hash=([BitConverter]::ToString($algorithm.ComputeHash($stream))).Replace('-','').ToLowerInvariant()}
   finally{$stream.Dispose()}
  }finally{$algorithm.Dispose()}
  if($script:CoopRetiredStarterHashes -notcontains $hash){continue}
  Remove-Item -LiteralPath $path -Force
  [pscustomobject]@{Removed=$path;Sha256=$hash}
 }
}
