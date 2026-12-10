# Package folder after a successful installation (v0.7.19, 08.12.2026,
# docs/superpowers/specs/2026-12-08-paketordner-launcher-design.md 7.2). Windows PowerShell 5.1 and PowerShell 7.
# Install-Coop.ps1 calls Invoke-CoopPackageFolderSetup last, after the starter stub, the cleanup of old versions and the
# removal of the download mark (Coop-StarterMigration.ps1). In this order:
# - Install-CoopStarterExe: TheRunCoop-Starter.exe from TheRunCoop-Starter.exe.payload (checked against the manifest,
#   written from bytes: no alternate data streams, so no download mark on the EXE). The payload stays, so every manifest
#   check stays complete.
# - Update-CoopLauncherShortcuts: "The Run Co-op.lnk" in the package, "The Run starten (Koop + Solo).lnk" next to the
#   game EXE (replaces the marked .cmd stub), "The Run Co-op.lnk" in the start menu; desktop/start menu shortcuts to an
#   older launcher starter of this game folder follow. Foreign files and shortcuts stay untouched.
# - Set-CoopPackageHidden: every entry of the package root except the three visible ones gets the attribute Hidden
#   (never System, never files inside subfolders, never links/junctions).
$script:CoopStarterPayload='TheRunCoop-Starter.exe.payload'
$script:CoopStarterExe='TheRunCoop-Starter.exe'
$script:CoopPackageLink='The Run Co-op.lnk'
$script:CoopGameLink='The Run starten (Koop + Solo).lnk'
$script:CoopGameStub='The Run starten (Koop + Solo).cmd'
$script:CoopStarterMarker='TheRunStoryCoop-Starter'
$script:CoopVisibleEntries=@('The Run Co-op.lnk','README-DE.md','README-EN.md')
$script:CoopLauncherStarterNames=@('Launch-Coop.cmd','Koop-Starten.cmd','Launch-Coop.vbs','TheRunCoop-Starter.exe')
$script:CoopPackageFolderPattern='^TheRun-Coop-v[A-Za-z0-9][A-Za-z0-9._-]*$'

function Get-CoopBytesSha256([byte[]]$Bytes){
 $sha=[Security.Cryptography.SHA256]::Create()
 try{return ([BitConverter]::ToString($sha.ComputeHash($Bytes))).Replace('-','')}finally{$sha.Dispose()}
}

function Install-CoopStarterExe {
 param([Parameter(Mandatory)][string]$PackageDirectory)
 $root=[IO.Path]::GetFullPath($PackageDirectory).TrimEnd('\')
 $manifest=Get-Content -LiteralPath (Join-Path $root 'package-manifest.json') -Raw|ConvertFrom-Json
 $entry=@($manifest.files|Where-Object {[string]$_.path -eq $script:CoopStarterPayload})
 if($entry.Count -ne 1){throw 'Starter payload not in the manifest / Starter fehlt im Manifest.'}
 $expected=[string]$entry[0].sha256
 $bytes=[IO.File]::ReadAllBytes((Join-Path $root $script:CoopStarterPayload))
 if((Get-CoopBytesSha256 $bytes) -ine $expected){throw 'Starter checksum mismatch / Starter-Pruefsumme falsch.'}
 $exe=Join-Path $root $script:CoopStarterExe
 if([IO.File]::Exists($exe) -and (Get-CoopBytesSha256 ([IO.File]::ReadAllBytes($exe))) -ieq $expected){return $exe}
 $temporary=Join-Path $root ([IO.Path]::GetRandomFileName())
 try{
  [IO.File]::WriteAllBytes($temporary,$bytes)
  if([IO.File]::Exists($exe)){[IO.File]::SetAttributes($exe,[IO.FileAttributes]::Normal);[IO.File]::Delete($exe)}
  [IO.File]::Move($temporary,$exe)
 }finally{if([IO.File]::Exists($temporary)){[IO.File]::Delete($temporary)}}
 return $exe
}

function Set-CoopShortcut {
 param([Parameter(Mandatory)][string]$Path,[Parameter(Mandatory)][string]$Target,[string]$WorkingDirectory,[string]$IconLocation,[string]$Description)
 $link=(New-Object -ComObject WScript.Shell).CreateShortcut($Path)
 $link.TargetPath=$Target;$link.Arguments='';$link.WorkingDirectory=$WorkingDirectory;$link.WindowStyle=1
 if($IconLocation){$link.IconLocation=$IconLocation}
 if($Description){$link.Description=$Description}
 $link.Save()
}

function Get-CoopLauncherLinkTarget($Link){
 # The launcher starter a shortcut opens (Launch-Coop.cmd/.vbs, Koop-Starten.cmd, TheRunCoop-Starter.exe), else $null.
 $target=[string]$Link.TargetPath
 if([IO.Path]::GetFileName($target) -match '^(?i)(wscript|cscript)\.exe$'){
  $target=$null
  foreach($match in [regex]::Matches([string]$Link.Arguments,'"([^"]+\.vbs)"|(\S+\.vbs)(?=\s|$)','IgnoreCase')){
   $target=if($match.Groups[1].Success){$match.Groups[1].Value}else{$match.Groups[2].Value};break
  }
  if(!$target){return $null}
 }
 $name=[IO.Path]::GetFileName($target)
 foreach($known in $script:CoopLauncherStarterNames){if($known -ieq $name){return $target}}
 return $null
}

function Test-CoopPackageStarterPath([string]$Path,[string]$Game){
 # True if $Path lies directly in a TheRun-Coop-v* folder of this game folder (the folder may be gone already).
 try{$folder=[IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($Path))}catch{return $false}
 return ([IO.Path]::GetDirectoryName($folder) -ieq $Game) -and ([IO.Path]::GetFileName($folder) -match $script:CoopPackageFolderPattern)
}

function Test-CoopOwnLink([string]$Path,[string]$Game){
 if(!(Test-Path -LiteralPath $Path -PathType Leaf)){return $true}
 try{$target=Get-CoopLauncherLinkTarget ((New-Object -ComObject WScript.Shell).CreateShortcut($Path))}catch{return $false}
 return [bool]$target -and (Test-CoopPackageStarterPath $target $Game)
}

function Update-CoopLauncherShortcuts {
 param([Parameter(Mandatory)][string]$GameDirectory,[Parameter(Mandatory)][string]$PackageDirectory,
  [string]$StartMenuDirectory=[Environment]::GetFolderPath('Programs'),
  [string[]]$Folders=@([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs')))
 $game=[IO.Path]::GetFullPath($GameDirectory).TrimEnd('\')
 $package=[IO.Path]::GetFullPath($PackageDirectory).TrimEnd('\')
 $exe=Join-Path $package $script:CoopStarterExe
 if(!(Test-Path -LiteralPath $exe -PathType Leaf)){throw 'Starter missing / Starter fehlt.'}
 $icon=(Join-Path $game 'Need For Speed The Run.exe')+',0'
 $rows=New-Object 'System.Collections.Generic.List[object]'
 $own=[ordered]@{(Join-Path $package $script:CoopPackageLink)='The Run Co-op';(Join-Path $game $script:CoopGameLink)=$script:CoopStarterMarker}
 if($StartMenuDirectory -and (Test-Path -LiteralPath $StartMenuDirectory -PathType Container)){$own[(Join-Path $StartMenuDirectory $script:CoopPackageLink)]='The Run Co-op'}
 foreach($path in $own.Keys){
  if(!(Test-CoopOwnLink $path $game)){continue}   # a foreign file of the same name stays
  Set-CoopShortcut -Path $path -Target $exe -WorkingDirectory $package -IconLocation $icon -Description $own[$path]
  $rows.Add([pscustomobject]@{Link=$path;From=$null;To=$exe})
 }
 $stub=Join-Path $game $script:CoopGameStub
 if((Test-Path -LiteralPath $stub -PathType Leaf) -and ([IO.File]::ReadAllText($stub)).Contains($script:CoopStarterMarker)){
  Remove-Item -LiteralPath $stub -Force
  $rows.Add([pscustomobject]@{Link=$stub;From=$stub;To=$null})
 }
 $shell=New-Object -ComObject WScript.Shell
 foreach($folder in @($Folders|Where-Object {$_ -and (Test-Path -LiteralPath $_ -PathType Container)})){
  foreach($file in @(Get-ChildItem -LiteralPath $folder -Filter '*.lnk' -File -Force -ErrorAction SilentlyContinue)){
   try{
    $link=$shell.CreateShortcut($file.FullName)
    $old=Get-CoopLauncherLinkTarget $link
    if(!$old -or !(Test-CoopPackageStarterPath $old $game)){continue}
    if([IO.Path]::GetFullPath($old) -ieq $exe){continue}
    $link.TargetPath=$exe;$link.Arguments='';$link.WorkingDirectory=$package;$link.WindowStyle=1;$link.IconLocation=$icon
    $link.Save()
    $rows.Add([pscustomobject]@{Link=$file.FullName;From=$old;To=$exe})
   }catch{Write-Warning ('Shortcut unchanged / Verknuepfung unveraendert: '+$file.FullName+': '+$_.Exception.Message)}
  }
 }
 return $rows.ToArray()
}

function Set-CoopPackageHidden {
 param([Parameter(Mandatory)][string]$PackageDirectory,[string[]]$Visible=$script:CoopVisibleEntries)
 $root=[IO.Path]::GetFullPath($PackageDirectory).TrimEnd('\')
 $hidden=0
 foreach($item in @(Get-ChildItem -LiteralPath $root -Force)){
  if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){continue}
  $keep=$false;foreach($name in $Visible){if($name -ieq $item.Name){$keep=$true}}
  $before=[int]$item.Attributes
  $after=if($keep){$before -band (-bnot [int][IO.FileAttributes]::Hidden)}else{$before -bor [int][IO.FileAttributes]::Hidden}
  if($after -ne $before){$item.Attributes=[IO.FileAttributes]$after}
  if(!$keep){$hidden++}
 }
 return $hidden
}

function Invoke-CoopPackageFolderSetup {
 param([Parameter(Mandatory)][string]$GameDirectory,[Parameter(Mandatory)][string]$PackageDirectory,
  [string]$StartMenuDirectory=[Environment]::GetFolderPath('Programs'),
  [string[]]$Folders=@([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs')))
 $report=[ordered]@{Starter=$null;Links=@();Hidden=0;Warnings=@()}
 $report.Starter=Install-CoopStarterExe -PackageDirectory $PackageDirectory
 try{$report.Links=@(Update-CoopLauncherShortcuts -GameDirectory $GameDirectory -PackageDirectory $PackageDirectory -StartMenuDirectory $StartMenuDirectory -Folders $Folders)}
 catch{$report.Warnings+=('Shortcuts / Verknuepfungen: '+$_.Exception.Message);Write-Warning $report.Warnings[-1]}
 try{$report.Hidden=Set-CoopPackageHidden -PackageDirectory $PackageDirectory}
 catch{$report.Warnings+=('Hide / Ausblenden: '+$_.Exception.Message);Write-Warning $report.Warnings[-1]}
 return $report
}
