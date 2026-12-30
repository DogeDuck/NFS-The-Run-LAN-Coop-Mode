#requires -Version 7.0
# Koop-Garage, Schreibteil fuer den Server (29.11.2026, SPEICHERZUGRIFFE-SCHRITT1-PS-2026-11-29.md).
# Nur der Host laedt diese Datei (Garage-Fenster.ps1 ohne -RelayOnly); der Gast kompiliert keine Schreibdeklaration.
# Schreibt genau 4 Byte, die Fahrzeug-Kennung [Spieler + [2731FE4] + E0], je Mensch im lokalen NFSTR_Server.exe:
# bei der Wahl und erneut, wenn Retry/Checkpoint sie zurueckgesetzt hat (Halten). Braucht Garage-Core.ps1
# (Open-GarageServer, Assert-GarageServer, Get-GarageServerPlayers, Read-GarageU32).
# Das Server-Handle wird einmal je Serverprozess geoeffnet und gehalten (Get-GarageServerSession), bis der Prozess
# wechselt oder das Fenster schliesst (Close-GarageServerSession). Jede Nutzung prueft Getter und Spieler-Offset
# wie vorher das Oeffnen in jeder Sekunde.
# 29.11.2026 spaet (Code F): unten der Seitenweg ohne Prozess-Handle (MemoryMappedFile); WriteProcessMemory bleibt der Rueckfall.

if(-not ('CoopGarage.ServerWrite' -as [type])){
Add-Type -Namespace CoopGarage -Name ServerWrite -MemberDefinition @'
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool WriteProcessMemory(IntPtr h, IntPtr addr, byte[] buf, int size, out IntPtr written);
'@
}

$script:GarageServerSession=$null

function Get-GarageServerSession([int]$ProcessId){
    $s=$script:GarageServerSession
    if($s -and $s.ProcessId -ne $ProcessId){Close-GarageServerSession;$s=$null}
    if(!$s){
        $script:GarageServerSession=Open-GarageServer $ProcessId 0x0438   # QUERY_INFORMATION|VM_OPERATION|VM_READ|VM_WRITE
        return $script:GarageServerSession
    }
    try{Assert-GarageServer $s}catch{Close-GarageServerSession;throw}   # beim naechsten Aufruf neu oeffnen
    return $s
}

function Close-GarageServerSession{
    if($script:GarageServerSession){Close-GarageServer $script:GarageServerSession;$script:GarageServerSession=$null}
}

function Confirm-GaragePlayer($Server,$Player){
    # Verify ownership immediately before the existing old-key check and four-byte write.
    $mgr=Read-GarageU32 $Server.Handle 0x28A3220
    if(!$mgr -or !$Player.Key -or $Player.Slot -lt 0 -or $Player.Slot -ge 8){return $false}
    $arr=Read-GarageU32 $Server.Handle ($mgr+0xA4)
    if(!$arr){return $false}
    $ptr=[int64](Read-GarageU32 $Server.Handle ($arr+4*$Player.Slot))
    return $ptr -and $ptr -eq $Player.Player -and $Player.Address -eq $ptr+$Server.Offset+0xE0 -and
        (Read-GarageU32 $Server.Handle 0x2731FE4) -eq $Server.Offset -and
        (Read-GarageU32 $Server.Handle ($ptr+0x2E4)) -eq $Player.Slot -and
        (Read-GarageByte $Server.Handle ($ptr+0x260)) -eq 0 -and
        (Read-GarageName $Server.Handle $ptr) -ceq $Player.Name -and
        (Read-GarageU32 $Server.Handle 0x28A3220) -eq $mgr -and
        (Read-GarageU32 $Server.Handle ($mgr+0xA4)) -eq $arr -and
        (Read-GarageU32 $Server.Handle ($arr+4*$Player.Slot)) -eq $ptr
}

function Set-GarageServerPlayerCar($Server,$Player,[uint32]$Key,$Catalog){
    if(!$Catalog.Keys.ContainsKey($Key)){throw 'Kennung steht nicht im Garage-Katalog.'}
    if(!(Confirm-GaragePlayer $Server $Player)){throw 'fremder Slot'}
    $now=Read-GarageU32 $Server.Handle $Player.Address
    if($now -ne $Player.Key){throw 'Spieler-Auto hat sich inzwischen geaendert; bitte neu suchen.'}
    $buf=[BitConverter]::GetBytes($Key);$n=[IntPtr]::Zero
    if(![CoopGarage.ServerWrite]::WriteProcessMemory($Server.Handle,[IntPtr]$Player.Address,$buf,4,[ref]$n) -or $n.ToInt64() -ne 4){throw 'Schreiben fehlgeschlagen.'}
    if((Read-GarageU32 $Server.Handle $Player.Address) -ne $Key){throw 'Kontrolle nach dem Schreiben fehlgeschlagen.'}
    $Player.Key=$Key
    return $now
}

function Sync-GarageServerDesired($Server,[hashtable]$Desired,$Catalog,[hashtable]$Owners){
    $players=@(Get-GarageServerPlayers $Server $Catalog)
    Update-GarageServerRoster $players
    foreach($slot in @($Owners.Keys)){
        $pl=@($players|Where-Object Slot -eq $slot)[0]
        if(!$pl -or $pl.Name -cne $Owners[$slot].Name){Remove-GarageChoice $slot;continue}
        $want=[uint32]$Desired[$slot]
        if(!$pl.Key -or $pl.Key -eq $want){continue}
        [void](Set-GarageServerPlayerCar $Server $pl $want $Catalog)
        $slot
    }
}

# ---------------- 29.11.2026 spaet: Seitenweg fuer Server-Code F (garage_server_shm_adapter, GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md) ----------------
# Mit F an gibt Start-Coop.ps1 dem Host-Server und diesem Fenster denselben Namen (THERUN_COOP_SERVER_GARAGE_SHM). Das Fenster legt die
# Seite an oder oeffnet sie (MemoryMappedFile.CreateOrOpen: kein Prozess-Handle, kein Zugriff auf Spielspeicher), schreibt die Wuensche
# hinein und haelt sie offen. Der Server liest sie bei jedem Spawn im Auto-Getter und meldet je Slot zurueck; das Halten nach
# Retry/Checkpoint macht er selbst. Layout: garage_server_shm_adapter.py. Rueckfall auf WriteProcessMemory (oben), wenn die Seite
# fehlt oder der Server sie nicht oeffnet. Die Pruefung gegen den Garage-Katalog bleibt hier im Fenster.
$script:GarageSrvMagic=[uint32]0x53475254      # 'TRGS'
$script:GarageSrvHold=[uint32]0x444C4F48       # 'HOLD'
$script:GarageSrvWish=0x100;$script:GarageSrvSlot=0x200;$script:GarageSrvSlots=8
# So lange nach "Server laeuft und der eigene Spieler ist im Rennen" darf der Server die Seite oeffnen (er oeffnet sie beim
# ersten Spawn, also bevor das eigene Spiel einen Spieler hat); danach Rueckfall auf WriteProcessMemory.
$script:GarageSrvGraceSeconds=20

# Wie der Server: Praefix 'Local\TheRunCoopServerGarage', dann nur [0-9A-Za-z-], hoechstens 63 Zeichen.
function Test-GarageServerShmName([AllowNull()][AllowEmptyString()][string]$Name){return ([string]$Name) -cmatch '^Local\\TheRunCoopServerGarage[0-9A-Za-z-]{1,35}$'}

# Anlegen oder oeffnen (wer zuerst kommt, legt an). Kopf nur auf einer leeren Seite schreiben: erst Version, dann Magic.
# Rueckgabe immer ein Objekt: Reason '' = offen, sonst bad-name / foreign-page / no-page (dann ohne Map und View).
function Open-GarageServerPage([string]$Name){
    $failed={param($why,$err)[pscustomobject]@{Map=$null;View=$null;Name=$Name;Seq=[uint32]0;Reason=$why;Error=[string]$err}}
    if(!(Test-GarageServerShmName $Name)){return (& $failed 'bad-name' '')}
    $access=[IO.MemoryMappedFiles.MemoryMappedFileAccess]::ReadWrite;$map=$null;$view=$null
    try{
        $map=[IO.MemoryMappedFiles.MemoryMappedFile]::CreateOrOpen($Name,4096,$access)
        $view=$map.CreateViewAccessor(0,4096,$access)
        $magic=$view.ReadUInt32(0);$version=$view.ReadUInt32(4)
        $foreign=if($magic -eq 0){$version -gt 1}else{$magic -ne $script:GarageSrvMagic -or $version -ne 1}
        if($foreign -or $view.ReadUInt32(0x1C) -notin @(0,$PID)){$view.Dispose();$map.Dispose();return (& $failed 'foreign-page' '')}   # nichts geschrieben
        if($magic -eq 0){$view.Write(4,[uint32]1);$view.Write(0,$script:GarageSrvMagic)}
        $view.Write(0x1C,[uint32]$PID)
        return [pscustomobject]@{Map=$map;View=$view;Name=$Name;Seq=[uint32]0;Reason='';Error=''}
    }catch{
        if($view){$view.Dispose()};if($map){$map.Dispose()}
        return (& $failed 'no-page' (("$($_.Exception.Message)" -replace '\s+',' ').Trim()))
    }
}
function Close-GarageServerPage($Page){
    if(!$Page){return}
    if($Page.View){if($Page.View.ReadUInt32(0x1C) -eq $PID){$Page.View.Write(0x1C,[uint32]0)};$Page.View.Dispose();$Page.View=$null}
    if($Page.Map){$Page.Map.Dispose();$Page.Map=$null}
}

# Kopf der Seite. Attached: der Server mit dieser PID hat die Seite geoeffnet (PID auf der Seite, OPENS > 0, Prozess laeuft).
# Kein Handle: Get-Process liest nur den Prozessnamen. Schreibt den eigenen Herzschlag (+20).
function Get-GarageServerPageState($Page,[int]$ServerPid=0){
    $v=$Page.View;$pagePid=[int]$v.ReadUInt32(8);$opens=$v.ReadUInt32(0x18)
    $alive=$false
    if($pagePid -and $opens -and $v.ReadUInt32(0) -eq $script:GarageSrvMagic){
        $p=Get-Process -Id $pagePid -ErrorAction SilentlyContinue
        $alive=[bool]($p -and $p.ProcessName -eq 'NFSTR_Server')
    }
    $v.Write(0x20,[uint32]([Environment]::TickCount -band 0x7FFFFFFF))
    return [pscustomobject]@{ServerPid=$pagePid;Alive=$alive;Attached=($alive -and (!$ServerPid -or $pagePid -eq $ServerPid));
        Heartbeat=$v.ReadUInt32(0x10);ServerTick=$v.ReadUInt32(0x14);Opens=$opens}
}

# Ersatz fuer Get-GarageServerPlayers: Stand beim letzten Getter- bzw. Spawn-Aufruf des Servers, nur vorhandene Menschen.
function Get-GarageServerSlots($Page,$Catalog){
    $v=$Page.View;$out=@()
    for($i=0;$i -lt $script:GarageSrvSlots;$i++){
        $at=$script:GarageSrvSlot+0x20*$i
        if($v.ReadUInt32($at) -ne 1 -or $v.ReadUInt32($at+4) -ne 1){continue}
        $wish=$script:GarageSrvWish+0x10*$i
        $k=$v.ReadUInt32($at+0x14);if(!$k){$k=$v.ReadUInt32($at+0x0C)};if(!$k){$k=$v.ReadUInt32($at+8)}
        $name=if($Catalog -and $Catalog.Keys.ContainsKey([uint32]$k)){$Catalog.Keys[[uint32]$k].DatabaseEntry}else{'0x{0:X8}' -f $k}
        $out+=[pscustomobject]@{Slot=$i;Key=[uint32]$k;Current=$name;Field=$v.ReadUInt32($at+8);Effective=$v.ReadUInt32($at+0x0C)
            Spawned=$v.ReadUInt32($at+0x14);Spawns=$v.ReadUInt32($at+0x18);Held=($v.ReadUInt32($wish) -eq $script:GarageSrvHold)}
    }
    return $out
}

# Ersatz fuer Set-GarageServerPlayerCar + Sync-GarageServerDesired: einmal schreiben, das Halten macht der Server.
# Reihenfolge wie im Adapter erwartet: FLAG=0, KEY, CHECK=~KEY, SEQ, dann FLAG='HOLD' (ausgerichtete 4-Byte-Schreibzugriffe).
function Set-GarageServerWish($Page,[int]$Slot,[uint32]$Key,$Catalog){
    if($Slot -lt 0 -or $Slot -ge $script:GarageSrvSlots){throw ('Spieler {0} ist gerade nicht im Rennen.' -f $Slot)}
    if($Key -eq 0 -or $Key -eq [uint32]::MaxValue -or !$Catalog.Keys.ContainsKey($Key)){throw 'Kennung steht nicht im Garage-Katalog.'}   # wie bisher: nur Katalogautos
    $v=$Page.View;$at=$script:GarageSrvWish+0x10*$Slot
    $Page.Seq=[uint32](([long]$Page.Seq+1) -band 0xFFFFFFFFL)
    $v.Write($at,[uint32]0)
    $v.Write($at+4,$Key)
    $v.Write($at+8,[uint32]([long]$Key -bxor [long][uint32]::MaxValue))
    $v.Write($at+12,$Page.Seq)
    $v.Write($at,$script:GarageSrvHold)
}
function Test-GarageOwnedWish($Page,[int]$ServerPid,[int]$Slot,$Sequence,[uint32]$Key){
    if(!$Page.View -or !$ServerPid -or $Page.View.ReadUInt32(8) -ne $ServerPid -or $null -eq $Sequence -or $Slot -lt 0 -or $Slot -ge $script:GarageSrvSlots){return $false}
    $v=$Page.View;$at=$script:GarageSrvWish+0x10*$Slot
    return $v.ReadUInt32(0) -eq $script:GarageSrvMagic -and $v.ReadUInt32(4) -eq 1 -and $v.ReadUInt32(0x1C) -eq $PID -and
        $v.ReadUInt32($at) -eq $script:GarageSrvHold -and $v.ReadUInt32($at+4) -eq $Key -and
        $v.ReadUInt32($at+8) -eq ([uint32]::MaxValue-$Key) -and $v.ReadUInt32($at+12) -eq $Sequence
}

function Set-GarageOwnedWish($Shm,[int]$ServerPid,[int]$Slot,[uint32]$Key,$Catalog,$Old,$Previous){
    $page=$Shm.Page;$view=$page.View
    if($Shm.Mode -ne 'shm' -or !$view -or !$ServerPid -or $view.ReadUInt32(8) -ne $ServerPid -or
       $view.ReadUInt32(0x18) -eq 0 -or $view.ReadUInt32(0x1C) -ne $PID -or
       $view.ReadUInt32(0) -ne $script:GarageSrvMagic -or $view.ReadUInt32(4) -ne 1 -or
       $Slot -lt 0 -or $Slot -ge $script:GarageSrvSlots){throw 'fremder Slot'}
    $at=$script:GarageSrvSlot+0x20*$Slot
    if($view.ReadUInt32($at) -ne 1 -or $view.ReadUInt32($at+4) -ne 1){
        throw ('Spieler {0} ist gerade nicht im Rennen.' -f $Slot)
    }
    if($view.ReadUInt32($script:GarageSrvWish+0x10*$Slot) -and
       !(Test-GarageOwnedWish $page $Old.Server $Slot $Old.PageSeq $Previous)){throw 'fremder Slot'}
    Set-GarageServerWish $page $Slot $Key $Catalog
    return $page.Seq
}

function Clear-GarageServerWish($Page,[int]$Slot){
    if(!$Page -or !$Page.View -or $Slot -lt 0 -or $Slot -ge $script:GarageSrvSlots){return}
    $Page.View.Write($script:GarageSrvWish+0x10*$Slot,[uint32]0)
}

# launcher.log im Sitzungsordner (gleiches Zeilenformat wie Coop-FixSwitch.ps1). Wirft nie; drei Versuche, weil Launcher,
# Sitzungs-Werkzeuge und dieses Fenster dieselbe Datei beschreiben.
function Write-GarageServerLog([AllowNull()][AllowEmptyString()][string]$SessionDirectory,[string]$Message){
    if(!$SessionDirectory){return}
    $line=(Get-Date).ToString('o')+' '+($Message -replace '[\r\n]+',' ')+"`r`n"
    for($try=0;$try -lt 3;$try++){
        try{[IO.File]::AppendAllText((Join-Path $SessionDirectory 'launcher.log'),$line,(New-Object Text.UTF8Encoding($false)));return}
        catch{Start-Sleep -Milliseconds 50}
    }
}

# Zustand des Seitenwegs im Fenster. Mode: off (kein Name: WriteProcessMemory wie bisher), pending (Seite offen, der Server hat sie
# noch nicht geoeffnet), shm (Server angedockt: nur die Seite), fallback (WriteProcessMemory; die Seite bleibt offen und
# bekommt weiter jeden Wunsch, damit beide Wege dasselbe Auto halten).
function New-GarageServerShmState([AllowNull()][AllowEmptyString()][string]$Name,[AllowNull()][AllowEmptyString()][string]$SessionDirectory){
    $s=[pscustomobject]@{Name=[string]$Name;Session=[string]$SessionDirectory;Page=$null;Mode='off';Reason='no-name';ServerPid=0;Since=$null
        Clock=[Diagnostics.Stopwatch]::StartNew();Attached=0;Fallbacks=0}
    if(!$Name){return $s}
    $page=Open-GarageServerPage $Name
    if($page.Reason){
        $s.Mode='fallback';$s.Reason=$page.Reason;$s.Fallbacks++
        Write-GarageServerLog $s.Session ('garage-server window={0} mode=fallback reason={1} page={2} script=Garage-ServerWrite.ps1{3}' -f $PID,$page.Reason,$Name,$(if($page.Error){' error='+$page.Error}else{''}))
        return $s
    }
    $s.Page=$page;$s.Mode='pending';$s.Reason=''
    Write-GarageServerLog $s.Session ('garage-server window={0} mode=shm page-open page={1} (wartet auf den Server/waiting for the server, Frist/grace {2}s ab Rennen/from race, Rueckfall/fallback Garage-ServerWrite.ps1)' -f $PID,$Name,$script:GarageSrvGraceSeconds)
    return $s
}
function Close-GarageServerShmState($Shm){if($Shm -and $Shm.Page){Close-GarageServerPage $Shm.Page}}
# $true = WriteProcessMemory benutzen (kein Seitenweg oder Rueckfall).
function Test-GarageServerWpm($Shm){return (!$Shm -or $Shm.Mode -eq 'off' -or $Shm.Mode -eq 'fallback')}

# Ein Takt (Fenster, jede Sekunde). $ServerPid = lokaler Server (0 = keiner), $OwnSlot = eigener Spieler ($null = nicht im Rennen).
# Neuer Server (andere PID, auch nach shm): wieder pending mit neuer Frist. Angedockt -> shm. Nicht angedockt $GraceSeconds nach
# dem ersten Takt mit Server und eigenem Spieler -> fallback (reason not-opened). Dockt der Server spaeter doch an, gilt wieder
# shm (das gehaltene Server-Handle wird geschlossen). Ohne Seite (no-page, foreign-page, bad-name) bleibt es beim Rueckfall.
function Step-GarageServerShm($Shm,[int]$ServerPid,[AllowNull()]$OwnSlot,[double]$GraceSeconds=$script:GarageSrvGraceSeconds){
    if(!$Shm -or !$Shm.Page){return}
    if($ServerPid -ne $Shm.ServerPid){
        $Shm.ServerPid=$ServerPid;$Shm.Since=$null;$Shm.Attached=0
        if($Shm.Mode -eq 'shm' -or ($Shm.Mode -eq 'fallback' -and $Shm.Reason -eq 'not-opened')){$Shm.Mode='pending';$Shm.Reason=''}   # neuer Server, neue Chance
    }
    if(!$ServerPid){return}
    $page=Get-GarageServerPageState $Shm.Page $ServerPid
    $now=$Shm.Clock.Elapsed.TotalSeconds
    if($page.Attached){
        if($Shm.Attached -ne $page.Opens -or $Shm.Mode -ne 'shm'){
            $after=if($null -ne $Shm.Since){$now-$Shm.Since}else{0}
            $was=$Shm.Mode;$Shm.Mode='shm';$Shm.Reason='';$Shm.Attached=$page.Opens
            if($was -eq 'fallback'){Close-GarageServerSession}   # nur noch die Seite
            Write-GarageServerLog $Shm.Session ('garage-server server={0} mode=shm attached opens={1} heartbeat={2} after={3:0}s page={4}{5}' -f $ServerPid,$page.Opens,$page.Heartbeat,$after,$Shm.Name,$(if($was -eq 'fallback'){' (nach Rueckfall/after fallback)'}else{''}))
        }
        return
    }
    if($null -eq $OwnSlot){return}                                  # noch kein Rennen: der Server hatte keinen Grund zu oeffnen
    if($null -eq $Shm.Since){$Shm.Since=$now}
    if($Shm.Mode -eq 'pending' -and $now-$Shm.Since -ge $GraceSeconds){
        $Shm.Mode='fallback';$Shm.Reason='not-opened';$Shm.Fallbacks++
        Write-GarageServerLog $Shm.Session ('garage-server server={0} mode=fallback reason=not-opened after={1:0}s opens={2} page_pid={3} page={4} script=Garage-ServerWrite.ps1' -f $ServerPid,($now-$Shm.Since),$page.Opens,$page.ServerPid,$Shm.Name)
    }
}

# Anzeige "aktuell" aus der Seite ('' = der Server hat fuer diesen Slot noch nichts gemeldet).
function Get-GarageServerShmCurrent($Shm,[AllowNull()]$Slot,$Catalog){
    if(!$Shm -or !$Shm.Page -or $null -eq $Slot){return ''}
    $row=@(Get-GarageServerSlots $Shm.Page $Catalog|Where-Object Slot -eq ([int]$Slot))[0]
    if($row -and $row.Key){return [string]$row.Current}
    return ''
}
