#requires -Version 7.0
# B2 Partner-Anzeige (Claude 17.11.2026): liest NUR den Speicher des eigenen Spiels (VM_READ), schreibt nichts.
# Spielertabelle [2888F78]: +BC lokaler Spieler, +8 Anzahl, +C0 Tabelle. Spieler +318 -> Entity (VT 254D220)
# -> +E4 Fahrzeug (VT 2400150) -> Pose +1070: Zeilen rechts / oben / vorne / Position (je 4 float).
# Dieselben Stellen nutzt die Taste "Zum Partner" (partner_key_adapter.py); test_partner_window prueft das.

$script:PartnerLayout=[ordered]@{Players=0x2888F78;Local=0xBC;Count=0x8;Table=0xC0;Entity=0x318;EntityVt=0x254D220
    Vehicle=0xE4;VehicleVt=0x2400150;Pose=0x1070;MaxPlayers=8}
$script:PartnerProcessName='Need For Speed The Run'

if(-not ('CoopPartner.Native' -as [type])){
Add-Type -Namespace CoopPartner -Name Native -MemberDefinition @'
[DllImport("kernel32.dll", SetLastError=true)] public static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool CloseHandle(IntPtr h);
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool IsWow64Process(IntPtr h, out bool wow);
[DllImport("kernel32.dll", SetLastError=true)] public static extern bool ReadProcessMemory(IntPtr h, IntPtr addr, byte[] buf, int size, out IntPtr read);
[DllImport("user32.dll")] public static extern int GetWindowLong(IntPtr h, int index);
[DllImport("user32.dll")] public static extern int SetWindowLong(IntPtr h, int index, int value);
'@
}

function Read-PartnerBytes([scriptblock]$Reader,[long]$Address,[int]$Size){
    if($Address -le 0 -or $Address + $Size -gt 0x100000000){return $null}     # 32-bit game: nothing above 4 GB
    $b=& $Reader $Address $Size                      # reader returns ,byte[] (one object) or nothing
    if($b -isnot [byte[]] -or $b.Length -ne $Size){return $null}
    return ,$b
}

function Read-PartnerU32([scriptblock]$Reader,[long]$Address){
    $b=Read-PartnerBytes $Reader $Address 4
    if($null -eq $b){return $null}
    return [long][BitConverter]::ToUInt32($b,0)
}

function Get-PartnerUnit([double[]]$V){
    $n=[Math]::Sqrt($V[0]*$V[0]+$V[1]*$V[1]+$V[2]*$V[2])
    if($n -lt 1e-6){return $null}
    return [double[]]@(($V[0]/$n),($V[1]/$n),($V[2]/$n))      # parentheses: ',' binds tighter than '/'
}

function Read-PartnerPose([scriptblock]$Reader,[long]$Player){
    $L=$script:PartnerLayout
    $entity=Read-PartnerU32 $Reader ($Player+$L.Entity)
    if(!$entity -or (Read-PartnerU32 $Reader $entity) -ne $L.EntityVt){return $null}
    $vehicle=Read-PartnerU32 $Reader ($entity+$L.Vehicle)
    if(!$vehicle -or (Read-PartnerU32 $Reader $vehicle) -ne $L.VehicleVt){return $null}
    $b=Read-PartnerBytes $Reader ($vehicle+$L.Pose) 64
    if($null -eq $b){return $null}
    $f=[double[]]::new(16)
    for($i=0;$i -lt 16;$i++){
        $f[$i]=[BitConverter]::ToSingle($b,4*$i)
        if([double]::IsNaN($f[$i]) -or [double]::IsInfinity($f[$i])){return $null}
    }
    $right=Get-PartnerUnit @($f[0],$f[1],$f[2]);$up=Get-PartnerUnit @($f[4],$f[5],$f[6]);$forward=Get-PartnerUnit @($f[8],$f[9],$f[10])
    if(!$right -or !$up -or !$forward){return $null}
    return [pscustomobject]@{Right=$right;Up=$up;Forward=$forward;Position=[double[]]@($f[12],$f[13],$f[14])}
}

function Get-PartnerDot([double[]]$A,[double[]]$B){return $A[0]*$B[0]+$A[1]*$B[1]+$A[2]*$B[2]}

# Angle: 0 = straight ahead, +90 = right, -90 = left, +-180 = behind (seen from the own car, horizontal plane).
# Sector: 0 ahead, 1 ahead-right, 2 right, 3 behind-right, 4 behind, 5 behind-left, 6 left, 7 ahead-left.
function Get-PartnerGeometry($Local,$Partner){
    $d=[double[]]@(($Partner.Position[0]-$Local.Position[0]),($Partner.Position[1]-$Local.Position[1]),($Partner.Position[2]-$Local.Position[2]))
    $side=Get-PartnerDot $d $Local.Right;$ahead=Get-PartnerDot $d $Local.Forward
    $angle=if([Math]::Abs($side)+[Math]::Abs($ahead) -lt 1e-6){0.0}else{[Math]::Atan2($side,$ahead)*180/[Math]::PI}
    return [pscustomobject]@{
        Distance=[Math]::Sqrt((Get-PartnerDot $d $d));Angle=$angle;Height=(Get-PartnerDot $d $Local.Up)
        Sector=[int]([Math]::Floor((($angle+360+22.5)%360)/45))%8
    }
}

function Get-PartnerSnapshot([scriptblock]$Reader){
    $L=$script:PartnerLayout
    $none={param($s)[pscustomobject]@{Status=$s;Partners=@()}}
    $root=Read-PartnerU32 $Reader $L.Players
    if(!$root){return & $none 'NoSession'}
    $local=Read-PartnerU32 $Reader ($root+$L.Local);$count=Read-PartnerU32 $Reader ($root+$L.Count);$table=Read-PartnerU32 $Reader ($root+$L.Table)
    if(!$local -or !$table -or $null -eq $count -or $count -gt $L.MaxPlayers){return & $none 'NoSession'}
    $mine=Read-PartnerPose $Reader $local
    if(!$mine){return & $none 'NoCar'}
    $partners=[Collections.Generic.List[object]]::new()
    for($i=0;$i -lt $count;$i++){
        $p=Read-PartnerU32 $Reader ($table+4*$i)
        if(!$p -or $p -eq $local){continue}
        $pose=Read-PartnerPose $Reader $p
        if(!$pose){continue}
        $g=Get-PartnerGeometry $mine $pose
        $g|Add-Member -NotePropertyName Slot -NotePropertyValue $i
        $partners.Add($g)
    }
    return [pscustomobject]@{Status=$(if($partners.Count){'Ok'}else{'NoPartner'});Partners=@($partners)}
}

function Get-PartnerGames{
    @(Get-Process -Name $script:PartnerProcessName -ErrorAction SilentlyContinue | Sort-Object StartTime)
}

function New-PartnerReader([IntPtr]$Handle){
    return {
        param([long]$Address,[int]$Size)
        $buf=[byte[]]::new($Size);$n=[IntPtr]::Zero
        if([CoopPartner.Native]::ReadProcessMemory($Handle,[IntPtr]$Address,$buf,$Size,[ref]$n) -and $n.ToInt64() -eq $Size){,$buf}
    }.GetNewClosure()
}

function Open-PartnerGame([int]$ProcessId){
    $p=Get-Process -Id $ProcessId -ErrorAction Stop
    if($p.ProcessName -ne $script:PartnerProcessName){throw 'NotGame'}
    $h=[CoopPartner.Native]::OpenProcess(0x1010,$false,$ProcessId)     # VM_READ | QUERY_LIMITED_INFORMATION, no write access
    if($h -eq [IntPtr]::Zero){throw 'NoAccess'}
    $wow=$false
    if(![CoopPartner.Native]::IsWow64Process($h,[ref]$wow) -or !$wow){[void][CoopPartner.Native]::CloseHandle($h);throw 'NotGame'}
    return [pscustomobject]@{Handle=$h;ProcessId=$ProcessId;StartTime=$p.StartTime;Reader=(New-PartnerReader $h)}
}

function Close-PartnerGame($Game){if($Game -and $Game.Handle -ne [IntPtr]::Zero){[void][CoopPartner.Native]::CloseHandle($Game.Handle)}}
