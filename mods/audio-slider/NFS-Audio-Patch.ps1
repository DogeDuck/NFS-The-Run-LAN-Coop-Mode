param(
    [ValidateSet('Apply','Restore')][string]$Mode='Apply',
    [string]$GamePath='',
    [switch]$CheckOnly
)
$ErrorActionPreference='Stop'
# Eigenstaendiger lokaler Audio-Patch (Koop-Mix): Musik original, Rennmusik +6 dB und Spieler-/Gegnerautos -4 dB
# auf der Film-Seite des Film-Experience-Reglers (Renn-Seite wie Original), Szenen/Moments +8 dB,
# Effekte/Umgebung/UI -2 dB, Sprache original. Erkennt Original, +3/+10/+25-dB-Musikpatch und Koop-Mix +25 dB.
# NFS-Audio-Patch.plan.json neben diesem Skript enthaelt Zielwerte UND saemtliche Originalbytes.
# 26.11.2026 (Virenschutz): die Daten liegen als NFS-Audio-Patch.plan.json neben dem Skript statt eingebettet.
# Vor dem Einlesen wird ihre SHA-256 geprueft; fehlt der Plan oder weicht er ab, bricht das Skript vor jedem Schreiben ab.
$planPath=Join-Path $PSScriptRoot 'NFS-Audio-Patch.plan.json'
$planSha256='136f5e9ee8b8c9e9fdb52a56655eb67550ba2f21d34e88161f0124a7a4a2b8d5'
if(-not (Test-Path -LiteralPath $planPath -PathType Leaf)) { throw 'NFS-Audio-Patch.plan.json fehlt neben dem Skript. Paket neu entpacken.' }
$planBytes=[IO.File]::ReadAllBytes($planPath)
$planHash=[Security.Cryptography.SHA256]::Create()
try { $planDigest=[BitConverter]::ToString($planHash.ComputeHash($planBytes)).Replace('-','').ToLowerInvariant() } finally { $planHash.Dispose() }
if($planDigest -ne $planSha256) { throw 'NFS-Audio-Patch.plan.json: Pruefsumme stimmt nicht. Paket neu entpacken.' }
$plan=[Text.Encoding]::UTF8.GetString($planBytes) | ConvertFrom-Json
if([string]::IsNullOrWhiteSpace($GamePath)) {
    if(Test-Path -LiteralPath (Join-Path $PSScriptRoot 'Need For Speed The Run.exe')) { $GamePath=$PSScriptRoot }
    else { $GamePath=$plan.game_directory }
}
$gameRoot=[IO.Path]::GetFullPath($GamePath).TrimEnd('\')+'\'
if(-not (Test-Path -LiteralPath (Join-Path $gameRoot 'Need For Speed The Run.exe'))) {
    throw "Die Spiel-EXE fehlt in $gameRoot. Den richtigen Ordner mit -GamePath angeben."
}
if(!$CheckOnly -and (Get-Process -Name 'Need For Speed The Run','dlss5-feed-host64' -ErrorAction SilentlyContinue)) {
    throw 'The Run und den DLSS-Host vor dem Patchen vollstaendig schliessen.'
}
function Resolve-GameFile([string]$Relative) {
    $path=[IO.Path]::GetFullPath([IO.Path]::Combine($gameRoot,$Relative))
    if(-not $path.StartsWith($gameRoot,[StringComparison]::OrdinalIgnoreCase)) { throw 'Ungueltiger Dateipfad im Patch.' }
    return $path
}
function Convert-HexBytes([string]$Hex) {
    $bytes=New-Object byte[] ($Hex.Length/2)
    for($i=0;$i -lt $bytes.Length;$i++) { $bytes[$i]=[Convert]::ToByte($Hex.Substring($i*2,2),16) }
    return ,$bytes
}
function Read-Bytes($Stream,[long]$Offset,[int]$Count) {
    if($Offset -lt 0 -or $Offset+$Count -gt $Stream.Length) { throw 'Ungueltige Dateiposition.' }
    [void]$Stream.Seek($Offset,[IO.SeekOrigin]::Begin)
    $bytes=New-Object byte[] $Count
    if($Stream.Read($bytes,0,$Count) -ne $Count) { throw 'Datei konnte nicht vollstaendig gelesen werden.' }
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
            if($digest -ne $expected) { throw "Audio-Asset stimmt nicht mit dem Patch ueberein: $($asset.asset)" }
            $stored=To-Hex (Read-Ranges $asset.checksum_ranges)
            if($stored -ne $digest) { throw "Pruefsumme stimmt nicht: $($asset.asset)" }
        }
    } finally { $sha.Dispose() }
}
$streams=@{}
$readers=@{}
$operations=New-Object 'System.Collections.Generic.List[object]'
$completed=New-Object 'System.Collections.Generic.List[object]'
$desired=if($Mode -eq 'Apply'){'Target'}else{'Original'}
try {
    foreach($entry in $plan.files) {
        $path=Resolve-GameFile $entry.path
        $stream=[IO.File]::Open($path,[IO.FileMode]::Open,$(if($CheckOnly){[IO.FileAccess]::Read}else{[IO.FileAccess]::ReadWrite}),[IO.FileShare]::Read)
        $streams[$path]=$stream
        if($stream.Length -ne [long]$entry.size) { throw "Andere Spieldateiversion: $path" }
        $candidates=@($plan.states)
        foreach($block in $entry.blocks) {
            $current=To-Hex (Read-Bytes $stream ([long]$block.offset) ($block.states.Original.Length/2))
            $candidates=@($candidates | Where-Object { $current -eq $block.states.$_ })
            $target=$block.states.$desired
            if($current -ne $target) {
                $operations.Add([pscustomobject]@{Path=$path;Offset=[long]$block.offset;Source=$current;Target=$target})
            }
        }
        if($candidates.Count -eq 0) { throw "Unbekannter oder anderweitig veraenderter Dateistand: $path. Vor dem Schreiben abgebrochen." }
    }
    if($CheckOnly){Write-Output 'Audio-Patch: Dateiversion und alle Patchstellen kompatibel.';return}
    foreach($op in $operations) {
        $stream=$streams[$op.Path]
        $bytes=Convert-HexBytes $op.Target
        [void]$stream.Seek($op.Offset,[IO.SeekOrigin]::Begin)
        $completed.Add($op)
        $stream.Write($bytes,0,$bytes.Length)
    }
    foreach($stream in $streams.Values) { $stream.Flush($true) }
    foreach($entry in $plan.files) {
        $path=Resolve-GameFile $entry.path
        foreach($block in $entry.blocks) {
            $actual=To-Hex (Read-Bytes $streams[$path] ([long]$block.offset) ($block.states.Original.Length/2))
            if($actual -ne $block.states.$desired) { throw 'Bytepruefung nach dem Schreiben fehlgeschlagen.' }
        }
    }
    Assert-Assets $desired
    if($Mode -eq 'Apply') { Write-Output 'Angewendet: Musik original, Szenen +8 dB, Film-Seite Rennmusik +6 dB / Autos -4 dB, Effekte/Umgebung/UI -2 dB, Sprache Original.' }
    else { Write-Output 'Originaler Audiomix vollstaendig wiederhergestellt.' }
    Write-Output "Gepruefte Audio-Assets: $($plan.assets.Count). Dateien: $($plan.files.Count). Geschriebene Bloecke: $($operations.Count)."
} catch {
    $failure=$_
    for($i=$completed.Count-1;$i -ge 0;$i--) {
        $op=$completed[$i]
        $bytes=Convert-HexBytes $op.Source
        $stream=$streams[$op.Path]
        [void]$stream.Seek($op.Offset,[IO.SeekOrigin]::Begin)
        $stream.Write($bytes,0,$bytes.Length)
    }
    foreach($stream in $streams.Values) { $stream.Flush($true) }
    throw $failure
} finally {
    foreach($stream in $readers.Values) { $stream.Dispose() }
    foreach($stream in $streams.Values) { $stream.Dispose() }
}
