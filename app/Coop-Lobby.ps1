#requires -Version 7.0
# Launcher contacts are not proof of native game connection or mission loading.

function Get-CoopItalianWarning([string]$Language=$script:CoopLanguage,[switch]$Incomplete){
 if($Incomplete){
  switch($Language){
   'de' {return 'Italian Pack unvollständig oder nicht lesbar. Bitte prüfe den Spielordner und repariere oder entferne das Paket vor dem Koop-Start.'}
   'ru' {return 'Italian Pack установлен не полностью или недоступен. Проверьте папку игры и восстановите или удалите пакет перед совместной игрой.'}
   'es' {return 'Italian Pack incompleto o ilegible. Revisa la carpeta del juego y repara o quita el paquete antes de jugar en cooperativo.'}
   'pt' {return 'Italian Pack incompleto ou ilegível. Confira a pasta do jogo e repare ou remova o pacote antes do modo cooperativo.'}
   default {return 'Italian Pack is incomplete or unreadable. Check the game folder and repair or remove the pack before starting co-op.'}
  }
 }
 switch($Language){
  'de' {return 'Alle brauchen denselben Launcher. Verwendet entweder alle den Community Patch 1.2.0 (Italian Pack) oder alle das Basisspiel.'}
  'ru' {return 'Всем нужен один и тот же лаунчер. Установите Italian Pack 1.2.0 на всех ПК или играйте все без него.'}
  'es' {return 'Todos necesitan el mismo lanzador. Usad Italian Pack 1.2.0 en todos los equipos o jugad todos sin él.'}
  'pt' {return 'Todos precisam do mesmo inicializador. Usem o Italian Pack 1.2.0 em todos os PCs ou joguem todos sem ele.'}
  default {return 'Use the same launcher on all PCs. Everyone must use Community Patch 1.2.0 (Italian Pack) or everyone must play without it.'}
 }
}
function Test-CoopItalianLabel($Value){
 return $Value -is [string] -and $Value -cmatch '\A(base|it120)\z'
}
function Test-CoopItalianRoster($People,$Label){
 if(!(Test-CoopItalianLabel $Label) -or $People -isnot [array] -or $People.Count -lt 1 -or $People.Count -gt 4){return $false}
 foreach($row in $People){
  if(!(Test-CoopItalianLabel $row.ItalianStatus) -or $row.ItalianStatus -cne $Label){return $false}
 }
 return $true
}

function Test-CoopLobbyName($Name){
 return $Name -is [string] -and $Name -cmatch '\A[A-Za-z0-9_-]{1,16}\z' -and $Name -inotmatch '^DICE-'
}

# Shared by the lobby, launcher and garage. Display data never authorizes a start.
function Get-CoopDashText([string]$Key,[string]$Language=$script:CoopLanguage){
    $index=switch($Language){'de'{0} 'ru'{2} 'es'{3} 'pt'{4} default{1}}
    $strings=@{
        contact=@('KONTAKT','CONTACT','СВЯЗЬ','CONTACTO','CONTATO')
        game=@('SPIEL BEREIT','GAME READY','ИГРА ГОТОВА','JUEGO LISTO','JOGO PRONTO')
        unknown=@('Unbekannt','Unknown','Неизвестно','Sin datos','Sem dados')
        missing=@('Fehlt','Lost','Нет','Perdido','Perdido')
        wait=@('Wartet','Waiting','Ждём','En espera','Aguarda')
        hint=@('RTT misst die Antwort des Host-Launchers. Der Spielserver startet erst nach Freigabe.',
            'RTT measures host launcher response time. The game server starts after approval.',
            'RTT — время ответа лаунчера хоста. Сервер игры запустится после подтверждения.',
            'RTT mide la respuesta del lanzador. El servidor del juego arranca tras la aprobación.',
            'RTT mede a resposta do inicializador. O servidor só inicia após a confirmação.')
        save=@('Lokal merken','Save locally','Сохранить на ПК','Guardar en este PC','Salvar neste PC')
        saved=@('Gespeichert','Saved','Сохранено','Guardado','Salvo')
        failed=@('Speichern fehlgeschlagen','Save failed','Ошибка сохранения','Error al guardar','Erro ao salvar')
        players=@('Mitspieler auf diesem PC','Players on this PC','Игроки на этом ПК','Jugadores en este PC','Jogadores neste PC')
        catchup=@('Nachholen bei Rückstand','Catch-up when trailing','При отставании','Recuperar distancia','Recuperar distância')
        normal=@('Standard','Default','Обычно','Normal','Padrão')
        disabled=@('Aus','Off','Выкл.','Desactivado','Desativado')
        catchTip=@('Dein Abstand zum Szenenwagen nach einer bewegten Szene. Stehen gebliebene Wagen werden weiter nachgeholt.',
            'Your gap to the scene car after a moving scene. Stopped cars are still recovered.',
            'Расстояние до машины после сцены в движении. Остановившиеся машины всё равно подтягиваются.',
            'Distancia al coche de la escena tras una secuencia en movimiento. Los coches parados se siguen recuperando.',
            'Distância ao carro da cena após uma sequência em movimento. Carros parados continuam sendo recuperados.')
        setup=@('Nächster Start','Next launch','Следующий запуск','Próximo inicio','Próximo início')
        fromHost=@('Gruppe und Schwierigkeit vom Host','Party and difficulty set by host','Группа и сложность задаются хостом','Grupo y dificultad del anfitrión','Grupo e dificuldade do anfitrião')
        solo=@('Einzelspieler','Single player','Одиночная игра','Un jugador','Um jogador')
        local=@('Persönlich','Personal','Лично','Personal','Pessoal')
        ping=@('Launcher-RTT zum Host','Host launcher RTT','RTT лаунчера хоста','RTT del lanzador del anfitrión','RTT do inicializador do anfitrião')
        quick=@('Kurz','Quick','Быстро','Rápida','Rápida')
        fair=@('Mittel','Moderate','Средне','Media','Média')
        slow=@('Langsam','Slow','Медленно','Lenta','Lenta')
        accepted=@('Für nächsten Start vorgemerkt','Requested for next start','Запрос на следующий старт','Solicitado para la próxima salida','Pedido para a próxima largada')
        keepOpen=@('Für die nächste Etappe beide Garagen offen lassen.','Keep both garages open for the next stage.',
            'Не закрывайте оба гаража до следующего этапа.','Dejad ambos garajes abiertos para la próxima etapa.',
            'Mantenham ambas as garagens abertas para a próxima etapa.')
        desired=@('Wunsch','Choice','Выбор','Elección','Escolha')
        spawned=@('Letzter Start','Last spawn','Последний старт','Última salida','Última largada')
        story=@('Die Story kann ein Fahrzeug vorgeben.','The story may require a specific car.',
            'Сюжет может задать машину.','La historia puede imponer un coche.','A história pode exigir um carro.')
        retry=@('Wahl neu laden','Reload choice','Вернуть выбор','Recuperar elección','Rever escolha')
        same=@('Bestätigt','Confirmed','Подтверждено','Confirmado','Confirmado')
        differs=@('Abweichung','Different car','Не совпадает','Diferente','Diferente')
    }
    return $strings[$Key][$index]
}

function Test-CoopLauncherRtt($Value){
    return ($Value -is [int] -or $Value -is [long]) -and $Value -ge 0 -and $Value -le 15000
}

function Format-CoopLauncherRtt($Value,[string]$Language){
    if(!(Test-CoopLauncherRtt $Value)){return '—'}
    # Includes the host's 200 ms poll loop. These bands describe launcher response only.
    $band=if($Value -le 250){'quick'}elseif($Value -le 600){'fair'}else{'slow'}
    return ('{0} ms · {1}' -f $Value,(Get-CoopDashText $band $Language))
}

function Get-CoopRoomRows($Ui,$View,[string]$Role,[string]$Language){
    $tick=Get-CoopLobbyTick
    if(!$Ui.Recent -or ($View.Session -and $Ui.Room -cne $View.Session) -or $View.Close){
        $Ui.Recent=@{}
        $Ui.Room=$View.Session
    }
    $present=@{}
    if($View.Stamp -and !$View.Close){
        foreach($player in $View.Players){
            $key=$player.Role+'/'+$player.Nickname
            $present[$key]=$true
            $address=if($player.Role -ceq 'Host'){$Ui.HostIp}else{$player.Address}
            $entry=@{Key=$key;Name=$player.Nickname;Address=$address;Role=$player.Role;Own=($View.Own -ceq $player.Nickname)
                Tick=$tick;Age=[double]$View.ContactAge[$key];Live=$true;Rtt=$player.LauncherRttMs}
            $Ui.Recent[$key]=$entry
            if($Role -ceq 'Host' -and $Ui.StartWindow -and
               $Ui.StartWindow.First[$key] -ge ([datetime]$player.SeenAt).ToUniversalTime().Ticks){$entry.Live=$false}
            $entry
        }
    }
    # Keep only the most recent missing players for empty seats. Never put them into View.Players.
    $free=$View.Expected-$present.psbase.Count
    foreach($row in @($Ui.Recent.psbase.Values|Sort-Object Tick -Descending)){
        if($present[$row.Key]){continue}
        if($free -le 0 -or $tick -lt $row.Tick){$Ui.Recent.Remove($row.Key);continue}
        $lost=$row.Clone()
        $lost.Age+=($tick-$row.Tick)/1000.0
        $lost.Live=$false
        $lost.Lost=$true
        $lost.Rtt=$null
        if($lost.Age -gt 120){$Ui.Recent.Remove($row.Key);continue}
        $free--
        $lost
    }
}

function Set-CoopRoomRows($Ui,$View,[string]$Role,[string]$Language){
    $de=$Language -ceq 'de'
    $rows=@(Get-CoopRoomRows $Ui $View $Role $Language)
    $items=$Ui.List.Items
    $previous=$Ui.RoomRows
    $selected=$Ui.List.SelectedIndex
    $Ui.RoomRows=$rows
    $index=0
    foreach($player in $rows){
        $label=if($player.Role -ceq 'Guest'){if($de){'Gast'}elseif($Language -eq 'ru'){'Гость'}elseif($Language -eq 'es'){'Invitado'}elseif($Language -eq 'pt'){'Convidado'}else{'Guest'}}
               elseif($Language -eq 'ru'){'Хост'}elseif($Language -eq 'es'){'Anfitrión'}elseif($Language -eq 'pt'){'Anfitrião'}else{'Host'}
        if($player.Own){$label+=' •'}
        $ip=if($Role -ceq 'Host' -and !$player.Own){$player.Address}else{'—'}
        $ack=if($player.Lost){Get-CoopDashText missing $Language}elseif(!$player.Live){Get-CoopDashText wait $Language}else{'OK'}
        $seen=$ack+' · '+[int][Math]::Floor($player.Age)+' s'
        $rtt=if($player.Role -ceq 'Guest'){Format-CoopLauncherRtt $player.Rtt $Language}else{'—'}
        $row=@($player.Name,$label,$ip,$seen,$rtt,(Get-CoopDashText unknown $Language)) -join ' — '
        if($items.Count -le $index){[void]$items.Add($row)}
        elseif($items[$index] -cne $row){$items[$index]=$row}
        $index++
    }
    while($items.Count -gt $index){$items.RemoveAt($items.Count-1)}
    if($null -ne $selected -and $selected -ge 0 -and
       ($selected -ge $rows.Count -or !$previous -or $previous[$selected].Key -cne $rows[$selected].Key -or
        $previous[$selected].Address -cne $rows[$selected].Address)){$Ui.List.SelectedIndex=-1}
    if($Ui.Remember){Update-CoopRememberButton $Ui $Language}
}

function Update-CoopRememberButton($Ui,[string]$Language){
    $i=$Ui.List.SelectedIndex
    $entry=if($i -ge 0 -and $i -lt $Ui.RoomRows.Count){$Ui.RoomRows[$i]}
    $Ui.Remember.Enabled=[bool]($entry -and !$entry.Lost -and !$entry.Own -and $entry.Address)
    $caption=if($entry -and $Ui.Saved -ceq ($entry.Key+'/'+$entry.Address)){'saved'}else{'save'}
    $Ui.Remember.Text=Get-CoopDashText $caption $Language
}

function Save-CoopRoomPlayer($Entry,$View,[string]$Path,[string]$HostIp){
    if(!$View.Stamp -or $View.Close -or !$Entry -or $Entry.Own -or $Entry.Lost -or
       $Entry.Name -ieq $View.Own -or !(Test-CoopLobbyName $Entry.Name)){return $false}
    $match=@($View.Players|Where-Object {$_.Nickname -ceq $Entry.Name -and $_.Role -ceq $Entry.Role})
    if($match.Count -ne 1){return $false}
    $ip=if($Entry.Role -ceq 'Host'){$HostIp}else{$match[0].Address}
    . (Join-Path $PSScriptRoot 'Coop-LauncherSettings.ps1')
    if($Entry.Address -cne $ip -or !(Test-CoopFavoriteIp $ip)){return $false}
    $data=Read-CoopJsonObject $Path
    $list=@(Add-CoopHostFavorite $data.HostFavorites $Entry.Name $ip)
    Merge-CoopJsonObject $Path @{HostFavorites=$list}
    return $true
}

function Get-CoopLobbyStatus {
 param($Status,[ValidateRange(1,4)][int]$Expected,[datetime]$Now=[datetime]::UtcNow)
 # The garage also consumes Fresh and Players. A partial set must remain visible after launch.
 $view=[ordered]@{Players=@();ContactAge=@{};Count=0;Expected=$Expected;Fresh=$false;CanStart=$false;CanJoin=$false
     Reason='waiting';Close=$false;Session='';Stamp='';Own='';Source='launcher-contacts-not-native-game'}
 if(!$Status -or $Status.Active -isnot [bool] -or !$Status.Active -or !$Status.UpdatedAt){return $view}
 try{
  $age=($Now.ToUniversalTime()-([datetime]$Status.UpdatedAt).ToUniversalTime()).TotalSeconds
 }catch{return $view}
 if($age -lt 0 -or $age -gt 12){$view.Reason='stale';return $view}
 $view.Fresh=$true
 if($Status.PeerStatus -isnot [string] -or $Status.PeerStatus -cne 'compatible'){
  if($Status.PeerStatus -is [string]){$view.Reason=$Status.PeerStatus}
  return $view
 }
 $view.Reason='invalid'
 if($Status.Role -isnot [string] -or $Status.Role -cnotin @('Host','Guest') -or
    !(Test-CoopLobbyName $Status.Nickname) -or $Status.Version -isnot [string] -or !$Status.Version){return $view}
 $view.Own=$Status.Nickname
 if(!(Test-CoopItalianRoster $Status.Players $Status.ItalianStatus)){$view.Reason='mismatch';return $view}
 $all=@($Status.Players)
 $hosts=@($all|Where-Object {$_.Role -ceq 'Host'})
 if($hosts.Count -ne 1 -or $all.Count -gt 4 -or !$hosts[0].SeenAt){return $view}
 $hostName=if($Status.Role -ceq 'Host'){$Status.Nickname}else{$Status.HostNickname}
 if(!(Test-CoopLobbyName $hostName) -or $hosts[0].Nickname -cne $hostName){return $view}
 # On a guest, peer times all belong to the host clock. Compare to the host's own
 # timestamp in this reply and add the age of the locally received sample.
 try{$reference=([datetime]$hosts[0].SeenAt).ToUniversalTime()}catch{return $view}
 $endpoints=@{};$names=@{};$ambiguous=@{};$invalid=$false;$wrongVersion=$false
 foreach($person in $all){
  if(!$person.SeenAt -or $person.Role -isnot [string] -or $person.Role -cnotin @('Host','Guest') -or
     !(Test-CoopLobbyName $person.Nickname)){$invalid=$true;continue}
  try{$seen=([datetime]$person.SeenAt).ToUniversalTime()}catch{$invalid=$true;continue}
  if($Status.Role -ceq 'Guest'){
   $elapsed=($reference-$seen).TotalSeconds
   if($elapsed -lt 0){$invalid=$true;continue}
   $elapsed+=$age
  }else{$elapsed=($Now.ToUniversalTime()-$seen).TotalSeconds}
  if($elapsed -lt 0){$invalid=$true;continue}
  if($elapsed -gt 12){continue}
  if($person.Version -isnot [string] -or $person.Version -cne $Status.Version){$wrongVersion=$true;continue}
  if($person.Role -ceq 'Guest'){
   $ip=$null
   if($person.Address -isnot [string] -or ![Net.IPAddress]::TryParse($person.Address,[ref]$ip) -or
      $ip.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork -or $ip.ToString() -cne $person.Address){
    $invalid=$true;continue
   }
   if($endpoints[$person.Address]){$view.Reason='address-busy';return $view}
   $endpoints[$person.Address]=$true
  }
  $name=$person.Nickname
  if($names.ContainsKey($name)){$ambiguous[$name]=$true}
  $view.ContactAge[$person.Role+'/'+$name]=$elapsed
  $names[$name]=$person
 }
 foreach($name in $ambiguous.psbase.Keys){$names.Remove($name)}
 if($wrongVersion){$view.Reason='mismatch'}
 if(!$names.ContainsKey($hostName)){return $view}
 $view.Players=@($names[$hostName])+@($names.psbase.Values|Where-Object {$_.Role -ceq 'Guest'}|Sort-Object Nickname)
 $view.Count=$view.Players.Count
 if($wrongVersion){return $view}
 if($ambiguous.psbase.Count){$view.Reason='duplicate-list';return $view}
 if($invalid -or $view.Count -gt $Expected -or !$names.ContainsKey($Status.Nickname)){return $view}
 $mine=$names[$Status.Nickname]
 if($mine.Nickname -cne $Status.Nickname -or $mine.Role -cne $Status.Role){return $view}
 $view.Session=$Status.LobbySession
 if($Status.Phase -isnot [string] -or $Status.Phase -cnotin @('waiting','running')){return $view}
 if($view.Session -isnot [string] -or $view.Session -cnotmatch '\A[a-f0-9]{32}\z'){return $view}
 if(($Status.ExpectedPlayers -isnot [int] -and $Status.ExpectedPlayers -isnot [long]) -or $Status.ExpectedPlayers -ne $Expected){return $view}
 $view.Stamp=$view.Session+'/'+$Expected+'/'+(@($view.Players|ForEach-Object {$_.Nickname+'@'+$_.Address}) -join '/')
 if($Status.Role -ceq 'Guest' -and $Status.Phase -ceq 'running'){
  # running is issued to the approved guests only. Losing another guest after approval
  # must not strand the remaining members. Own host and guest confirmations still apply.
  $view.CanJoin=$true;$view.Reason='running'
 }elseif($view.Count -ne $Expected){
  $view.Reason='missing'
  if($Status.Role -ceq 'Host' -and $Status.RecentMismatch -eq $true){$view.Reason='recent-mismatch'}
 }elseif($Status.Role -ceq 'Host' -and $Status.Phase -ceq 'waiting'){
  $view.CanStart=$true;$view.Reason='ready'
 }elseif($Status.Role -ceq 'Guest' -and $Status.Phase -ceq 'waiting'){$view.Reason='await-host'}
 return $view
}

function Get-CoopQteTargets($Cache,[string]$SessionFile,$Record,[int]$Port,[datetime]$Now){
 # The worker may start before the host clicks Start. Keep the approved identities
 # for this process only. Contact age is rechecked even when a status read fails.
 try{
  if(!$Cache.Grant){
   $latest=Get-Content -LiteralPath $SessionFile -Raw -ErrorAction Stop|ConvertFrom-Json -AsHashtable -ErrorAction Stop
   $grant=$latest.LobbyApproved
   if($Record.Role -cne 'Host' -or $latest.Role -cne 'Host' -or $latest.Status -cne 'running' -or
      $latest.Client.Id -ne $Record.Client.Id -or $latest.Client.StartTicks -ne $Record.Client.StartTicks -or
      $latest.Nickname -cne $Record.Nickname -or $latest.Version -cne $Record.Version -or
      $latest.MaxPlayers -ne $Record.MaxPlayers -or $grant.Host -cne $Record.Nickname -or
      $grant.Session -cnotmatch '\A[a-f0-9]{32}\z' -or $grant['Count'] -ne $Record.MaxPlayers -or
      $grant.Guests -isnot [array] -or $grant.Guests.Count -ne $Record.MaxPlayers-1){return}
   $Cache.Grant=$grant
  }
  try{
   $path=Join-Path (Split-Path -LiteralPath $SessionFile) 'session-status.json'
   $fresh=Get-Content -LiteralPath $path -Raw -ErrorAction Stop|ConvertFrom-Json -AsHashtable -ErrorAction Stop
   if($fresh -is [Collections.IDictionary]){$Cache.Sample=$fresh}
  }catch{}
  $row=$Cache.Sample
  if(!$row -or $row.Role -cne 'Host' -or $row.Nickname -cne $Record.Nickname -or $row.Version -cne $Record.Version -or
     $row.LobbyClientId -ne $Record.Client.Id -or $row.LobbyClientStartTicks -ne $Record.Client.StartTicks -or
     $row.GarageSession -cne $Cache.Grant.Session -or $row.LobbySession -cne $Cache.Grant.Session){return}
  # A status written while reading it must not appear to come from the future.
  if(!$PSBoundParameters.ContainsKey('Now')){$Now=[datetime]::UtcNow}
  $view=Get-CoopLobbyStatus $row $Record.MaxPlayers $Now
  if(!$view.Stamp -or $row.Phase -cne 'running'){return}
  $seen=@{}
  foreach($person in $view.Players){
   if($person.Role -cne 'Guest' -or $seen[$person.Address]){continue}
   foreach($guest in $Cache.Grant.Guests){
    if($guest.Nickname -cne $person.Nickname -or $guest.Address -cne $person.Address){continue}
    $ip=[Net.IPAddress]::Parse($person.Address)
    if($ip.GetAddressBytes()[0] -lt 224 -and !$ip.Equals([Net.IPAddress]::Any)){
     $seen[$person.Address]=$true
     [Net.IPEndPoint]::new($ip,$Port)
    }
    break
   }
  }
 }catch{return}
}

function Read-CoopLobbySnapshot {
 param([string]$SessionFile,[string]$StatusPath,[string]$Role,[int]$Expected)
 $empty=Get-CoopLobbyStatus $null $Expected
 try{
  $session=Read-CoopJsonObject $SessionFile
  if(!$session.Client -or $session.Status -cne 'client-started' -or !(Test-CoopSessionProcess $session.Client)){
   $empty.Reason='ended';$empty.Close=$true;return $empty
  }
  if($session.Role -isnot [string] -or $session.Role -cne $Role -or !(Test-CoopLobbyName $session.Nickname) -or
     $session.Version -isnot [string] -or !$session.Version){
   $empty.Reason='session-changed';return $empty
  }
  if($Role -ceq 'Guest'){
   # The hidden local host preference is unrelated to the count agreed with this host.
   $wanted=$session.ExpectedPlayers
   if(($wanted -isnot [int] -and $wanted -isnot [long]) -or $wanted -lt 2 -or $wanted -gt 4){
    $empty.Reason='invalid';return $empty
   }
   $empty.Expected=$wanted
  }else{
   if(($session.MaxPlayers -isnot [int] -and $session.MaxPlayers -isnot [long]) -or $session.MaxPlayers -ne $Expected){
    $empty.Reason='session-changed';return $empty
   }
   $wanted=$Expected
  }
  $status=Read-CoopJsonObject $StatusPath
  if(!$status.Count){return $empty}
  if($status.Role -isnot [string] -or $status.Role -cne $Role -or $status.Nickname -cne $session.Nickname -or
     $status.Version -cne $session.Version -or !$status.LobbyClientId -or !$status.LobbyClientStartTicks -or
     $status.LobbyClientId -ne $session.Client.Id -or $status.LobbyClientStartTicks -ne $session.Client.StartTicks){
   $empty.Reason='session-changed';return $empty
  }
  if($status.Active -is [bool] -and !$status.Active){$empty.Reason='ended';$empty.Close=$true;return $empty}
  $view=Get-CoopLobbyStatus $status $wanted
  if(!$view.Fresh){return $view}
  if($Role -ceq 'Guest'){
   if($status.PeerStatus -cin @('duplicate-name','full','mismatch','invalid','session-changed')){
    $view.Close=$true;return $view
   }
   if($status.PeerStatus -ceq 'compatible' -and ($session.ExpectedHost -cne $status.HostNickname -or
      $session.ExpectedSession -cne $status.LobbySession -or $session.ExpectedPlayers -ne $status.ExpectedPlayers)){
    $empty.Reason='session-changed';$empty.Close=$true;return $empty
   }
  }elseif($status.LobbySession -cne $status.GarageSession){
   $empty.Reason='session-changed';return $empty
  }
  return $view
 }catch{return $empty}
}

function Get-CoopLobbyMessage {
 param($View,[string]$Language)
 $de=$Language -ceq 'de'
 $missing=[Math]::Max(0,([int]$View.Expected-[int]$View.Count))
 $line=$(if($de){'Launcher bestätigt {0}/{1}. Es fehlen {2}.'}elseif($Language -eq 'ru'){'Лаунчер подтвердил {0}/{1}. Не хватает: {2}.'}elseif($Language -eq 'es'){'Jugadores confirmados en el lanzador: {0}/{1}. Por confirmar: {2}.'}elseif($Language -eq 'pt'){'Confirmações no inicializador: {0}/{1}. A confirmar: {2}.'}else{'Launcher confirmed {0}/{1}. Missing {2}.'}) -f $View.Count,$View.Expected,$missing
 if(!$missing){$line=$(if($de){'Launcher bestätigt {0}/{1}.'}elseif($Language -eq 'ru'){'Лаунчер подтвердил {0}/{1}.'}elseif($Language -eq 'es'){'Jugadores confirmados en el lanzador: {0}/{1}.'}elseif($Language -eq 'pt'){'Confirmações no inicializador: {0}/{1}.'}else{'Launcher confirmed {0}/{1}.'}) -f $View.Count,$View.Expected}
 elseif($de -and $missing -eq 1){$line='Launcher bestätigt {0}/{1}. Es fehlt 1.' -f $View.Count,$View.Expected}
 $tip=switch($View.Reason){
  'settling' {
   $format=switch($Language){
    'de' {'Spieler verbunden. Start in frühestens {0} s.'}
    'ru' {'Игроки подключены. До старта не менее {0} с.'}
    'es' {'Jugadores conectados. Espera al menos {0} s para iniciar.'}
    'pt' {'Jogadores conectados. Aguarde pelo menos {0} s para iniciar.'}
    default {'Players connected. Wait at least {0} s before starting.'}
   }
   $format -f $View.Remaining
  }
  'confirming' {
   switch($Language){
    'de' {'Warte auf die nächste Bestätigung aller Spieler.'}
    'ru' {'Ждём повторного подтверждения от всех игроков.'}
    'es' {'Esperando otra confirmación de todos los jugadores.'}
    'pt' {'Aguardando nova confirmação de todos os jogadores.'}
    default {'Waiting for all players to confirm again.'}
   }
  }
  'ready' {if($de){'Alle sind da. Du kannst starten.'}elseif($Language -eq 'ru'){'Все на месте. Можно начинать.'}elseif($Language -eq 'es'){'Ya están todos. Puedes empezar.'}elseif($Language -eq 'pt'){'Todos estão aqui. Pode começar.'}else{'Everyone is here. You can start.'}}
  'await-host' {if($de){'Warte auf den Start durch den Host.'}elseif($Language -eq 'ru'){'Ждём старта от хоста.'}elseif($Language -eq 'es'){'Esperando a que el anfitrión inicie la sesión.'}elseif($Language -eq 'pt'){'Aguardando o anfitrião iniciar a sessão.'}else{'Waiting for the host to start.'}}
  'running' {if($de){'Der Host hat die Runde gestartet.'}elseif($Language -eq 'ru'){'Хост начал сеанс.'}elseif($Language -eq 'es'){'El anfitrión ha iniciado la sesión.'}elseif($Language -eq 'pt'){'O anfitrião iniciou a sessão.'}else{'The host started the session.'}}
  'changed' {if($de){'Die Liste hat sich geändert. Prüfe sie und klicke erneut auf Starten.'}elseif($Language -eq 'ru'){'Список изменился. Проверьте его и снова нажмите «Начать».'}elseif($Language -eq 'es'){'La lista ha cambiado. Revísala y vuelve a pulsar «Iniciar».'}elseif($Language -eq 'pt'){'A lista mudou. Confira e clique em “Iniciar” de novo.'}else{'The list changed. Check it and click Start again.'}}
  'missing' {
   if($View.Count -eq 3 -and $View.Expected -eq 4){
    switch($Language){
     'de' {'Ihr seid zu dritt? Brecht ab. Der Host wählt bei „Erwartete Spieler“ 3 und startet neu.'}
     'ru' {'Играете втроём? Отмените запуск. Хосту нужно выбрать 3 игроков и начать заново.'}
     'es' {'¿Sois tres? Cancelad. El anfitrión debe elegir 3 jugadores y volver a iniciar.'}
     'pt' {'São três? Cancelem. O anfitrião deve escolher 3 jogadores e iniciar de novo.'}
     default {'Playing as three? Cancel. The host sets Expected players to 3 and starts again.'}
    }
   }elseif($View.Count -eq 2 -and $View.Expected -gt 2){
    if($de){'Für zwei Spieler abbrechen. Der Host wählt „Erwartete Spieler“ 2 und startet neu.'}
    elseif($Language -eq 'ru'){'Для игры вдвоём отмените запуск. Хосту нужно задать «Число игроков» равным 2 и начать заново.'}elseif($Language -eq 'es'){'Para jugar entre dos, cancela. El anfitrión debe poner «N.º de jugadores» en 2 y volver a iniciar.'}elseif($Language -eq 'pt'){'Para jogar em dupla, cancele. O anfitrião deve definir “Nº de jogadores” como 2 e iniciar de novo.'}else{'To play as two, cancel. The host sets Expected players to 2 and starts again.'}
   }elseif($de){'Warte auf die übrigen Spieler. Die gewählte Zahl schließt den Host ein.'}
   elseif($Language -eq 'ru'){'Ждём остальных игроков. Хост входит в выбранное число.'}elseif($Language -eq 'es'){'Espera a los demás. El número de jugadores incluye al anfitrión.'}elseif($Language -eq 'pt'){'Aguarde os outros jogadores. O total inclui o anfitrião.'}else{'Wait for the other players. The selected number includes the host.'}
  }
  'recent-mismatch' {if($de){'Ein Gast hat ein anderes Paket. Alle müssen dasselbe Paket nutzen, auch bei gleicher Versionsnummer.'}
                     elseif($Language -eq 'ru'){'У гостя другой пакет. Всем нужен один и тот же пакет, даже если номера версий совпадают.'}elseif($Language -eq 'es'){'Un invitado tiene otro paquete. Todos deben usar el mismo aunque coincidan los números de versión.'}elseif($Language -eq 'pt'){'Um convidado tem outro pacote. Todos precisam usar o mesmo pacote, ainda que as versões coincidam.'}else{'A guest has a different package. Use the same package even if the version numbers match.'}}
  'duplicate-list' {if($de){'Namen sind doppelt. Jeder Gast braucht einen eigenen Spielernamen.'}elseif($Language -eq 'ru'){'Имена повторяются. У каждого гостя должно быть своё имя.'}elseif($Language -eq 'es'){'Hay nombres repetidos. Cada invitado necesita un nombre distinto.'}elseif($Language -eq 'pt'){'Há nomes repetidos. Cada convidado precisa de um nome diferente.'}else{'Duplicate names. Each guest needs a distinct player name.'}}
  'address-busy' {if($de){'Eine Gast-IP ist schon belegt. Nach dem Schließen des alten Clients wird der Platz in 12 Sekunden frei.'}
                  elseif($Language -eq 'ru'){'IP гостя уже занят. Закройте старый клиент. Место освободится через 12 секунд.'}elseif($Language -eq 'es'){'La IP de un invitado ya está en uso. Cierra el cliente anterior. La plaza se liberará en 12 segundos.'}elseif($Language -eq 'pt'){'O IP de um convidado já está em uso. Feche o cliente anterior. A vaga será liberada em 12 segundos.'}else{'A guest IP is already in use. Close the old client. Its seat expires after 12 seconds.'}}
  'unavailable' {if($de){'Host nicht erreichbar. Falls er abgebrochen hat, brich ab und tritt seiner neuen Sitzung bei.'}
                 elseif($Language -eq 'ru'){'Хост недоступен. Если он прервал сеанс, нажмите «Отмена» и войдите в новый сеанс.'}elseif($Language -eq 'es'){'No se puede contactar con el anfitrión. Si canceló, cancela aquí y únete a la nueva sesión.'}elseif($Language -eq 'pt'){'O anfitrião está inacessível. Se ele cancelou a sessão, cancele aqui e entre na nova sessão.'}else{'Host unreachable. If the host cancelled, cancel here and join the new session.'}}
  'stale' {if($de){'Status veraltet. Warte auf die nächste Bestätigung.'}elseif($Language -eq 'ru'){'Статус устарел. Дождитесь нового подтверждения.'}elseif($Language -eq 'es'){'El estado ha caducado. Espera una nueva confirmación.'}elseif($Language -eq 'pt'){'O status expirou. Aguarde uma nova confirmação.'}else{'Status expired. Wait for fresh confirmation.'}}
  'port-unavailable' {if($de){'Der Lobby-Port ist belegt. Schließe eine frühere Sitzung und starte neu.'}
                      elseif($Language -eq 'ru'){'Порт лобби занят. Закройте предыдущий сеанс и попробуйте снова.'}elseif($Language -eq 'es'){'El puerto de la sala está ocupado. Cierra la sesión anterior e inténtalo de nuevo.'}elseif($Language -eq 'pt'){'A porta da sala está em uso. Encerre a sessão anterior e tente de novo.'}else{'The lobby port is busy. Close the previous session and try again.'}}
  'invalid' {if($de){'Prüfe Spielernamen, Rollen und Spielerzahl. Warte auf eine gültige Bestätigung.'}
             elseif($Language -eq 'ru'){'Проверьте имена, роли и число игроков. Дождитесь корректного подтверждения.'}elseif($Language -eq 'es'){'Revisa los nombres, los roles y el número de jugadores. Espera una confirmación válida.'}elseif($Language -eq 'pt'){'Confira os nomes, as funções e o número de jogadores. Aguarde uma confirmação válida.'}else{'Check player names, roles and the expected count. Wait for a valid confirmation.'}}
  'waiting' {if($de){'Warte auf den Sitzungsstatus.'}elseif($Language -eq 'ru'){'Ждём данных о сеансе.'}elseif($Language -eq 'es'){'Esperando el estado de la sesión.'}elseif($Language -eq 'pt'){'Aguardando o status da sessão.'}else{'Waiting for session status.'}}
  default {Get-CoopJoinError $View.Reason $Language}
 }
 return $line+[Environment]::NewLine+$tip
}

function Get-CoopLobbyTick {return [Environment]::TickCount64}

function Test-CoopLobbyStartWindow($Ui,$View){
 $nowMs=Get-CoopLobbyTick
 $last=$Ui.StartWindow
 $reset=(!$last -or $last.Stamp -cne $View.Stamp -or $nowMs -lt $last.Tick -or ($nowMs-$last.Tick) -gt 12000)
 $contacts=@{}
 $advanced=$true
 foreach($person in $View.Players){
  $key=$person.Role+'/'+$person.Nickname
  $seen=([datetime]$person.SeenAt).ToUniversalTime().Ticks
  $contacts[$key]=$seen
  if(!$reset){
   if(!$last.Latest.ContainsKey($key) -or $seen -lt $last.Latest[$key]){$reset=$true}
   elseif($seen -le $last.First[$key]){$advanced=$false}
  }
 }
 if($reset){
  $last=@{Stamp=$View.Stamp;Since=$nowMs;First=$contacts}
  $Ui.StartWindow=$last
 }
 $last.Tick=$nowMs
 $last.Latest=$contacts
 $left=12000-($nowMs-$last.Since)
 if($left -gt 0){
  $View.Reason='settling'
  $View['Remaining']=[int][Math]::Ceiling($left/1000.0)
  return $false
 }
 if(!$advanced){$View.Reason='confirming';return $false}
 return $true
}

function Update-CoopLobby {
 param($Ui,[string]$SessionFile,[string]$StatusPath,[string]$Role,[int]$Expected,[string]$Language,[switch]$Click)
 # Recheck the session, process and heartbeat age on every tick and every click.
 $Ui.Approved=$null
 try{
  $view=Read-CoopLobbySnapshot $SessionFile $StatusPath $Role $Expected
  $de=$Language -ceq 'de'
  $ready=($Role -ceq 'Host' -and $view.CanStart -and $view.Stamp -and !$view.Close)
  if($Role -ceq 'Host' -and $Expected -gt 1){
   if(!$ready){$Ui.StartWindow=$null}
   elseif(!(Test-CoopLobbyStartWindow $Ui $view)){$ready=$false}
  }
  $same=$ready -and $view.Stamp -ceq $Ui.Shown
  if(!$ready -and $Ui.Start.Enabled){$Ui.Start.Enabled=$false}
  if($ready){
   if(($Click -and !$same) -or ($Ui.LastReady -and $Ui.LastReady -cne $view.Stamp)){$Ui.Review=$true}
   $Ui.LastReady=$view.Stamp
   if($Ui.Review){$view.Reason='changed'}
  }
  Set-CoopRoomRows $Ui $view $Role $Language
  if($Ui.Capacity){
   $Ui.Capacity.Text=('{0} / {1}' -f $view.Count,$view.Expected)
   $Ui.Capacity.ForeColor=if($ready -or $view.Reason -ceq 'await-host'){[Drawing.Color]::FromArgb(131,220,174)}else{[Drawing.Color]::FromArgb(255,154,56)}
  }
  $message=Get-CoopLobbyMessage $view $Language
  if($Ui.Summary.Text -cne $message){$Ui.Summary.Text=$message}
  $Ui.Shown=if($ready){$view.Stamp}else{''}
  if($ready -and !$Ui.Start.Enabled){$Ui.Start.Enabled=$true}
 }catch{
  $Ui.StartWindow=$null
  $Ui.Shown=''
  if($Ui.Capacity){$Ui.Capacity.Text='—'}
  $Ui.Start.Enabled=$false
  $Ui.Summary.Text=Get-CoopLobbyMessage (Get-CoopLobbyStatus $null $Expected) $Language
  return
 }
 if($view.Close){
  $Ui.Form.Tag=Get-CoopJoinError $view.Reason $Language
  $Ui.Form.DialogResult='Cancel';$Ui.Form.Close();return
 }
 if($Click -and $same -and $Ui.Start.Enabled){
  $guests=@($view.Players|Where-Object {$_.Role -ceq 'Guest'}|ForEach-Object {
      [ordered]@{Nickname=$_.Nickname;Address=$_.Address}
  })
  $Ui.Approved=[ordered]@{Session=$view.Session;Host=$view.Own;Count=$view.Expected;Guests=$guests}
 }elseif($Role -cne 'Guest' -or !$view.CanJoin -or $Click){return}
 $Ui.Form.DialogResult='OK';$Ui.Form.Close()
}

function Show-CoopLobby {
 param([string]$SessionFile,[ValidateSet('Host','Guest')][string]$Role,[ValidateSet('de','en','ru','es','pt')][string]$Language='en',[ValidateRange(1,4)][int]$Expected=2,[string]$HostDisplayAddress,[switch]$ValidateOnly,[string]$Screenshot)
 Add-Type -AssemblyName System.Windows.Forms,System.Drawing
 $de=$Language -eq 'de'
 # R9 lobby. Keep the existing approval timer, close handler and selection.
 $form=[Windows.Forms.Form]::new()
 $form.Text=if($de){'The Run Koop · Lobby'}elseif($Language -eq 'ru'){'The Run Кооператив · Лобби'}elseif($Language -eq 'es'){'The Run Cooperativo · Sala'}elseif($Language -eq 'pt'){'The Run Cooperativo · Sala'}else{'The Run Co-op · Lobby'}
 $form.StartPosition='CenterScreen'
 $form.Font=[Drawing.Font]::new('Segoe UI',10)
 $form.AutoScaleDimensions=[Drawing.SizeF]::new(96,96)
 $form.AutoScaleMode='Dpi'
 $form.FormBorderStyle='FixedDialog'
 $form.MaximizeBox=$false
 $form.ClientSize=[Drawing.Size]::new(860,530)
 $form.BackColor=[Drawing.Color]::FromArgb(19,20,24)
 $form.ForeColor=[Drawing.Color]::FromArgb(245,245,247)
 $muted=[Drawing.Color]::FromArgb(185,190,202)
 $panel=[Drawing.Color]::FromArgb(32,34,41)
 $orange=[Drawing.Color]::FromArgb(255,154,56)
 function New-RoomLabel([int]$X,[int]$Y,[int]$W,[int]$H,$Color,[string]$Caption){
    $item=[Windows.Forms.Label]::new()
    $item.SetBounds($X,$Y,$W,$H)
    $item.ForeColor=$Color
    $item.Text=$Caption
    $item.UseMnemonic=$false
    $item.TextAlign='MiddleLeft'
    $form.Controls.Add($item)
    return $item
 }
 function New-RoomButton([int]$X,[int]$Y,[int]$W,[int]$H,[string]$Caption){
    $button=[Windows.Forms.Button]::new()
    $button.SetBounds($X,$Y,$W,$H)
    $button.Text=$Caption
    $button.BackColor=$panel
    $button.FlatStyle='Flat'
    $button.FlatAppearance.BorderColor=[Drawing.Color]::FromArgb(80,84,96)
    $button.Cursor='Hand'
    $form.Controls.Add($button)
    return $button
 }
 $badge=New-RoomLabel 26 15 280 24 $orange $(if($Role -ceq 'Host'){if($Language -eq 'ru'){'ХОСТ  /  0.7.24-TEST'}elseif($Language -eq 'es'){'ANFITRIÓN  /  0.7.24-TEST'}elseif($Language -eq 'pt'){'ANFITRIÃO  /  0.7.24-TEST'}else{'HOST  /  0.7.24-TEST'}}elseif($de){'GAST  /  0.7.24-TEST'}elseif($Language -eq 'ru'){'ГОСТЬ  /  0.7.24-TEST'}elseif($Language -eq 'es'){'INVITADO  /  0.7.24-TEST'}elseif($Language -eq 'pt'){'CONVIDADO  /  0.7.24-TEST'}else{'GUEST  /  0.7.24-TEST'})
 $badge.Font=[Drawing.Font]::new('Segoe UI Semibold',10)
 $heading=New-RoomLabel 24 40 488 46 $form.ForeColor $(if($de){'Gemeinsam starten'}elseif($Language -eq 'ru'){'Совместный старт'}elseif($Language -eq 'es'){'Inicio conjunto'}elseif($Language -eq 'pt'){'Iniciar em grupo'}else{'Start together'})
 $heading.Font=[Drawing.Font]::new('Segoe UI Semibold',21)
 $capacity=New-RoomLabel 714 35 120 48 $orange '—'
 $capacity.TextAlign='MiddleRight'
 $capacity.Font=[Drawing.Font]::new('Segoe UI Semibold',20)
 $caption=New-RoomLabel 27 93 144 38 $muted $(if($de){'Host-IP'}elseif($Language -eq 'ru'){'IP хоста'}elseif($Language -eq 'es'){'IP del anfitrión'}elseif($Language -eq 'pt'){'IP do anfitrião'}else{'Host IP'})
 $addresses=@(Get-CoopRoomAddresses $HostDisplayAddress)
 $copy=New-RoomButton 697 93 137 38 $(if($de){'IP kopieren'}elseif($Language -eq 'ru'){'Копировать IP'}elseif($Language -eq 'es'){'Copiar IP'}elseif($Language -eq 'pt'){'Copiar IP'}else{'Copy IP'})
 $copy.Enabled=$addresses.Count -eq 1
 if($addresses.Count -gt 1){
    $address=[Windows.Forms.ComboBox]::new()
    $address.DropDownStyle='DropDownList'
    $address.FlatStyle='Flat'
    $address.SetBounds(176,98,506,30)
    $address.BackColor=$panel
    $address.ForeColor=$form.ForeColor
    [void]$address.Items.Add($(if($de){'Host-IP auswählen'}elseif($Language -eq 'ru'){'Выберите IP хоста'}elseif($Language -eq 'es'){'Elige la IP del anfitrión'}elseif($Language -eq 'pt'){'Escolha o IP do anfitrião'}else{'Choose host IP'}))
    foreach($ip in $addresses){[void]$address.Items.Add($ip)}
    $address.SelectedIndex=0
    $address.Add_SelectedIndexChanged({
       $copy.Enabled=$address.SelectedIndex -gt 0
       $copy.Text=if($de){'IP kopieren'}elseif($Language -eq 'ru'){'Копировать IP'}elseif($Language -eq 'es'){'Copiar IP'}elseif($Language -eq 'pt'){'Copiar IP'}else{'Copy IP'}
    })
    $form.Controls.Add($address)
 }else{
    $address=New-RoomLabel 176 93 506 38 $form.ForeColor $(if($addresses.Count){$addresses[0]}else{'—'})
    $address.AutoEllipsis=$true
 }
 $address.Font=[Drawing.Font]::new('Consolas',12)
 $copy.Add_Click({
    if($address.Text -cnotin $addresses){return}
    try{
       [Windows.Forms.Clipboard]::SetText($address.Text)
       $copy.Text=if($de){'Kopiert'}elseif($Language -eq 'ru'){'Скопировано'}elseif($Language -eq 'es'){'IP copiada'}elseif($Language -eq 'pt'){'IP copiado'}else{'Copied'}
    }catch{$copy.Text=if($de){'Erneut versuchen'}elseif($Language -eq 'ru'){'Повторить'}elseif($Language -eq 'es'){'Reintentar'}elseif($Language -eq 'pt'){'Tentar de novo'}else{'Try again'}}
 })
 $colName=New-RoomLabel 40 145 150 29 $muted $(if($de){'SPIELER'}elseif($Language -eq 'ru'){'ИГРОК'}elseif($Language -eq 'es'){'JUGADOR'}elseif($Language -eq 'pt'){'JOGADOR'}else{'PLAYER'})
 $colRole=New-RoomLabel 195 145 85 29 $muted $(if($de){'ROLLE'}elseif($Language -eq 'ru'){'РОЛЬ'}elseif($Language -eq 'es'){'ROL'}elseif($Language -eq 'pt'){'FUNÇÃO'}else{'ROLE'})
 $colDetail=New-RoomLabel 285 145 135 29 $muted 'IPv4'
 $contact=New-RoomLabel 425 145 120 29 $muted (Get-CoopDashText contact $Language)
 $latency=New-RoomLabel 550 145 150 29 $muted 'RTT · HOST'
 $native=New-RoomLabel 705 145 129 29 $muted (Get-CoopDashText game $Language)
 $list=[Windows.Forms.ListBox]::new()
 $list.DrawMode='OwnerDrawFixed'
 $list.BorderStyle='None'
 $list.IntegralHeight=$false
 $list.ItemHeight=44
 $list.SetBounds(26,175,808,176)
 $list.BackColor=$panel
 $list.ForeColor=$form.ForeColor
 $list.AccessibleName=if($de){'Bestätigte Launcher-Kontakte'}elseif($Language -eq 'ru'){'Контакты, подтверждённые лаунчером'}elseif($Language -eq 'es'){'Contactos confirmados en el lanzador'}elseif($Language -eq 'pt'){'Contatos confirmados no inicializador'}else{'Confirmed launcher contacts'}
 $form.Controls.Add($list)
 $list.Add_DrawItem({
    param($source,$line)
    if($line.Index -lt 0 -or $line.Index -ge $source.Items.Count){return}
    $labels=([string]$source.Items[$line.Index]) -split ' — ',6
    if($labels.Count -ne 6){return}
    $area=$line.Bounds
    $color=if($line.State -band [Windows.Forms.DrawItemState]::Selected){[Drawing.Color]::FromArgb(61,62,69)}
           elseif($line.Index % 2){[Drawing.Color]::FromArgb(37,39,47)}else{$source.BackColor}
    $bg=[Drawing.SolidBrush]::new($color)
    try{$line.Graphics.FillRectangle($bg,$area)}finally{$bg.Dispose()}
    $flags=[Windows.Forms.TextFormatFlags]'SingleLine, VerticalCenter, EndEllipsis, NoPrefix, NoPadding'
    $scale=$area.Width/808.0
    $cols=@(14,169,259,399,524,679,804)
    for($i=0;$i -lt 6;$i++){
        $region=[Drawing.Rectangle]::new([int]($cols[$i]*$scale),$area.Y,[int](($cols[$i+1]-$cols[$i]-9)*$scale),$area.Height)
        $ink=if($i -eq 0){$source.ForeColor}
             elseif($i -eq 3){if($labels[3].StartsWith('OK')){[Drawing.Color]::FromArgb(131,220,174)}else{$orange}}
             else{$muted}
        [Windows.Forms.TextRenderer]::DrawText($line.Graphics,[string]$labels[$i],$source.Font,$region,$ink,$flags)
    }
    $line.DrawFocusRectangle()
 })
 $form.Add_Load({$list.ItemHeight=[Math]::Max(1,[int][Math]::Floor($list.ClientSize.Height/4.0))})
 $summary=New-RoomLabel 26 358 808 66 $form.ForeColor ''
 $summary.AccessibleName=if($de){'Sitzungsstatus'}elseif($Language -eq 'ru'){'Состояние сеанса'}elseif($Language -eq 'es'){'Estado de la sesión'}elseif($Language -eq 'pt'){'Status da sessão'}else{'Session status'}
 $hint=New-RoomLabel 26 424 808 26 $muted (Get-CoopDashText hint $Language)
 $remember=New-RoomButton 193 464 235 42 (Get-CoopDashText save $Language)
 $remember.Enabled=$false
 $start=New-RoomButton 658 464 176 42 $(if($de){'Starten'}elseif($Language -eq 'ru'){'Начать'}elseif($Language -eq 'es'){'Iniciar'}elseif($Language -eq 'pt'){'Iniciar'}else{'Start'})
 $start.BackColor=$orange
 $start.ForeColor=[Drawing.Color]::FromArgb(23,23,26)
 $start.FlatAppearance.BorderSize=0
 $start.Enabled=$false
 $start.Visible=$Role -eq 'Host'
 $cancel=New-RoomButton 26 464 150 42 $(if($de){'Abbrechen'}elseif($Language -eq 'ru'){'Отмена'}elseif($Language -eq 'es'){'Cancelar'}elseif($Language -eq 'pt'){'Cancelar'}else{'Cancel'})
 $cancel.DialogResult=[Windows.Forms.DialogResult]::Cancel
 $form.CancelButton=$cancel
 $statusPath=Join-Path ([IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($SessionFile))) 'session-status.json'
 $ui=@{Capacity=$capacity;Start=$start;List=$list;Summary=$summary;Form=$form;Shown='';Approved=$null
       Remember=$remember;HostIp=$(if($Role -ceq 'Guest' -and $addresses.Count -eq 1){$addresses[0]})}
 $list.Add_SelectedIndexChanged({Update-CoopRememberButton $ui $Language})
 $remember.Add_Click({
    if($list.SelectedIndex -lt 0){return}
    $entry=$ui.RoomRows[$list.SelectedIndex]
    try{
       $snapshot=Read-CoopLobbySnapshot $SessionFile $statusPath $Role $Expected
       $path=Join-Path $script:CoopStateRoot 'launcher.json'
       if($snapshot.Session -ceq $ui.Room -and (Save-CoopRoomPlayer $entry $snapshot $path $ui.HostIp)){
          $ui.Saved=$entry.Key+'/'+$entry.Address
          Update-CoopRememberButton $ui $Language
          return
       }
    }catch{}
    [void][Windows.Forms.MessageBox]::Show($form,(Get-CoopDashText failed $Language),$form.Text)
 })
 $start.Add_Click({Update-CoopLobby $ui $SessionFile $statusPath $Role $Expected $Language -Click})
 $timer=[Windows.Forms.Timer]::new();$timer.Interval=1000
 $timer.Add_Tick({Update-CoopLobby $ui $SessionFile $statusPath $Role $Expected $Language})
 $form.Add_Shown({Update-CoopLobby $ui $SessionFile $statusPath $Role $Expected $Language})
 try {
  if($ValidateOnly){
   if($Screenshot){$null=$form.Handle;foreach($control in $form.Controls){$null=$control.Handle};$bitmap=[Drawing.Bitmap]::new($form.Width,$form.Height);try{$form.DrawToBitmap($bitmap,[Drawing.Rectangle]::new(0,0,$form.Width,$form.Height));$bitmap.Save([IO.Path]::GetFullPath($Screenshot),[Drawing.Imaging.ImageFormat]::Png)}finally{$bitmap.Dispose()}}
   return [ordered]@{Controls=$form.Controls.Count;Role=$Role;Language=$Language;StartsGame=$false}
  }
  $timer.Start();$result=$form.ShowDialog()
  if($form.Tag){throw $form.Tag}
  if($result -ne [Windows.Forms.DialogResult]::OK){throw $(if($de){'Sitzung abgebrochen.'}elseif($Language -eq 'ru'){'Сеанс отменён.'}elseif($Language -eq 'es'){'Sesión cancelada.'}elseif($Language -eq 'pt'){'Sessão cancelada.'}else{'Session cancelled.'})}
  if($Role -ceq 'Host'){
   if(!$ui.Approved){throw (Get-CoopJoinError 'invalid' $Language)}
   return $ui.Approved
  }
 }finally{$timer.Stop();$timer.Dispose();$form.Dispose()}
}

# R9 - pure presentation. Never approve a connection from a short code.
function Get-CoopRoomAddresses([string]$Display){
    # Start-Coop can send more than one Radmin address in one string.
    $seen=@{}
    foreach($part in $Display.Split(',')){
        $value=$part.Trim()
        $ip=$null
        if(![Net.IPAddress]::TryParse($value,[ref]$ip) -or
           $ip.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork -or
           $ip.ToString() -cne $value -or $seen.ContainsKey($value)){continue}
        $first=$ip.GetAddressBytes()[0]
        if($first -gt 0 -and $first -lt 224){$seen[$value]=$true;$value}
    }
}

function Format-CoopBuild($Package) {
    $parts=@()
    if($Package.Version -is [string] -and $Package.Version -cmatch '\A[0-9][A-Za-z0-9.+_-]{0,30}\z'){
        $parts+='v'+$Package.Version
    }
    if($Package.Compatibility -is [string] -and $Package.Compatibility -cmatch '\A[a-f0-9]{64}\z'){
        $parts+=$Package.Compatibility.Substring(0,8).ToUpperInvariant()
    }
    if(!$parts.Count){return '—'}
    if(Test-CoopItalianLabel $Package.ItalianStatus){
        $parts+=$(if($Package.ItalianStatus -ceq 'it120'){'Italian 1.2.0'}else{'Base'})
    }
    return $parts -join '  ·  '
}

function Get-CoopBuildMessage($Local,$Remote,[string]$Language) {
    $here=Format-CoopBuild $Local
    $there=Format-CoopBuild $Remote
    if((Test-CoopItalianLabel $Local.ItalianStatus) -and
       (!(Test-CoopItalianLabel $Remote.ItalianStatus) -or $Local.ItalianStatus -cne $Remote.ItalianStatus)){
        return (Get-CoopItalianWarning $Language)+"`n"+$here+" / "+$there
    }
    $de=$Language -ceq 'de'
    $same=$here -ceq $there
    if($de){
        $note=if($same){'Die vollständige Paketprüfung ist fehlgeschlagen.'}else{'Eure Pakete unterscheiden sich.'}
        return "$note`nDieser PC   $here`nHost            $there`nInstalliert beide dasselbe Paket und verbindet euch erneut."
    }
    $note=if($same){if($Language -eq 'ru'){'Полная проверка пакета не пройдена.'}elseif($Language -eq 'es'){'Ha fallado la comprobación completa del paquete.'}elseif($Language -eq 'pt'){'Falha na verificação completa do pacote.'}else{'The full package check failed.'}}else{if($Language -eq 'ru'){'У вас разные пакеты.'}elseif($Language -eq 'es'){'Los paquetes son distintos.'}elseif($Language -eq 'pt'){'Os pacotes são diferentes.'}else{'Your packages differ.'}}
    $message=if($Language -eq 'ru'){'{0}' + "`n" + 'Этот ПК   {1}' + "`n" + 'Хост         {2}' + "`n" + 'Установите один и тот же пакет на оба ПК и подключитесь заново.'}elseif($Language -eq 'es'){'{0}' + "`n" + 'Este PC     {1}' + "`n" + 'Anfitrión   {2}' + "`n" + 'Instala el mismo paquete en ambos PC y vuelve a conectarte.'}elseif($Language -eq 'pt'){'{0}' + "`n" + 'Este PC      {1}' + "`n" + 'Anfitrião    {2}' + "`n" + 'Instale o mesmo pacote nos dois PCs e conecte-se de novo.'}else{'{0}' + "`n" + 'This PC   {1}' + "`n" + 'Host       {2}' + "`n" + 'Install the same package on both PCs and reconnect.'}
    return $message -f $note,$here,$there
}

function Get-CoopContactView($Record,$Status,[string]$Language,[datetime]$Now=[datetime]::UtcNow) {
    $de=$Language -ceq 'de'
    $output=[ordered]@{Players=@();Active=$false;Message='';Code='unknown'}
    $output.Message=if($de){'Kein aktueller Sitzungsstatus.'}elseif($Language -eq 'ru'){'Нет свежих данных о сеансе.'}elseif($Language -eq 'es'){'No hay datos actuales de la sesión.'}elseif($Language -eq 'pt'){'Não há dados atuais da sessão.'}else{'No current session status.'}
    if(!$Record -or !$Status -or $Record.Version -cne $Status.Version -or
       $Record.Nickname -cne $Status.Nickname -or $Record.Role -cne $Status.Role){return $output}
    if($Record.Status -ceq 'stopped' -or ($Status.Active -is [bool] -and !$Status.Active)){
        $output.Code='ended'
        $output.Message=if($de){'Sitzung beendet.'}elseif($Language -eq 'ru'){'Сеанс завершён.'}elseif($Language -eq 'es'){'Sesión finalizada.'}elseif($Language -eq 'pt'){'Sessão encerrada.'}else{'Session ended.'}
        return $output
    }
    if($Record.Status -cne 'running' -or $Status.Active -isnot [bool]){return $output}
    try{$age=($Now.ToUniversalTime()-([datetime]$Status.UpdatedAt).ToUniversalTime()).TotalSeconds}catch{return $output}
    if($age -lt 0 -or $age -gt 12){
        $output.Code='stale'
        $output.Message=if($de){'Status veraltet. Warte auf die nächste Meldung.'}elseif($Language -eq 'ru'){'Статус устарел. Ждём обновления.'}elseif($Language -eq 'es'){'El estado ha caducado. Esperando la próxima actualización.'}elseif($Language -eq 'pt'){'O status expirou. Aguardando a próxima atualização.'}else{'Status expired. Waiting for the next update.'}
        return $output
    }
    if($Record.Role -ceq 'Solo'){
        $output.Active=$true
        $output.Code='solo'
        $output.Message=if($de){'Einzelspieler'}elseif($Language -eq 'ru'){'Одиночная игра'}elseif($Language -eq 'es'){'Un jugador'}elseif($Language -eq 'pt'){'Um jogador'}else{'Single player'}
        return $output
    }
    if(!$Record.Client.Id -or !$Record.Client.StartTicks -or $Record.Client.Id -ne $Status.LobbyClientId -or
       $Record.Client.StartTicks -ne $Status.LobbyClientStartTicks){return $output}
    $hostRole=$Record.Role -ceq 'Host'
    if($hostRole){
        $expected=$Record.MaxPlayers
        $allow=$Record.LobbyApproved
        if(!$allow -or !$allow.Session -or $Status.GarageSession -cne $allow.Session -or
           $Status.LobbySession -cne $allow.Session -or $allow.Host -cne $Record.Nickname -or
           $allow.Guests -isnot [array] -or $allow.Guests.Count -ne ($expected-1)){return $output}
    }elseif($Record.Role -ceq 'Guest'){
        $expected=$Record.ExpectedPlayers
        if(!$Record.ExpectedHost -or $Record.ExpectedHost -cne $Status.HostNickname -or
           !$Record.ExpectedSession -or $Record.ExpectedSession -cne $Status.LobbySession){return $output}
    }else{return $output}
    if(($expected -isnot [int] -and $expected -isnot [long]) -or $expected -lt 2 -or $expected -gt 4){return $output}
    $view=Get-CoopLobbyStatus $Status $expected $Now
    if(!$view.Stamp -or $Status.Phase -cne 'running'){
        if($view.Reason -ceq 'unavailable'){
            $output.Code='unavailable'
            $output.Message=if($de){'Keine Antwort vom Host. Der Launcher versucht es erneut.'}elseif($Language -eq 'ru'){'Хост не отвечает. Лаунчер повторит попытку.'}elseif($Language -eq 'es'){'El anfitrión no responde. El lanzador volverá a intentarlo.'}elseif($Language -eq 'pt'){'O anfitrião não responde. O inicializador vai tentar de novo.'}else{'No reply from host. The launcher will retry.'}
        }elseif($view.Reason -ceq 'session-changed'){
            $output.Code='changed'
            $output.Message=if($de){'Die Runde hat gewechselt. Tritt der neuen Sitzung bei.'}elseif($Language -eq 'ru'){'Сеанс сменился. Войдите в новый сеанс.'}elseif($Language -eq 'es'){'La sesión ha cambiado. Únete a la nueva sesión.'}elseif($Language -eq 'pt'){'A sessão mudou. Entre na nova sessão.'}else{'Session changed. Join the new session.'}
        }
        return $output
    }
    $players=@($view.Players)
    $missing=@()
    if($hostRole){
        foreach($guest in $allow.Guests){
            if(!(Test-CoopLobbyName $guest.Nickname)){return $output}
            $present=@($players|Where-Object {$_.Role -ceq 'Guest' -and $_.Nickname -ceq $guest.Nickname -and $_.Address -ceq $guest.Address})
            if(!$present.Count){$missing+=$guest.Nickname}
        }
        if($missing.Count+$players.Count -ne $expected){return $output}
    }
    $output.Active=$true
    $output.Players=$players
    $output.Code='confirmed'
    $output.Message=$(if($de){'Launcher-Kontakte {0}/{1}'}elseif($Language -eq 'ru'){'Контакты лаунчера: {0}/{1}'}elseif($Language -eq 'es'){'Contactos del lanzador: {0}/{1}'}elseif($Language -eq 'pt'){'Contatos do inicializador: {0}/{1}'}else{'Launcher contacts {0}/{1}'}) -f $players.Count,$expected
    if($players.Count -lt $expected){
        $output.Code='partial'
        if($hostRole){
            $output.Message+=$(if($de){'  ·  Kontakt verloren mit '}elseif($Language -eq 'ru'){'  ·  Связь потеряна с '}elseif($Language -eq 'es'){'  ·  Sin contacto con '}elseif($Language -eq 'pt'){'  ·  Contato perdido com '}else{'  ·  Lost contact with '})+($missing -join ', ')
        }else{
            $output.Message+=$(if($de){'  ·  Dein Kontakt zum Host besteht.'}elseif($Language -eq 'ru'){'  ·  Связь с хостом сохраняется.'}elseif($Language -eq 'es'){'  ·  Sigues en contacto con el anfitrión.'}elseif($Language -eq 'pt'){'  ·  Você ainda tem contato com o anfitrião.'}else{'  ·  You still have contact with the host.'})
        }
    }
    return $output
}
