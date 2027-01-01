#requires -Version 7.0
# 10.12.2026 (v0.7.20 Stufe A, docs/superpowers/specs/2026-12-10-launcher-einstellungen-design.md 6.3/6.4/6.7):
# persoenliche Launcher-Einstellungen. Diese Datei wird am Anfang von Connect-Coop.ps1 geladen (vor Read-LauncherState);
# Texte meldet Add-CoopLauncherSettingTexts erst nach Coop-UiTheme.ps1 an. Nichts hier liest fremden Prozess-Speicher.

$script:CoopLauncherSettingTexts = @{
    ru=@{
        SetAssists='Без помощников (только своя машина)'
        SetPhoto='Фоторежим всегда доступен'
        SetStandings='Скрыть позиции в кооперативе'
        TipStandings='Скрывает список позиций в левом верхнем углу во время гонки. Итоги не меняются.'
        SetBorderless='Окно без рамки (нужен оконный режим)'
        TipAssists='Отключает помощь в рулении и удержании полосы только для вашей машины. ИИ ездит как обычно.'
        TipPhoto='Фоторежим всегда доступен в меню паузы.'
        TipBorderless='Убирает рамку и заголовок окна игры и растягивает его на весь экран. Сначала включите оконный режим в игре.'
        FavSave='Сохранить'
        FavRemove='Удалить'
        ConnTest='Проверить связь'
        ConnOk='Доступен ({0}/{1})'
        ConnVersion='Другая версия {0}'
        ConnUnreachable='Недоступен'
        ConnBadIp='Неверный IP'
        FavNamePrompt='Имя хоста'
        ConnHelp='Лаунчер хоста не отвечает. Возможные причины
- Хост ещё не запустил игру. До запуска лаунчер недоступен.
- Неверный IP. Укажите IPv4 хоста в Radmin, а не свой.
- Брандмауэр хоста блокирует связь. На ПК хоста откройте «Помощь и ремонт» > «Доступ через брандмауэр».
Проверить порт игры можно только после её запуска.'
        TipFavorites='Сохранённые хосты. Выберите хост, чтобы подставить его IP.'
        TipFavSave='Сохраняет введённый IP под выбранным именем.'
        TipFavRemove='Удаляет выбранный хост из избранного.'
        TipConnTest='Проверяет доступность лаунчера хоста и совпадение версий.'
        StatsButton='Статистика'
        StatsInfo='Сеансы и напарники. Данные хранятся только на этом ПК.'
        StatsTitle='Статистика сеансов'
        StatsSessions='Сеансов: {0}'
        StatsTime='В игре: {0} ч {1:00} мин'
        StatsLast='Последний сеанс: {0}'
        StatsPartners='Напарники:'
        StatsNone='Сеансов пока нет.'
        TipStats='Показывает, с кем, как часто и как долго вы играли, по данным из папок сеансов на этом ПК.'
    }
    es=@{
        SetAssists='Sin ayudas de conducción (solo tu coche)'
        SetPhoto='Modo foto siempre disponible'
        SetStandings='Ocultar clasificación en cooperativo'
        TipStandings='Oculta la clasificación de la carrera en la esquina superior izquierda. Los resultados se mantienen.'
        SetBorderless='Sin bordes (requiere modo ventana)'
        TipAssists='Desactiva las ayudas de dirección y de mantenimiento de carril solo para tu coche. La IA conduce como siempre.'
        TipPhoto='El modo foto siempre está disponible en el menú de pausa.'
        TipBorderless='Quita el marco y la barra de título y ajusta la ventana a la pantalla. Activa primero el modo ventana en el juego.'
        FavSave='Guardar'
        FavRemove='Eliminar'
        ConnTest='Probar conexión'
        ConnOk='Accesible ({0}/{1})'
        ConnVersion='Otra versión {0}'
        ConnUnreachable='Inaccesible'
        ConnBadIp='IP no válida'
        FavNamePrompt='Nombre del anfitrión'
        ConnHelp='El lanzador del anfitrión no responde. Posibles causas
- El anfitrión aún no ha iniciado el juego. Solo entonces responde el lanzador.
- IP incorrecta. Usa la IPv4 de Radmin del anfitrión, no la tuya.
- El firewall del anfitrión bloquea la conexión. En su PC, abre «Ayuda y reparación» > «Dar acceso en el firewall».
El puerto del juego solo se puede comprobar tras iniciar el juego.'
        TipFavorites='Anfitriones guardados. Elige uno para rellenar la IP.'
        TipFavSave='Guarda la IP introducida con un nombre.'
        TipFavRemove='Elimina el favorito seleccionado.'
        TipConnTest='Comprueba si el lanzador del anfitrión responde y tiene la misma versión.'
        StatsButton='Estadísticas'
        StatsInfo='Sesiones y compañeros. Los datos se quedan en este PC.'
        StatsTitle='Estadísticas de sesiones'
        StatsSessions='Sesiones: {0}'
        StatsTime='Tiempo de juego: {0} h {1:00} min'
        StatsLast='Última sesión: {0}'
        StatsPartners='Compañeros:'
        StatsNone='Aún no hay sesiones.'
        TipStats='Muestra con quién has jugado, cuántas veces y durante cuánto tiempo según las carpetas de sesión de este PC.'
    }
    pt=@{
        SetAssists='Sem assistências de direção (só seu carro)'
        SetPhoto='Modo foto sempre disponível'
        SetStandings='Ocultar classificação no cooperativo'
        TipStandings='Oculta a classificação da corrida no canto superior esquerdo. Os resultados continuam os mesmos.'
        SetBorderless='Janela sem bordas (requer modo janela)'
        TipAssists='Desativa as assistências de direção e de permanência na faixa só para o seu carro. A IA dirige como sempre.'
        TipPhoto='O modo foto fica sempre disponível no menu de pausa.'
        TipBorderless='Remove a borda e a barra de título da janela do jogo e ajusta a janela ao tamanho da tela. Primeiro ative o modo janela no jogo.'
        FavSave='Salvar'
        FavRemove='Remover'
        ConnTest='Testar conexão'
        ConnOk='Acessível ({0}/{1})'
        ConnVersion='Outra versão {0}'
        ConnUnreachable='Inacessível'
        ConnBadIp='IP inválido'
        FavNamePrompt='Nome do anfitrião'
        ConnHelp='O inicializador do anfitrião não responde. Possíveis causas
- O anfitrião ainda não abriu o jogo. O inicializador só responde depois disso.
- IP incorreto. Use o IPv4 do anfitrião no Radmin, não o seu.
- O firewall do anfitrião bloqueia a conexão. No PC dele, abra “Ajuda e reparo” > “Liberar parceiro no firewall”.
Só é possível testar a porta do jogo depois de abri-lo.'
        TipFavorites='Anfitriões salvos. Selecione um para preencher o IP.'
        TipFavSave='Salva o IP informado com um nome.'
        TipFavRemove='Remove o favorito selecionado.'
        TipConnTest='Verifica se o inicializador do anfitrião responde e se a versão é a mesma.'
        StatsButton='Estatísticas'
        StatsInfo='Sessões e parceiros. Os dados ficam só neste PC.'
        StatsTitle='Estatísticas das sessões'
        StatsSessions='Sessões: {0}'
        StatsTime='Tempo de jogo: {0} h {1:00} min'
        StatsLast='Última sessão: {0}'
        StatsPartners='Parceiros:'
        StatsNone='Nenhuma sessão ainda.'
        TipStats='Mostra com quem você jogou, quantas vezes e por quanto tempo, com base nas pastas de sessão deste PC.'
    }
    de = [ordered]@{
        SetAssists = 'Fahrhilfen aus (nur eigenes Auto)'
        SetPhoto = 'Fotomodus immer verfügbar'
        SetStandings = 'Gegnerliste ausblenden (Koop)'
        TipStandings = 'Blendet die Liste oben links im Rennen aus. Die Wertung bleibt unverändert.'
        SetBorderless = 'Randloses Fenster (Spiel im Fenstermodus)'
        TipAssists = 'Schaltet die Lenk- und Spurhilfen des Spiels für dein eigenes Auto ab. Die KI fährt wie immer.'
        TipPhoto = 'Der Fotomodus steht im Pausenmenü immer zur Verfügung.'
        TipBorderless = 'Nimmt dem Spielfenster Rahmen und Titelleiste und zieht es auf Bildschirmgröße. Stell dafür im Spiel den Fenstermodus ein.'
        FavSave = 'Merken'; FavRemove = 'Löschen'; ConnTest = 'Verbindung prüfen'
        ConnOk = 'Erreichbar ({0}/{1})'; ConnVersion = 'Andere Version {0}'; ConnUnreachable = 'Nicht erreichbar'; ConnBadIp = 'IP ungültig'
        FavNamePrompt = 'Name für diesen Host:'
        ConnHelp = "Der Launcher des Hosts antwortet nicht. Mögliche Gründe:`n- Der Host hat das Spiel noch nicht gestartet (erst dann ist sein Launcher erreichbar).`n- Falsche IP: nimm die Radmin-IPv4 des Hosts, nicht deine eigene.`n- Die Firewall des Hosts blockt: Hilfe > Firewall für Partner freigeben.`nDen Spiel-Port selbst kann man erst nach dem Spielstart prüfen."
        TipFavorites = 'Gespeicherte Hosts. Die Auswahl trägt die IP ein.'; TipFavSave = 'Die eingetragene IP unter einem Namen merken.'
        TipFavRemove = 'Den ausgewählten Favoriten löschen.'; TipConnTest = 'Fragt beim Launcher des Hosts, ob er erreichbar ist und dieselbe Version hat.'
        StatsButton = 'Statistik'; StatsInfo = 'Deine Sitzungen und Mitspieler. Nur auf diesem PC, wird nie hochgeladen.'
        StatsTitle = 'Sitzungsstatistik'; StatsSessions = 'Sitzungen: {0}'; StatsTime = 'Gespielt: {0} h {1:00} min'
        StatsLast = 'Letzte Sitzung: {0}'; StatsPartners = 'Mitspieler:'; StatsNone = 'Noch keine Sitzungen.'
        TipStats = 'Zeigt, wie oft und wie lange du mit wem gespielt hast (aus den Sitzungsordnern dieses PCs).'
    }
    en = [ordered]@{
        SetAssists = 'Driving assists off (own car only)'
        SetPhoto = 'Photo mode always available'
        SetStandings = 'Hide standings (co-op)'
        TipStandings = 'Hides the race standings in the top left. Results are unchanged.'
        SetBorderless = 'Borderless window (game in windowed mode)'
        TipAssists = 'Turns off the game''s steering and lane assists for your own car. The AI drives as always.'
        TipPhoto = 'Photo mode is always available in the pause menu.'
        TipBorderless = 'Removes the game window''s frame and title bar and fits it to the screen. Set windowed mode in the game first.'
        FavSave = 'Save'; FavRemove = 'Remove'; ConnTest = 'Test connection'
        ConnOk = 'Reachable ({0}/{1})'; ConnVersion = 'Other version {0}'; ConnUnreachable = 'Not reachable'; ConnBadIp = 'Invalid IP'
        FavNamePrompt = 'Name for this host:'
        ConnHelp = "The host's launcher does not answer. Possible reasons:`n- The host has not started the game yet (only then is the launcher reachable).`n- Wrong IP: use the host's Radmin IPv4, not your own.`n- The host's firewall blocks it: Help > Allow partner through firewall.`nThe game port itself can only be checked after the game has started."
        TipFavorites = 'Saved hosts. Choosing one fills in the IP.'; TipFavSave = 'Save the entered IP under a name.'
        TipFavRemove = 'Remove the selected favorite.'; TipConnTest = 'Asks the host''s launcher whether it is reachable and has the same version.'
        StatsButton = 'Statistics'; StatsInfo = 'Your sessions and partners. Only on this PC, never uploaded.'
        StatsTitle = 'Session statistics'; StatsSessions = 'Sessions: {0}'; StatsTime = 'Played: {0} h {1:00} min'
        StatsLast = 'Last session: {0}'; StatsPartners = 'Played with:'; StatsNone = 'No sessions yet.'
        TipStats = 'Shows how often and how long you played with whom (from this PC''s session folders).'
    }
}

function Add-CoopLauncherSettingTexts {
    # Ergaenzt die Texte der Optik-Schicht (Coop-UiTheme.ps1), damit Update-CoopUiTexts sie mit der Sprache wechselt.
    foreach ($language in 'de','en','ru','es','pt') {
        foreach ($pair in $script:CoopLauncherSettingTexts[$language].GetEnumerator()) { $script:CoopUiTexts[$language][$pair.Key] = $pair.Value }
    }
}

function ConvertTo-CoopLauncherSettingsState($Json) {
    # Liest die neuen launcher.json-Schluessel; alles, was kein echter Wahrheitswert ist, bleibt beim Standard (aus).
    $state = [ordered]@{ DisablePlayerAssists = $false; AlwaysShowPhotoMode = $false; Borderless = $false; HideStandings = $false; HostFavorites = @() }
    if ($null -eq $Json) { return $state }
    foreach ($key in 'DisablePlayerAssists', 'AlwaysShowPhotoMode', 'Borderless', 'HideStandings') {
        $property = $Json.PSObject.Properties[$key]
        if ($property -and $property.Value -is [bool]) { $state[$key] = [bool]$property.Value }
    }
    $favorites = $Json.PSObject.Properties['HostFavorites']
    if ($favorites) { $state.HostFavorites = @(ConvertTo-CoopHostFavorites $favorites.Value) }
    return $state
}

# --- Host-Favoriten und Verbindungstest (6.4) ---------------------------------------------------------------------

$script:CoopFavoriteLimit = 10

function Test-CoopFavoriteIp([string]$Ip) {
    # Nur echte IPv4 mit vier Teilen 0..255 ohne fuehrende Null (010 waere sonst oktal = 8), wie Invoke-CoopPeerQuery
    # weder 0.0.0.0 noch Broadcast noch Multicast.
    $octet = '(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)'
    if ([string]$Ip -notmatch ('^' + $octet + '(\.' + $octet + '){3}$')) { return $false }
    $parts = @($Ip.Split('.') | ForEach-Object { [int]$_ })
    return -not ($Ip -eq '0.0.0.0' -or $Ip -eq '255.255.255.255' -or $parts[0] -ge 224 -or $parts[0] -eq 0)
}

function ConvertTo-CoopFavoriteName($Name, [string]$Ip) {
    $text = if ($Name -is [string]) { $Name.Trim() } else { '' }
    if (!$text -or $text.Length -gt 24 -or $text -match '[\p{C}]') { return $Ip }
    return $text
}

function ConvertTo-CoopHostFavorites($Value) {
    # Bereinigte Liste [ordered]@{Name;Ip} (Aufrufer fassen mit @() zusammen): nur gueltige IPv4, jede IP einmal, hoechstens 10; schlechte Namen = IP.
    $list = [Collections.Generic.List[object]]::new()
    foreach ($item in @($Value)) {
        if ($null -eq $item -or $item -is [string] -or $item -is [ValueType]) { continue }
        $ip = if ($item -is [Collections.IDictionary]) { $item['Ip'] } else { $item.Ip }
        $name = if ($item -is [Collections.IDictionary]) { $item['Name'] } else { $item.Name }
        if ($ip -isnot [string] -or !(Test-CoopFavoriteIp $ip)) { continue }
        if (@($list | Where-Object { $_.Ip -eq $ip }).Count) { continue }
        $list.Add([ordered]@{ Name = (ConvertTo-CoopFavoriteName $name $ip); Ip = $ip })
        if ($list.Count -ge $script:CoopFavoriteLimit) { break }
    }
    return $list.ToArray()
}

function Add-CoopHostFavorite($List, [string]$Name, [string]$Ip) {
    # Gleiche IP: Name ersetzen und nach vorn; ungueltige IP: Liste unveraendert.
    $current = @(ConvertTo-CoopHostFavorites $List)
    if (!(Test-CoopFavoriteIp $Ip)) { return $current }
    $rest = @($current | Where-Object { $_.Ip -ne $Ip })
    return @(ConvertTo-CoopHostFavorites (@([ordered]@{ Name = $Name; Ip = $Ip }) + $rest))
}

function Remove-CoopHostFavorite($List, [string]$Ip) {
    return @(@(ConvertTo-CoopHostFavorites $List) | Where-Object { $_.Ip -ne $Ip })
}

function Test-CoopHostConnection([string]$PackageDirectory, [string]$HostAddress, [string]$Nickname, [int]$TimeoutMs = 2500, [int]$Port = 25212, [string]$GameDirectory) {
    # Schickt die vorhandene 'probe' an den Launcher des Hosts (registriert den Gast nicht). Braucht Coop-SessionTools.ps1.
    $result = [ordered]@{ State = 'unreachable'; HostVersion = ''; Players = 0; MaxPlayers = 0; QtePortFree = $false }
    $address = ([string]$HostAddress).Trim()
    if (!(Test-CoopFavoriteIp $address)) { $result.State = 'badip'; return $result }
    if (!(Test-CoopLobbyName $Nickname)) { $result.State = 'badname'; return $result }
    $udp = $null
    try { $udp = [Net.Sockets.UdpClient]::new(25214); $result.QtePortFree = $true } catch {} finally { if ($udp) { $udp.Dispose() } }
    try {
        try { $compat = Get-CoopCompatibility $PackageDirectory -GameDirectory $GameDirectory }
        catch { $result.State = 'installation'; return $result }
        $request = [ordered]@{ Protocol = 1; Kind = 'probe'; Nickname = $Nickname; Version = $compat.Version; Compatibility = $compat.Compatibility; ItalianStatus = $compat.ItalianStatus }
        $elapsed = [Diagnostics.Stopwatch]::StartNew()
        $reply = Invoke-CoopPeerQuery $address $request $Port $TimeoutMs
        $elapsed.Stop()
        if ($reply -isnot [Collections.IDictionary] -or $reply.Status -isnot [string] -or
            $reply.Status -cnotin @('compatible','mismatch','incompatible') -or
            ($reply.Protocol -isnot [int] -and $reply.Protocol -isnot [long]) -or
            $reply.Version -isnot [string] -or !$reply.Version -or
            $reply.Compatibility -isnot [string] -or !$reply.Compatibility) {
            $result.State = 'invalid'
            return $result
        }
        $result.HostVersion = [string]$reply.Version
        $result.LocalTag = Format-CoopBuild $compat
        $result.RemoteTag = Format-CoopBuild $reply
        $result.Players = @($reply.Players).Count
        $result.MaxPlayers = [int]$reply.MaxPlayers
        $same = (Test-CoopItalianLabel $reply.ItalianStatus) -and $reply.ItalianStatus -ceq $compat.ItalianStatus -and $reply.Protocol -eq 1 -and $reply.Version -ceq $compat.Version -and $reply.Compatibility -ceq $compat.Compatibility -and $reply.Status -eq 'compatible'
        $result.State = if ($same) { 'ok' } else { 'version' }
        if ($same) {
            if ((Get-CoopJoinStatus $reply $compat.Compatibility $Nickname -Version $compat.Version -ItalianStatus $compat.ItalianStatus) -cne 'compatible') {
                $result.State='invalid'
            } else {
                $result.HostName=$reply.HostNickname
                if(Test-CoopLauncherRtt $elapsed.ElapsedMilliseconds){$result.LauncherRttMs=$elapsed.ElapsedMilliseconds}
            }
        }
    } catch { $result.State = 'unreachable' }
    return $result
}

function Merge-CoopPersonalIniDefaults($State, $Json) {
    # Haeckchen, die launcher.json noch nicht kennt, uebernehmen den Wert aus der Spieler-INI: von Hand gesetzte
    # DisablePlayerAssists/AlwaysShowPhotoMode = 1 werden so nicht beim ersten Start auf 0 gesetzt (Review 10.12.).
    try {
        $missing = @('DisablePlayerAssists', 'AlwaysShowPhotoMode' | Where-Object { -not ($Json -and $Json.PSObject.Properties[$_]) })
        if (!$missing.Count -or !$State.GameDirectory) { return }
        $ini = Get-CoopDeIniValues ([string]$State.GameDirectory) $missing
        foreach ($key in $missing) { if ($ini.Contains($key)) { $State[$key] = ($ini[$key] -eq '1') } }
    } catch {}
}

function Get-CoopPersonalDeValues($State) {
    # Persoenliche DE-INI-Werte (0/1) aus dem Launcher-Zustand.
    $get = { param($name) if ($State -is [Collections.IDictionary]) { $State[$name] } else { $State.$name } }
    return [ordered]@{
        DisablePlayerAssists = $(if ((& $get 'DisablePlayerAssists') -eq $true) { 1 } else { 0 })
        AlwaysShowPhotoMode = $(if ((& $get 'AlwaysShowPhotoMode') -eq $true) { 1 } else { 0 })
    }
}

function Get-CoopLauncherSettingsUiState([object[]]$Boxes, [hashtable]$Tips, $FavoriteBox = $null) {
    # Fuer -ValidateForm: Namen, Haken und Tooltip-Schluessel der neuen Kaestchen, Eintraege der Favoritenliste.
    return [ordered]@{
        Controls = @($Boxes | ForEach-Object { $_.Name })
        Checked = @($Boxes | ForEach-Object { [bool]$_.Checked })
        ToolTips = @($Boxes | ForEach-Object { [string]$Tips[$_] })
        Favorites = @(if ($FavoriteBox) { $FavoriteBox.Items | ForEach-Object { [string]$_ } })
    }
}

# --- Sitzungsstatistik (6.7) ----------------------------------------------------------------------------------------

function Get-CoopSessionStats([string]$StateRoot) {
    # Aus %LOCALAPPDATA%\TheRunStoryCoop\Sessions\<id>\: launcher.log (erste Zeile = Start, 'stopped' = Ende, sonst
    # Dateizeit), session.json (eigener Spitzname), session-status.json (Spieler). Ordner ohne lesbare Startzeile fallen weg.
    $invariant = [Globalization.CultureInfo]::InvariantCulture
    $sessions = 0; $minutes = 0; $last = $null; $partners = @{}
    $folder = Join-Path ([string]$StateRoot) 'Sessions'
    foreach ($dir in @(Get-ChildItem -LiteralPath $folder -Directory -ErrorAction SilentlyContinue)) {
        try {
            $log = Join-Path $dir.FullName 'launcher.log'
            if (!(Test-Path -LiteralPath $log -PathType Leaf)) { continue }
            $lines = @(Get-Content -LiteralPath $log -Encoding utf8 -ErrorAction Stop)
            if (!$lines.Count) { continue }
            $start = [datetimeoffset]::Parse(($lines[0] -split ' ', 2)[0], $invariant)
            $stopLine = @($lines | Where-Object { $_ -match '^\S+ stopped\b' }) | Select-Object -Last 1
            $end = if ($stopLine) { [datetimeoffset]::Parse(($stopLine -split ' ', 2)[0], $invariant) } else { [datetimeoffset](Get-Item -LiteralPath $log).LastWriteTime }
            $span = [math]::Max(0, [int][math]::Round(($end - $start).TotalMinutes))
            $sessions++; $minutes += $span
            if ($null -eq $last -or $start -gt $last) { $last = $start }
            $own = ''
            try { $own = [string](Get-Content -LiteralPath (Join-Path $dir.FullName 'session.json') -Raw -Encoding utf8 | ConvertFrom-Json).Nickname } catch {}
            $players = @()
            try { $players = @((Get-Content -LiteralPath (Join-Path $dir.FullName 'session-status.json') -Raw -Encoding utf8 | ConvertFrom-Json).Players) } catch {}
            foreach ($nick in @($players | ForEach-Object { [string]$_.Nickname } | Where-Object { $_ -and $_ -ne $own } | Sort-Object -Unique)) {
                if (!$partners.ContainsKey($nick)) { $partners[$nick] = [ordered]@{ Nickname = $nick; Sessions = 0; Minutes = 0 } }
                $partners[$nick].Sessions++; $partners[$nick].Minutes += $span
            }
        } catch { continue }
    }
    $list = @($partners.Values | Sort-Object -Property @{ Expression = { $_.Sessions }; Descending = $true }, @{ Expression = { $_.Minutes }; Descending = $true }, @{ Expression = { $_.Nickname } })
    return [ordered]@{ Sessions = $sessions; TotalMinutes = $minutes; LastSession = $(if ($last) { $last.ToString('o', $invariant) } else { $null }); Partners = $list }
}

function Format-CoopSessionStats($Stats) {
    # Textzeilen fuer das Statistik-Fenster (Sprache ueber Get-CoopUiText).
    $lines = [Collections.Generic.List[string]]::new()
    if (!$Stats.Sessions) { $lines.Add((Get-CoopUiText 'StatsNone')) }
    else {
        $lines.Add(((Get-CoopUiText 'StatsSessions') -f $Stats.Sessions))
        $lines.Add(((Get-CoopUiText 'StatsTime') -f [math]::Floor($Stats.TotalMinutes / 60), ($Stats.TotalMinutes % 60)))
        $lines.Add(((Get-CoopUiText 'StatsLast') -f ([datetimeoffset]::Parse($Stats.LastSession, [Globalization.CultureInfo]::InvariantCulture).LocalDateTime.ToString('g'))))
        if (@($Stats.Partners).Count) {
            $lines.Add(''); $lines.Add((Get-CoopUiText 'StatsPartners'))
            foreach ($p in @($Stats.Partners)) { $lines.Add(('  {0}: {1}×, {2} h {3:00} min' -f $p.Nickname, $p.Sessions, [math]::Floor($p.Minutes / 60), ($p.Minutes % 60))) }
        }
    }
    return $lines.ToArray()
}

function Show-CoopSessionStats($Owner, $Stats) {
    # Kleines Fenster im Launcher-Stil mit den Werten aus Get-CoopSessionStats.
    $dark = [Drawing.Color]::FromArgb(24, 24, 28); $text = [Drawing.Color]::FromArgb(240, 240, 240)
    $lines = @(Format-CoopSessionStats $Stats)
    $form = New-Object Windows.Forms.Form
    $form.Text = Get-CoopUiText 'StatsTitle'; $form.StartPosition = 'CenterParent'; $form.FormBorderStyle = 'FixedDialog'
    $form.MaximizeBox = $false; $form.MinimizeBox = $false; $form.ShowInTaskbar = $false; $form.BackColor = $dark; $form.ForeColor = $text
    $form.ClientSize = New-Object Drawing.Size(420, [math]::Min(560, 60 + 22 * $lines.Count))
    $label = New-Object Windows.Forms.Label; $label.Dock = 'Fill'; $label.Padding = New-Object Windows.Forms.Padding(16)
    $label.Font = New-Object Drawing.Font('Segoe UI', 10); $label.Text = ($lines -join "`n"); $form.Controls.Add($label)
    try { [void]$form.ShowDialog($Owner) } finally { $form.Dispose() }
}
