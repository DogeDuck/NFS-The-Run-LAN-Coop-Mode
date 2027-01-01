#requires -Version 7.0
# Small launcher control channel. No game memory, injection, input or remote commands.
. (Join-Path $PSScriptRoot 'Coop-UserData.ps1')
. (Join-Path $PSScriptRoot 'Coop-Lobby.ps1')
$script:CoopPeerPort=25212

function Get-CoopItalianForLobby([string]$GameDirectory,[string]$Language=$script:CoopLanguage){
 $mode=$null
 if(![string]::IsNullOrWhiteSpace($GameDirectory)){
  try{
   . (Join-Path $PSScriptRoot 'Coop-ItalianStatus.ps1')
   $mode=Get-CoopItalianStatus -GameDirectory $GameDirectory
  }catch{$mode=$null}
 }
 if(!(Test-CoopItalianLabel $mode)){throw (Get-CoopItalianWarning $Language -Incomplete)}
 return $mode
}

function Get-CoopCompatibility {
 param([Parameter(Mandatory)][string]$PackageDirectory,[string]$GameDirectory,[string]$Language=$script:CoopLanguage,$CheckedStatus)
 # Solo uses the package version only. Never infer a base LAN installation.
 $mode=if($PSBoundParameters.ContainsKey('GameDirectory')){Get-CoopItalianForLobby $GameDirectory $Language}
 elseif($PSBoundParameters.ContainsKey('CheckedStatus')){
  if(!(Test-CoopItalianLabel $CheckedStatus)){throw (Get-CoopItalianWarning $Language -Incomplete)}
  $CheckedStatus
 }else{'unchecked'}
 $manifest=Read-CoopJsonObject (Join-Path $PackageDirectory 'package-manifest.json') 4MB
 foreach($key in 'client_sha256','server_sha256'){if([string]$manifest[$key] -notmatch '^[a-fA-F0-9]{64}$'){throw $(if($script:CoopLanguage -eq 'de'){'Ungültige Paketprüfsummen.'}elseif($script:CoopLanguage -eq 'ru'){'Неверные контрольные суммы пакета.'}elseif($script:CoopLanguage -eq 'es'){'Sumas de verificación del paquete no válidas.'}elseif($script:CoopLanguage -eq 'pt'){'Somas de verificação do pacote inválidas.'}else{'Invalid package hashes.'})}}
 $version=[string]$manifest.version
 if(!$version -or $version.Length -gt 128){throw $(if($script:CoopLanguage -eq 'de'){'Ungültige Paketversion.'}elseif($script:CoopLanguage -eq 'ru'){'Неверная версия пакета.'}elseif($script:CoopLanguage -eq 'es'){'Versión de paquete no válida.'}elseif($script:CoopLanguage -eq 'pt'){'Versão do pacote inválida.'}else{'Invalid package version.'})}
 $text='1|italian-v1|'+$mode+'|'+$version+'|'+([string]$manifest.client_sha256).ToLowerInvariant()+'|'+([string]$manifest.server_sha256).ToLowerInvariant()
 $sha=[Security.Cryptography.SHA256]::Create()
 try{$hash=([BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($text)))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
 return [ordered]@{Protocol=1;Version=$version;Compatibility=$hash;ItalianStatus=$mode;ClientSha256=$manifest.client_sha256;ServerSha256=$manifest.server_sha256}
}
function Read-CoopPeerLine {
 param([Parameter(Mandatory)]$Stream,[int]$MaxBytes=4096)
 $bytes=[Collections.Generic.List[byte]]::new()
 while($bytes.Count -le $MaxBytes){$b=$Stream.ReadByte();if($b -lt 0){throw $(if($script:CoopLanguage -eq 'de'){'Unvollständige Launchernachricht.'}elseif($script:CoopLanguage -eq 'ru'){'Неполное сообщение лаунчера.'}elseif($script:CoopLanguage -eq 'es'){'Mensaje incompleto del lanzador.'}elseif($script:CoopLanguage -eq 'pt'){'Mensagem incompleta do inicializador.'}else{'Incomplete launcher message.'})};if($b -eq 10){return [Text.Encoding]::UTF8.GetString($bytes.ToArray()).TrimEnd("`r")};$bytes.Add([byte]$b)}
 throw $(if($script:CoopLanguage -eq 'de'){'Launchernachricht zu groß.'}elseif($script:CoopLanguage -eq 'ru'){'Сообщение лаунчера слишком большое.'}elseif($script:CoopLanguage -eq 'es'){'Mensaje del lanzador demasiado grande.'}elseif($script:CoopLanguage -eq 'pt'){'Mensagem do inicializador grande demais.'}else{'Launcher message too large.'})
}
function Invoke-CoopPeerQuery {
 param([Parameter(Mandatory)][string]$HostAddress,[Parameter(Mandatory)][System.Collections.IDictionary]$Request,[int]$Port=25212,[int]$TimeoutMs=1200)
 $ip=$null
 if(![Net.IPAddress]::TryParse($HostAddress,[ref]$ip) -or $ip.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork -or $ip.Equals([Net.IPAddress]::Any) -or $ip.Equals([Net.IPAddress]::Broadcast) -or $ip.GetAddressBytes()[0] -ge 224){throw $(if($script:CoopLanguage -eq 'de'){'Ungültige Host-IPv4.'}elseif($script:CoopLanguage -eq 'ru'){'Неверный IPv4-адрес хоста.'}elseif($script:CoopLanguage -eq 'es'){'IPv4 del anfitrión no válida.'}elseif($script:CoopLanguage -eq 'pt'){'IPv4 do anfitrião inválido.'}else{'Invalid host IPv4.'})}
 $client=[Net.Sockets.TcpClient]::new()
 try{
  $client.SendTimeout=$TimeoutMs;$client.ReceiveTimeout=$TimeoutMs
  if(!$client.ConnectAsync($ip,$Port).Wait($TimeoutMs)){throw $(if($script:CoopLanguage -eq 'de'){'Host-Versionsprüfung nicht erreichbar (TCP 25212).'}elseif($script:CoopLanguage -eq 'ru'){'Не удалось проверить версию хоста (TCP 25212).'}elseif($script:CoopLanguage -eq 'es'){'No se pudo comprobar la versión del anfitrión (TCP 25212).'}elseif($script:CoopLanguage -eq 'pt'){'Não foi possível verificar a versão do anfitrião (TCP 25212).'}else{'Host version check unavailable (TCP 25212).'})}
  $stream=$client.GetStream();$bytes=[Text.Encoding]::UTF8.GetBytes(($Request|ConvertTo-Json -Compress -Depth 6)+"`n")
  if($bytes.Length -gt 4096){throw $(if($script:CoopLanguage -eq 'de'){'Anfrage zu groß.'}elseif($script:CoopLanguage -eq 'ru'){'Запрос слишком большой.'}elseif($script:CoopLanguage -eq 'es'){'Solicitud demasiado grande.'}elseif($script:CoopLanguage -eq 'pt'){'Solicitação grande demais.'}else{'Request too large.'})}
  $stream.Write($bytes,0,$bytes.Length)
  $reply=Read-CoopPeerLine $stream 16384
  return ConvertFrom-Json -InputObject $reply -AsHashtable -Depth 8
 }finally{$client.Dispose()}
}
function New-CoopPeerState {
 param([Parameter(Mandatory)][System.Collections.IDictionary]$Compatibility,[Parameter(Mandatory)][string]$Nickname,[ValidateRange(1,4)][int]$MaxPlayers=2,[ValidateRange(0,3)][int]$Difficulty=1)
 if($Nickname -notmatch '^[A-Za-z0-9_-]{1,16}$'){throw $(if($script:CoopLanguage -eq 'de'){'Ungültiger Spielername.'}elseif($script:CoopLanguage -eq 'ru'){'Недопустимое имя игрока.'}elseif($script:CoopLanguage -eq 'es'){'Nombre de jugador no válido.'}elseif($script:CoopLanguage -eq 'pt'){'Nome de jogador inválido.'}else{'Invalid nickname.'})}
 return [ordered]@{Protocol=1;Version=$Compatibility.Version;Compatibility=$Compatibility.Compatibility;ItalianStatus=$Compatibility.ItalianStatus;Nickname=$Nickname;MaxPlayers=$MaxPlayers;Difficulty=$Difficulty;Peers=@{};Phase='waiting';Session=[Guid]::NewGuid().ToString('N')}
}
function Invoke-CoopPeerRequest {
 param([Parameter(Mandatory)][System.Collections.IDictionary]$State,[Parameter(Mandatory)]$Request,[Parameter(Mandatory)][string]$RemoteAddress,[datetime]$Now=[datetime]::UtcNow)
 # Use the same twelve-second contact window as the displayed lobby.
 foreach($key in @($State.Peers.Keys)){
  $seconds=($Now-$State.Peers[$key].Seen).TotalSeconds
  if($seconds -gt 12 -or $seconds -lt 0){$State.Peers.Remove($key)}
 }
 $valid=$Request -is [System.Collections.IDictionary] -and ($Request.Protocol -is [int] -or $Request.Protocol -is [long]) -and
  $Request.Protocol -eq 1 -and $Request.Kind -is [string] -and $Request.Kind -cin @('probe','hello') -and
  (Test-CoopLobbyName $Request.Nickname) -and $Request.Compatibility -is [string] -and
  $Request.Compatibility -cmatch '\A[a-f0-9]{64}\z'
 if(!$valid){return [ordered]@{Protocol=1;Status='invalid'}}
 $join=($Request.Kind -ceq 'hello' -or ($Request.Kind -ceq 'probe' -and $Request.CheckName -eq $true))
 $ok=(Test-CoopItalianLabel $Request.ItalianStatus) -and (Test-CoopItalianLabel $State.ItalianStatus) -and
     $Request.ItalianStatus -ceq $State.ItalianStatus -and $Request.Compatibility -ceq $State.Compatibility -and $Request.Version -is [string] -and $Request.Version -ceq $State.Version
 $status=if($ok){'compatible'}else{'mismatch'}
 if(!$ok -and $join){
  $State['MismatchAt']=$Now
  if($Request.Kind -ceq 'hello' -and $Request.ExpectedSession -is [string] -and $Request.ExpectedSession -ceq $State.Session){
   $key=$RemoteAddress+'/'+$Request.Nickname
   if($State.Peers[$key].Nickname -ceq $Request.Nickname){
    [void]$State.Peers.Remove($key)
    if($State.Confirmed){[void]$State.Confirmed.Remove($key)}
   }
  }
 }
 if($ok -and $Request.Kind -ceq 'hello' -and
    ($Request.ExpectedSession -isnot [string] -or $Request.ExpectedSession -cne $State.Session)){
  $status='session-changed'
 }elseif($ok -and $join){
  $key=$RemoteAddress+'/'+$Request.Nickname
  if($Request.Nickname -ieq $State.Nickname){$status='duplicate-name'}
  elseif($State.Peers.Values|Where-Object {$_.Nickname -ieq $Request.Nickname -and $_.Address -ne $RemoteAddress}){$status='duplicate-name'}
  elseif(($State.Phase -ceq 'running' -or $State.Contains('Approved')) -and
         (!$State.Approved -or $State.Approved[$key] -cne $Request.Nickname)){$status='full'}
  elseif($State.Peers.Values|Where-Object {$_.Address -ceq $RemoteAddress -and $_.Nickname -cne $Request.Nickname}){
   $status='address-busy'
  }
  elseif(!$State.Peers.ContainsKey($key) -and $State.Peers.Count -ge ($State.MaxPlayers-1)){$status='full'}
  elseif($Request.Kind -ceq 'hello'){
   $State.Peers[$key]=@{Nickname=$Request.Nickname;Address=$RemoteAddress;Seen=$Now;Version=$Request.Version;ItalianStatus=$Request.ItalianStatus}
   if(Test-CoopLauncherRtt $Request.LauncherRttMs){
    $State.Peers[$key]['LauncherRttMs']=$Request.LauncherRttMs
   }
   # Keep only successful hello identities until the server actually starts.
   # The live rows may expire between the click and the next helper sample.
   if(!$State.Contains('Approved')){
    if(!$State.Contains('Confirmed')){$State['Confirmed']=@{}}
    $State.Confirmed[$key]=$Request.Nickname
   }
  }
 }
 $peers=@([ordered]@{Nickname=$State.Nickname;Role='Host';Version=$State.Version;ItalianStatus=$State.ItalianStatus;SeenAt=$Now.ToString('o')})
 foreach($peer in $State.Peers.Values){$peers+= [ordered]@{Nickname=$peer.Nickname;Role='Guest';Version=$peer.Version;ItalianStatus=$peer.ItalianStatus;Address=$peer.Address;LauncherRttMs=$peer.LauncherRttMs;SeenAt=$peer.Seen.ToString('o')}}
 $peerReply=[ordered]@{Protocol=1;Kind=$Request.Kind;Status=$status;Version=$State.Version;Compatibility=$State.Compatibility;ItalianStatus=$State.ItalianStatus;Session=$State.Session;MaxPlayers=$State.MaxPlayers;Difficulty=$State.Difficulty;HostNickname=$State.Nickname;Phase=$State.Phase;Players=$peers;Source='launcher-heartbeats-not-native-race-state'}
 if($State.Contains('FixServer')){$peerReply['FixServer']=[string]$State['FixServer']}   # 25.11.: Server-Buchstaben des Host-Servers (W braucht I)
 # Poll only after the existing approval and identity checks. One revision
 # is shared by all eligible guests, including those sampled on later ticks.
 if($status -ceq 'compatible' -and $Request.Kind -ceq 'hello'){
  try{
   if($State.Contains('GarageEvent') -and $State.GarageEvent.WaitOne(0)){
    $State['GarageRevision']=[Guid]::NewGuid().ToString('N')
   }
  }catch{}
  $peerReply['GarageRevision']=[string]$State['GarageRevision']
 }
 return $peerReply
}
function Receive-CoopPeerRequests {
 param([Parameter(Mandatory)]$Listener,[Parameter(Mandatory)][System.Collections.IDictionary]$State)
 $count=0
 while($count -lt 4 -and $Listener.Pending()){
  $peer=$Listener.AcceptTcpClient();$count++
  try{
   $peer.ReceiveTimeout=400;$peer.SendTimeout=400;$stream=$peer.GetStream()
   $request=ConvertFrom-Json -InputObject (Read-CoopPeerLine $stream 4096) -AsHashtable -Depth 6
   $answer=Invoke-CoopPeerRequest $State $request ([Net.IPEndPoint]$peer.Client.RemoteEndPoint).Address.ToString()
   $data=[Text.Encoding]::UTF8.GetBytes(($answer|ConvertTo-Json -Compress -Depth 8)+"`n");$stream.Write($data,0,$data.Length)
  }catch{}finally{$peer.Dispose()}
 }
}
function Assert-CoopLanName([string]$Nickname,[string]$Language){
 if($Nickname.StartsWith('DICE-',[StringComparison]::OrdinalIgnoreCase)){
  if($Language -eq 'de'){throw 'Das Spiel kann DICE- am Namensanfang entfernen und Spieler verwechseln. Wähle für den Koop-Modus einen Namen ohne diesen Anfang.'}elseif($Language -eq 'ru'){throw 'Игра может убрать DICE- в начале имени и перепутать игроков. Для совместной игры выберите имя без этой приставки.'}elseif($Language -eq 'es'){throw 'El juego puede quitar DICE- del principio de tu nombre y confundir a los jugadores. Elige un nombre sin ese prefijo.'}elseif($Language -eq 'pt'){throw 'O jogo pode remover DICE- do início do nome e confundir os jogadores. Escolha um nome sem esse prefixo.'}else{throw 'The game can strip DICE- from the start of your name and mix up players. Choose a co-op name without this prefix.'}
 }
}

function Get-CoopJoinStatus {
 param($Reply,[string]$Compatibility,[string]$Nickname,[string]$ExpectedSession,
       [string]$ExpectedHost,[int]$ExpectedPlayers,[string]$Version,$ItalianStatus)
 if($Reply -isnot [System.Collections.IDictionary]){return 'invalid'}
 if(($Reply.Protocol -isnot [int] -and $Reply.Protocol -isnot [long]) -or $Reply.Protocol -ne 1 -or
    $Reply.Compatibility -isnot [string] -or $Reply.Compatibility -cne $Compatibility -or
    $Reply.Version -isnot [string] -or !$Reply.Version -or ($Version -and $Version -cne $Reply.Version)){return 'mismatch'}
 if($Reply.Status -isnot [string] -or $Reply.Status -cnotin @('compatible','duplicate-name','full','mismatch','session-changed','address-busy')){return 'invalid'}
 if($Reply.Status -cne 'compatible'){return $Reply.Status}
 if(!(Test-CoopItalianLabel $Reply.ItalianStatus) -or !(Test-CoopItalianLabel $ItalianStatus) -or
    $Reply.ItalianStatus -cne $ItalianStatus -or !(Test-CoopItalianRoster $Reply.Players $ItalianStatus)){return 'mismatch'}
 $confirm=$PSBoundParameters.ContainsKey('ExpectedSession')
 $kind=if($confirm){'hello'}else{'probe'}
 if($Reply.Kind -isnot [string] -or $Reply.Kind -cne $kind -or $Reply.Session -isnot [string] -or
    $Reply.Session -cnotmatch '\A[a-f0-9]{32}\z' -or !(Test-CoopLobbyName $Reply.HostNickname) -or
    ($Reply.MaxPlayers -isnot [int] -and $Reply.MaxPlayers -isnot [long]) -or
    $Reply.MaxPlayers -lt 2 -or $Reply.MaxPlayers -gt 4 -or $Reply.Phase -isnot [string] -or
    $Reply.Phase -cnotin @('waiting','running')){return 'invalid'}
 if($Reply.HostNickname -ieq $Nickname){return 'duplicate-name'}
 if($confirm){
  if($ExpectedSession -cne $Reply.Session -or $ExpectedHost -cne $Reply.HostNickname -or
     $ExpectedPlayers -ne $Reply.MaxPlayers){return 'session-changed'}
  $now=[datetime]::UtcNow
  $sample=@{Role='Guest';Nickname=$Nickname;Version=$Reply.Version;PeerStatus='compatible';Active=$true;UpdatedAt=$now
      ItalianStatus=$ItalianStatus;Players=$Reply.Players;Phase=$Reply.Phase;LobbySession=$Reply.Session;HostNickname=$Reply.HostNickname;ExpectedPlayers=$ExpectedPlayers}
  $view=Get-CoopLobbyStatus $sample $ExpectedPlayers $now
  if($view.Reason -ceq 'mismatch'){return 'mismatch'}
  if($view.Reason -cnotin @('missing','await-host','running')){return 'invalid'}
 }
 return 'compatible'
}

function Set-CoopLobbyPhase($State,$Latest,$Record){
 # The click stores the approved participants in the host's local session only.
 # Rejoining the same session is allowed for the same guest and endpoint.
 $State.Phase='waiting'
 if(!(Test-CoopItalianLabel $Latest.ItalianStatus) -or $Latest.ItalianStatus -cne $State.ItalianStatus){return}
 if($Latest.Status -cne 'running' -or $Latest.Role -cne 'Host' -or
    $Latest.Client.Id -ne $Record.Client.Id -or $Latest.Client.StartTicks -ne $Record.Client.StartTicks -or
    $Latest.Version -cne $State.Version -or $Latest.Nickname -cne $State.Nickname -or $Latest.MaxPlayers -ne $State.MaxPlayers){return}
 $grant=$Latest.LobbyApproved
 if($grant -isnot [System.Collections.IDictionary] -or !$grant.Contains('Count') -or
    $grant.Guests -isnot [array] -or $grant.Session -isnot [string] -or $grant.Session -cne $State.Session -or
    $grant.Host -cne $State.Nickname -or ($grant.Count -isnot [int] -and $grant.Count -isnot [long]) -or
    $grant.Count -ne $State.MaxPlayers -or
    @($grant.Guests).Count -ne $State.MaxPlayers-1){return}
 $known=if($State.Contains('Approved')){$State.Approved}else{$State.Confirmed}
 $approved=@{};$endpoints=@{}
 foreach($guest in $grant.Guests){
  if(!(Test-CoopLobbyName $guest.Nickname) -or $guest.Nickname -ieq $State.Nickname -or
     $guest.Address -isnot [string] -or !$guest.Address -or $guest.Nickname -iin $approved.Values){return}
  if($endpoints[$guest.Address]){return}
  $endpoints[$guest.Address]=$true
  $key=$guest.Address+'/'+$guest.Nickname
  if(!$known -or $known[$key] -cne $guest.Nickname){return}
  $approved[$key]=$guest.Nickname
 }
 foreach($key in @($State.Peers.Keys)){
  if($approved[$key] -cne $State.Peers[$key].Nickname){$State.Peers.Remove($key)}
 }
 $State['Approved']=$approved
 $State.Remove('Confirmed')
 $State.Phase='running'
}

function Update-CoopPeerSample($Sample,$Record,$State,$Package,[string]$SessionFile,[bool]$Listening,[datetime]$When){
 $previous=if($Sample.PeerStatus -ceq 'compatible' -and $Sample.LobbySession -ceq $Record.ExpectedSession -and
              $Sample.HostNickname -ceq $Record.ExpectedHost -and $Sample.LobbyClientId -eq $Record.Client.Id -and
              $Sample.LobbyClientStartTicks -eq $Record.Client.StartTicks){$Sample.LauncherRttMs}
 $Sample['LauncherRttMs']=$null
 $Sample['ItalianReady']=$false
 $Sample['ItalianStatus']=$Package.ItalianStatus
 $Sample.LobbyClientId=$Record.Client.Id
 $Sample.LobbyClientStartTicks=$Record.Client.StartTicks
 $Sample.Players=@()
 $Sample.Phase=$null
 [void]$Sample.Remove('GarageRevision')
 if(!(Test-CoopItalianLabel $Record.ItalianStatus) -or $Record.ItalianStatus -cne $Package.ItalianStatus){
  $Sample.PeerStatus='mismatch'
  return
 }
 if($Record.Role -ceq 'Guest'){
  $Sample.HostNickname=$Record.ExpectedHost
  $Sample['GarageRevision']=''
  $Sample.ExpectedPlayers=$Record.ExpectedPlayers
  $Sample.LobbySession=$Record.ExpectedSession
  $Sample.HostDifficulty=$null
  $Sample.PeerStatus='unavailable'
  try{
   $request=@{Protocol=1;Kind='hello';ExpectedSession=$Record.ExpectedSession;Nickname=$Record.Nickname
              Version=$Package.Version;Compatibility=$Package.Compatibility;ItalianStatus=$Package.ItalianStatus}
   if(Test-CoopLauncherRtt $previous){$request['LauncherRttMs']=$previous}
   $elapsed=[Diagnostics.Stopwatch]::StartNew()
   $reply=Invoke-CoopPeerQuery ([string]$Record.HostAddress) $request
   $elapsed.Stop()
   $Sample.PeerStatus=Get-CoopJoinStatus $reply $Package.Compatibility $Record.Nickname -ExpectedSession $Record.ExpectedSession -ExpectedHost $Record.ExpectedHost -ExpectedPlayers $Record.ExpectedPlayers -Version $Package.Version -ItalianStatus $Package.ItalianStatus
   if($Sample.PeerStatus -ceq 'compatible'){
    $Sample.Players=@($reply.Players)
    if(Test-CoopLauncherRtt $elapsed.ElapsedMilliseconds){
     $Sample.LauncherRttMs=$elapsed.ElapsedMilliseconds
     foreach($player in $Sample.Players){
      if($player.Nickname -ceq $Record.Nickname -and $player -is [Collections.IDictionary]){
       $player['LauncherRttMs']=$Sample.LauncherRttMs
      }
     }
    }
    $Sample.Phase=$reply.Phase
    $Sample.HostDifficulty=$reply.Difficulty
    if($reply.GarageRevision -is [string] -and $reply.GarageRevision -cmatch '\A[0-9a-f]{32}\z'){
     $Sample['GarageRevision']=$reply.GarageRevision
    }
   }
  }catch{$Sample.PeerStatus='unavailable';$Sample.Players=@();$Sample.Phase=$null}
 }elseif($Record.Role -ceq 'Host'){
  try{Set-CoopLobbyPhase $State (Read-CoopJsonObject $SessionFile) $Record}catch{$State.Phase='waiting'}
  $request=@{Protocol=1;Kind='probe';Nickname=$Record.Nickname;Version=$Package.Version;Compatibility=$Package.Compatibility;ItalianStatus=$Package.ItalianStatus}
  $reply=Invoke-CoopPeerRequest $State $request '127.0.0.1' $When
  $Sample.HostNickname=$State.Nickname
  $Sample.LobbySession=$State.Session
  $Sample.ExpectedPlayers=$State.MaxPlayers
  $Sample.RecentMismatch=$State.MismatchAt -and ($When-$State.MismatchAt).TotalSeconds -ge 0 -and ($When-$State.MismatchAt).TotalSeconds -le 12
  if($Listening){
   $Sample.Players=@($reply.Players);$Sample.PeerStatus=$reply.Status;$Sample.Phase=$reply.Phase
  }else{$Sample.PeerStatus='port-unavailable'}
 }
 # A verified running subset can keep playing. The optional cars require
 # a current, complete, same-installation roster on every sample.
 if($Sample.Phase -ceq 'running' -and $Sample.PeerStatus -ceq 'compatible' -and
    $Sample.ExpectedPlayers -in 2,3,4 -and (Test-CoopItalianRoster $Sample.Players $Sample.ItalianStatus)){
  $room=Get-CoopLobbyStatus $Sample $Sample.ExpectedPlayers $When
  $Sample.ItalianReady=[bool]($room.Fresh -and $room.Stamp -and $room.Count -eq $Sample.ExpectedPlayers)
 }
}

function Get-CoopJoinError([string]$Reason,[string]$Language){
 $de=$Language -eq 'de'
 switch($Reason){
  'duplicate-name' {if($de){return 'Dieser Spielername ist schon vergeben. Wähle einen anderen Namen.'}elseif($Language -eq 'ru'){return 'Это имя уже занято. Выберите другое.'}elseif($Language -eq 'es'){return 'Este nombre ya está en uso. Elige otro.'}elseif($Language -eq 'pt'){return 'Este nome já está em uso. Escolha outro.'}else{return 'This player name is already in use. Choose a different name.'}}
  'full' {if($de){return 'Die Runde ist voll oder bereits gestartet. Bitte den Host um eine neue Runde mit passender Spielerzahl.'}elseif($Language -eq 'ru'){return 'Все места заняты или игра уже началась. Попросите хоста создать сеанс с нужным числом игроков.'}elseif($Language -eq 'es'){return 'La sesión está llena o ya ha empezado. Pide al anfitrión que cree otra con el número correcto de jugadores.'}elseif($Language -eq 'pt'){return 'A sessão está lotada ou já começou. Peça ao anfitrião para criar outra com o número certo de jogadores.'}else{return 'The session is full or already started. Ask the host to start a new session with the right player count.'}}
  'mismatch' {if($de){return 'Die installierten Pakete unterscheiden sich. Nutze genau das Paket des Hosts und tritt erneut bei.'}elseif($Language -eq 'ru'){return 'Установлены разные пакеты. Используйте тот же пакет, что и хост, и войдите снова.'}elseif($Language -eq 'es'){return 'Los paquetes instalados son distintos. Usa el mismo que el anfitrión y vuelve a unirte.'}elseif($Language -eq 'pt'){return 'Os pacotes instalados são diferentes. Use o mesmo pacote do anfitrião e entre de novo.'}else{return 'The installed packages differ. Use the same package as the host and join again.'}}
  'address-busy' {if($de){return 'Diese Gast-IP ist noch belegt. Schließe die alte Sitzung und versuche es nach 12 Sekunden erneut.'}elseif($Language -eq 'ru'){return 'Этот IP-адрес гостя ещё занят. Закройте прошлый сеанс и повторите попытку через 12 секунд.'}elseif($Language -eq 'es'){return 'La IP del invitado sigue en uso. Cierra la sesión anterior y vuelve a intentarlo en 12 segundos.'}elseif($Language -eq 'pt'){return 'O IP do convidado ainda está em uso. Feche a sessão anterior e tente de novo em 12 segundos.'}else{return 'This guest IP is still in use. Close the old session and try again after 12 seconds.'}}
  'ended' {if($de){return 'Diese Sitzung wurde beendet. Starte eine neue Runde.'}elseif($Language -eq 'ru'){return 'Сеанс завершён. Начните новый сеанс.'}elseif($Language -eq 'es'){return 'La sesión ha terminado. Inicia otra.'}elseif($Language -eq 'pt'){return 'A sessão terminou. Inicie outra.'}else{return 'This session has ended. Start a new session.'}}
  'session-changed' {if($de){return 'Der Host hat die Sitzung gewechselt. Tritt erneut bei.'}elseif($Language -eq 'ru'){return 'Хост сменил сеанс. Войдите снова.'}elseif($Language -eq 'es'){return 'El anfitrión ha cambiado de sesión. Vuelve a unirte.'}elseif($Language -eq 'pt'){return 'O anfitrião mudou de sessão. Entre de novo.'}else{return 'The host changed sessions. Join again.'}}
  default {if($de){return 'Der Host hat deine Anmeldung nicht bestätigt. Tritt erneut bei.'}elseif($Language -eq 'ru'){return 'Хост не подтвердил ваш вход. Войдите снова.'}elseif($Language -eq 'es'){return 'El anfitrión no confirmó tu entrada. Vuelve a unirte.'}elseif($Language -eq 'pt'){return 'O anfitrião não confirmou sua entrada. Entre de novo.'}else{return 'The host did not confirm your entry. Join again.'}}
 }
}

function Test-CoopPeerVersion {
 param([Parameter(Mandatory)][string]$PackageDirectory,[Parameter(Mandatory)][string]$HostAddress,[Parameter(Mandatory)][string]$Nickname,[int]$Port=25212,[switch]$GuestStart,[string]$Language='en',[string]$GameDirectory,$CheckedStatus)
 $compat=if($PSBoundParameters.ContainsKey('CheckedStatus')){
  Get-CoopCompatibility $PackageDirectory -CheckedStatus $CheckedStatus -Language $Language
 }else{Get-CoopCompatibility $PackageDirectory -GameDirectory $GameDirectory -Language $Language}
 $request=[ordered]@{Protocol=1;Kind='probe';Nickname=$Nickname;Version=$compat.Version;Compatibility=$compat.Compatibility;ItalianStatus=$compat.ItalianStatus}
 if($GuestStart){$request.CheckName=$true}
 $reply=Invoke-CoopPeerQuery $HostAddress $request $Port
 if($GuestStart){
  $result=Get-CoopJoinStatus $reply $compat.Compatibility $Nickname -Version $compat.Version -ItalianStatus $compat.ItalianStatus
  if($result -ceq 'mismatch'){throw (Get-CoopBuildMessage $compat $reply $Language)}
  if($result -ne 'compatible'){throw (Get-CoopJoinError $result $Language)}
  return $reply
 }
 if(!(Test-CoopItalianLabel $reply.ItalianStatus) -or $reply.ItalianStatus -cne $compat.ItalianStatus -or
    !(Test-CoopItalianRoster $reply.Players $compat.ItalianStatus) -or $reply.Protocol -ne 1 -or $reply.Version -cne $compat.Version -or $reply.Compatibility -cne $compat.Compatibility -or $reply.Status -cne 'compatible'){
  throw (Get-CoopBuildMessage $compat $reply $Language)
 }
 return $reply
}
function Assert-CoopPeerPortAvailable {
 param([int]$Port=25212)
 $listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Any,$Port)
 try{$listener.Start(1)}catch{throw $(if($script:CoopLanguage -eq 'de'){'Launcher-Sitzungsport ist bereits belegt (TCP 25212).'}elseif($script:CoopLanguage -eq 'ru'){'Порт сеанса лаунчера уже занят (TCP 25212).'}elseif($script:CoopLanguage -eq 'es'){'El puerto de sesión del lanzador ya está en uso (TCP 25212).'}elseif($script:CoopLanguage -eq 'pt'){'A porta de sessão do inicializador já está em uso (TCP 25212).'}else{'Launcher session port already in use (TCP 25212).'})}finally{$listener.Stop()}
}
function Test-CoopSessionProcess {
 param([Parameter(Mandatory)]$Record)
 try{$p=Get-Process -Id ([int]$Record.Id) -ErrorAction Stop;return $p.ProcessName -eq 'Need For Speed The Run' -and $p.StartTime.ToUniversalTime().Ticks -eq [long]$Record.StartTicks}catch{return $false}
}
function Write-CoopDiagnosticEvent {
 param([Parameter(Mandatory)][string]$Directory,[Parameter(Mandatory)][System.Collections.IDictionary]$Event,[int]$MaxBytes=2MB)
 # Count the actual UTF-8 bytes, including LF, before changing any files.
 $line=(ConvertTo-Json -InputObject $Event -Compress -Depth 6)+"`n"
 $utf8=[Text.UTF8Encoding]::new($false)
 $bytes=$utf8.GetByteCount($line)
 if($bytes -gt $MaxBytes){throw [IO.InvalidDataException]::new()}
 $path=[IO.Path]::Combine($Directory,'events.jsonl')
 $current=[IO.FileInfo]::new($path)
 if(!$current.Exists){
  [void][IO.Directory]::CreateDirectory($Directory)
 }elseif($current.Length+$bytes -gt $MaxBytes){
  $previous=[IO.Path]::Combine($Directory,'events.1.jsonl')
  if([IO.File]::Exists($previous)){
   [IO.File]::Replace($path,$previous,[IO.Path]::Combine($Directory,'events.2.jsonl'))
  }else{
   [IO.File]::Move($path,$previous)
  }
 }
 [IO.File]::AppendAllText($path,$line,$utf8)
}

# LAN host search (Claude 17.11.2026): guests broadcast one small UDP 'discover' datagram, a running host helper answers
# with nickname, package version and compatibility hash. Replies are untrusted: only an IPv4 sender address and bounded
# fields are used; the guest still runs the normal TCP version check before starting.
$script:CoopDiscoveryPort=25215
function New-CoopDiscoveryReply {
 param([Parameter(Mandatory)][System.Collections.IDictionary]$State)
 $players=1+@($State.Peers.Values).Count
 return [ordered]@{Protocol=1;Kind='host';Nickname=[string]$State.Nickname;Version=[string]$State.Version;Compatibility=[string]$State.Compatibility;ItalianStatus=$State.ItalianStatus;Players=$players;MaxPlayers=[int]$State.MaxPlayers}
}
function Receive-CoopDiscovery {
 param([Parameter(Mandatory)]$Udp,[Parameter(Mandatory)][System.Collections.IDictionary]$State)
 $count=0
 while($count -lt 8 -and $Udp.Available -gt 0){
  $count++;$remote=[Net.IPEndPoint]::new([Net.IPAddress]::Any,0)
  try{
   $data=$Udp.Receive([ref]$remote)
   if($data.Length -gt 512){continue}
   $request=ConvertFrom-Json -InputObject ([Text.Encoding]::UTF8.GetString($data)) -AsHashtable -Depth 3
   if($request.Protocol -ne 1 -or $request.Kind -ne 'discover'){continue}
   $reply=[Text.Encoding]::UTF8.GetBytes((New-CoopDiscoveryReply $State|ConvertTo-Json -Compress -Depth 3))
   [void]$Udp.Send($reply,$reply.Length,$remote)
  }catch{}
 }
}
function Find-CoopHosts {
 param([string]$PackageDirectory,[string]$Target='255.255.255.255',[int]$Port=$script:CoopDiscoveryPort,[int]$TimeoutMs=1500,[string]$GameDirectory)
 $local=if($PackageDirectory){Get-CoopCompatibility $PackageDirectory -GameDirectory $GameDirectory}else{$null}
 $udp=[Net.Sockets.UdpClient]::new(0);$udp.EnableBroadcast=$true;$found=[ordered]@{}
 try{
  $request=[Text.Encoding]::UTF8.GetBytes((@{Protocol=1;Kind='discover'}|ConvertTo-Json -Compress))
  [void]$udp.Send($request,$request.Length,$Target,$Port)
  $end=[datetime]::UtcNow.AddMilliseconds($TimeoutMs)
  while([datetime]::UtcNow -lt $end){
   if($udp.Available -le 0){Start-Sleep -Milliseconds 30;continue}
   $remote=[Net.IPEndPoint]::new([Net.IPAddress]::Any,0)
   try{$data=$udp.Receive([ref]$remote)}catch{continue}
   if($data.Length -gt 1024 -or $remote.Address.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork){continue}
   try{$r=ConvertFrom-Json -InputObject ([Text.Encoding]::UTF8.GetString($data)) -AsHashtable -Depth 3}catch{continue}
   if($r.Protocol -ne 1 -or $r.Kind -ne 'host' -or [string]$r.Nickname -notmatch '^[A-Za-z0-9_-]{1,16}$'){continue}
   $address=$remote.Address.ToString()
   $found[$address]=[ordered]@{Address=$address;Nickname=[string]$r.Nickname;Version=([string]$r.Version).Substring(0,[Math]::Min(64,([string]$r.Version).Length));
    Compatible=($null -ne $local -and (Test-CoopItalianLabel $r.ItalianStatus) -and $r.ItalianStatus -ceq $local.ItalianStatus -and $r.Compatibility -is [string] -and $r.Compatibility -ceq $local.Compatibility);Players=[int]$r.Players;MaxPlayers=[int]$r.MaxPlayers}
  }
 }finally{$udp.Dispose()}
 return @($found.Values)
}
