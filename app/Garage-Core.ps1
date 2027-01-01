#requires -Version 7.0
# Koop-Garage: Katalog, Vorschaubilder, Relay (TCP 25211) und NUR LESENDER Zugriff auf das eigene Spiel
# (Spieler-Nummer) und den lokalen Server (aktuelles Auto je Spieler).
# Seit 29.11.2026 (SPEICHERZUGRIFFE-SCHRITT1-PS-2026-11-29.md): das Schreiben in den Server steht in
# Garage-ServerWrite.ps1 (nur Host, ohne -RelayOnly), der Foto-Download in Garage-PhotoDownload.ps1. Der tote
# Schreibpfad in den LAN-Helper (ASI, ohne Aufrufer im Paket) ist entfernt.
# Keine Spielstand-, INI- oder EXE-Aenderung.

$script:GarageProcessName = 'Need For Speed The Run'

if(-not ('CoopGarage.Native' -as [type])){
Add-Type -Namespace CoopGarage -Name Native -MemberDefinition @'
[DllImport("kernel32.dll", SetLastError=true)] public static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool CloseHandle(IntPtr h);
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool IsWow64Process(IntPtr h, out bool wow);
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool ReadProcessMemory(IntPtr h, IntPtr addr, byte[] buf, int size, out IntPtr read);
'@
}

function Get-GarageCatalog([string]$Path=(Join-Path $PSScriptRoot 'Garage-Cars.json')){
    if((Get-Item -LiteralPath $Path -Force).Length -gt 2MB){throw 'Garage-Katalog ist zu gross.'}
    $cars=Get-Content -LiteralPath $Path -Raw -Encoding utf8 | ConvertFrom-Json -ErrorAction Stop
    $keys=@{}
    foreach($car in $cars){
        if($car.Id -notmatch '^[A-Za-z0-9_-]{1,24}$' -or !$car.Name){throw 'Ungueltiger Garage-Eintrag.'}
        foreach($pack in $car.Packs){foreach($v in $pack.Variants){
            $k=[uint32]$v.VehicleKey
            if($k -eq 0 -or $keys.ContainsKey($k)){throw 'Ungueltige oder doppelte Fahrzeug-Kennung.'}
            if($v.DatabaseEntry -notmatch '^[a-z0-9_]{3,64}$'){throw 'Ungueltiger Datenbankname.'}
            $keys[$k]=$v
        }}
    }
    return [pscustomobject]@{Cars=@($cars);Keys=$keys}
}

function Get-GarageGameProcesses{
    @(Get-Process -Name $script:GarageProcessName -ErrorAction SilentlyContinue | Sort-Object StartTime)
}

function Get-GarageDataDirectory{
    if(!$env:LOCALAPPDATA){throw 'LOCALAPPDATA fehlt.'}
    $d=Join-Path $env:LOCALAPPDATA 'TheRunStoryCoop'
    if(!(Test-Path -LiteralPath $d)){[void](New-Item -ItemType Directory -Path $d)}
    return $d
}

function Get-GaragePreviewPath([string]$Entry,[string]$CarId){
    $dir=Join-Path (Get-GarageDataDirectory) 'previews'
    foreach($name in @($Entry,$CarId)){
        foreach($ext in '.png','.jpg','.jpeg','.bmp'){
            $p=Join-Path $dir ($name+$ext)
            if(Test-Path -LiteralPath $p){return $p}
        }
    }
    return $null
}

function Save-GaragePreview([string]$Source,[string]$Name){
    if($Name -notmatch '^[A-Za-z0-9_-]{1,64}$'){throw 'Ungueltiger Bildname.'}
    $ext=[IO.Path]::GetExtension($Source).ToLowerInvariant()
    if($ext -notin '.png','.jpg','.jpeg','.bmp'){throw 'Nur PNG, JPG oder BMP.'}
    if((Get-Item -LiteralPath $Source).Length -gt 20MB){throw 'Bild ist zu gross.'}
    $dir=Join-Path (Get-GarageDataDirectory) 'previews'
    if(!(Test-Path -LiteralPath $dir)){[void](New-Item -ItemType Directory -Path $dir)}
    Get-ChildItem -LiteralPath $dir -Filter ($Name+'.*') | Remove-Item
    $target=Join-Path $dir ($Name+$ext)
    Copy-Item -LiteralPath $Source -Destination $target
    return $target
}

function Read-GarageLastSelection{
    $p=Join-Path (Get-GarageDataDirectory) 'garage-selection.json'
    if(!(Test-Path -LiteralPath $p) -or (Get-Item -LiteralPath $p).Length -gt 4096){return $null}
    try{return Get-Content -LiteralPath $p -Raw -Encoding utf8 | ConvertFrom-Json}catch{return $null}
}

function Save-GarageLastSelection([string]$CarId,[string]$Pack,[int]$N){
    $p=Join-Path (Get-GarageDataDirectory) 'garage-selection.json'
    $tmp=$p+'.tmp'
    [IO.File]::WriteAllText($tmp,(@{Schema=1;CarId=$CarId;Pack=$Pack;N=$N}|ConvertTo-Json),[Text.UTF8Encoding]::new($false))
    Move-Item -LiteralPath $tmp -Destination $p -Force
}


# ---------------- Server-Modus (Story-Auto pro Spieler), lesender Teil ----------------
# Der Server holt das Spielerauto in 13EAF90: ohne Debug-Liste gilt [Spieler + [2731FE4] + E0].
# Aufrufer 13CDBB0/13D6320 (Fahrzeug-Spawn). Pro Spieler, bleibt bis die Story ein neues setzt.
# Nur auf dem PC, auf dem NFSTR_Server.exe laeuft (Host). Die 4 Byte schreibt nur Garage-ServerWrite.ps1.
$script:GarageServerBuilds=@('C2D85FF73808702F4B5F787A04B5E2DEFF3C534708721FFEB3FBBE0AC99C6B70')
$script:GarageServerGetter='a130638e028b50042b10740c8b0050e84c199cff83c404c38b81e0000000c3'
$script:GarageServerShaCache=@{}

function Read-GarageU32($Handle,[int64]$Address){
    $b=New-Object byte[] 4;$n=[IntPtr]::Zero
    if(![CoopGarage.Native]::ReadProcessMemory($Handle,[IntPtr]$Address,$b,4,[ref]$n) -or $n.ToInt64() -ne 4){throw ('Speicher nicht lesbar bei 0x{0:X8}.' -f $Address)}
    return [BitConverter]::ToUInt32($b,0)
}

function Get-GarageServerProcesses{@(Get-Process -Name 'NFSTR_Server' -ErrorAction SilentlyContinue)}

function Open-GarageServer([int]$ProcessId,[uint32]$Access=0x0410){
    # 0x0410 = QUERY_INFORMATION|VM_READ. Mit Schreibrecht oeffnet nur Garage-ServerWrite.ps1 (Host), einmal je Serverprozess.
    $p=Get-Process -Id $ProcessId -ErrorAction Stop
    if($p.ProcessName -ne 'NFSTR_Server'){throw 'Das ist kein The-Run-Server.'}
    $path=$p.MainModule.FileName
    if(!$script:GarageServerShaCache.ContainsKey($path)){$script:GarageServerShaCache[$path]=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash}
    if($script:GarageServerShaCache[$path] -notin $script:GarageServerBuilds){throw 'Unbekannte Server-Version; Server-Modus nicht freigegeben.'}
    $h=[CoopGarage.Native]::OpenProcess($Access,$false,$ProcessId)
    if($h -eq [IntPtr]::Zero){throw 'Kein Zugriff auf den Server.'}
    try{
        $wow=$false
        if(![CoopGarage.Native]::IsWow64Process($h,[ref]$wow) -or !$wow){throw 'Unerwarteter Serverprozess (nicht 32-Bit).'}
        $server=[pscustomobject]@{Handle=$h;ProcessId=$ProcessId;Offset=[int64]0}
        Assert-GarageServer $server
        return $server
    }catch{[void][CoopGarage.Native]::CloseHandle($h);throw}
}

function Assert-GarageServer($Server){
    # Beim Oeffnen und vor jeder Nutzung eines gehaltenen Handles: Getter unveraendert, Spieler-Offset plausibel.
    $code=New-Object byte[] 31;$n=[IntPtr]::Zero
    if(![CoopGarage.Native]::ReadProcessMemory($Server.Handle,[IntPtr]0x13EAF90,$code,31,[ref]$n)){throw 'Server-Code nicht lesbar.'}
    $hex=-join ($code|ForEach-Object{$_.ToString('x2')})
    if($hex -ne $script:GarageServerGetter){throw 'Server-Autovorgabe ist umgeleitet (ForceServerPlayersCarHash aktiv?). Bitte im Helper auf 0 setzen.'}
    $off=Read-GarageU32 $Server.Handle 0x2731FE4
    if($off -lt 4 -or $off -gt 0x10000){throw 'Unerwarteter Spieler-Offset.'}
    $Server.Offset=[int64]$off
}

function Close-GarageServer($Server){
    if($Server -and $Server.Handle -ne [IntPtr]::Zero){[void][CoopGarage.Native]::CloseHandle($Server.Handle);$Server.Handle=[IntPtr]::Zero}
}

# The LAN name is a NUL-terminated ASCII string behind player+10.
# Read through the first terminator only. Do not repair or truncate names.
function Read-GarageByte($Handle,[int64]$Address){
    $b=New-Object byte[] 1;$n=[IntPtr]::Zero
    if(![CoopGarage.Native]::ReadProcessMemory($Handle,[IntPtr]$Address,$b,1,[ref]$n) -or $n.ToInt64() -ne 1){
        throw ('Speicher nicht lesbar bei 0x{0:X8}.' -f $Address)
    }
    return $b[0]
}

function Test-GarageLanName($Name){
    return $Name -is [string] -and $Name -cmatch '\A[A-Za-z0-9_-]{1,16}\z' -and $Name -inotmatch '^DICE-'
}

function Read-GarageName($Handle,[int64]$Player){
    $ptr=[int64](Read-GarageU32 $Handle ($Player+0x10))
    if(!$ptr){return $null}
    $name=''
    for($i=0;$i -le 16;$i++){
        $b=Read-GarageByte $Handle ($ptr+$i)
        if(!$b){
            if((Test-GarageLanName $name) -and (Read-GarageU32 $Handle ($Player+0x10)) -eq $ptr){return $name}
            return $null
        }
        if($b -gt 127){return $null}
        $name+=[char]$b
    }
    return $null
}

function Get-GarageRoster($Handle,[int64]$Table,[int]$IdOffset,[int]$Capacity=8){
    $rows=@{};$seen=@{}
    for($i=0;$i -lt [Math]::Min(8,$Capacity);$i++){
        $p=[int64](Read-GarageU32 $Handle ($Table+4*$i))
        if(!$p){continue}
        if($IdOffset -eq 0x334 -and (Read-GarageU32 $Handle $p) -ne 0x254F020){continue}
        if((Read-GarageByte $Handle ($p+0x260)) -ne 0){continue}
        $name=Read-GarageName $Handle $p
        if(!$name){continue}
        if($seen.ContainsKey($name)){$rows.Remove($seen[$name]);continue}
        $seen[$name]=$i
        if((Read-GarageU32 $Handle ($p+$IdOffset)) -ne $i -or (Read-GarageU32 $Handle ($Table+4*$i)) -ne $p){continue}
        $rows[$i]=[pscustomobject]@{Slot=$i;Player=$p;Name=$name}
    }
    return $rows
}

function Get-GarageServerPlayers($Server,$Catalog){
    $mgr=Read-GarageU32 $Server.Handle 0x28A3220
    if(!$mgr){return @()}
    $arr=Read-GarageU32 $Server.Handle ($mgr+0xA4)
    if(!$arr){return @()}
    $rows=Get-GarageRoster $Server.Handle $arr 0x2E4
    foreach($row in $rows.Values){
        $addr=$row.Player+$Server.Offset+0xE0
        $k=Read-GarageU32 $Server.Handle $addr
        $name=if($Catalog.Keys.ContainsKey([uint32]$k)){$Catalog.Keys[[uint32]$k].DatabaseEntry}else{'0x{0:X8}' -f $k}
        [pscustomobject]@{Slot=$row.Slot;Player=$row.Player;Name=$row.Name;Address=$addr;Key=[uint32]$k;Current=$name}
    }
}

# The local player must also be the same object in the client's indexed table.
function Get-GarageClientIdentity([int]$ProcessId){
    $p=Get-Process -Id $ProcessId -ErrorAction Stop
    if($p.ProcessName -ne $script:GarageProcessName){throw 'Das ist kein The-Run-Prozess.'}
    $h=[CoopGarage.Native]::OpenProcess(0x0410,$false,$ProcessId)
    if($h -eq [IntPtr]::Zero){throw 'Kein Zugriff auf das Spiel.'}
    try{return Read-GarageClientIdentity $h}catch{return $null}finally{[void][CoopGarage.Native]::CloseHandle($h)}
}

function Read-GarageClientIdentity($Handle){
    $mgr=Read-GarageU32 $Handle 0x2888F78
    if(!$mgr){return $null}
    $capacity=Read-GarageU32 $Handle ($mgr+8)
    if(!$capacity -or $capacity -gt 64){return $null}
    $pl=Read-GarageU32 $Handle ($mgr+0xBC)
    $table=Read-GarageU32 $Handle ($mgr+0xC0)
    if(!$pl -or !$table){return $null}
    $id=Read-GarageU32 $Handle ($pl+0x334)
    if($id -ge 8 -or $id -ge $capacity){return $null}
    $rows=Get-GarageRoster $Handle $table 0x334 $capacity
    if($rows[[int]$id].Player -ne $pl -or (Read-GarageU32 $Handle 0x2888F78) -ne $mgr -or
       (Read-GarageU32 $Handle ($mgr+0xBC)) -ne $pl -or (Read-GarageU32 $Handle ($mgr+0xC0)) -ne $table){return $null}
    return [pscustomobject]@{Slot=[int]$id;Rows=$rows}
}

$script:GarageRelayPort=25211

function Get-GarageClientServerIp([int]$ProcessId){
    $cmd=(Get-CimInstance Win32_Process -Filter "ProcessId=$ProcessId").CommandLine
    if($cmd -match '-Client\.ServerIp\s+(\d{1,3}(?:\.\d{1,3}){3})'){return $Matches[1]}
    return $null
}

function Send-GarageRelayRequest([string]$HostIp,[int]$Slot,[uint32]$Key,[string]$Name,[string]$Session,[int]$Port=25211){
    $tcp=New-Object Net.Sockets.TcpClient
    try{
        $task=$tcp.ConnectAsync($HostIp,$Port)
        if(!$task.Wait(2000) -or !$tcp.Connected){throw 'Host-Garage nicht erreichbar (Fenster beim Host offen? Firewall TCP 25211?).'}
        $tcp.ReceiveTimeout=3000
        $s=$tcp.GetStream();$w=New-Object IO.StreamWriter($s);$r=New-Object IO.StreamReader($s)
        $w.WriteLine((@{v=2;slot=$Slot;key=$Key;name=$Name;session=$Session}|ConvertTo-Json -Compress));$w.Flush()
        $answer=$r.ReadLine()
        if($answer -ne 'OK'){throw ('Host lehnt ab: '+$answer)}
    }finally{$tcp.Dispose()}
}

function Start-GarageRelayListener([int]$Port=25211){
    $l=New-Object Net.Sockets.TcpListener([Net.IPAddress]::Any,$Port)
    $l.Start()
    return $l
}

function Invoke-GarageRelayLine([string]$Line,[int]$OwnSlot,[string]$Address,[scriptblock]$Apply){
    if(!$Line -or $Line.Length -gt 200){return 'ungueltig'}
    try{$req=ConvertFrom-Json -InputObject $Line -AsHashtable -Depth 3 -ErrorAction Stop}catch{return 'ungueltig'}
    if($req -isnot [System.Collections.IDictionary]){return 'ungueltig'}
    if(($req.v -isnot [long] -and $req.v -isnot [int]) -or $req.v -ne 2){return 'Garage-Version passt nicht.'}
    foreach($n in @($req.slot,$req.key)){if($n -isnot [long] -and $n -isnot [int]){return 'ungueltig'}}
    if($req.Count -ne 5 -or $req.key -lt 0 -or $req.key -ge [uint32]::MaxValue -or
       !(Test-GarageLanName $req.name) -or $req.session -isnot [string] -or
       $req.session -cnotmatch '\A[a-f0-9]{32}\z'){return 'ungueltig'}
    if(!$Address -or $OwnSlot -lt 0 -or $OwnSlot -ge 8 -or $req.slot -eq $OwnSlot -or $req.slot -lt 0 -or $req.slot -ge 8){
        return 'fremder Slot'
    }
    return (& $Apply ([int]$req.slot) ([uint32]$req.key) $req $Address)
}

function Receive-GarageRelayRequests($Listener,[int]$OwnSlot,[scriptblock]$Apply){
    # One request per connection. Never take the source address from the request.
    for($pending=0;$pending -lt 3 -and $Listener.Pending();$pending++){
        $relayClient=$Listener.AcceptTcpClient()
        try{
            $relayClient.ReceiveTimeout=2000
            $s=$relayClient.GetStream();$r=New-Object IO.StreamReader($s);$w=New-Object IO.StreamWriter($s)
            $msg=Invoke-GarageRelayLine $r.ReadLine() $OwnSlot $relayClient.Client.RemoteEndPoint.Address.ToString() $Apply
            $w.WriteLine($msg);$w.Flush()
        }catch{}finally{$relayClient.Dispose()}
    }
    return $pending
}

# ---------------- Vorschaubilder aus dem NFS-Wiki (vom Nutzer selbst gespeichert) ----------------
function Get-GarageWikiPage($Car){
    $p=Join-Path $PSScriptRoot 'Garage-Wiki.json'
    if(Test-Path -LiteralPath $p){
        $w=Get-Content -LiteralPath $p -Raw -Encoding utf8|ConvertFrom-Json
        $u=$w.Pages.($Car.Id)
        if($u -match '^https://nfs\.fandom\.com/wiki/'){return $u}
    }
    return 'https://nfs.fandom.com/wiki/Special:Search?query='+[Uri]::EscapeDataString($Car.Name+' The Run')
}

function Save-GarageWikiPreview([string]$Source,$Car){
    # Bild gilt fuer das ganze Auto (alle Varianten ohne eigenes Bild) und bekommt einen Credit.
    $target=Save-GaragePreview $Source $Car.Id
    $credit=Join-Path (Split-Path $target) ($Car.Id+'.credit.txt')
    [IO.File]::WriteAllText($credit,('Bild: Need for Speed Wiki (Fandom) – '+(Get-GarageWikiPage $Car)),[Text.UTF8Encoding]::new($false))
    return $target
}

function Get-GaragePreviewCredit([string]$Path){
    if(!$Path){return ''}
    $name=[IO.Path]::GetFileNameWithoutExtension($Path)
    $c=Join-Path (Split-Path $Path) ($name+'.credit.txt')
    if(Test-Path -LiteralPath $c){return (Get-Content -LiteralPath $c -Raw -Encoding utf8).Trim()}
    return ''
}

# Automatische Fotos (Wikimedia Commons): seit 29.11.2026 in Garage-PhotoDownload.ps1, getrennt von den Speicherzugriffen.
