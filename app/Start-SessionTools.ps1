#requires -Version 7.0
param([Parameter(Mandatory)][string]$SessionFile,[Parameter(Mandatory)][string]$PackageDirectory,[switch]$DiagnosticsEnabled,[ValidateRange(10,86400)][int]$MaxSeconds=43200)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Coop-SessionTools.ps1')
if(Test-Path -LiteralPath (Join-Path $PSScriptRoot 'Coop-FixSwitch.ps1') -PathType Leaf){. (Join-Path $PSScriptRoot 'Coop-FixSwitch.ps1')}   # 29.11. (Code 8): QTE-Spiegel ueber die Seite des Spiels
$record=Read-CoopJsonObject $SessionFile
if($record.Role -notin @('Host','Guest','Solo') -or $record.Nickname -notmatch '^[A-Za-z0-9_-]{1,16}$' -or !(Test-CoopSessionProcess $record.Client)){throw 'Session identity no longer matches / Sitzungsidentitaet stimmt nicht mehr.'}
# Retain this verified process handle. This avoids a process-list query on every
# broker tick and cannot silently follow a later process that reuses the PID.
$observed=Get-Process -Id ([int]$record.Client.Id) -ErrorAction Stop
# 29.11.2026 (Review B2): own handle for the liveness check, SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION (0x00101000),
# instead of the .NET Handle property (it opens PROCESS_ALL_ACCESS). Opened before the identity check and held until
# the end, so the PID cannot move to a later process. Exited = WaitForSingleObject(h,0) is not WAIT_TIMEOUT (0x102);
# the exit code comes from GetExitCodeProcess. The handle is closed on every regular way out.
Add-Type -Namespace CoopSession -Name ObservedProcess -MemberDefinition @'
[DllImport("kernel32.dll", SetLastError=true)] public static extern System.IntPtr OpenProcess(uint access, bool inherit, int pid);
[DllImport("kernel32.dll")] public static extern uint WaitForSingleObject(System.IntPtr h, uint ms);
[DllImport("kernel32.dll")] public static extern bool GetExitCodeProcess(System.IntPtr h, out int code);
[DllImport("kernel32.dll")] public static extern bool CloseHandle(System.IntPtr h);
'@
$observedHandle=[CoopSession.ObservedProcess]::OpenProcess(0x00101000,$false,$observed.Id)
if($observedHandle -eq [IntPtr]::Zero){$observed.Dispose();throw 'Game process could not be opened / Spielprozess konnte nicht geoeffnet werden.'}
function Test-CoopObservedExited{return [CoopSession.ObservedProcess]::WaitForSingleObject($observedHandle,0) -ne 0x102}
function Get-CoopObservedExitCode{$code=0;if([CoopSession.ObservedProcess]::GetExitCodeProcess($observedHandle,[ref]$code)){return $code};return $null}
if($observed.ProcessName -ne 'Need For Speed The Run' -or $observed.StartTime.ToUniversalTime().Ticks -ne [long]$record.Client.StartTicks){$observed.Dispose();[void][CoopSession.ObservedProcess]::CloseHandle($observedHandle);throw 'Session process changed / Sitzungsprozess hat gewechselt.'}
$directory=[IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($SessionFile));$statusFile=Join-Path $directory 'session-status.json'
# 08.12.2026 (LAUFZEIT-PRUEFUNG-2026-12-08.md Nr. 1): session-status.json is read every 1-2 s by the lobby, the session
# overview and the QTE mirror. While a reader or a virus scanner holds it (or the temp file) open, the atomic replace
# fails. Three tries 75 ms apart, then this round is given up: the helper (peer listener, LAN search, QTE mirror)
# keeps running and the next 5 s sample writes again. Failures are only counted in the status itself.
# Extend only the existing session record, on its existing five-second tick.
function Get-RunHistoryString([string]$Key,[string]$Language){
    $strings=@{
        current=@('Aktuelle Sitzung','Current session','Текущий сеанс','Sesión actual','Sessão atual')
        export=@('Fehlerbericht speichern','Save error report','Сохранить отчёт','Guardar informe','Salvar relatório')
        private=@('Lokal ohne Namen, IPs oder Pfade','Local only, no names, IPs or paths','Локально, без имён, IP и путей','Local, sin nombres, IP ni rutas','Local, sem nomes, IPs ou caminhos')
        team=@('Letztes Ergebnis','Last result','Последний результат','Último resultado','Último resultado')
        you=@('Du','You','Вы','Tú','Você')
        slot=@('Spieler','Player','Игрок','Jugador','Jogador')
        none=@('Keine Zeit','No time','Нет времени','Sin tiempo','Sem tempo')
        full=@('Gruppe vollständig','Everyone connected','Группа в сборе','Grupo completo','Grupo completo')
        partial=@('Gruppe unvollständig','Player missing','Неполная группа','Falta un jugador','Falta um jogador')
        unconfirmed=@('Kontakt unbestätigt','Contact unconfirmed','Связь не подтверждена','Contacto sin confirmar','Contato não confirmado')
        error=@('Bericht konnte nicht gespeichert werden.','Unable to save report.','Не удалось сохранить отчёт.','No se pudo guardar el informe.','Não foi possível salvar o relatório.')
    }
    $strings[$Key][(Get-CoopUiLanguageIndex $Language)]
}
function Update-RunHistory($Sample,[datetime]$When){
    if($Sample.DiagnosticsEnabled -isnot [bool] -or !$Sample.DiagnosticsEnabled){return}
    $kind=$Sample.ContactSummary.Last
    if($kind -cin @('full','partial','unconfirmed')){
        $events=@($Sample.LinkChanges | Where-Object {$_})
        if(!$events.Count -or $events[-1].Kind -cne $kind){
            $stamp=$When.ToUniversalTime().ToString('o')
            $events+=@{At=$stamp;Kind=$kind}
            $Sample.LinkChanges=@($events|Select-Object -Last 32)
        }
    }
    $team=ConvertTo-RunTeam $Sample.TeamFinish
    if($team){
        $past=@($Sample.EventResults|Where-Object {$_})
        if(!$past.Count -or $past[-1].Sequence -ne $team.Sequence -or $past[-1].Challenge -ne $team.Challenge){
            $past+=$team
        }else{$past[-1]=$team}
        $Sample.EventResults=@($past|Select-Object -Last 24)
    }
}
function ConvertTo-RunTeam($Value){
    if(!$Value -or $Value.Challenge -isnot [string] -or $Value.Challenge -cnotmatch '^[0-9]{1,2}\.[0-9]{1,2}[AB]?\z' -or
       $Value.Rows -isnot [array] -or $Value.Rows.Count -notin 2,3,4 -or $Value['Count'] -ne $Value.Rows.Count){return}
    $local=$Value.Local
    if($local -isnot [int] -and $local -isnot [long]){return}
    if($Value.Sequence -isnot [int] -and $Value.Sequence -isnot [long] -and $Value.Sequence -isnot [uint32]){return}
    $seen=@{}
    $clean=@()
    foreach($r in $Value.Rows){
        if(($r.Slot -isnot [int] -and $r.Slot -isnot [long]) -or $r.Slot -notin 0..63 -or $seen.ContainsKey([int]$r.Slot)){return}
        $seen[[int]$r.Slot]=$true
        $rank=$null;$duration=$null
        if($null -ne $r.Seconds){
            if($r.Seconds -isnot [ValueType] -or $r.Seconds -is [bool] -or !([double]$r.Seconds -gt 0 -and [double]$r.Seconds -lt 86400) -or
                ($r.Rank -isnot [int] -and $r.Rank -isnot [long]) -or $r.Rank -notin 1..64){return}
            $rank=[int]$r.Rank;$duration=[math]::Round([double]$r.Seconds,3)
        }
        $clean+=,[ordered]@{Slot=[int]$r.Slot;Rank=$rank;Seconds=$duration}
    }
    if(!$seen.ContainsKey([int]$local)){return}
    [ordered]@{Count=$clean.Count;Sequence=[long]$Value.Sequence;Challenge=$Value.Challenge;Local=[int]$local;Rows=@($clean)}
}
function New-RunSupportReport($Status){
    if($Status.DiagnosticsEnabled -isnot [bool] -or !$Status.DiagnosticsEnabled){throw 'Diagnostics disabled'}
    # Positive field list only. No raw events, server data, dump, paths, names or free text.
    $out=[ordered]@{Schema=1}
    if($Status.Version -is [string] -and $Status.Version -cmatch '^\d{1,3}\.\d{1,3}\.\d{1,3}-(?:EXPERIMENT|TEST)\z'){$out.Version=$Status.Version}
    if($Status.Role -is [string] -and $Status.Role -cin @('Host','Guest','Solo')){$out.Role=$Status.Role}
    foreach($field in 'Samples','Full','Partial','Unavailable','Mismatch','Drops','Returns'){
        $value=$Status.ContactSummary.$field
        if(($value -is [long] -or $value -is [int]) -and $value -ge 0){$out[$field]=$value}
    }
    if($Status.ExitCode -is [int] -or $Status.ExitCode -is [long]){$out.ExitCode=$Status.ExitCode}
    $out.Changes=@(foreach($row in @($Status.LinkChanges|Select-Object -Last 32)){
        if($row.Kind -isnot [string] -or $row.Kind -cnotin @('full','partial','unconfirmed')){continue}
        try{$at=([datetimeoffset]$row.At).UtcDateTime.ToString('o')}catch{continue}
        [ordered]@{Utc=$at;State=$row.Kind}
    })
    $out.Races=@(foreach($v in @($Status.EventResults|Select-Object -Last 24)){ConvertTo-RunTeam $v})
    $out
}
function Format-RunHistory($Status,[string]$Language){
    $diag=$Status.DiagnosticsEnabled -is [bool] -and $Status.DiagnosticsEnabled
    $team=ConvertTo-RunTeam $Status.TeamFinish
    if($team){
        ''
        (Get-RunHistoryString team $Language)+'   ·   '+$team.Challenge
        foreach($row in $team.Rows){
            $who=if($row.Slot -eq $team.Local){Get-RunHistoryString you $Language}else{(Get-RunHistoryString slot $Language)+' '+($row.Slot+1)}
            $time=if($row.Seconds){'#'+$row.Rank+'   '+[timespan]::FromSeconds($row.Seconds).ToString('hh\:mm\:ss\.fff')}else{Get-RunHistoryString none $Language}
            '  '+$who+'     '+$time
        }
    }
    if(!$diag){return}
    $report=New-RunSupportReport $Status
    if($report.Races.Count -gt 1){
        '  '+(@($report.Races|ForEach-Object {$_.Challenge}) -join '  →  ')
    }
    $changes=$report.Changes
    for($i=0;$i -lt $changes.Count;$i++){
        $start=[datetimeoffset]$changes[$i].Utc
        $line=$start.LocalDateTime.ToString('HH:mm:ss')+'   '+(Get-RunHistoryString $changes[$i].State $Language)
        if($i+1 -lt $changes.Count){
            $duration=([datetimeoffset]$changes[$i+1].Utc-$start).TotalSeconds
            if($duration -ge 0){$line+='   ·   '+[math]::Round($duration)+' s'}
        }
        $line
    }
}
function Get-RunPreviousSessions([string]$StateRoot){
    $root=Join-Path $StateRoot 'Sessions'
    if(!(Test-Path -LiteralPath $root -PathType Container) -or ((Get-Item -LiteralPath $root -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)){return}
    Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue |
        Where-Object {$_.Name -cmatch '^[0-9]{8}-[0-9]{6}-[a-f0-9]{8}\z' -and !($_.Attributes -band [IO.FileAttributes]::ReparsePoint)} |
        Sort-Object Name -Descending | Select-Object -First 24 | ForEach-Object {
            $path=Join-Path $_.FullName 'session-status.json'
            $f=Get-Item -LiteralPath $path -ErrorAction SilentlyContinue
            if($f -and !$f.PSIsContainer -and $f.Length -le 262144 -and !($f.Attributes -band [IO.FileAttributes]::ReparsePoint)){$_.Name}
        }
}
function Update-CoopLinkTotals($Sample,[datetime]$When) {
 # Called only by the optional diagnostics path and only on its five-second tick.
 if($Sample.DiagnosticsEnabled -isnot [bool] -or !$Sample.DiagnosticsEnabled -or
    $Sample.Active -isnot [bool] -or !$Sample.Active -or $Sample.Role -cnotin @('Host','Guest')){return}
 $old=$Sample.ContactSummary
 $next=[ordered]@{Samples=1;Full=0;Drops=0;Returns=0;Unavailable=0;Partial=0;Mismatch=0;Mismatched=$false;Last='waiting'}
 if($old){
    foreach($k in @($next.Keys)){ $next[$k]=$old[$k] }
    $next.Samples++
 }
 # The host's own probe can still be compatible after a rejected join.
 $mismatch=$Sample.PeerStatus -ceq 'mismatch' -or
    ($Sample.Role -ceq 'Host' -and $Sample.RecentMismatch -is [bool] -and $Sample.RecentMismatch)
 if($mismatch -and !$next.Mismatched){$next.Mismatch++}
 $next.Mismatched=$mismatch
 $present='waiting'
 if($Sample.PeerStatus -ceq 'compatible' -and $Sample.Phase -ceq 'running' -and
    ($Sample.ExpectedPlayers -is [int] -or $Sample.ExpectedPlayers -is [long]) -and $Sample.ExpectedPlayers -in 2,3,4){
    $view=Get-CoopLobbyStatus $Sample $Sample.ExpectedPlayers $When
    if($view.Stamp){
        if($view.Count -eq $view.Expected){$present='full';$next.Full++}
        else{$present='partial';$next.Partial++}
    }
 }
 if($present -ceq 'waiting' -and ($next.Full -or $next.Partial)){
    $present='unconfirmed'
    $next.Unavailable++
 }
 if($next.Last -ceq 'full' -and $present -cne 'full'){$next.Drops++}
 if($present -ceq 'full' -and $next.Last -cne 'full' -and $next.Drops -gt $next.Returns){$next.Returns++}
 $next.Last=$present
 $Sample.ContactSummary=$next
}

# Local snapshot of the last complete timed-race list. No driver names or network lookups.
function ConvertFrom-CoopTeamFinish([byte[]]$Data,[int]$ProcessId) {
    if($Data.Length -ne 816 -or $ProcessId -le 0 -or
       [BitConverter]::ToUInt32($Data,0) -ne 0x46545254 -or
       [BitConverter]::ToUInt32($Data,4) -ne 1 -or
       [BitConverter]::ToUInt32($Data,8) -ne $ProcessId -or
       [BitConverter]::ToUInt32($Data,12) -ne 1){return}
    $stamp=[BitConverter]::ToUInt32($Data,16)
    $driver=[BitConverter]::ToUInt32($Data,20)
    $expected=[BitConverter]::ToUInt32($Data,24)
    $size=[BitConverter]::ToUInt32($Data,28)
    if(!$stamp -or ($stamp % 2) -or $expected -lt 2 -or $expected -gt 4 -or
       $size -lt $expected -or $size -gt 64 -or $driver -gt 63){return}
    $missions=@{
        '6e4465d5-c4f7-4dd6-9a96-611969216152' = '2.2'
        'ab6472b4-55f5-415b-9435-2c0d25d688b3' = '2.3A'
        'ae29a7bb-76ec-422d-9e82-cea570e43597' = '2.4'
        'a50adedb-c5ac-4489-9917-087d9e8ceb69' = '2.5'
        'a879cf15-a57a-4dfb-acf7-63c43f24e329' = '3.1'
        '9a6fd91f-70cd-4876-8d03-413064286eb4' = '3.3'
        '1289338c-c4b2-4123-83a5-f4c1ce9bff58' = '3.41'
        '6be7deda-d431-4a04-a184-1689dd69b0d2' = '3.5'
        'afec441b-b481-4449-a024-71e5a9181777' = '4.3A'
        '09a09070-5f2b-4c78-bcd7-0a196e687d6f' = '5.1'
        '5252017e-4681-49d6-ae3d-8a85ab8ea274' = '5.2'
        '1fc46f13-2cdc-4ae0-b7e9-0937a779dc5b' = '6.1'
        '3b39a225-26ed-4fb2-9f04-bcdd7e3f7fbb' = '6.2'
        '7026f4b9-d357-4f8d-8fe0-0ac25a41e1ee' = '6.21'
        '5bccc9e0-4cb8-4584-aa6d-2b8033fb4636' = '6.3'
        '1fb33f57-4774-43ba-a8a4-af1100c40637' = '9.0'
        'bb6ad963-2173-4e0a-b79c-0b18127592dc' = '9.21'
        '70d54b95-9604-47a2-b16c-d0572ae6cef6' = '9.3'
        '39b49ce4-6ca3-4e45-b4e9-33cbed0bcdf3' = '10.1'
        'f630307b-183d-4b34-85cb-5ca561db596b' = '10.2'
        '3e2c57e0-ed14-47e3-b63a-805c8b53ec28' = '10.31'
        'c94e574a-8a86-4d08-98bd-260deec5eff1' = '11.0'
        '4f52b248-96f3-4b30-81bc-b3877e5a17e8' = '11.11'
        'b5639684-74df-40c8-b056-85f8477b8961' = '11.2'
        '3bf7e4df-48b7-4fff-8752-286c4886c927' = '12.1'
        '5a5439cf-6b96-44fb-b3e8-a703279d60b4' = '12.2'
        '20f7d137-8b4f-4b83-ab9d-90d68214e01b' = '12.31'
        '5d408f56-f54b-4d8e-bda4-fd58884dbd1f' = '13.1'
        '40ebc864-ea75-4be3-baca-12fe4de8e695' = '13.2'
        '3ddfa5a6-654b-433b-9c13-6145985061e2' = '13.31'
        '2d707c7e-7383-4558-a927-631457df7960' = '13.4'
        'ea240523-7973-41a8-a760-78d8ee0da69e' = '13.41'
    }
    $guid=[guid]::new([byte[]]($Data[32..47])).ToString('D')
    $challenge=$missions[$guid]
    if(!$challenge){return}
    $seen=@{};$rows=@();$last=0.0;$unplaced=$false;$found=$false
    for($i=0;$i -lt $size;$i++){
        $at=48+$i*12
        $slot=[BitConverter]::ToUInt32($Data,$at)
        $time=[BitConverter]::ToSingle($Data,$at+4)
        $bot=[BitConverter]::ToUInt32($Data,$at+8)
        if($slot -gt 63 -or $seen.ContainsKey($slot) -or $bot -gt 1 -or
           ![single]::IsFinite($time) -or $time -lt 0 -or $time -ge 86400){return}
        $seen[$slot]=$true
        if($time -eq 0){$unplaced=$true}
        elseif($unplaced -or $time -lt $last){return}
        else{$last=$time}
        if(!$bot){
            if($slot -eq $driver){$found=$true}
            $rows+=,[ordered]@{
                Slot=[int]$slot
                Rank=$(if($time -gt 0){$i+1})
                Seconds=$(if($time -gt 0){[double]$time})
            }
        }
    }
    if(!$found -or $rows.Count -ne $expected){return}
    return [ordered]@{
        Count=$rows.Count; Challenge=$challenge; Local=[int]$driver
        Sequence=[long]($stamp/2); Rows=$rows
    }
}

function Read-CoopTeamFinish([string]$Name,[int]$ProcessId) {
    if($Name -cnotmatch '\ALocal\\TheRunCoopTeam-[0-9a-f]{32}\z'){return}
    $map=$null;$view=$null
    try{
        $map=[IO.MemoryMappedFiles.MemoryMappedFile]::OpenExisting($Name,[IO.MemoryMappedFiles.MemoryMappedFileRights]::Read)
        $view=$map.CreateViewAccessor(0,4096,[IO.MemoryMappedFiles.MemoryMappedFileAccess]::Read)
        $stamp=$view.ReadUInt32(16)
        if(!$stamp -or ($stamp % 2)){return}
        $data=[byte[]]::new(816)
        if($view.ReadArray(0,$data,0,$data.Length) -ne $data.Length -or
           [BitConverter]::ToUInt32($data,16) -ne $stamp -or $view.ReadUInt32(16) -ne $stamp){return}
        ConvertFrom-CoopTeamFinish $data $ProcessId
    }catch{
        # Missing before the first timed result, or after the game exited.
        return
    }finally{
        if($view){$view.Dispose()}
        if($map){$map.Dispose()}
    }
}

function Write-CoopSessionStatus{
 for($try=1;$try -le 3;$try++){
  try{Write-CoopJsonObjectAtomic $statusFile $status;return $true}
  catch{$status.StatusWriteErrors=1+[int]$status.StatusWriteErrors;$status.StatusWriteLastError=$_.Exception.GetBaseException().GetType().Name;if($try -lt 3){Start-Sleep -Milliseconds 75}}
 }
 return $false
}
$compat=if($record.Role -ceq 'Solo'){Get-CoopCompatibility $PackageDirectory}else{
 # The starter verified the actual installation. Reuse that session's result.
 Get-CoopCompatibility $PackageDirectory -CheckedStatus $record.ItalianStatus
}
if($record.Role -cne 'Solo' -and (!(Test-CoopItalianLabel $record.ItalianStatus) -or $record.ItalianStatus -cne $compat.ItalianStatus)){
 throw (Get-CoopItalianWarning)
}
$peerState=New-CoopPeerState $compat $record.Nickname ([int]$record.MaxPlayers) ([int]$record.Difficulty)
if($record.Role -eq 'Host' -and $record.FixSwitches){$peerState['FixServer']=[string]$record.FixSwitches.Server}   # 25.11.: Gaeste schalten W ab, wenn hier I aus ist
$listener=$null;$lastSample=[datetime]::MinValue;$end=[datetime]::UtcNow.AddSeconds($MaxSeconds)
$diag=$null
if($DiagnosticsEnabled){
 $nextDiagnostic=[datetime]::MinValue
 try{
  $gameRoot=[string]$record.GameDirectory
  if(![IO.Path]::IsPathFullyQualified($gameRoot)){throw [ArgumentException]::new()}
  $leaf=[IO.Path]::GetFileName($directory)+'-'+$record.Role+'-'+$record.Nickname
  $diag=[IO.Path]::Combine([IO.Path]::GetFullPath($gameRoot),'TheRun-Coop-Logs',$leaf)
 }catch{$diagInitError=$_.Exception.GetBaseException().GetType().Name}
}
$status=[ordered]@{Schema=1;Role=$record.Role;Nickname=$record.Nickname;Version=$compat.Version;Active=$true;Players=@();DiagnosticsEnabled=[bool]$DiagnosticsEnabled;DiagnosticDirectory=$(if($DiagnosticsEnabled){$diag}else{$null});PeerStatus='waiting';SessionDirectory=$directory}
if($record.Role -ceq 'Host'){$status['GarageSession']=$peerState.Session}
try{
 $qteWorker=$null
 if($record.Role -ceq 'Host'){
  try{
   $peerState['GarageEvent']=[Threading.EventWaitHandle]::new($false,[Threading.EventResetMode]::AutoReset,
       ('Local\TheRunGarageRefresh-'+$peerState.Session))
  }catch{} # A missing optional event must never prevent a lobby from opening.
 }
 if($record.Role -in @('Host','Guest')){
  $manifest=Read-CoopJsonObject (Join-Path $PackageDirectory 'package-manifest.json') 4MB
  if($manifest.qte_mirror_data){
   $info=[Diagnostics.ProcessStartInfo]::new((Join-Path $PSHOME 'pwsh.exe'));$info.UseShellExecute=$false;$info.CreateNoWindow=$true
   foreach($arg in @('-NoProfile','-File',(Join-Path (Join-Path $PackageDirectory 'app') 'qte_mirror_net.ps1'),'-Mode',$record.Role,'-ProcessId',[string]$record.Client.Id,'-DataAddress',('0x{0:X}' -f [long]$manifest.qte_mirror_data),'-SessionFile',$SessionFile,'-PackageDirectory',$PackageDirectory)){$info.ArgumentList.Add($arg)}
   if($record.Role -eq 'Guest'){$info.ArgumentList.Add('-HostAddress');$info.ArgumentList.Add([string]$record.HostAddress)}
   $qteShm=if(Get-Command Get-CoopQteShmSession -ErrorAction SilentlyContinue){Get-CoopQteShmSession $record (Join-Path $PackageDirectory 'app')}else{''}   # 29.11. (Code 8): '' = 8 aus, wie bisher
   if($qteShm){$qteNet=$info;$qteWorker=Start-CoopQteShmMirror $info $qteShm (Join-Path $PackageDirectory 'app') $directory ([string]$record.Client.Id)}   # $qteNet = Rueckfall qte_mirror_net.ps1
   else{$qteWorker=[Diagnostics.Process]::Start($info)}
  }
 }
 if($record.Role -eq 'Host'){try{$listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Any,$script:CoopPeerPort);$listener.Start(8)}catch{$status.PeerStatus='port-unavailable'}}
 $discovery=$null
 if($record.Role -eq 'Host'){try{$discovery=[Net.Sockets.UdpClient]::new($script:CoopDiscoveryPort)}catch{$status.DiscoveryStatus='port-unavailable'}}
 while([datetime]::UtcNow -lt $end -and !(Test-CoopObservedExited)){
  if($qteNet -and $qteWorker -and $qteWorker.HasExited -and !(Test-CoopObservedExited)){$qteWorker=Step-CoopQteMirrorFallback $qteWorker $qteNet $directory ([string]$record.Client.Id);$qteNet=$null}   # 29.11. (Code 8): Seite kam nicht -> einmal qte_mirror_net.ps1
  if($listener){Receive-CoopPeerRequests $listener $peerState}
  if($discovery){Receive-CoopDiscovery $discovery $peerState}
  if(([datetime]::UtcNow-$lastSample).TotalSeconds -ge 5){
   $lastSample=[datetime]::UtcNow;$status.UpdatedAt=$lastSample.ToString('o')
   if($record.Role -in @('Host','Guest')){
    Update-CoopPeerSample $status $record $peerState $compat $SessionFile ([bool]$listener) $lastSample
   }else{
    $status.Players=@([ordered]@{Nickname=$record.Nickname;Role='Solo';Version=$compat.Version});$status.PeerStatus='solo'
   }
   if($record.Role -cin @('Host','Guest') -and $record.TeamShm){
    try{
     $teamRow=Read-CoopTeamFinish $record.TeamShm $record.Client.Id
     if($teamRow){$status['TeamFinish']=$teamRow}
    }catch{}
   }
   if($DiagnosticsEnabled){
    try{Update-CoopLinkTotals $status $lastSample}catch{$status.ContactSummaryError=$true}
    try{Update-RunHistory $status $lastSample}catch{$status.ContactSummaryError=$true}
   }
   [void](Write-CoopSessionStatus)
   if($DiagnosticsEnabled){
    if(!$diag){$status.DiagnosticError=$diagInitError}
    elseif($lastSample -ge $nextDiagnostic){
     try{
      $observed.Refresh()
      Write-CoopDiagnosticEvent $diag @{At=$status.UpdatedAt;Type='sample';Role=$record.Role;Nickname=$record.Nickname;Version=$compat.Version;WorkingSetBytes=$observed.WorkingSet64;CpuSeconds=$observed.TotalProcessorTime.TotalSeconds;PeerStatus=$status.PeerStatus}
      $status.Remove('DiagnosticError')
     }catch{
      $status.DiagnosticErrors=1+[int]$status.DiagnosticErrors
      $status.DiagnosticError=$_.Exception.GetBaseException().GetType().Name
      $nextDiagnostic=$lastSample.AddSeconds(30)
     }
    }
   }
  }
  Start-Sleep -Milliseconds 200
 }
}finally{
 # An isolated cleanup error must not suppress the final status.
 if($peerState.Contains('GarageEvent')){
  try{$peerState.GarageEvent.Dispose()}catch{}
  $peerState.Remove('GarageEvent')
 }
 if($qteWorker){
  try{if(!$qteWorker.HasExited){[void]$qteWorker.WaitForExit(1500)}}catch{$status.CleanupError=$_.Exception.GetBaseException().GetType().Name}
  try{$qteWorker.Dispose()}catch{$status.CleanupError=$_.Exception.GetBaseException().GetType().Name}
 }
 if($discovery){try{$discovery.Dispose()}catch{$status.CleanupError=$_.Exception.GetBaseException().GetType().Name}}
 if($listener){try{$listener.Stop()}catch{$status.CleanupError=$_.Exception.GetBaseException().GetType().Name}}
 $status.ItalianReady=$false;$status.Active=$false;$status.UpdatedAt=[datetime]::UtcNow.ToString('o')
 $status.EndReason='helper-stopped';$status.ExitCode=$null
 try{if((Test-CoopObservedExited)){$status.EndReason='game-exited';$status.ExitCode=(Get-CoopObservedExitCode)}}catch{}
 if($DiagnosticsEnabled){
  if(!$diag){$status.DiagnosticError=$diagInitError}
  else{
   # Always try the last row. Retry only Windows sharing or lock violations.
   for($attempt=1;$attempt -le 3;$attempt++){
    try{
     Write-CoopDiagnosticEvent $diag @{At=$status.UpdatedAt;Type='session-ended';Role=$record.Role;Nickname=$record.Nickname;Version=$compat.Version;EndReason=$status.EndReason;ExitCode=$status.ExitCode;ContactSummary=$status.ContactSummary}
     $status.Remove('DiagnosticError')
     break
    }catch{
     $cause=$_.Exception.GetBaseException()
     if($attempt -lt 3 -and $cause -is [IO.IOException] -and ($cause.HResult -band 65535) -in 32,33){
      Start-Sleep -Milliseconds 75
      continue
     }
     $status.DiagnosticErrors=1+[int]$status.DiagnosticErrors
     $status.DiagnosticError=$cause.GetType().Name
     break
    }
   }
  }
 }
 if(!$DiagnosticsEnabled){$status.Remove('TeamFinish')}
 [void](Write-CoopSessionStatus)
 $observed.Dispose();[void][CoopSession.ObservedProcess]::CloseHandle($observedHandle)
}
