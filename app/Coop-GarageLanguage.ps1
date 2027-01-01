#requires -Version 7.0
# Garage display only. Keep the original relay messages.
. (Join-Path $PSScriptRoot 'Coop-Language.ps1')
$script:GarageText=@{
    'Fahrzeugwahl pausiert'='Car choice paused'
    'Fahrzeugwahl nicht bestätigt'='Car choice unconfirmed'
    'Bitte das gewünschte Auto im Rennen erneut übernehmen.'='Once in the race, apply your car choice again.'
    'Warte auf Bestätigung. Lass die Garage offen.'='Waiting for confirmation. Keep the garage open.'
    'Fahrzeugwahl wieder bestätigt.'='Car choice confirmed again.'
    'Favorit'='Favorite';'Nur Favoriten'='Favorites only';'Set speichern'='Save preset';'Set laden'='Load preset';'Set löschen'='Delete preset'
    'Fahrzeugset gespeichert.'='Vehicle preset saved.';'Fahrzeugset nicht gefunden.'='Vehicle preset not found.'
    'Fahrzeugset ausgewählt – mit Übernehmen bestätigen.'='Vehicle preset selected. Confirm with Apply.';'Fahrzeugset gelöscht.'='Vehicle preset deleted.'
    'Fahrzeugsets'='Vehicle presets';'Spaß (experimentell)'='Fun (experimental)';'Weitere Autos'='Other cars'
    'The Run Koop – Garage'='The Run Co-op – Garage'
    'Suche dein Spiel ...'='Looking for your game ...'; 'Warte auf dein Spiel ...'='Waiting for your game ...'
    'Auto suchen'='Search cars'; 'Paket'='Pack'; 'Variante / Lack'='Variant / paint'
    'Fürs nächste Rennen übernehmen'='Apply for the next race'; 'Story-Auto'='Story car'
    'Vorschaubild...'='Choose image...'
    'Du wählst nur dein eigenes Auto. Es kommt beim nächsten Etappenstart und bleibt auch nach Retry, solange dieses Fenster offen ist. Der Host muss sein Garage-Fenster ebenfalls offen haben.'='Choose only your own car. It appears at the next stage start and stays selected after Retry while this window is open. The host must also keep their garage open.'
    'Lade Foto von Wikimedia Commons ...'='Loading a photo from Wikimedia Commons ...'
    'Kein Foto gefunden – eigenes Bild hineinziehen oder "Vorschaubild..." wählen.'='No photo found. Drag your own image here or use "Choose image...".'
    'Kein Vorschaubild – ein Bild ins Fenster ziehen oder "Vorschaubild..." wählen.'='No preview. Drag an image into this window or use "Choose image...".'
    'Serie'='Stock'; 'Einzeln'='Single'; 'Style-Pack 1'='Style Pack 1'; 'Style-Pack 2'='Style Pack 2'; 'Style-Pack 3'='Style Pack 3'
    'Gast'='Guest'; ' · wird gehalten'=' · selection held'; ' · aktuell '=' · current '
    'Dein Spieler ist noch nicht im Rennen.'='Your player is not in the race yet.'
    'Auswahl aufgehoben. Die nächste Fahrzeugwahl der Story gilt wieder.'='Selection released. The next story car choice will apply.'
    'Story-Auto: nur der Host kann das Halten beenden (oder einfach ein anderes Auto wählen).'='Story car: only the host can stop holding the selection. Guests can choose another car instead.'
    'Host-Adresse unbekannt.'='Host address is unknown.'; 'Kein Spiel gefunden.'='No game found.'
    'Eigenes Vorschaubild gespeichert.'='Your preview image was saved.'
    'Garage-Fenster.ps1 fehlt.'='Garage-Fenster.ps1 is missing.'
    'Garage-Katalog ist zu gross.'='The garage catalogue is too large.'; 'Ungueltiger Garage-Eintrag.'='Invalid garage catalogue entry.'
    'Ungueltige oder doppelte Fahrzeug-Kennung.'='Invalid or duplicate vehicle key.'; 'Ungueltiger Datenbankname.'='Invalid database entry name.'
    'Module des Spiels nicht lesbar.'='Could not read the game modules.'; 'Das ist kein The-Run-Prozess.'='This is not a The Run process.'
    'Kein Zugriff auf das Spiel (gleiche Rechte wie das Spiel noetig).'='Cannot access the game. Run the garage with the same permissions as the game.'
    'Unerwarteter Spielprozess (nicht 32-Bit).'='Unexpected game process: it is not 32-bit.'
    'LAN-Helper ist in diesem Spiel nicht geladen.'='The LAN helper is not loaded in this game.'
    'Unbekannte LAN-Helper-Version; Garage nicht freigegeben.'='Unsupported LAN helper version. The garage cannot use it.'
    'Aktuelle Vorgabe nicht lesbar.'='Could not read the current car selection.'
    'Kennung steht nicht im Garage-Katalog.'='This vehicle key is not in the garage catalogue.'
    'Schreiben fehlgeschlagen.'='Could not write the car selection.'; 'Kontrolle nach dem Schreiben fehlgeschlagen.'='Car selection verification failed after writing.'
    'LOCALAPPDATA fehlt.'='LOCALAPPDATA is missing.'; 'Ungueltiger Bildname.'='Invalid preview image name.'
    'Nur PNG, JPG oder BMP.'='Use a PNG, JPG or BMP image.'; 'Bild ist zu gross.'='The image is too large (maximum 20 MB).'
    'Spielfenster nicht gefunden.'='Game window not found.'; 'Spielfenster ist minimiert.'='The game window is minimized.'
    'Fenstergroesse nicht lesbar.'='Could not read the game window size.'; 'Spielfenster zu klein.'='The game window is too small.'
    'Das ist kein The-Run-Server.'='This is not a The Run server.'
    'Unbekannte Server-Version; Server-Modus nicht freigegeben.'='Unsupported server version. The garage cannot use it.'
    'Kein Zugriff auf den Server.'='Cannot access the server.'; 'Unerwarteter Serverprozess (nicht 32-Bit).'='Unexpected server process: it is not 32-bit.'
    'Server-Code nicht lesbar.'='Could not read the server code.'
    'Server-Autovorgabe ist umgeleitet (ForceServerPlayersCarHash aktiv?). Bitte im Helper auf 0 setzen.'='The server car getter is redirected. Check whether ForceServerPlayersCarHash is enabled; the garage requires it to be 0.'
    'Unerwarteter Spieler-Offset.'='Unexpected player offset.'
    'Spieler-Auto hat sich inzwischen geaendert; bitte neu suchen.'='The player car changed in the meantime. Wait for the player list to refresh and try again.'
    'Kein Zugriff auf das Spiel.'='Cannot access the game.'
    'Host-Garage nicht erreichbar (Fenster beim Host offen? Firewall TCP 25211?).'='Cannot reach the host garage. Is its window open? Does the firewall allow TCP 25211?'
    'Garage-Version passt nicht.'='Garage versions do not match.'
    'ungueltig'='invalid request'; 'fremder Slot'='player slot is not allowed'
}
$script:GarageText += @{
    'Filter löschen'='Clear filters'
    'Keine Treffer'='No matches'
    'Keine Favoriten'='No favorites'
    '{0} von {1} Autos'='{0} of {1} cars'
    'Suche nach einem oder mehreren Wörtern. Eingabe wählt den ersten Treffer. Esc löscht beide Filter.'='Search by one or more words. Enter selects the first match. Esc clears both filters.'
    'Dieses Auto ist ausgeblendet. Wähle ein Auto aus der Liste oder lösche die Filter.'='This car is hidden. Select a car in the list or clear the filters.'
    'Als Favorit markieren'='Add to favorites'
    'Aus Favoriten entfernen'='Remove from favorites'
    'Favorit hinzugefügt.'='Added to favorites.'
    'Favorit entfernt.'='Removed from favorites.'
    'Name für das Fahrzeugset'='Vehicle preset name'
    'Gib einen neuen Namen ein oder wähle ein gespeichertes Set.'='Enter a new name or choose a saved preset.'
    'Neues Set'='New preset'
    'Gespeichert'='Saved'
    'Lack'='Paint'
    'Set „{0}“ überschreiben?'='Replace preset “{0}”?'
    'Set „{0}“ löschen?'='Delete preset “{0}”?'
    'Gib einen Namen mit 1 bis 48 Zeichen ein.'='Enter a name with 1 to 48 characters.'
    'Du kannst bis zu 32 Sets speichern.'='You can save up to 32 presets.'
    'Mehrere Sets passen. Wähle den genauen Namen aus der Liste.'='Several presets match. Choose the exact name from the list.'
    'Das Set wurde inzwischen geändert. Prüfe die Auswahl erneut.'='This preset has changed. Check your selection again.'
    'Das Auto ist im Katalog nicht verfügbar.'='This car is unavailable in the catalogue.'
    'Dieses Paket ist nicht verfügbar.'='This pack is unavailable.'
    'Diese Lackvariante ist nicht verfügbar.'='This paint variant is unavailable.'
    'Fahrzeugset aktualisiert.'='Vehicle preset updated.'
    'Die Garagenprofile sind ungültig. Die Datei bleibt erhalten.'='Invalid garage profiles. The file has been preserved.'
    'Ein Favorit ist ungültig.'='Invalid favorite.'
    'Die Fahrzeugkennung ist ungültig.'='Invalid vehicle ID.'
    'Zu viele Favoriten.'='Too many favorites.'
}
$script:GaragePatterns=@(
    @('^Gast \(Spieler (\d+)\) nutzt wieder das Story-Auto\.$','Guest (player {0}) has gone back to the story car.'),
    @('^Kennung: (.+)$','Key: {0}'),
    @('^Lack (\d+): Farbe unbekannt$','Paint {0}: colour unknown'),
    @('^Lack (\d+): (.+)$','Paint {0}: {1}'),
    @('^Spaß \(experimentell, nicht offiziell fahrbar\) – Liste aus: (.+)$','Fun vehicle (experimental, not officially driveable). Source: {0}'),
    @('^Tier (.+) von 6 \(Serienversion laut NFS-Wiki\)$','Tier {0} of 6 (stock version, according to the NFS Wiki)'),
    @('^Tier (\d+)$','Tier {0}'),
    @('^Dein Auto \((.+)\) – warte, bis du im Rennen bist \.\.\.$','Your car ({0}) – waiting for you to enter a race ...'),
    @('^Dein Auto · Spieler (\d+) \((.+)\)(.*)$','Your car · Player {0} ({1}){2}'),
    @('^Spieler (\d+) ist gerade nicht im Rennen\.$','Player {0} is not in the race right now.'),
    @('^Übernommen: (.+) – kommt beim nächsten Etappenstart und wird gehalten \(Fenster offen lassen\)\.$','Applied: {0}. Appears at the next stage start and stays selected while this window is open.'),
    @('^Gast \(Spieler (\d+)\) hat ein Auto gewählt\.$','Guest (player {0}) selected a car.'),
    @('^Auto für Spieler (.+) erneut gesetzt \(Retry/Checkpoint\)\.$','Car selection restored for player(s) {0} (Retry/checkpoint).'),
    @('^Unerwarteter Altwert (0x[0-9A-F]+); nichts geschrieben\.$','Unexpected previous value {0}; nothing was written.'),
    @('^Speicher nicht lesbar bei (0x[0-9A-F]+)\.$','Could not read memory at {0}.'),
    @('^(.+) mehrfach geladen\.$','{0} is loaded more than once.')
)
$script:GarageTranslations=@{
    'Car choice paused'=@{ru='Выбор машины приостановлен'; es='Selección en pausa'; pt='Seleção pausada'}
    'Car choice unconfirmed'=@{ru='Выбор машины не подтверждён'; es='Selección sin confirmar'; pt='Seleção sem confirmação'}
    'Once in the race, apply your car choice again.'=@{ru='В гонке подтвердите выбор машины ещё раз.'; es='Vuelve a aplicar la selección en la carrera.'; pt='Na corrida, aplique a seleção de novo.'}
    'Waiting for confirmation. Keep the garage open.'=@{ru='Ждём подтверждения. Не закрывайте гараж.'; es='Esperando confirmación. Deja el garaje abierto.'; pt='Aguardando confirmação. Mantenha a garagem aberta.'}
    'Car choice confirmed again.'=@{ru='Выбор машины снова подтверждён.'; es='Selección confirmada de nuevo.'; pt='Seleção confirmada de novo.'}
    'Favorite'=@{ru='Избранное'; es='Favorito'; pt='Favorito'}
    'Favorites only'=@{ru='Избранные'; es='Solo favoritos'; pt='Só favoritos'}
    'Save preset'=@{ru='Сохранить'; es='Guardar'; pt='Salvar'}
    'Load preset'=@{ru='Загрузить'; es='Cargar'; pt='Carregar'}
    'Delete preset'=@{ru='Удалить'; es='Eliminar'; pt='Excluir'}
    'Vehicle preset saved.'=@{ru='Набор сохранён.'; es='Ajuste guardado.'; pt='Configuração salva.'}
    'Vehicle preset not found.'=@{ru='Набор не найден.'; es='No se encontró el ajuste.'; pt='Configuração não encontrada.'}
    'Vehicle preset selected. Confirm with Apply.'=@{ru='Набор выбран. Нажмите «Применить для следующей гонки».'; es='Ajuste seleccionado. Pulsa «Aplicar en la próxima carrera».'; pt='Configuração selecionada. Clique em “Aplicar na próxima corrida”.'}
    'Vehicle preset deleted.'=@{ru='Набор удалён.'; es='Ajuste eliminado.'; pt='Configuração excluída.'}
    'Vehicle presets'=@{ru='Наборы машин'; es='Ajustes de vehículos'; pt='Configurações de carros'}
    'Fun (experimental)'=@{ru='Для забавы (тест)'; es='Extras (en pruebas)'; pt='Extras (em teste)'}
    'Other cars'=@{ru='Другие машины'; es='Otros coches'; pt='Outros carros'}
    'The Run Co-op – Garage'=@{ru='The Run Кооператив – Гараж'; es='The Run Cooperativo – Garaje'; pt='The Run Cooperativo – Garagem'}
    'Looking for your game ...'=@{ru='Поиск игры…'; es='Buscando tu partida…'; pt='Procurando seu jogo…'}
    'Waiting for your game ...'=@{ru='Ожидание запуска игры…'; es='Esperando a que inicies el juego…'; pt='Aguardando o início do jogo…'}
    'Search cars'=@{ru='Поиск машины'; es='Buscar coches'; pt='Buscar carros'}
    'Pack'=@{ru='Пакет'; es='Paquete'; pt='Pacote'}
    'Variant / paint'=@{ru='Вариант / цвет'; es='Variante / pintura'; pt='Variante / pintura'}
    'Apply for the next race'=@{ru='Применить для следующей гонки'; es='Aplicar en la próxima carrera'; pt='Aplicar na próxima corrida'}
    'Story car'=@{ru='По сюжету'; es='De la historia'; pt='Da história'}
    'Choose image...'=@{ru='Выбрать фото…'; es='Elegir imagen…'; pt='Escolher foto…'}
    'Choose only your own car. It appears at the next stage start and stays selected after Retry while this window is open. The host must also keep their garage open.'=@{ru='Вы выбираете только свою машину. Она появится в начале следующего этапа. Чтобы сохранить выбор при повторе, оставьте это окно открытым. У хоста гараж тоже должен быть открыт.'; es='Solo eliges tu coche. Aparecerá al inicio de la próxima etapa. Deja esta ventana abierta para mantener la selección al reintentar. El anfitrión también debe dejar abierto su garaje.'; pt='Você escolhe apenas o seu carro. Ele aparecerá no início da próxima etapa. Deixe esta janela aberta para manter a escolha ao tentar de novo. O anfitrião também deve manter a garagem aberta.'}
    'Loading a photo from Wikimedia Commons ...'=@{ru='Загрузка фото с Викисклада…'; es='Cargando foto de Wikimedia Commons…'; pt='Carregando foto do Wikimedia Commons…'}
    'No photo found. Drag your own image here or use "Choose image...".'=@{ru='Фото не найдено. Перетащите его сюда или нажмите «Выбрать фото…».'; es='No se encontró ninguna foto. Arrastra una aquí o pulsa «Elegir imagen…».'; pt='Foto não encontrada. Arraste uma para cá ou clique em “Escolher foto…”.'}
    'No preview. Drag an image into this window or use "Choose image...".'=@{ru='Нет фото. Перетащите его в окно или нажмите «Выбрать фото…».'; es='Sin vista previa. Arrastra una imagen aquí o pulsa «Elegir imagen…».'; pt='Sem prévia. Arraste uma imagem para cá ou clique em “Escolher foto…”.'}
    'Stock'=@{ru='Заводской'; es='De serie'; pt='Original'}
    'Single'=@{ru='Отдельный'; es='Individual'; pt='Individual'}
    'Style Pack 1'=@{ru='Стиль 1'; es='Estilo 1'; pt='Estilo 1'}
    'Style Pack 2'=@{ru='Стиль 2'; es='Estilo 2'; pt='Estilo 2'}
    'Style Pack 3'=@{ru='Стиль 3'; es='Estilo 3'; pt='Estilo 3'}
    'Guest'=@{ru='Гость'; es='Invitado'; pt='Convidado'}
    'Host'=@{ru='Хост'; es='Anfitrión'; pt='Anfitrião'}
    ' · selection held'=@{ru=' · выбор закреплён'; es=' · selección fija'; pt=' · escolha fixa'}
    ' · current '=@{ru=' · сейчас '; es=' · actual '; pt=' · atual '}
    'Your player is not in the race yet.'=@{ru='Вы ещё не в гонке.'; es='Aún no estás en la carrera.'; pt='Você ainda não está na corrida.'}
    'Selection released. The next story car choice will apply.'=@{ru='Выбор снят. При следующей смене машина будет выбрана по сюжету.'; es='Selección anulada. Se usará el próximo coche que elijas en la historia.'; pt='Escolha cancelada. Será usado o próximo carro que você escolher na história.'}
    'Story car: only the host can stop holding the selection. Guests can choose another car instead.'=@{ru='Только хост может снять закрепление машины. Гости могут выбрать другую машину.'; es='Solo el anfitrión puede anular la selección fija para volver al coche de la historia. Los invitados pueden elegir otro coche.'; pt='Só o anfitrião pode cancelar a escolha fixa para voltar ao carro da história. Os convidados podem escolher outro carro.'}
    'Host address is unknown.'=@{ru='Адрес хоста неизвестен.'; es='Se desconoce la dirección del anfitrión.'; pt='Endereço do anfitrião desconhecido.'}
    'No game found.'=@{ru='Игра не найдена.'; es='No se encontró ninguna partida.'; pt='Jogo não encontrado.'}
    'Your preview image was saved.'=@{ru='Ваше фото сохранено.'; es='Tu imagen de vista previa se ha guardado.'; pt='Sua imagem de prévia foi salva.'}
    'Garage-Fenster.ps1 is missing.'=@{ru='Файл Garage-Fenster.ps1 не найден.'; es='Falta Garage-Fenster.ps1.'; pt='Arquivo Garage-Fenster.ps1 ausente.'}
    'The garage catalogue is too large.'=@{ru='Каталог гаража слишком большой.'; es='El catálogo del garaje es demasiado grande.'; pt='O catálogo da garagem é grande demais.'}
    'Invalid garage catalogue entry.'=@{ru='Неверная запись в каталоге гаража.'; es='Entrada no válida en el catálogo del garaje.'; pt='Entrada inválida no catálogo da garagem.'}
    'Invalid or duplicate vehicle key.'=@{ru='Ключ машины неверен или уже используется.'; es='Clave de vehículo no válida o duplicada.'; pt='Chave de veículo inválida ou duplicada.'}
    'Invalid database entry name.'=@{ru='Неверное имя записи в базе данных.'; es='Nombre de registro no válido en la base de datos.'; pt='Nome de registro inválido no banco de dados.'}
    'Could not read the game modules.'=@{ru='Не удалось прочитать модули игры.'; es='No se pudieron leer los módulos del juego.'; pt='Não foi possível ler os módulos do jogo.'}
    'This is not a The Run process.'=@{ru='Этот процесс не относится к The Run.'; es='El proceso no pertenece a The Run.'; pt='O processo não pertence ao The Run.'}
    'Cannot access the game. Run the garage with the same permissions as the game.'=@{ru='Нет доступа к игре. Запустите гараж с теми же правами, что и игру.'; es='Sin acceso al juego. Abre el garaje con los mismos permisos que el juego.'; pt='Sem acesso ao jogo. Abra a garagem com as mesmas permissões do jogo.'}
    'Unexpected game process: it is not 32-bit.'=@{ru='Ожидался 32-разрядный процесс игры.'; es='Se esperaba un proceso de juego de 32 bits.'; pt='Era esperado um processo de jogo de 32 bits.'}
    'The LAN helper is not loaded in this game.'=@{ru='Модуль LAN не загружен в игре.'; es='El módulo LAN no está cargado en esta partida.'; pt='O módulo LAN não foi carregado neste jogo.'}
    'Unsupported LAN helper version. The garage cannot use it.'=@{ru='Гараж не поддерживает эту версию модуля LAN.'; es='El garaje no admite esta versión del módulo LAN.'; pt='A garagem não aceita esta versão do módulo LAN.'}
    'Could not read the current car selection.'=@{ru='Не удалось определить выбранную машину.'; es='No se pudo leer la selección de coche actual.'; pt='Não foi possível ler a seleção atual de carro.'}
    'This vehicle key is not in the garage catalogue.'=@{ru='Ключа этой машины нет в каталоге гаража.'; es='La clave del vehículo no figura en el catálogo del garaje.'; pt='A chave do veículo não consta no catálogo da garagem.'}
    'Could not write the car selection.'=@{ru='Не удалось записать выбор машины.'; es='No se pudo guardar la selección de coche.'; pt='Não foi possível gravar a escolha do carro.'}
    'Car selection verification failed after writing.'=@{ru='Не удалось проверить выбор машины после записи.'; es='No se pudo verificar la selección tras guardarla.'; pt='Não foi possível verificar a escolha do carro após gravá-la.'}
    'LOCALAPPDATA is missing.'=@{ru='Переменная LOCALAPPDATA не задана.'; es='Falta LOCALAPPDATA.'; pt='Variável LOCALAPPDATA ausente.'}
    'Invalid preview image name.'=@{ru='Недопустимое имя файла фото.'; es='Nombre de imagen de vista previa no válido.'; pt='Nome de imagem de prévia inválido.'}
    'Use a PNG, JPG or BMP image.'=@{ru='Выберите файл PNG, JPG или BMP.'; es='Usa una imagen PNG, JPG o BMP.'; pt='Use uma imagem PNG, JPG ou BMP.'}
    'The image is too large (maximum 20 MB).'=@{ru='Изображение слишком большое (до 20 МБ).'; es='Imagen demasiado grande (máximo 20 MB).'; pt='Imagem grande demais (máximo de 20 MB).'}
    'Game window not found.'=@{ru='Окно игры не найдено.'; es='No se encontró la ventana del juego.'; pt='Janela do jogo não encontrada.'}
    'The game window is minimized.'=@{ru='Окно игры свёрнуто.'; es='La ventana del juego está minimizada.'; pt='A janela do jogo está minimizada.'}
    'Could not read the game window size.'=@{ru='Не удалось определить размер окна игры.'; es='No se pudo determinar el tamaño de la ventana del juego.'; pt='Não foi possível determinar o tamanho da janela do jogo.'}
    'The game window is too small.'=@{ru='Окно игры слишком маленькое.'; es='La ventana del juego es demasiado pequeña.'; pt='A janela do jogo é pequena demais.'}
    'This is not a The Run server.'=@{ru='Это не сервер The Run.'; es='Este servidor no es de The Run.'; pt='Este servidor não é do The Run.'}
    'Unsupported server version. The garage cannot use it.'=@{ru='Гараж не поддерживает эту версию сервера.'; es='El garaje no admite esta versión del servidor.'; pt='A garagem não aceita esta versão do servidor.'}
    'Cannot access the server.'=@{ru='Нет доступа к серверу.'; es='Sin acceso al servidor.'; pt='Sem acesso ao servidor.'}
    'Unexpected server process: it is not 32-bit.'=@{ru='Ожидался 32-разрядный процесс сервера.'; es='Se esperaba un proceso de servidor de 32 bits.'; pt='Era esperado um processo de servidor de 32 bits.'}
    'Could not read the server code.'=@{ru='Не удалось прочитать код сервера.'; es='No se pudo leer el código del servidor.'; pt='Não foi possível ler o código do servidor.'}
    'The server car getter is redirected. Check whether ForceServerPlayersCarHash is enabled; the garage requires it to be 0.'=@{ru='Выбор машины на сервере перенаправлен. Установите ForceServerPlayersCarHash в 0 в настройках модуля LAN.'; es='La selección de coche está redirigida en el servidor. Pon ForceServerPlayersCarHash en 0 en el módulo LAN.'; pt='A seleção de carro no servidor foi redirecionada. Defina ForceServerPlayersCarHash como 0 no módulo LAN.'}
    'Unexpected player offset.'=@{ru='Неожиданное смещение данных игрока.'; es='Desplazamiento de datos del jugador inesperado.'; pt='Deslocamento inesperado dos dados do jogador.'}
    'The player car changed in the meantime. Wait for the player list to refresh and try again.'=@{ru='Машина игрока изменилась. Дождитесь обновления списка игроков и повторите попытку.'; es='El coche ha cambiado. Espera a que se actualice la lista de jugadores y vuelve a intentarlo.'; pt='O carro mudou. Aguarde a atualização da lista de jogadores e tente de novo.'}
    'Cannot access the game.'=@{ru='Нет доступа к игре.'; es='Sin acceso al juego.'; pt='Sem acesso ao jogo.'}
    'Cannot reach the host garage. Is its window open? Does the firewall allow TCP 25211?'=@{ru='Гараж хоста недоступен. Проверьте, открыто ли окно гаража и разрешён ли порт TCP 25211.'; es='No se puede acceder al garaje del anfitrión. ¿Está abierto? ¿Permite el cortafuegos el puerto TCP 25211?'; pt='Sem acesso à garagem do anfitrião. A janela está aberta? O firewall permite a porta TCP 25211?'}
    'Garage versions do not match.'=@{ru='Версии гаража не совпадают.'; es='Las versiones del garaje no coinciden.'; pt='As versões da garagem são diferentes.'}
    'invalid request'=@{ru='неверный запрос'; es='solicitud no válida'; pt='solicitação inválida'}
    'player slot is not allowed'=@{ru='нет доступа к месту игрока'; es='plaza de jugador no permitida'; pt='vaga de jogador não permitida'}
    'Clear filters'=@{ru='Сбросить'; es='Borrar filtros'; pt='Limpar filtros'}
    'No matches'=@{ru='Ничего не найдено'; es='Sin resultados'; pt='Sem resultados'}
    'No favorites'=@{ru='Избранное пусто'; es='Sin favoritos'; pt='Sem favoritos'}
    '{0} of {1} cars'=@{ru='Машин: {0} из {1}'; es='{0} de {1} coches'; pt='{0} de {1} carros'}
    'Search by one or more words. Enter selects the first match. Esc clears both filters.'=@{ru='Введите одно или несколько слов. Enter выбирает первый результат, Esc сбрасывает оба фильтра.'; es='Busca una o varias palabras. Intro selecciona el primer resultado y Esc borra ambos filtros.'; pt='Busque uma ou mais palavras. Enter seleciona o primeiro resultado e Esc limpa os dois filtros.'}
    'This car is hidden. Select a car in the list or clear the filters.'=@{ru='Эта машина скрыта. Выберите машину из списка или сбросьте фильтры.'; es='Este coche está oculto. Elige uno de la lista o borra los filtros.'; pt='Este carro está oculto. Escolha um da lista ou limpe os filtros.'}
    'Add to favorites'=@{ru='Добавить в избранное'; es='Añadir a favoritos'; pt='Adicionar aos favoritos'}
    'Remove from favorites'=@{ru='Удалить из избранного'; es='Quitar de favoritos'; pt='Remover dos favoritos'}
    'Added to favorites.'=@{ru='Машина добавлена в избранное.'; es='Coche añadido a favoritos.'; pt='Carro adicionado aos favoritos.'}
    'Removed from favorites.'=@{ru='Машина удалена из избранного.'; es='Coche eliminado de favoritos.'; pt='Carro removido dos favoritos.'}
    'Vehicle preset name'=@{ru='Название набора'; es='Nombre del ajuste'; pt='Nome da configuração'}
    'Enter a new name or choose a saved preset.'=@{ru='Введите новое название или выберите сохранённый набор.'; es='Escribe un nombre nuevo o elige un ajuste guardado.'; pt='Digite um nome novo ou escolha uma configuração salva.'}
    'New preset'=@{ru='Новый набор'; es='Nuevo ajuste'; pt='Nova configuração'}
    'Saved'=@{ru='Сохранено'; es='Guardado'; pt='Salvo'}
    'Paint'=@{ru='Цвет'; es='Pintura'; pt='Pintura'}
    'Replace preset “{0}”?'=@{ru='Заменить набор «{0}»?'; es='¿Reemplazar el ajuste «{0}»?'; pt='Substituir a configuração “{0}”?'}
    'Delete preset “{0}”?'=@{ru='Удалить набор «{0}»?'; es='¿Eliminar el ajuste «{0}»?'; pt='Excluir a configuração “{0}”?'}
    'Enter a name with 1 to 48 characters.'=@{ru='Введите название длиной от 1 до 48 символов.'; es='Escribe un nombre de 1 a 48 caracteres.'; pt='Digite um nome de 1 a 48 caracteres.'}
    'You can save up to 32 presets.'=@{ru='Можно сохранить до 32 наборов.'; es='Puedes guardar hasta 32 ajustes.'; pt='Você pode salvar até 32 configurações.'}
    'Several presets match. Choose the exact name from the list.'=@{ru='Найдено несколько наборов. Выберите точное название из списка.'; es='Hay varios ajustes que coinciden. Elige el nombre exacto de la lista.'; pt='Há várias configurações correspondentes. Escolha o nome exato na lista.'}
    'This preset has changed. Check your selection again.'=@{ru='Набор изменился. Проверьте выбор ещё раз.'; es='El ajuste ha cambiado. Revisa tu selección.'; pt='A configuração mudou. Confira sua seleção.'}
    'This car is unavailable in the catalogue.'=@{ru='Этой машины нет в каталоге.'; es='Este coche no está disponible en el catálogo.'; pt='Este carro não está disponível no catálogo.'}
    'This pack is unavailable.'=@{ru='Этот пакет недоступен.'; es='Este paquete no está disponible.'; pt='Este pacote não está disponível.'}
    'This paint variant is unavailable.'=@{ru='Этот цвет недоступен.'; es='Esta variante de pintura no está disponible.'; pt='Esta opção de pintura não está disponível.'}
    'Vehicle preset updated.'=@{ru='Набор обновлён.'; es='Ajuste actualizado.'; pt='Configuração atualizada.'}
    'Invalid garage profiles. The file has been preserved.'=@{ru='Профили гаража повреждены. Файл сохранён без изменений.'; es='Perfiles de garaje no válidos. El archivo se ha conservado.'; pt='Perfis de garagem inválidos. O arquivo foi preservado.'}
    'Invalid favorite.'=@{ru='Недопустимая запись в избранном.'; es='Favorito no válido.'; pt='Favorito inválido.'}
    'Invalid vehicle ID.'=@{ru='Неверный ID машины.'; es='ID de vehículo no válido.'; pt='ID de veículo inválido.'}
    'Too many favorites.'=@{ru='Слишком много избранных машин.'; es='Demasiados favoritos.'; pt='Favoritos demais.'}
    'Guest (player {0}) has gone back to the story car.'=@{ru='Гость (игрок {0}) снова на машине из сюжета.'; es='El invitado (jugador {0}) vuelve al coche de la historia.'; pt='O convidado (jogador {0}) voltou ao carro da história.'}
    'Key: {0}'=@{ru='Ключ: {0}'; es='Clave: {0}'; pt='Chave: {0}'}
    'Paint {0}: colour unknown'=@{ru='Цвет {0}: неизвестен'; es='Pintura {0}: color desconocido'; pt='Pintura {0}: cor desconhecida'}
    'Paint {0}: {1}'=@{ru='Цвет {0}: {1}'; es='Pintura {0}: {1}'; pt='Pintura {0}: {1}'}
    'Fun vehicle (experimental, not officially driveable). Source: {0}'=@{ru='Тестовая машина. В обычной игре недоступна для вождения. Источник: {0}'; es='Vehículo de prueba. No se puede conducir en el juego normal. Fuente: {0}'; pt='Veículo de teste. Não dá para dirigir no jogo normal. Fonte: {0}'}
    'Tier {0} of 6 (stock version, according to the NFS Wiki)'=@{ru='Класс {0} из 6 (заводская версия по данным NFS Wiki)'; es='Clase {0} de 6 (de serie, según NFS Wiki)'; pt='Classe {0} de 6 (versão original, segundo a NFS Wiki)'}
    'Tier {0}'=@{ru='Класс {0}'; es='Clase {0}'; pt='Classe {0}'}
    'Your car ({0}) – waiting for you to enter a race ...'=@{ru='Ваша машина ({0}) — ожидание входа в гонку…'; es='Tu coche ({0}) – esperando a que entres en la carrera…'; pt='Seu carro ({0}) – aguardando sua entrada na corrida…'}
    'Your car · Player {0} ({1}){2}'=@{ru='Ваша машина · Игрок {0} ({1}){2}'; es='Tu coche · Jugador {0} ({1}){2}'; pt='Seu carro · Jogador {0} ({1}){2}'}
    'Player {0} is not in the race right now.'=@{ru='Игрок {0} сейчас не в гонке.'; es='El jugador {0} no está en la carrera.'; pt='O jogador {0} não está na corrida.'}
    'Applied: {0}. Appears at the next stage start and stays selected while this window is open.'=@{ru='Выбрано: {0}. Со следующего этапа, пока это окно открыто.'; es='Selección: {0}. Se aplicará desde la próxima etapa mientras esta ventana siga abierta.'; pt='Seleção: {0}. Vale a partir da próxima etapa enquanto esta janela estiver aberta.'}
    'Guest (player {0}) selected a car.'=@{ru='Гость (игрок {0}) выбрал машину.'; es='El invitado (jugador {0}) eligió un coche.'; pt='O convidado (jogador {0}) escolheu um carro.'}
    'Car selection restored for player(s) {0} (Retry/checkpoint).'=@{ru='Выбор машин восстановлен (повтор или контрольная точка). Игроки: {0}.'; es='Selección restaurada para {0} (reintento o punto de control).'; pt='Escolha restaurada para {0} (nova tentativa ou ponto de controle).'}
    'Unexpected previous value {0}; nothing was written.'=@{ru='Неожиданное исходное значение {0}. Изменения не внесены.'; es='Valor anterior inesperado ({0}). No se ha escrito nada.'; pt='Valor anterior inesperado ({0}). Nada foi gravado.'}
    'Could not read memory at {0}.'=@{ru='Не удалось прочитать память по адресу {0}.'; es='No se pudo leer la memoria en {0}.'; pt='Não foi possível ler a memória em {0}.'}
    '{0} is loaded more than once.'=@{ru='Модуль {0} загружен несколько раз.'; es='{0} se ha cargado más de una vez.'; pt='{0} foi carregado mais de uma vez.'}
    'Host rejected the request:'=@{ru='Хост отклонил запрос:'; es='El anfitrión rechazó la solicitud:'; pt='O anfitrião recusou a solicitação:'}
    'Could not accept guest requests:'=@{ru='Не удалось принять запросы гостей:'; es='No se pudieron aceptar solicitudes de invitados:'; pt='Não foi possível aceitar solicitações de convidados:'}
    '★ Fun ·'=@{ru='★ Для забавы ·'; es='★ Extras ·'; pt='★ Extras ·'}
    'Photo:'=@{ru='Фото:'; es='Foto:'; pt='Foto:'}
    'Image:'=@{ru='Изображение:'; es='Imagen:'; pt='Imagem:'}
    'Silver'=@{ru='Серебристый'; es='Plateado'; pt='Prata'}
    'Dark red'=@{ru='Тёмно-красный'; es='Rojo oscuro'; pt='Vermelho escuro'}
    'Yellow'=@{ru='Жёлтый'; es='Amarillo'; pt='Amarelo'}
    'Teal'=@{ru='Бирюзовый'; es='Turquesa'; pt='Turquesa'}
    'Black'=@{ru='Чёрный'; es='Negro'; pt='Preto'}
    'White'=@{ru='Белый'; es='Blanco'; pt='Branco'}
    'Grey'=@{ru='Серый'; es='Gris'; pt='Cinza'}
    'Dark blue'=@{ru='Тёмно-синий'; es='Azul oscuro'; pt='Azul escuro'}
    'Red'=@{ru='Красный'; es='Rojo'; pt='Vermelho'}
    'Blue'=@{ru='Синий'; es='Azul'; pt='Azul'}
    'Dark grey'=@{ru='Тёмно-серый'; es='Gris oscuro'; pt='Cinza escuro'}
    'Orange'=@{ru='Оранжевый'; es='Naranja'; pt='Laranja'}
    'Light blue'=@{ru='Голубой'; es='Azul claro'; pt='Azul claro'}
    'Brown'=@{ru='Коричневый'; es='Marrón'; pt='Marrom'}
    'Dark green'=@{ru='Тёмно-зелёный'; es='Verde oscuro'; pt='Verde escuro'}
    'Lime green'=@{ru='Лаймовый'; es='Verde lima'; pt='Verde-limão'}
    'Pink'=@{ru='Розовый'; es='Rosa'; pt='Rosa'}
    'Purple'=@{ru='Фиолетовый'; es='Violeta'; pt='Roxo'}
    'Green'=@{ru='Зелёный'; es='Verde'; pt='Verde'}
}
function Get-GarageTranslation([string]$English,[string]$Language){
    if($Language -eq 'en'){return $English}
    $row=$script:GarageTranslations[$English]
    if($row -and $row[$Language]){return $row[$Language]}
    return $English
}
function Get-GarageUiText([string]$Text,[string]$Language=$script:CoopLanguage){
    if($Text -ceq 'Italian Pack · 1.2.0'){return $Text}
    if($Text -ceq 'Italian Pack · gesperrt' -and $Language -ne 'de'){return @{en='Italian Pack · locked';ru='Italian Pack · заблокировано';es='Italian Pack · bloqueado';pt='Italian Pack · bloqueado'}[$Language]}
    if($Text -ceq 'Italian Pack 1.2.0 bei allen Spielern erforderlich.' -and $Language -ne 'de'){return @{en='All players need Italian Pack 1.2.0.';ru='Всем игрокам нужен Italian Pack 1.2.0.';es='Todos necesitan Italian Pack 1.2.0.';pt='Todos precisam do Italian Pack 1.2.0.'}[$Language]}
    if($Language -eq 'de'){return $Text}
    if($script:GarageText.ContainsKey($Text)){
        return Get-GarageTranslation $script:GarageText[$Text] $Language
    }
    foreach($prefix in @('Gast-Anfragen nicht moeglich: ','Host lehnt ab: ')){
        if($Text.StartsWith($prefix)){
            $label=if($prefix -eq 'Host lehnt ab: '){'Host rejected the request:'}else{'Could not accept guest requests:'}
            return (Get-GarageTranslation $label $Language)+' '+(Get-GarageUiText $Text.Substring($prefix.Length) $Language)
        }
    }
    foreach($pattern in $script:GaragePatterns){
        $match=[regex]::Match($Text,$pattern[0])
        if(!$match.Success){continue}
        $values=@(for($index=1;$index -lt $match.Groups.Count;$index++){
            $part=$match.Groups[$index].Value
            # Translate the role and status markers, never substrings in a name or vehicle ID.
            if($pattern[1].StartsWith('Your car')){
                if($part -eq 'Gast'){$part=Get-GarageTranslation 'Guest' $Language}
                elseif($part -eq 'Host'){$part=Get-GarageTranslation 'Host' $Language}
                elseif($index -eq 3){
                    foreach($token in ' · aktuell ',' · wird gehalten'){
                        $part=$part.Replace($token,(Get-GarageTranslation $script:GarageText[$token] $Language))
                    }
                }
            }elseif($pattern[1].StartsWith('Applied: ')){
                if($part -match '^(.+ · )(Serie|Einzeln|Style-Pack [123])( \d+)$'){
                    $part=$Matches[1]+(Get-GarageTranslation $script:GarageText[$Matches[2]] $Language)+$Matches[3]
                }
            }
            $part
        })
        return (Get-GarageTranslation $pattern[1] $Language) -f $values
    }
    $credits=@{'★ Spaß · '='★ Fun ·';'Foto: '='Photo:';'Bild: '='Image:'}
    foreach($prefix in $credits.Keys){
        if($Text.StartsWith($prefix)){
            return (Get-GarageTranslation $credits[$prefix] $Language)+' '+$Text.Substring($prefix.Length)
        }
    }
    return ConvertTo-CoopUserError $Text $Language
}
