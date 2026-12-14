#requires -Version 7.0
<#
QTE-Spiegel ueber die Seite des Spiels (Claude 27.11.2026, verdrahtet 29.11.2026 als Code 8, QTE-SHM-VERDRAHTUNG-2026-11-29.md).
Gegenseite zu qte_shm_adapter.py (SPEICHERZUGRIFFE-INS-SPIEL-PLAN-2026-11-27.md, Schritt 2a). Start-SessionTools.ps1 des
Experiment-Pakets startet dieses Skript statt qte_mirror_net.ps1, wenn Code 8 an ist (Start-Coop.ps1 hat dem Spiel dann
THERUN_COOP_SHM=Local\TheRunCoop-<GUID> gegeben); kommt die Seite nicht, startet es danach einmal qte_mirror_net.ps1.

Unterschied zu qte_mirror_net.ps1: keine Laufzeit-Kompilierung, kein Prozess-Handle, kein Zugriff auf fremden
Prozessspeicher (die alten P/Invoke-Namen stehen bewusst nicht einmal im Text). Der Client legt die Seite selbst an
(CreateFileMappingA, Name aus THERUN_COOP_SHM), dieses Skript oeffnet sie nur mit
[IO.MemoryMappedFiles.MemoryMappedFile]::OpenExisting und prueft den Kopf (Magic 'TRQS', Version 1, PID des Clients).
Felder wie im statischen Block: +40 SEND_MASK, +44 SEND_SEQ, +48 RECV_MASK, +4C RECV_TICK.

Host-Modus:  liest +40/+44 alle 10 ms (wie bisher, aber ohne Prozesszugriff) und schickt jede neue Sequenz per UDP.
Gast-Modus:  empfaengt die Pakete und schreibt RECV_MASK + RECV_TICK als EINE 8-Byte-Schreibung. RECV_TICK ist
             [Environment]::TickCount64 (untere 32 Bit = GetTickCount derselben Maschine).
Paket unveraendert: 'TRQM' + Version 1 + Sequenz (uint32) + Maske (uint32) = 13 Byte, little endian.

Warten auf die Seite (Wait-QteShm): der Client legt sie beim ersten Aufruf von 8D2FF5 an (HUD-Eingabe; ob schon im
Frontend, ist live nicht belegt). Eine OpenExisting-Probe pro Sekunde. Aufgegeben wird
  - 'foreign-page' sofort, wenn unter dem Namen eine fertige Seite (Magic, Version) eines anderen Prozesses liegt
    (der Client hat sie dann nicht angelegt, REASON 4, und bleibt beim statischen Block);
  - 'no-page', wenn das Spiel einen Level geladen hat (Arbeitsspeicher >= LevelMegabytes, Regel wie beim Rueckfall von
    Code 6) und danach LevelSeconds lang keine passende Seite kam, oder nach AttachSeconds insgesamt.
Exitcodes: 0 Ende (Spiel beendet oder -Seconds), 3 'no-page', 4 'foreign-page', 1 sonstiger Fehler. Bei 3/4 (und 1)
startet Start-SessionTools.ps1 einmal qte_mirror_net.ps1 (launcher.log: qte-mirror ... mode=fallback).
Mit -SessionFile schreibt das Skript eigene Zeilen in launcher.log des Sitzungsordners (qte-mirror ... mode=shm ...).
Aufruf (Start-SessionTools.ps1, gleiche Argumente wie qte_mirror_net.ps1, statt -DataAddress der Seitenname):
  pwsh -NoProfile -File qte_mirror_shm.ps1 -Mode Host  -ProcessId <PID> -ShmName Local\TheRunCoop-<GUID> -SessionFile ... -PackageDirectory ...
  pwsh -NoProfile -File qte_mirror_shm.ps1 -Mode Guest -ProcessId <PID> -ShmName Local\TheRunCoop-<GUID> -SessionFile ... -HostAddress 26.1.2.4
Die Funktionen lassen sich per Punkt-Aufruf laden (Tests), dann laeuft der Hauptteil nicht.
#>
param(
    [ValidateSet('Host','Guest')][string]$Mode,
    [int]$ProcessId,
    [string]$ShmName,
    [string[]]$Peers=@(),
    [string]$HostAddress='',
    [int]$Port=25214,
    [int]$Seconds=43200,
    [int]$AttachSeconds=43200,
    [ValidateRange(1,86400)][int]$LevelSeconds=120,
    [ValidateRange(1,65536)][int]$LevelMegabytes=600,
    [string]$SessionFile,
    [string]$PackageDirectory=(Split-Path -Parent $PSScriptRoot)
)
$ErrorActionPreference='Stop'
$script:QteShmMagic=0x53515254      # 'TRQS'
$script:QteShmVersion=1
$script:QteShmLog=$null

function Test-QteShmName([string]$Name){ return $Name -cmatch '^Local\\TheRunCoop[0-9A-Za-z-]{1,47}$' }

# Gast (Review 17.11., unveraendert): nach mehr als 2 s ohne angenommenes Paket wird jede Sequenz wieder akzeptiert.
function Test-QteSeqAccept([long]$Seq,[long]$LastSeq,[double]$SilenceSeconds){
    if($LastSeq -lt 0 -or $SilenceSeconds -gt 2){return $true}
    return $Seq -gt $LastSeq
}

function Get-QteTick{ return [uint32]([Environment]::TickCount64 -band 0xFFFFFFFFL) }

# launcher.log im Sitzungsordner (gleiches Zeilenformat wie Coop-FixSwitch.ps1 Write-CoopFixSwitchLog). Wirft nie.
function Write-QteShmLog([string]$Message){
    if(!$script:QteShmLog){return}
    $line=(Get-Date).ToString('o')+' '+($Message -replace '[\r\n]+',' ')+"`r`n"
    for($i=0;$i -lt 3;$i++){
        try{[IO.File]::AppendAllText($script:QteShmLog,$line,[Text.UTF8Encoding]::new($false));return}catch{Start-Sleep -Milliseconds 20}
    }
}

# Eine Probe: die Seite (Objekt mit Map/View), 'foreign' (fertiger Kopf eines anderen Prozesses) oder $null (noch keine).
function Open-QteShmOnce([string]$Name,[int]$ProcessId){
    $map=$null;$view=$null
    try{
        $map=[IO.MemoryMappedFiles.MemoryMappedFile]::OpenExisting($Name,[IO.MemoryMappedFiles.MemoryMappedFileRights]::ReadWrite)
        $view=$map.CreateViewAccessor(0,0x60,[IO.MemoryMappedFiles.MemoryMappedFileAccess]::ReadWrite)
        $magic=$view.ReadUInt32(0);$version=$view.ReadUInt32(4);$owner=$view.ReadUInt32(8)
        if($magic -eq $script:QteShmMagic -and $version -eq $script:QteShmVersion -and $owner -eq [uint32]$ProcessId){
            $shm=[pscustomobject]@{Name=$Name;Map=$map;View=$view;StaticData=$view.ReadUInt32(12)};$map=$null;$view=$null
            return $shm
        }
        if($magic -eq $script:QteShmMagic -and $version -eq $script:QteShmVersion){return 'foreign'}   # Magic zuletzt geschrieben: Kopf fertig
        return $null
    }catch [IO.FileNotFoundException]{return $null}
    finally{if($view){$view.Dispose()};if($map){$map.Dispose()}}
}

# Wartet auf die Seite des Clients. Ergebnis: Shm (oder $null), Reason ('' / no-page / foreign-page / game-exited),
# Seconds, WorkingSetMB, Error (letzter unerwarteter Fehler der Probe, z. B. fehlende Rechte).
function Wait-QteShm([string]$Name,[int]$ProcessId,$Process=$null,[int]$AttachSeconds=43200,[int]$LevelSeconds=120,
                     [long]$LevelBytes=600MB,[int]$PollMilliseconds=1000){
    if(-not (Test-QteShmName $Name)){throw 'Ungueltiger Name der QTE-Seite.'}
    $clock=[Diagnostics.Stopwatch]::StartNew();$levelAt=-1.0;$workingSet=0L;$lastError=''
    while($true){
        $now=$clock.Elapsed.TotalSeconds
        if($Process){
            try{$Process.Refresh()}catch{}
            if($Process.HasExited){return [pscustomobject]@{Shm=$null;Reason='game-exited';Seconds=$now;WorkingSetMB=[long]($workingSet/1MB);Error=$lastError}}
            try{$workingSet=[long]$Process.WorkingSet64}catch{}
        }
        $probe=$null
        try{$probe=Open-QteShmOnce $Name $ProcessId}catch{$lastError=("$($_.Exception.Message)" -replace '\s+',' ').Trim()}
        if($probe -is [string]){return [pscustomobject]@{Shm=$null;Reason='foreign-page';Seconds=$now;WorkingSetMB=[long]($workingSet/1MB);Error=$lastError}}
        if($probe){return [pscustomobject]@{Shm=$probe;Reason='';Seconds=$now;WorkingSetMB=[long]($workingSet/1MB);Error=$lastError}}
        if($levelAt -lt 0 -and $workingSet -ge $LevelBytes){$levelAt=$now}
        if(($levelAt -ge 0 -and $now-$levelAt -ge $LevelSeconds) -or $now -ge $AttachSeconds){
            return [pscustomobject]@{Shm=$null;Reason='no-page';Seconds=$now;WorkingSetMB=[long]($workingSet/1MB);Error=$lastError}
        }
        Start-Sleep -Milliseconds $PollMilliseconds
    }
}

# Kurzform mit Ausnahme (Tests, Handbetrieb): wartet hoechstens TimeoutSeconds.
function Open-QteShm([string]$Name,[int]$ProcessId,[int]$TimeoutSeconds=60,$Process=$null){
    $r=Wait-QteShm -Name $Name -ProcessId $ProcessId -Process $Process -AttachSeconds ([Math]::Max(0,$TimeoutSeconds)) -LevelSeconds 86400 -LevelBytes ([long]::MaxValue)
    if($r.Shm){return $r.Shm}
    switch($r.Reason){'foreign-page'{throw 'QTE-Seite gehoert nicht zu diesem Client.'}'game-exited'{throw 'Spielclient beendet.'}default{throw 'QTE-Seite nicht vorhanden.'}}
}

function Get-QteShmExitCode([string]$Reason){ switch($Reason){'game-exited'{return 0}'foreign-page'{return 4}default{return 3}} }

function Read-QteSend($Shm){
    $v=$Shm.View.ReadUInt64(0x40)                       # eine 8-Byte-Lesung: Maske und Sequenz passen zusammen
    return @([uint32]($v -band 0xFFFFFFFFL),[uint32]($v -shr 32))
}

function Write-QteRecv($Shm,[uint32]$Mask,[uint32]$Tick){
    $Shm.View.Write(0x48,([uint64]$Tick -shl 32) -bor [uint64]$Mask)   # eine 8-Byte-Schreibung
}

function Close-QteShm($Shm){ if($Shm){$Shm.View.Dispose();$Shm.Map.Dispose()} }

if($MyInvocation.InvocationName -eq '.'){return}

if(!$Mode -or $ProcessId -le 0 -or !$ShmName){throw 'Mode, ProcessId und ShmName angeben.'}
if($SessionFile){$script:QteShmLog=Join-Path ([IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($SessionFile))) 'launcher.log'}
$proc=Get-Process -Id $ProcessId -ErrorAction Stop
if($proc.ProcessName -ne 'Need For Speed The Run'){throw "PID $ProcessId ist nicht der Spielclient."}
if($SessionFile){
 $record=Get-Content -LiteralPath $SessionFile -Raw|ConvertFrom-Json
 $manifest=Get-Content -LiteralPath (Join-Path $PackageDirectory 'package-manifest.json') -Raw|ConvertFrom-Json
 if($proc.StartTime.ToUniversalTime().Ticks -ne [long]$record.Client.StartTicks -or $proc.Path -ine (Join-Path $record.GameDirectory 'Need For Speed The Run.exe') -or (Get-FileHash -LiteralPath $proc.Path).Hash -ine $manifest.client_sha256){throw 'QTE session identity/version mismatch'}
}
$wait=Wait-QteShm -Name $ShmName -ProcessId $ProcessId -Process $proc -AttachSeconds $AttachSeconds -LevelSeconds $LevelSeconds -LevelBytes ([long]$LevelMegabytes*1MB)
if(!$wait.Shm){
    $state=if($wait.Reason -eq 'game-exited'){'ended'}else{'no-page'}
    Write-QteShmLog ('qte-mirror game={0} mode=shm {1} reason={2} after={3:0}s working_set={4}MB{5}' -f $ProcessId,$state,$wait.Reason,$wait.Seconds,$wait.WorkingSetMB,$(if($wait.Error){' error='+$wait.Error}else{''}))
    Write-Output "QTE-Seite nicht verfuegbar: $($wait.Reason)"
    exit (Get-QteShmExitCode $wait.Reason)
}
$shm=$wait.Shm
Write-QteShmLog ('qte-mirror game={0} mode=shm page-open role={1} after={2:0}s working_set={3}MB static=0x{4:X}' -f $ProcessId,$Mode,$wait.Seconds,$wait.WorkingSetMB,$shm.StaticData)
$udp=New-Object Net.Sockets.UdpClient
$end=(Get-Date).AddSeconds($Seconds);$count=0
try{
    if($Mode -eq 'Host'){
        $targets=@($Peers|ForEach-Object{New-Object Net.IPEndPoint([Net.IPAddress]::Parse($_),$Port)})
        $lastSeq=-1;$nextDiscovery=[datetime]::MinValue
        Write-Output "Host-Spiegel (Seite) aktiv: $($Peers -join ', ') Port $Port"
        while((Get-Date) -lt $end -and !$proc.HasExited){
            if($SessionFile -and $Peers.Count -eq 0 -and [datetime]::UtcNow -ge $nextDiscovery){
             $nextDiscovery=[datetime]::UtcNow.AddSeconds(1);$targets=@()
             try{$status=Get-Content -LiteralPath (Join-Path (Split-Path $SessionFile) 'session-status.json') -Raw|ConvertFrom-Json
              foreach($address in @($status.Players|Where-Object Role -eq 'Guest'|Select-Object -ExpandProperty Address -Unique)){
               $ip=$null;if([Net.IPAddress]::TryParse($address,[ref]$ip) -and $ip.AddressFamily -eq [Net.Sockets.AddressFamily]::InterNetwork -and $ip.GetAddressBytes()[0] -lt 224 -and !$ip.Equals([Net.IPAddress]::Any)){$targets+= [Net.IPEndPoint]::new($ip,$Port)}
              }
             }catch{}
            }
            $mask,$seq=Read-QteSend $shm
            if($seq -ne $lastSeq){
                $pkt=[byte[]](0x54,0x52,0x51,0x4D,1)+[BitConverter]::GetBytes([uint32]$seq)+[BitConverter]::GetBytes([uint32]$mask)
                foreach($t in $targets){[void]$udp.Send($pkt,$pkt.Length,$t)};$lastSeq=$seq;$count++
            }
            Start-Sleep -Milliseconds 10
        }
    }else{
        $udp.Close();$udp=New-Object Net.Sockets.UdpClient($Port);$udp.Client.ReceiveTimeout=500
        if(!$HostAddress){throw 'Verified host address required'}
        $hostIp=[Net.IPAddress]::Parse($HostAddress)
        Write-Output "Gast-Spiegel (Seite) aktiv: Port $Port, nur von $hostIp"
        $remote=New-Object Net.IPEndPoint([Net.IPAddress]::Any,0);$lastSeq=-1;$lastAccepted=[datetime]::MinValue
        while((Get-Date) -lt $end -and !$proc.HasExited){
            try{$pkt=$udp.Receive([ref]$remote)}catch [Net.Sockets.SocketException]{continue}
            if($pkt.Length -ne 13 -or $pkt[0] -ne 0x54 -or $pkt[1] -ne 0x52 -or $pkt[2] -ne 0x51 -or $pkt[3] -ne 0x4D -or $pkt[4] -ne 1){continue}
            if(-not $remote.Address.Equals($hostIp)){continue}
            $seq=[BitConverter]::ToUInt32($pkt,5);$mask=[BitConverter]::ToUInt32($pkt,9)
            if(-not (Test-QteSeqAccept $seq $lastSeq ([datetime]::UtcNow-$lastAccepted).TotalSeconds)){continue}
            Write-QteRecv $shm $mask (Get-QteTick)
            $lastSeq=$seq;$lastAccepted=[datetime]::UtcNow;$count++
        }
    }
}finally{
    $udp.Close();Close-QteShm $shm
    Write-QteShmLog ('qte-mirror game={0} mode=shm ended role={1} masks={2}' -f $ProcessId,$Mode,$count)
    Write-Output "Beendet, Masken: $count"
}
