# Package folder after a successful installation, version for the tidy package (v0.7.21, 12.12.2026,
# docs/superpowers/specs/2026-12-12-paket-aufraeumen-design.md, plan Task 8). Windows PowerShell 5.1 and PowerShell 7.
# A complete copy of package_tools/Coop-PackageFolder.ps1 (v0.7.19/0.7.20, which stays as it was shipped) with these changes:
# the starter payload lies in app\, the starter EXE is written into the package root (it looks for its scripts in app\
# next to it), old shortcuts get the starter argument that matches what they opened, and a marked .cmd stub next to the
# game EXE goes before the starter is written.
# Install-Coop.ps1 (in app\) calls Invoke-CoopPackageFolderSetup last, after the cleanup of old versions and the removal
# of the download mark (Coop-StarterMigration.ps1), with the package root as -PackageDirectory. In this order:
# - Remove-CoopMarkedGameStub: "The Run starten (Koop + Solo).cmd" next to the game EXE, written by 0.7.18 and older,
#   goes if it carries the starter mark (it calls a batch file of a package folder the cleanup removed). It does not
#   depend on the next step. A foreign file of that name stays.
# - Install-CoopStarterExe: <package>\TheRunCoop-Starter.exe from app\TheRunCoop-Starter.exe.payload (checked against the
#   manifest, written from bytes: no alternate data streams, so no download mark on the EXE). The payload stays, so
#   every manifest check stays complete.
# - Update-CoopLauncherShortcuts: "The Run Co-op.lnk" in the package, "The Run starten (Koop + Solo).lnk" next to the
#   game EXE, "The Run Co-op.lnk" in the start menu. Desktop and start menu shortcuts that open an old starter of a
#   package folder of this game folder (a batch file, a .vbs through wscript, an older starter EXE; the folder may be
#   gone already) follow to the starter EXE with the argument of $script:CoopStarterModes. Foreign files and shortcuts
#   stay untouched.
# - Set-CoopPackageHidden: every entry of the package root except the three visible ones gets the attribute Hidden
#   (never System, never files inside subfolders, never links/junctions).
$script:CoopStarterPayload='app\TheRunCoop-Starter.exe.payload'
$script:CoopStarterExe='TheRunCoop-Starter.exe'
$script:CoopPackageLink='The Run Co-op.lnk'
$script:CoopGameLink='The Run starten (Koop + Solo).lnk'
$script:CoopGameStub='The Run starten (Koop + Solo).cmd'
$script:CoopStarterMarker='TheRunStoryCoop-Starter'
$script:CoopVisibleEntries=@('The Run Co-op.lnk','README-DE.md','README-EN.md')
# Old starter name -> argument of TheRunCoop-Starter.exe ('' = the launcher). The names are files of OLDER package
# folders that a shortcut may still open; none of them is looked for in this package. $null: the shortcut opens a
# starter EXE already and keeps its own arguments.
$script:CoopStarterModes=[ordered]@{
 'Launch-Coop.cmd'='';'Koop-Starten.cmd'='';'Launch-Coop.vbs'='';'Install.cmd'='';'Install-Coop.cmd'='';'Setup.vbs'=''
 'Start-Host.cmd'='';'Start-Guest.cmd'=''
 'Garage-Fenster.cmd'='--garage';'Garage-Fenster.vbs'='--garage';'Launch-Garage.cmd'='--garage'
 'Partner-Fenster.cmd'='--partner';'Partner-Fenster.vbs'='--partner'
 'Auto-Auswaehlen.cmd'='--car-choice'
 'TheRunCoop-Starter.exe'=$null
}
$script:CoopPackageFolderPattern='^TheRun-Coop-v[A-Za-z0-9][A-Za-z0-9._-]*$'

function Get-CoopShellFolder([string]$Name){
 # 'Desktop' or 'Programs' (start menu) of the user. The tests name other folders through THERUN_TEST_DESKTOP and
 # THERUN_TEST_PROGRAMS, so that no test run looks at or writes to the real desktop or start menu (a redirected desktop
 # does not follow USERPROFILE). A named folder is taken as it is, also when it does not exist.
 $named=[Environment]::GetEnvironmentVariable('THERUN_TEST_'+$Name.ToUpperInvariant())
 if($named){return $named}
 return [Environment]::GetFolderPath($Name)
}

function Get-CoopBytesSha256([byte[]]$Bytes){
 $sha=[Security.Cryptography.SHA256]::Create()
 try{return ([BitConverter]::ToString($sha.ComputeHash($Bytes))).Replace('-','')}finally{$sha.Dispose()}
}

function Install-CoopStarterExe {
 param([Parameter(Mandatory)][string]$PackageDirectory,[switch]$CheckOnly)
 $root=[IO.Path]::GetFullPath($PackageDirectory).TrimEnd('\')
 $manifest=Get-Content -LiteralPath (Join-Path $root 'package-manifest.json') -Raw|ConvertFrom-Json
 $listed=$script:CoopStarterPayload.Replace('\','/')
 $entry=@($manifest.files|Where-Object {([string]$_.path).Replace('\','/') -eq $listed})
 if($entry.Count -ne 1){throw 'Starter payload not in the manifest / Starter fehlt im Manifest.'}
 $expected=[string]$entry[0].sha256
 $bytes=[IO.File]::ReadAllBytes((Join-Path $root $script:CoopStarterPayload))
 if((Get-CoopBytesSha256 $bytes) -ine $expected){throw 'Starter checksum mismatch / Starter-Pruefsumme falsch.'}
 $exe=Join-Path $root $script:CoopStarterExe
 if(Test-Path -LiteralPath $exe -ErrorAction Stop){
  $item=Get-Item -LiteralPath $exe -Force -ErrorAction Stop
  if($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $item.Length -ne $bytes.Length -or (Get-CoopBytesSha256 ([IO.File]::ReadAllBytes($exe))) -ine $expected){
   throw ('Starter collision / Fremder Starter bleibt erhalten: '+$exe)
  }
  return $exe
 }
 if($CheckOnly){return}
 $temporary=Join-Path $root ([IO.Path]::GetRandomFileName())
 try{
  [IO.File]::WriteAllBytes($temporary,$bytes)
  [IO.File]::Move($temporary,$exe)
 }finally{if([IO.File]::Exists($temporary)){[IO.File]::Delete($temporary)}}
 return $exe
}

function Remove-CoopMarkedGameStub {
 # The .cmd stub of 0.7.18 and older next to the game EXE, only with the starter mark. Returns its row or nothing.
 param([Parameter(Mandatory)][string]$GameDirectory)
 $stub=Join-Path ([IO.Path]::GetFullPath($GameDirectory).TrimEnd('\')) $script:CoopGameStub
 if((Test-Path -LiteralPath $stub -PathType Leaf) -and ([IO.File]::ReadAllText($stub)).Contains($script:CoopStarterMarker)){
  Remove-Item -LiteralPath $stub -Force
  return [pscustomobject]@{Link=$stub;From=$stub;To=$null}
 }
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
 # The old starter a shortcut opens and the starter argument that stands for it: Path (the batch file, the .vbs behind
 # wscript/cscript, or a starter EXE) and Arguments (from $script:CoopStarterModes; for a starter EXE the arguments of
 # the shortcut itself). $null for every other shortcut.
 $target=[string]$Link.TargetPath
 if([IO.Path]::GetFileName($target) -match '^(?i)(wscript|cscript)\.exe$'){
  $target=$null
  foreach($match in [regex]::Matches([string]$Link.Arguments,'"([^"]+\.vbs)"|(\S+\.vbs)(?=\s|$)','IgnoreCase')){
   $target=if($match.Groups[1].Success){$match.Groups[1].Value}else{$match.Groups[2].Value};break
  }
  if(!$target){return $null}
 }
 $name=[IO.Path]::GetFileName($target)
 foreach($known in $script:CoopStarterModes.Keys){
  if($known -ine $name){continue}
  $mode=$script:CoopStarterModes[$known]
  if($null -eq $mode){$mode=([string]$Link.Arguments).Trim()}
  return [pscustomobject]@{Path=$target;Arguments=[string]$mode}
 }
 return $null
}

function Test-CoopPackageStarterPath([string]$Path,[string]$Game){
 # True if $Path lies directly in a TheRun-Coop-v* folder of this game folder (the folder may be gone already).
 try{$folder=[IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($Path))}catch{return $false}
 return ([IO.Path]::GetDirectoryName($folder) -ieq $Game) -and ([IO.Path]::GetFileName($folder) -match $script:CoopPackageFolderPattern)
}

function Test-CoopOwnLink([string]$Path,[string]$Game){
 # One of the three shortcuts this script writes may be written: it is missing, or it opens the launcher (no argument)
 # of a package folder of this game folder. A file of that name that opens anything else is foreign and stays.
 if(!(Test-Path -LiteralPath $Path -PathType Leaf)){return $true}
 try{$target=Get-CoopLauncherLinkTarget ((New-Object -ComObject WScript.Shell).CreateShortcut($Path))}catch{return $false}
 return ($null -ne $target) -and !$target.Arguments -and (Test-CoopPackageStarterPath $target.Path $Game)
}

function Update-CoopLauncherShortcuts {
 param([Parameter(Mandatory)][string]$GameDirectory,[Parameter(Mandatory)][string]$PackageDirectory,
  [string]$StartMenuDirectory=(Get-CoopShellFolder 'Programs'),
  [string[]]$Folders=@((Get-CoopShellFolder 'Desktop'),(Get-CoopShellFolder 'Programs')))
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
 $stub=Remove-CoopMarkedGameStub -GameDirectory $game   # Invoke-CoopPackageFolderSetup did it already; kept for a direct call
 if($stub){$rows.Add($stub)}
 $shell=New-Object -ComObject WScript.Shell
 foreach($folder in @($Folders|Where-Object {$_ -and (Test-Path -LiteralPath $_ -PathType Container)})){
  foreach($file in @(Get-ChildItem -LiteralPath $folder -Filter '*.lnk' -File -Force -ErrorAction SilentlyContinue)){
   try{
    $link=$shell.CreateShortcut($file.FullName)
    $old=Get-CoopLauncherLinkTarget $link
    if(($null -eq $old) -or !(Test-CoopPackageStarterPath $old.Path $game)){continue}
    if([IO.Path]::GetFullPath($old.Path) -ieq $exe){continue}   # opens the starter of this package already: as it is
    $link.TargetPath=$exe;$link.Arguments=$old.Arguments;$link.WorkingDirectory=$package;$link.WindowStyle=1;$link.IconLocation=$icon
    $link.Save()
    $rows.Add([pscustomobject]@{Link=$file.FullName;From=$old.Path;To=$exe})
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
  [string]$StartMenuDirectory=(Get-CoopShellFolder 'Programs'),
  [string[]]$Folders=@((Get-CoopShellFolder 'Desktop'),(Get-CoopShellFolder 'Programs')))
 $report=[ordered]@{Starter=$null;Links=@();Hidden=0;Warnings=@()}
 # First, and whatever happens to the starter EXE below: the marked stub of 0.7.18 and older goes.
 $stub=$null
 try{$stub=Remove-CoopMarkedGameStub -GameDirectory $GameDirectory}
 catch{$report.Warnings+=('Stub / Batchdatei: '+$_.Exception.Message);Write-Warning $report.Warnings[-1]}
 if($stub){$report.Links=@($stub)}
 $report.Starter=Install-CoopStarterExe -PackageDirectory $PackageDirectory
 try{$report.Links=@($report.Links)+@(Update-CoopLauncherShortcuts -GameDirectory $GameDirectory -PackageDirectory $PackageDirectory -StartMenuDirectory $StartMenuDirectory -Folders $Folders)}
 catch{$report.Warnings+=('Shortcuts / Verknuepfungen: '+$_.Exception.Message);Write-Warning $report.Warnings[-1]}
 try{$report.Hidden=Set-CoopPackageHidden -PackageDirectory $PackageDirectory}
 catch{$report.Warnings+=('Hide / Ausblenden: '+$_.Exception.Message);Write-Warning $report.Warnings[-1]}
 return $report
}
