param(
    [ValidateSet('Apply','Restore')][string]$Mode='Apply',
    [string]$GamePath='',
    [switch]$CheckOnly,
    [switch]$CheckInstallAccess
)
if($CheckInstallAccess){$CheckOnly=$true}
$ErrorActionPreference='Stop'
# Eigenstaendiger lokaler Audio-Patch (Koop-Mix): Musik original, Rennmusik +6 dB und Spieler-/Gegnerautos -4 dB
# auf der Film-Seite des Film-Experience-Reglers (Renn-Seite wie Original), Szenen/Moments +8 dB,
# Effekte/Umgebung/UI -2 dB, Sprache original. Erkennt Original, +3/+10/+25-dB-Musikpatch und Koop-Mix +25 dB.
# NFS-Audio-Patch.plan.json neben diesem Skript enthaelt Zielwerte UND saemtliche Originalbytes.
# 26.11.2026 (Virenschutz): die Daten liegen als NFS-Audio-Patch.plan.json neben dem Skript statt eingebettet.
# Vor dem Einlesen wird ihre SHA-256 geprueft; fehlt der Plan oder weicht er ab, bricht das Skript vor jedem Schreiben ab.
$planPath=Join-Path $PSScriptRoot 'NFS-Audio-Patch.plan.json'
$planSha256='52880bd153eedb4a9db7febab58ccbb766c673b0b43acdc61ceacf763a8eaee5'
if(-not (Test-Path -LiteralPath $planPath -PathType Leaf)) { throw 'NFS-Audio-Patch.plan.json is missing. Extract the package again.' }
$planBytes=[IO.File]::ReadAllBytes($planPath)
$planHash=[Security.Cryptography.SHA256]::Create()
try { $planDigest=[BitConverter]::ToString($planHash.ComputeHash($planBytes)).Replace('-','').ToLowerInvariant() } finally { $planHash.Dispose() }
if($planDigest -ne $planSha256) { throw 'NFS-Audio-Patch.plan.json failed verification. Extract the package again.' }
$plan=[Text.Encoding]::UTF8.GetString($planBytes) | ConvertFrom-Json
if([string]::IsNullOrWhiteSpace($GamePath)) {
    if(Test-Path -LiteralPath (Join-Path $PSScriptRoot 'Need For Speed The Run.exe')) { $GamePath=$PSScriptRoot }
    else { $GamePath=$plan.game_directory }
}
$gameRoot=[IO.Path]::GetFullPath($GamePath).TrimEnd('\')+'\'
if(-not (Test-Path -LiteralPath (Join-Path $gameRoot 'Need For Speed The Run.exe'))) {
    throw "Game executable missing in $gameRoot. Specify the game folder with -GamePath."
}
if(!$CheckOnly -and (Get-Process -Name 'Need For Speed The Run','dlss5-feed-host64' -ErrorAction SilentlyContinue)) {
    throw 'Close The Run and the DLSS host before changing the audio mix.'
}
function Resolve-GameFile([string]$Relative) {
    $path=[IO.Path]::GetFullPath([IO.Path]::Combine($gameRoot,$Relative))
    if(-not $path.StartsWith($gameRoot,[StringComparison]::OrdinalIgnoreCase)) { throw 'Invalid file path in the audio patch.' }
    return $path
}
function Convert-HexBytes([string]$Hex) {
    $bytes=New-Object byte[] ($Hex.Length/2)
    for($i=0;$i -lt $bytes.Length;$i++) { $bytes[$i]=[Convert]::ToByte($Hex.Substring($i*2,2),16) }
    return ,$bytes
}
function Read-Bytes($Stream,[long]$Offset,[int]$Count) {
    if($Offset -lt 0 -or $Offset+$Count -gt $Stream.Length) { throw 'Invalid file offset.' }
    [void]$Stream.Seek($Offset,[IO.SeekOrigin]::Begin)
    $bytes=New-Object byte[] $Count
    if($Stream.Read($bytes,0,$Count) -ne $Count) { throw 'Could not read the entire file.' }
    return ,$bytes
}
function To-Hex([byte[]]$Bytes) {
    return [BitConverter]::ToString($Bytes).Replace('-','').ToLowerInvariant()
}
function Read-Ranges($Ranges) {
    $buffer=New-Object IO.MemoryStream
    try {
        foreach($range in $Ranges) {
            $path=Resolve-GameFile $range.path
            if($streams.ContainsKey($path)) { $stream=$streams[$path] }
            else {
                if(-not $readers.ContainsKey($path)) { $readers[$path]=[IO.File]::OpenRead($path) }
                $stream=$readers[$path]
            }
            $bytes=Read-Bytes $stream ([long]$range.offset) ([int]$range.length)
            $buffer.Write($bytes,0,$bytes.Length)
        }
        return ,$buffer.ToArray()
    } finally { $buffer.Dispose() }
}
function Assert-Assets([string]$State) {
    $sha=[Security.Cryptography.SHA1]::Create()
    try {
        foreach($asset in $plan.assets) {
            $bytes=Read-Ranges $asset.data_ranges
            $digest=To-Hex ($sha.ComputeHash($bytes))
            $expected=if($State -eq 'Target'){$asset.new_sha1}else{$asset.original_sha1}
            if($digest -ne $expected) { throw "Audio asset does not match the patch: $($asset.asset)" }
            $stored=To-Hex (Read-Ranges $asset.checksum_ranges)
            if($stored -ne $digest) { throw "Checksum mismatch: $($asset.asset)" }
        }
    } finally { $sha.Dispose() }
}
function Open-AudioFile([string]$Path,[IO.FileAccess]$Access) {
    try {
        return [IO.File]::Open($Path,[IO.FileMode]::Open,$Access,[IO.FileShare]::Read)
    } catch {
        $errorCode=$_.Exception.GetBaseException().HResult -band 65535
        if($errorCode -in 32,33){throw "COOP_AUDIO_BUSY - File in use: $Path"}
        if($errorCode -eq 5) {
            $item=Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
            if($Access -eq [IO.FileAccess]::ReadWrite -and $item.IsReadOnly){
                throw "COOP_AUDIO_READONLY - Read-only file: $Path"
            }
            throw "COOP_AUDIO_DENIED - Access denied: $Path"
        }
        throw
    }
}
$streams=@{}
$readers=@{}
$operations=New-Object 'System.Collections.Generic.List[object]'
$completed=New-Object 'System.Collections.Generic.List[object]'
$desired=if($Mode -eq 'Apply'){'Target'}else{'Original'}
try {
    foreach($entry in $plan.files) {
        $path=Resolve-GameFile $entry.path
        $firstOperation=$operations.Count
        $seen=New-Object 'System.Collections.Generic.List[string]'
        $stream=Open-AudioFile $path ([IO.FileAccess]::Read)
        $streams[$path]=$stream
        if($stream.Length -ne [long]$entry.size) { throw "Unsupported game file version: $path" }
        $candidates=@($plan.states)
        foreach($block in $entry.blocks) {
            $current=To-Hex (Read-Bytes $stream ([long]$block.offset) ($block.states.Original.Length/2))
            $candidates=@($candidates | Where-Object { $current -eq $block.states.$_ })
            $seen.Add($current)
            $target=$block.states.$desired
            if($current -ne $target) {
                $operations.Add([pscustomobject]@{Path=$path;Offset=[long]$block.offset;Source=$current;Target=$target})
            }
        }
        if($candidates.Count -eq 0) { throw "Unknown or modified file: $path. No changes were made." }
        if(($CheckInstallAccess -or !$CheckOnly) -and $operations.Count -gt $firstOperation) {
            # Reopen only when this file actually needs changes. Verify the entire set
            # of patch locations against the first read before accepting the new handle.
            $stream.Dispose()
            $stream=Open-AudioFile $path ([IO.FileAccess]::ReadWrite)
            $streams[$path]=$stream
            if($stream.Length -ne [long]$entry.size){throw "File changed during setup: $path"}
            $i=0
            foreach($block in $entry.blocks) {
                $actual=To-Hex (Read-Bytes $stream ([long]$block.offset) ($block.states.Original.Length/2))
                if($actual -ne $seen[$i]){throw "File changed during setup: $path"}
                $i++
            }
        }
    }
    if($CheckOnly){Write-Output 'Audio patch: file versions and patch locations are compatible.';return}
    foreach($op in $operations) {
        $stream=$streams[$op.Path]
        $bytes=Convert-HexBytes $op.Target
        [void]$stream.Seek($op.Offset,[IO.SeekOrigin]::Begin)
        $completed.Add($op)
        $stream.Write($bytes,0,$bytes.Length)
    }
    foreach($stream in $streams.Values) { if($stream.CanWrite){$stream.Flush($true)} }
    foreach($entry in $plan.files) {
        $path=Resolve-GameFile $entry.path
        foreach($block in $entry.blocks) {
            $actual=To-Hex (Read-Bytes $streams[$path] ([long]$block.offset) ($block.states.Original.Length/2))
            if($actual -ne $block.states.$desired) { throw 'Audio file verification failed after writing.' }
        }
    }
    Assert-Assets $desired
    if($Mode -eq 'Apply') { Write-Output 'Audio mix applied. Music and voices unchanged. Cutscenes +8 dB. Film mix: race music +6 dB, cars -4 dB, effects, ambience and UI -2 dB.' }
    else { Write-Output 'Original audio mix restored.' }
    Write-Output "Audio assets checked: $($plan.assets.Count). Files: $($plan.files.Count). Blocks written: $($operations.Count)."
} catch {
    $failure=$_
    for($i=$completed.Count-1;$i -ge 0;$i--) {
        $op=$completed[$i]
        $bytes=Convert-HexBytes $op.Source
        $stream=$streams[$op.Path]
        [void]$stream.Seek($op.Offset,[IO.SeekOrigin]::Begin)
        $stream.Write($bytes,0,$bytes.Length)
    }
    foreach($stream in $streams.Values) { if($stream.CanWrite){$stream.Flush($true)} }
    throw $failure
} finally {
    foreach($stream in $readers.Values) { $stream.Dispose() }
    foreach($stream in $streams.Values) { $stream.Dispose() }
}
