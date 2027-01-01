#requires -Version 7.0
# Local, user-selected input only. Fixed allow-list from the verified ZIP directory.
# No command, destination, switch or filename is taken from the input archive.
function Get-ItalianDigest([IO.Stream]$Stream) {
    $sha=[Security.Cryptography.SHA256]::Create()
    try {return [BitConverter]::ToString($sha.ComputeHash($Stream)).Replace('-','').ToLowerInvariant()}
    finally {$sha.Dispose()}
}
function Get-ItalianPath([string]$Path) {
    if($Path -notmatch '^[A-Za-z]:[\\/][^:]*$' -or $Path -match '(^|[\\/])\.\.([\\/]|$)'){throw 'Choose a local folder.'}
    $full=[IO.Path]::GetFullPath($Path).TrimEnd('\')
    $current=[IO.Path]::GetPathRoot($full)
    foreach($part in $full.Substring($current.Length).Split('\')){
        $current=[IO.Path]::Combine($current,$part)
        try {
            if([IO.File]::GetAttributes($current) -band [IO.FileAttributes]::ReparsePoint){throw 'Linked locations are unsupported.'}
        }catch [IO.FileNotFoundException],[IO.DirectoryNotFoundException]{break}
    }
    return $full
}
function Get-ItalianHash([string]$Path) {
    $file=Get-ItalianPath $Path
    if([IO.Directory]::Exists($file)){throw "A folder is in the way: $file"}
    if(![IO.File]::Exists($file)){return 'missing'}
    $stream=[IO.File]::OpenRead($file)
    try {return Get-ItalianDigest $stream} finally {$stream.Dispose()}
}
function Assert-ItalianClosed {
    if(Get-Process -Name 'Need For Speed The Run','NFSTR_Server' -ErrorAction SilentlyContinue){throw 'Close the game and server first.'}
}
function Get-ItalianEntries {
    $bytes=[IO.File]::ReadAllBytes((Get-ItalianPath (Join-Path $PSScriptRoot 'Italian-Files.json')))
    $stream=[IO.MemoryStream]::new($bytes,$false)
    try {
        if((Get-ItalianDigest $stream) -cne '260b5a2cbf60a07035c6e07abd8c3e0759cc38d0d526cf3bbeb7e3cab6830223'){throw 'Italian Pack file list differs. Repair the co-op package.'}
    } finally {$stream.Dispose()}
    return ([Text.Encoding]::UTF8.GetString($bytes) | ConvertFrom-Json)
}
function Test-CoopItalianBackup([string]$GameDirectory) {
    try {return [IO.File]::Exists((Get-ItalianPath (Join-Path $GameDirectory 'TheRun-Italian-Backup\original.json')))}
    catch {return $false}
}
function Copy-ItalianSource($Source,$Temp,$Rows){
    $file=Get-ItalianPath $Source
    $archive=$null
    $stream=$null
    try {
        if([IO.Directory]::Exists($file)){
            if((Get-CoopItalianStatus -GameDirectory $file) -ne 'it120'){throw 'Select the original extracted v1.2.0 folder containing Data and Update.'}
        }else{
            if([IO.Path]::GetExtension($file) -ine '.zip'){throw 'Select the v1.2.0 ZIP.'}
            $stream=[IO.File]::OpenRead($file)
            if($stream.Length -ne 309600597 -or (Get-ItalianDigest $stream) -cne '15c4387af02cb3748ff0d91fee141c4189c4a5286469217e12954fa6b2ec66f4'){
                throw 'Expected the original Community Patch v1.2.0 ZIP. Check the version and download.'
            }
            $stream.Position=0
            $archive=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Read,$true)
            $entries=@{}
            foreach($item in $archive.Entries){
                $name=$item.FullName.Replace('\','/')
                if($name.EndsWith('/')){continue}
                if($entries.ContainsKey($name)){throw 'Duplicate entry.'}
                $entries[$name]=$item
            }
            if($entries.Count -ne $Rows.Count){throw 'Wrong number of entries.'}
        }
        foreach($row in $Rows){
            $target=Get-ItalianPath (Join-Path $Temp $row.path)
            [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target))
            if($archive){
                $item=$entries[$row.path]
                if(!$item -or $item.Length -ne $row.size){throw 'Unexpected entry in pack.'}
                $reader=$item.Open()
            }else{
                $reader=[IO.File]::OpenRead((Get-ItalianPath (Join-Path $file $row.path)))
            }
            try{
                $writer=[IO.File]::Open($target,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
                try{$reader.CopyTo($writer)}finally{$writer.Dispose()}
            }finally{$reader.Dispose()}
        }
    }finally{
        if($archive){$archive.Dispose()}
        if($stream){$stream.Dispose()}
    }
    if((Get-CoopItalianStatus -GameDirectory $Temp) -ne 'it120'){throw 'The staged files failed the 126-file check.'}
}
# Only this attempt's staging files. Never recursively remove a tree or
# discard unknown files, an original in "previous", or a disputed rollback.
function Clear-ItalianScratch([string]$Root,[string]$Temp,$Rows){
    try{
        $safe=Get-ItalianPath $Temp
        if(![IO.Directory]::Exists($safe) -or [IO.Path]::GetDirectoryName($safe) -ine $Root -or
           [IO.Path]::GetFileName($safe) -cnotmatch '^\.Italian-[a-f0-9]{32}$'){return}
        $dirs=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
        foreach($leaf in 'input','previous'){
            $base=[IO.Path]::Combine($safe,$leaf)
            foreach($row in $Rows){
                $file=Get-ItalianPath ([IO.Path]::Combine($base,$row.path))
                if(!$file.StartsWith($base+'\',[StringComparison]::OrdinalIgnoreCase)){return}
                if($leaf -eq 'input' -and [IO.File]::Exists($file)){[IO.File]::Delete($file)}
                for($directory=[IO.Path]::GetDirectoryName($file);$directory.Length -ge $base.Length;$directory=[IO.Path]::GetDirectoryName($directory)){
                    if(!$dirs.Add($directory)){break}
                }
            }
        }
        for($i=0;$i -lt $Rows.Count;$i++){
            $file=Get-ItalianPath ([IO.Path]::Combine($safe,"rejected-$i"))
            if([IO.File]::Exists($file)){[IO.File]::Delete($file)}
        }
        foreach($folder in ($dirs|Sort-Object Length -Descending)){
            if([IO.Directory]::Exists($folder)){[IO.Directory]::Delete((Get-ItalianPath $folder),$false)}
        }
        $file=Get-ItalianPath (Join-Path $safe 'original.json')
        if([IO.File]::Exists($file)){[IO.File]::Delete($file)}
        [IO.Directory]::Delete($safe,$false)
    }catch{Write-Verbose "Kept scratch files in $Temp"}
}
function Enter-ItalianGameWrite([string]$GameDirectory) {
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
function Exit-ItalianGameWrite($Lock){
 if($null -ne $Lock){try{$Lock.ReleaseMutex()}finally{$Lock.Dispose()}}
}
function Invoke-ItalianChange([string]$GameDirectory,[string]$Source,[switch]$Undo) {
    $ErrorActionPreference='Stop'
    $root=Get-ItalianPath $GameDirectory
    if($root.Split('\') -contains 'THERUNBACKUP'){throw 'Choose the active game folder, not THERUNBACKUP.'}
    $writer=Enter-ItalianGameWrite $root
    try {Invoke-ItalianTransaction -GameDirectory $root -Source $Source -Undo:$Undo}
    finally {Exit-ItalianGameWrite $writer}
}
function Invoke-ItalianTransaction([string]$GameDirectory,[string]$Source,[switch]$Undo) {
    $ErrorActionPreference='Stop'
    Assert-ItalianClosed
    $root=Get-ItalianPath $GameDirectory
    $info=Get-Content -Raw -LiteralPath (Join-Path (Split-Path -Parent $PSScriptRoot) 'package-manifest.json')|ConvertFrom-Json
    if($info.client_sha256 -notmatch '^[a-f0-9]{64}$' -or $info.server_sha256 -notmatch '^[a-f0-9]{64}$' -or
       (Get-ItalianHash (Join-Path $root 'Need For Speed The Run.exe')) -ine $info.client_sha256 -or
       (Get-ItalianHash (Join-Path $root 'NFSTR_Server.exe')) -ine $info.server_sha256){
        throw 'Select the game folder belonging to this installed co-op version.'
    }
    $backup=Get-ItalianPath (Join-Path $root 'TheRun-Italian-Backup')
    $temp=Get-ItalianPath (Join-Path $root ('.Italian-'+[Guid]::NewGuid().ToString('N')))
    $incoming=Join-Path $temp 'input'
    $old=Join-Path $temp 'previous'
    $journal=Join-Path $temp 'original.json'
    $rows=@(Get-ItalianEntries)
    $state=Get-CoopItalianStatus -GameDirectory $root
    $desired=if($Undo){'base'}else{'it120'}
    if($Undo){
        if($state -ne 'it120' -or !(Test-CoopItalianBackup $root)){throw 'No matching installation and backup. No changes made.'}
        $original=Get-Content -Raw -LiteralPath (Join-Path $backup 'original.json')|ConvertFrom-Json -AsHashtable
        if($original.Count -ne $rows.Count){throw 'Incomplete backup.'}
    }elseif($state -ne 'base' -or (Test-Path -LiteralPath $backup)){
        throw 'Another pack or backup is present. No changes made.'
    }
    $history=[ordered]@{}
    $changes=[Collections.Generic.List[object]]::new()
    $claim=Join-Path $root '.Italian-import.lock'
    $lock=[IO.File]::Open($claim,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    $clean=$false
    $conflicts=0
    try{
        if([IO.File]::Exists($temp) -or [IO.Directory]::Exists($temp)){throw 'Scratch folder already exists.'}
        [void][IO.Directory]::CreateDirectory($temp)
        $clean=$true
        if((Get-CoopItalianStatus -GameDirectory $root -DuringImport) -ne $state){throw 'Game content changed before installation.'}
        if(!$Undo){Copy-ItalianSource $Source $incoming $rows}
        foreach($row in $rows){
            $name=$row.path
            $target=Get-ItalianPath (Join-Path $root $name)
            $before=Get-ItalianHash $target
            $history[$name]=$before
            if($Undo){
                $from=Get-ItalianPath (Join-Path $backup ('previous/'+$name))
                $after=$original[$name]
                if($after -isnot [string] -or $after -cnotmatch '^(missing|[a-f0-9]{64})$' -or (Get-ItalianHash $from) -cne $after){throw "Backup mismatch: $name"}
                # Copy into scratch before any live change, so a failed copy
                # (e.g. low disk space) cannot strand a partial target.
                if($after -ne 'missing'){
                    $staged=Get-ItalianPath (Join-Path $incoming $name)
                    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($staged))
                    [IO.File]::Copy($from,$staged,$false)
                    if((Get-ItalianHash $staged) -cne $after){throw "Backup changed: $name"}
                    $from=$staged
                }
            }else{
                $from=Join-Path $incoming $name
                $after=Get-ItalianHash $from
                if($after -eq 'missing'){throw "Missing file: $name"}
            }
            if($after -eq $before -and $after -eq 'missing'){continue}
            $spare=Get-ItalianPath (Join-Path $old $name)
            [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($spare))
            $changes.Add([pscustomobject]@{Target=$target;From=$from;Old=$spare;Before=$before;After=$after;Saved=$false;Applied=$false})
        }
        [IO.File]::WriteAllText($journal,($history|ConvertTo-Json -Depth 3))
        Assert-ItalianClosed
        $clean=$false
        try{
            foreach($item in $changes){
                if((Get-ItalianHash $item.Target) -cne $item.Before){throw 'Game files changed during preparation.'}
                if($item.Before -ne 'missing'){
                    [IO.File]::Move($item.Target,$item.Old)
                    $item.Saved=$true
                }
                if($item.After -ne 'missing'){
                    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($item.Target))
                    [IO.File]::Move((Get-ItalianPath $item.From),(Get-ItalianPath $item.Target))
                    $item.Applied=$true
                }
                if((Get-ItalianHash $item.Target) -cne $item.After){throw 'Written file changed.'}
            }
            if((Get-CoopItalianStatus -GameDirectory $root -DuringImport) -ne $desired){throw 'Unexpected installation status.'}
            if($Undo){
                $retained=Get-ItalianPath (Join-Path $root ('TheRun-Italian-Original-'+[Guid]::NewGuid().ToString('N')))
                [IO.Directory]::Move($backup,$retained)
            }else{
                [IO.Directory]::Move($temp,$backup)
                $retained=$backup
            }
        }catch{
            $failure=$_
            $conflicts=0
            for($i=$changes.Count-1;$i -ge 0;$i--){
                $item=$changes[$i]
                try{
                    if($item.Applied){
                        if((Get-ItalianHash $item.Target) -cne $item.After){throw 'Changed target'}
                        [IO.File]::Move($item.Target, (Join-Path $temp ('rejected-'+$i)))
                    }
                    if($item.Saved){[IO.File]::Move((Get-ItalianPath $item.Old),(Get-ItalianPath $item.Target))}
                }catch{$conflicts++}
            }
            if($conflicts){throw "Rollback needs attention. Preserve $temp ($conflicts conflicts)."}
            $clean=$true
            throw $failure
        }
        if($Undo){
            $clean=$true
            # Only verified pack files from this successful removal are disposable.
            foreach($item in $changes){
                try{if($item.Saved -and (Get-ItalianHash $item.Old) -ceq $item.Before){[IO.File]::Delete($item.Old)}}catch{}
            }
        }
        [pscustomobject]@{Status=$desired;Backup=$retained}
    }finally{
        $lock.Dispose()
        if(!$conflicts){[IO.File]::Delete($claim)}
        if($clean){Clear-ItalianScratch $root $temp $rows}
    }
}
function Install-CoopItalianPack([string]$GameDirectory,[string]$Source){
    Invoke-ItalianChange -GameDirectory $GameDirectory -Source $Source
}
function Uninstall-CoopItalianPack([string]$GameDirectory){
    Invoke-ItalianChange -GameDirectory $GameDirectory -Undo
}
