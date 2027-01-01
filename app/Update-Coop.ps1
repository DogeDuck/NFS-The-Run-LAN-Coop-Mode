#requires -Version 7.0
param([switch]$CheckOnly,[switch]$Install,[string]$GameDirectory,[string]$CurrentPackageDirectory=(Split-Path -Parent $PSScriptRoot),[string]$ResultPath)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Coop-UpdateStage.ps1')

function Save-UpdateResult($Value){
    $json=$Value|ConvertTo-Json -Depth 8
    if($ResultPath){
        $parent=Split-Path -Parent ([IO.Path]::GetFullPath($ResultPath));[void][IO.Directory]::CreateDirectory($parent)
        $temp=Join-Path $parent ([IO.Path]::GetRandomFileName())
        [IO.File]::WriteAllText($temp,$json,[Text.UTF8Encoding]::new($false))
        [IO.File]::Move($temp,[IO.Path]::GetFullPath($ResultPath),$true)
    }
    Write-Output $json
}
function Get-ReleaseNumber([string]$Text){
    if($Text -notmatch '^v?(\d+)\.(\d+)(?:\.(\d+))?(?:-[A-Za-z0-9.-]+)?$'){throw 'Unrecognized release version.'}
    $patch=if($Matches[3]){[int]$Matches[3]}else{0}
    return [Version]::new([int]$Matches[1],[int]$Matches[2],$patch)
}
function Assert-UpdateGameClosed{
    if(@(Get-Process -Name 'Need For Speed The Run','NFSTR_Server' -ErrorAction SilentlyContinue).Count){throw 'UPDATE_GAME_RUNNING'}
}
function Resolve-UpdateChild([string]$Root,[string]$Relative){
    if(!$Relative -or [IO.Path]::IsPathRooted($Relative) -or $Relative.Contains(':') -or $Relative -match '(^|[\\/])\.\.([\\/]|$)'){throw 'Unsafe package path.'}
    $prefix=[IO.Path]::GetFullPath($Root).TrimEnd('\','/')+[IO.Path]::DirectorySeparatorChar
    $target=[IO.Path]::GetFullPath((Join-Path $Root $Relative))
    if(!$target.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'Package path leaves its directory.'}
    return $target
}
function Assert-UpdatePackage([string]$Directory,[string]$Version){
    $manifestPath=Join-Path $Directory 'package-manifest.json'
    $manifest=Get-Content -LiteralPath $manifestPath -Raw -Encoding utf8|ConvertFrom-Json
    if([string]$manifest.version -ne $Version){throw 'Release and package versions differ.'}
    $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
    [void]$seen.Add('package-manifest.json')
    foreach($item in $manifest.files){
        $relative=([string]$item.path).Replace('/','\')
        if(!$seen.Add($relative)){throw 'Duplicate package entry.'}
        $path=Resolve-UpdateChild $Directory $relative
        if(!(Test-Path -LiteralPath $path -PathType Leaf) -or (Get-Item -LiteralPath $path -Force).Length -ne [long]$item.bytes -or (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne [string]$item.sha256){throw ('Package checksum mismatch: '+$relative)}
    }
    # 08.12.2026 (v0.7.19): an installed package folder is hidden except three entries (-Force) and holds what
    # Install-Coop.ps1 created there (manifest 'generated': the starter EXE with its SHA-256, the package shortcut).
    $generated=@{}
    foreach($entry in @($manifest.generated)){if($null -ne $entry -and [string]$entry.path -and [IO.Path]::GetFileName([string]$entry.path) -ceq [string]$entry.path){$generated[[string]$entry.path]=$entry}}
    foreach($path in Get-ChildItem -LiteralPath $Directory -Recurse -File -Force){
        $relative=[IO.Path]::GetRelativePath($Directory,$path.FullName)
        if(!$seen.Contains($relative)){
            $extra=$generated[$relative]
            if($extra -and (([string]$extra.kind -ceq 'file' -and [string]$extra.sha256 -match '^[0-9a-fA-F]{64}$' -and (Get-FileHash -LiteralPath $path.FullName -Algorithm SHA256).Hash -ieq [string]$extra.sha256) -or
                ([string]$extra.kind -ceq 'shortcut' -and $path.Extension -ieq '.lnk' -and $path.Name -ceq [string]$extra.path))){continue}
            throw ('Unlisted package file: '+$relative)
        }
        if($path.Extension -in @('.exe','.dll','.ebx','.sb','.toc','.dmp')){throw 'Package contains a full game/runtime binary.'}
    }
    foreach($name in 'Install-Coop.ps1','Connect-Coop.ps1','Coop-Core.ps1'){
        if(!(Test-Path -LiteralPath (Join-Path $Directory $name) -PathType Leaf)){throw ('Missing update entrypoint: '+$name)}
    }
}

# An optional second check AFTER the installer and the package directory have
# run their own error handlers. No restore script, INI, profiles or save paths.
function Assert-CoopUpdateNode([string]$Path,[switch]$Directory) {
    $full=[IO.Path]::GetFullPath($Path)
    if($full -ine $Path -or $full -notmatch '^[A-Za-z]:\\' -or
       $full -match '(?i)(^|\\)THERUNBACKUP(\\|$)'){throw 'Invalid recovery path.'}
    $here=$full
    do{
        $node=Get-Item -LiteralPath $here -Force -ErrorAction Stop
        if(($node.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $node.LinkType -or
           $node.PSIsContainer -ne ($here -ine $full -or $Directory.IsPresent)){throw 'Invalid recovery object.'}
        $here=[IO.Path]::GetDirectoryName($here)
    }while($here)
}

function Get-CoopUpdateDigest([string]$Path) {
    Assert-CoopUpdateNode $Path
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant()
}

function Get-CoopUpdateRecord([string]$Path) {
    Assert-CoopUpdateNode $Path
    if((Get-Item -LiteralPath $Path -Force -ErrorAction Stop).Length -gt 4MB){throw 'Invalid update record.'}
    $record=ConvertFrom-Json -InputObject ([IO.File]::ReadAllText($Path)) -Depth 16 -AsHashtable -NoEnumerate -ErrorAction Stop
    if($record -isnot [Collections.IDictionary]){throw 'Invalid update record.'}
    return $record
}

function Get-CoopUpdateBackupNames([string]$Root) {
    if(!(Test-Path -LiteralPath $Root -ErrorAction Stop)){
        Assert-CoopUpdateNode ([IO.Path]::GetDirectoryName($Root)) -Directory
        return
    }
    Assert-CoopUpdateNode $Root -Directory
    foreach($item in Get-ChildItem -LiteralPath $Root -Directory -Force -ErrorAction Stop){
        if($item.Name -cmatch '\A[0-9]{8}-[0-9]{6}-[a-f0-9]{8}\z'){$item.Name}
    }
}

function New-CoopUpdateCheckpoint([string]$Game,[string]$Current,[string]$Next,[string]$Version,
                                  [string]$BackupRoot,[string]$Preflight) {
    # Never infer the previous build from last-install.txt. Capture the old
    # pair and the exact proposed changes before this one installer starts.
    try{
        $Game=[IO.Path]::GetFullPath($Game).TrimEnd('\')
        $Current=[IO.Path]::GetFullPath($Current).TrimEnd('\')
        if([IO.Path]::GetDirectoryName($Current) -ine $Game -or
           [IO.Path]::GetFileName($BackupRoot) -cne 'InstallBackups'){return}
        $before=Join-Path $Current 'package-manifest.json'
        $previous=Get-CoopUpdateRecord $before
        $after=Get-CoopUpdateRecord (Join-Path $Next 'package-manifest.json')
        if($previous.version -isnot [string] -or $previous.version -cnotmatch '\A[0-9.]+-(?:TEST|EXPERIMENT)\z' -or
           [IO.Path]::GetFileName($Current) -cne ('TheRun-Coop-v'+$previous.version) -or
           $after.version -isnot [string] -or $after.version -cne $Version -or
           $Version -cnotmatch '\A[0-9]+\.[0-9]+(?:\.[0-9]+)?-TEST\z'){return}
        # The packaged audio helper prints this one line before the installer's
        # JSON. Accept only this known prefix, never search arbitrary log output.
        $Preflight=$Preflight.Trim()
        $prefix='Audio patch: file versions and patch locations are compatible.'
        if($Preflight.StartsWith($prefix,[StringComparison]::Ordinal)){
            $Preflight=$Preflight.Substring($prefix.Length).TrimStart()
        }
        $probe=ConvertFrom-Json -InputObject $Preflight -Depth 8 -AsHashtable -NoEnumerate -ErrorAction Stop
        if($probe -isnot [Collections.IDictionary] -or $probe.Status -cne 'verified' -or
           $probe.GameDirectory -isnot [string] -or $probe.GameDirectory -ine $Game -or
           $probe.Changes -isnot [array]){return}
        $binaries=@('Need For Speed The Run.exe','NFSTR_Server.exe','dinput8.dll',
                    'Scripts\NFSTR_LANOnlineHelper.asi','Scripts\NFSTR_DefinitiveEdition.asi')
        $allowed=$binaries+@('Scripts\NFSTR_LANOnlineHelper.ini','Scripts\NFSTR_DefinitiveEdition.ini')
        $files=[ordered]@{}
        foreach($row in $probe.Changes){
            $name=$row.RelativePath
            if($name -isnot [string] -or $name -cnotin $allowed -or $files.Contains($name) -or
               $row.AfterExists -isnot [bool] -or !$row.AfterExists -or
               $row.AfterSha256 -isnot [string] -or $row.AfterSha256 -cnotmatch '\A[0-9A-Fa-f]{64}\z'){return}
            $files[$name]=@{Next=$row.AfterSha256}
        }
        foreach($name in $binaries){
            if(!$files.Contains($name)){return}
            $file=$files[$name]
            $file.Target=Join-Path $Game $name
            $file.Old=Get-CoopUpdateDigest $file.Target
        }
        foreach($pair in @(@($binaries[0],'client_sha256'),@($binaries[1],'server_sha256'))){
            $item=$files[$pair[0]]
            $key=$pair[1]
            if($previous[$key] -isnot [string] -or $previous[$key] -ine $item.Old -or
               $after[$key] -isnot [string] -or $after[$key] -ine $item.Next){return}
        }
        return @{Game=$Game;Files=$files;Binaries=$binaries;Version=$Version;Root=$BackupRoot
            Previous=@(Get-CoopUpdateBackupNames $BackupRoot);Manifest=$before;Digest=(Get-CoopUpdateDigest $before)}
    }catch{return}
}

function Get-CoopUpdateRemainder($Checkpoint) {
    if((Get-CoopUpdateDigest $Checkpoint.Manifest) -ine $Checkpoint.Digest){throw 'Previous package changed.'}
    foreach($name in $Checkpoint.Binaries){
        $item=$Checkpoint.Files[$name]
        $actual=Get-CoopUpdateDigest $item.Target
        if($actual -ieq $item.Old){continue}
        if($actual -ine $item.Next){throw 'Unrecognized file after failure.'}
        $name
    }
}

function Get-CoopUpdateUndoSource($Checkpoint) {
    $new=@(Get-CoopUpdateBackupNames $Checkpoint.Root|Where-Object {$_ -cnotin $Checkpoint.Previous})
    if($new.Count -ne 1){throw 'No unique backup.'}
    $folder=Join-Path $Checkpoint.Root $new[0]
    $manifest=Get-CoopUpdateRecord (Join-Path $folder 'install-manifest.json')
    if($manifest.Status -isnot [string] -or $manifest.Status -cnotin 'failed-rollback-attempted','backed-up' -or
       $manifest.Version -isnot [string] -or $manifest.Version -cne $Checkpoint.Version -or
       $manifest.GameDirectory -isnot [string] -or $manifest.GameDirectory -ine $Checkpoint.Game -or
       $manifest.BackupDirectory -isnot [string] -or $manifest.BackupDirectory -ine $folder -or
       $manifest.Files -isnot [array] -or $manifest.Files.Count -ne $Checkpoint.Files.psbase.Count){throw 'Wrong backup.'}
    $seen=@{}
    foreach($entry in $manifest.Files){
        $name=$entry.RelativePath
        if($name -isnot [string] -or $name -cnotin $Checkpoint.Files.psbase.Keys -or $seen.ContainsKey($name)){
            throw 'Unexpected backup entry.'
        }
        $seen[$name]=$true
        $expected=$Checkpoint.Files[$name]
        if($entry.AfterExists -isnot [bool] -or !$entry.AfterExists -or
           $entry.AfterSha256 -isnot [string] -or $entry.AfterSha256 -ine $expected.Next){throw 'Wrong update digest.'}
        if($name -cnotin $Checkpoint.Binaries){continue}
        if($entry.BeforeExists -isnot [bool] -or !$entry.BeforeExists -or
           $entry.BeforeSha256 -isnot [string] -or $entry.BeforeSha256 -ine $expected.Old -or
           (Get-CoopUpdateDigest (Join-Path $folder $name)) -ine $expected.Old){throw 'Wrong backup digest.'}
    }
    return $folder
}

function Undo-CoopFailedUpdate($Checkpoint) {
    if(!$Checkpoint){return 'review'}
    $staged=@{}
    try{
        Assert-UpdateGameClosed
        $pending=@(Get-CoopUpdateRemainder $Checkpoint)
        if(!$pending.Count){return 'intact'}
        $folder=Get-CoopUpdateUndoSource $Checkpoint
        # Stage every needed replacement first. Only these five existing binary
        # paths are ever considered, and no path is taken from the backup JSON.
        foreach($name in $pending){
            $entry=$Checkpoint.Files[$name]
            $temp=Join-Path ([IO.Path]::GetDirectoryName($entry.Target)) ([IO.Path]::GetRandomFileName())
            $source=Join-Path $folder $name
            Assert-CoopUpdateNode $source
            Assert-CoopUpdateNode $entry.Target
            [IO.File]::Copy($source,$temp,$false)
            $staged[$name]=$temp
            if((Get-CoopUpdateDigest $temp) -ine $entry.Old){throw 'Staged restore mismatch.'}
        }
        $now=@(Get-CoopUpdateRemainder $Checkpoint)
        if(($now -join '|') -cne ($pending -join '|')){throw 'Concurrent update.'}
        foreach($name in $pending){
            $entry=$Checkpoint.Files[$name]
            $temp=$staged[$name]
            if((Get-CoopUpdateDigest $temp) -ine $entry.Old -or
               (Get-CoopUpdateDigest $entry.Target) -ine $entry.Next){throw 'Concurrent edit.'}
            Assert-UpdateGameClosed
            [IO.File]::Replace($temp,$entry.Target,[NullString]::Value)
            $staged.Remove($name)
        }
        if(@(Get-CoopUpdateRemainder $Checkpoint).Count){throw 'Incomplete recovery.'}
        return 'recovered'
    }catch{return 'review'}
    finally{
        foreach($name in $staged.psbase.Keys){
            try{
                $file=$staged[$name]
                if((Get-CoopUpdateDigest $file) -ieq $Checkpoint.Files[$name].Old){
                    Remove-Item -LiteralPath $file -Force -ErrorAction Stop
                }
            }catch{}
        }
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
# Recheck the committed pair and the generated starter at the actual target.
function Assert-CoopInstalledPair([string]$Game,[string]$Directory){
 $index=Get-Content -LiteralPath (Join-Path $Directory 'package-manifest.json') -Raw -Encoding utf8 -ErrorAction Stop|ConvertFrom-Json -ErrorAction Stop
 $items=@($index.files|Where-Object {$_.path -ceq 'app/TheRunCoop-Starter.exe.payload'})
 if($items.Count -ne 1){throw 'Starter missing from manifest.'}
 $expected=@{
  (Join-Path $Directory 'TheRunCoop-Starter.exe')=$items[0].sha256
  (Join-Path $Game 'Need For Speed The Run.exe')=$index.client_sha256
  (Join-Path $Game 'NFSTR_Server.exe')=$index.server_sha256
 }
 foreach($target in $expected.Keys){
  $file=Get-Item -LiteralPath $target -Force -ErrorAction SilentlyContinue
  if(!$file -or $file.PSIsContainer -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
     $expected[$target] -isnot [string] -or $expected[$target] -notmatch '^[0-9a-f]{64}\z' -or
     (Get-FileHash -LiteralPath $target -Algorithm SHA256 -ErrorAction Stop).Hash -ine $expected[$target]){
   throw ('Starter missing or installed file differs. '+[IO.Path]::GetFileName($target))
  }
 }
}
if($MyInvocation.InvocationName -eq '.'){return}
$writeLock=$null
$attempt=@{Started=$false;Completed=$false;Checkpoint=$null}


try{
    $currentManifest=Get-Content -LiteralPath (Join-Path $CurrentPackageDirectory 'package-manifest.json') -Raw -Encoding utf8|ConvertFrom-Json
    $current=[string]$currentManifest.version;$number=Get-ReleaseNumber $current
    # This project publishes TEST prereleases. /latest would omit all of them.
    # Accept published TEST releases, never drafts, DEV/GAS/ALL/CANDIDATE builds.
    $headers=@{'User-Agent'='TheRunStoryCoop-Updater';Accept='application/vnd.github+json';'X-GitHub-Api-Version'='2026-03-10'}
    # Invoke-RestMethod emits the JSON array as one pipeline object. Wrapping
    # the call in @() creates a nested array, so .draft becomes an array too.
    $releases=Invoke-RestMethod -Uri 'https://api.github.com/repos/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases?per_page=30' -Headers $headers -TimeoutSec 12
    $choices=@(foreach($release in $releases){
        if($release.draft -or [string]$release.tag_name -notmatch '^v\d+\.\d+(?:\.\d+)?-TEST$'){continue}
        $version=([string]$release.tag_name).Substring(1)
        $assetName='TheRun-Coop-v'+$version+'.zip'
        $assets=@($release.assets|Where-Object {$_.name -eq $assetName -and $_.state -eq 'uploaded'})
        if($assets.Count -ne 1){continue}
        $asset=$assets[0];$uri=[Uri]$asset.browser_download_url
        $expected='/DogeDuck/NFS-The-Run-LAN-Coop-Mode/releases/download/'+[string]$release.tag_name+'/'+$assetName
        if($uri.Scheme -ne 'https' -or $uri.Host -ne 'github.com' -or [Uri]::UnescapeDataString($uri.AbsolutePath) -cne $expected){continue}
        if([string]$asset.digest -notmatch '^sha256:[0-9a-fA-F]{64}$' -or [long]$asset.size -gt 209715200){continue}
        [pscustomobject]@{Version=$version;Number=(Get-ReleaseNumber $version);Url=$uri.AbsoluteUri;Sha256=([string]$asset.digest).Substring(7);Bytes=[long]$asset.size;ReleaseUrl=[string]$release.html_url}
    })
    $latest=$choices|Sort-Object Number -Descending|Select-Object -First 1
    if(!$latest -or $latest.Number -le $number){Save-UpdateResult @{Status='current';CurrentVersion=$current};return}
    if(!$Install -or $CheckOnly){Save-UpdateResult @{Status='available';CurrentVersion=$current;Version=$latest.Version;ReleaseUrl=$latest.ReleaseUrl};return}
    Assert-UpdateGameClosed
    if(!$GameDirectory){throw 'UPDATE_MISSING_GAME'}
    $game=[IO.Path]::GetFullPath($GameDirectory.Trim('"')).TrimEnd('\')
    if($game.Split('\') -contains 'THERUNBACKUP' -or !(Test-Path -LiteralPath (Join-Path $game 'Need For Speed The Run.exe') -PathType Leaf)){throw 'UPDATE_MISSING_GAME'}
    $writeLock=Enter-CoopGameWrite $game
    $updates=Join-Path $env:LOCALAPPDATA 'TheRunStoryCoop\Updates'
    $stage=Join-Path $updates ([Guid]::NewGuid().ToString('N'));[void][IO.Directory]::CreateDirectory($stage)
    $zip=Join-Path $stage 'package.zip'
    Invoke-WebRequest -Uri $latest.Url -OutFile $zip -Headers @{'User-Agent'='TheRunStoryCoop-Updater'} -TimeoutSec 120
    if((Get-Item -LiteralPath $zip).Length -ne $latest.Bytes -or (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $latest.Sha256){throw 'Release download checksum mismatch.'}
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $extract=Join-Path $stage 'unpacked';[void][IO.Directory]::CreateDirectory($extract)
    $archive=[IO.Compression.ZipFile]::OpenRead($zip)
    try{
        if($archive.Entries.Count -gt 5000){throw 'Too many package files.'}
        $total=0L;$entries=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        foreach($entry in $archive.Entries){
            $relative=$entry.FullName.Replace('/','\');$target=Resolve-UpdateChild $extract $relative
            if(!$entries.Add($target)){throw 'Duplicate archive path.'}
            $total+=$entry.Length;if($total -gt 419430400){throw 'Unpacked package is too large.'}
            if((($entry.ExternalAttributes -shr 16) -band 0xF000) -eq 0xA000){throw 'Archive symlinks are unsupported.'}
        }
    }finally{$archive.Dispose()}
    [IO.Compression.ZipFile]::ExtractToDirectory($zip,$extract)
    $folder='TheRun-Coop-v'+$latest.Version
    $package=Resolve-UpdateChild $extract $folder
    Assert-UpdatePackage $package $latest.Version
    $target=Resolve-UpdateChild $game $folder
    $sourceHash=(Get-FileHash -LiteralPath (Join-Path $package 'package-manifest.json') -Algorithm SHA256).Hash
    $verifyPackage={
        param($directory)
        Assert-UpdatePackage $directory $latest.Version
        if((Get-FileHash -LiteralPath (Join-Path $directory 'package-manifest.json') -Algorithm SHA256).Hash -cne $sourceHash){
            throw 'Package manifest differs / Paketmanifest weicht von der Quelle ab.'
        }
    }
    Assert-UpdateGameClosed
    # The existing installer validates native deltas/support files before writing
    # and backs up every changed mod file. Never call a save restore here.
    $pwsh=Join-Path $PSHOME 'pwsh.exe'
    . (Join-Path $package 'Coop-LanDownload.ps1')
    $originalArchive=Get-CoopOriginalLanArchive (Join-Path $env:LOCALAPPDATA 'TheRunStoryCoop\LANBase') -GameDirectory $game
    $freshSource=Join-Path $stage 'original-LAN'
    Expand-CoopOriginalLanArchive $originalArchive $freshSource
    $freshArguments=@('-NonInteractive','-FreshBase','-LanPackageDirectory',$freshSource)
    $preflight=& $pwsh -NoProfile -File (Join-Path $package 'Install-Coop.ps1') -GameDirectory $game -CheckOnly @freshArguments 2>&1
    $preflightCode=$LASTEXITCODE
    $preflight|Set-Content -LiteralPath (Join-Path $stage 'preflight.txt') -Encoding utf8
    if($preflightCode -ne 0){throw ('Installer preflight failed / Vorpruefung fehlgeschlagen. '+($preflight -join ' '))}
    $backup=Join-Path $stage 'personal-settings-before';[void][IO.Directory]::CreateDirectory($backup)
    $state=Join-Path $env:LOCALAPPDATA 'TheRunStoryCoop'
    foreach($name in 'launcher.json','language.json','car-preferences.json','garage-selection.json','garage-profiles.json','settings.json'){
        $path=Join-Path $state $name;if(Test-Path -LiteralPath $path -PathType Leaf){Copy-Item -LiteralPath $path -Destination (Join-Path $backup $name)}
    }
    Assert-UpdateGameClosed
    $installPackage={
        param($directory)
        Assert-UpdateGameClosed
        $attempt.Checkpoint=New-CoopUpdateCheckpoint $game $CurrentPackageDirectory $directory $latest.Version (Join-Path $state 'InstallBackups') ($preflight -join [Environment]::NewLine)
        Assert-UpdateGameClosed
        $attempt.Started=$true
        $log=& $pwsh -NoProfile -File (Join-Path $directory 'Install-Coop.ps1') -GameDirectory $game @freshArguments 2>&1
        $code=$LASTEXITCODE
        try{$log|Set-Content -LiteralPath (Join-Path $stage 'installer.log') -Encoding utf8}
        catch{Write-Warning ('installer.log - '+$_.Exception.Message)}
        if($code -ne 0){throw ('Installer failed. Check backups / Installation fehlgeschlagen. Sicherungen pruefen. '+$stage)}
        Assert-CoopInstalledPair $game $directory
    }
    $published=Publish-CoopUpdatePackage -GameDirectory $game -SourcePackage $package -Version $latest.Version -CurrentPackageDirectory $CurrentPackageDirectory -VerifyPackage $verifyPackage -InstallPackage $installPackage
    $attempt.Completed=$true
    $target=$published.PackageDirectory
    Save-UpdateResult @{Status='installed';Version=$latest.Version;PackageDirectory=$target;BackupDirectory=$stage;SaveRestore=$false}
}catch{
    $message=$_.Exception.Message
    $status=if($message -eq 'UPDATE_GAME_RUNNING'){'game-running'}elseif($message -eq 'UPDATE_MISSING_GAME'){'missing-game'}elseif($Install){'failed'}else{'offline'}
    $failure=@{Status=$status;Error=$message}
    if($Install -and $attempt.Started -and !$attempt.Completed){
        $failure.Recovery='review'
        if($message -notlike '*Package rollback failed*'){
            $failure.Recovery=Undo-CoopFailedUpdate $attempt.Checkpoint
        }
    }
    Save-UpdateResult $failure
    if($Install){exit 1}
}finally{Exit-CoopGameWrite $writeLock}
