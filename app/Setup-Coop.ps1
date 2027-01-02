# Windows PowerShell5.1 GUI: runtime7 is prepared by the installation worker (visible, minimized console since 26.11.).
param([ValidateSet('auto','de','en','ru','es','pt')][string]$Language='auto',[switch]$ValidateForm,[string]$Screenshot)
# Shared by the standalone Windows PowerShell setup and the PowerShell 7 launcher.
# The two-letter codes are personal preferences. They never select a game's language.
$script:CoopUiLanguages = [ordered]@{
    de = 'Deutsch'
    en = 'English'
    ru = 'Русский'
    es = 'Español'
    pt = 'Português (BR)'
}

function Get-CoopUiLanguageNames {
    return [string[]]$script:CoopUiLanguages.Values
}

function Get-CoopUiLanguageIndex([string]$Code) {
    $index = [array]::IndexOf([string[]]$script:CoopUiLanguages.Keys, $Code.ToLowerInvariant())
    if ($index -lt 0) { return 1 }
    return $index
}

function Get-CoopUiLanguageCode([int]$Index) {
    if ($Index -lt 0 -or $Index -ge $script:CoopUiLanguages.Count) { return 'en' }
    return ([string[]]$script:CoopUiLanguages.Keys)[$Index]
}

function Resolve-CoopUiLanguage(
    [string]$Requested = 'auto',
    [string]$StateRoot = (Join-Path $env:LOCALAPPDATA 'TheRunStoryCoop'),
    [string]$CultureName = [Globalization.CultureInfo]::CurrentUICulture.Name
) {
    if ($script:CoopUiLanguages.Contains($Requested)) { return $Requested.ToLowerInvariant() }
    try {
        $path = Join-Path $StateRoot 'language.json'
        $item = Get-Item -LiteralPath $path -ErrorAction Stop
        if (!$item.PSIsContainer -and $item.Length -le 4096) {
            $raw = [IO.File]::ReadAllText($item.FullName)
            # ConvertFrom-Json unwraps single-element arrays in older PowerShell.
            if ($raw.TrimStart().StartsWith('{')) {
                $saved = ConvertFrom-Json -InputObject $raw -ErrorAction Stop
                if ($saved.Language -is [string] -and $script:CoopUiLanguages.Contains($saved.Language)) {
                    return $saved.Language.ToLowerInvariant()
                }
            }
        }
    } catch { } # Missing/damaged settings must not prevent startup.
    if ($CultureName -match '^de($|-)') { return 'de' }
    return 'en'
}

$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
$script:CoopLanguage=Resolve-CoopUiLanguage -Requested $Language
$words=@{
 de=@{
  ClearSource='Auswahl aufheben'
  SettingsReadOnly='Die Datei settings.json ist schreibgeschützt. Prüfe den Schreibschutz, um den neuen Spielordner zu speichern.'
  Title='The Run Co-op – Installation'
  Heading='Bereit für euren gemeinsamen Run'
  Intro='Installiert oder aktualisiert die Koop-Mod. Deine Einstellungen und Spielstände bleiben erhalten.'
  Game='Spielordner'
  Browse='Durchsuchen…'
  Lan='Fehlende LAN-Dateien bei Bedarf von MEGA laden (ca. 16 MB)'
  Import='LAN-Archiv auswählen…'
  Folder='LAN-Ordner auswählen…'
  Imported='Optionaler Import'
  Credit='LAN Script: Hypercycle, And799, mRally2 · Helfer und ASI-Loader (MIT) sind enthalten'
  Shortcut='Desktop-Verknüpfung erstellen'
  Install='Installieren / aktualisieren'
  Close='Schließen'
  Ready='Das Setup sucht zuerst lokal. Wähle den Spielordner und starte die Installation.'
  Checking='Dateien und Voraussetzungen werden geprüft…'
  Runtime='PowerShell7 wird geprüft / bei Bedarf vorbereitet…'
  Downloading='Originales LAN-Paket wird heruntergeladen und geprüft…'
  Importing='LAN-Dateien werden entpackt und geprüft…'
  Backup='Aktueller Spielstand wird gesichert…'
  Installing='Koop-Mod wird installiert…'
  Done='Installation abgeschlossen. Du kannst den Launcher öffnen.'
  LanguageWarning='Installation abgeschlossen. Die Sprache konnte nicht gespeichert werden.'
  Launch='Launcher öffnen'
  Failed='Installation nicht abgeschlossen. Einzelheiten stehen unten.'
  Needs='LAN-Dateien fehlen. Wähle ein Archiv oder einen Ordner oder erlaube den Download von MEGA.'
  Busy='Die Installation läuft. Bitte bis zum Abschluss warten.'
  Details='Einzelheiten'
  NeedGame='Bitte den Ordner mit Need For Speed The Run.exe wählen.'
  NotStarted='Vorschau: keine Installation gestartet.'
  Archive='LAN-Archiv'
  MissingStarter='TheRunCoop-Starter.exe fehlt im Paketordner. Bitte das Setup erneut ausführen.'
  InvalidResult='Das Setup konnte den Abschluss nicht bestätigen. Prüfe das Protokoll im folgenden Ordner.'
  Installed='Installiert'
  PackageFolder='Ordner'
  BackupFolder='Sicherung'
  Rollback='Die Rücknahme war unvollständig. Bewahre die Sicherung auf und prüfe das Protokoll vor einem neuen Versuch.'
  SaveChanged='Der Spielstand hat sich geändert. Die Sicherung bleibt erhalten. Es wurde kein Spielstand zurückgespielt.'
  SaveLink='Der Spielstand enthält eine Verknüpfung. Prüfe den Speicherort in den Dokumenten. Lösche keine Spielstände.'
  CloseGame='Schließe The Run und den Koop-Server. Klicke danach erneut auf Installieren.'
  ChooseLan='LAN-Dateien fehlen. Wähle ein Archiv oder einen Ordner oder erlaube den Download von MEGA.'
  FilesChanged='Dateien haben sich während der Installation geändert. Schließe Spiel, Server und Launcher und prüfe die Änderungen.'
  UnpackLan='Entpacke das LAN-Archiv und wähle den entpackten Ordner aus.'
  AudioReadOnly='Entferne den Schreibschutz der unten genannten Datei, falls du sie bearbeiten möchtest. Starte die Installation dann erneut.'
  AudioDenied='Der Audiomix kann die unten genannte Datei nicht öffnen. Prüfe deine Zugriffsrechte für diese Datei und versuche es erneut.'
  AudioBusy='Die unten genannte Datei wird verwendet. Schließe das Spiel und andere Programme, die darauf zugreifen, und versuche es erneut.'
  LanFailed='Das LAN-Paket konnte nicht geladen oder geprüft werden. Prüfe die Verbindung oder wähle das Originalarchiv aus.'
  RuntimeFailed='PowerShell 7 konnte nicht vorbereitet werden. Prüfe die Fehlermeldung unten.'
  BackupFailed='Die Sicherung des Spielstands ist fehlgeschlagen. Prüfe den Speicherort und die Fehlermeldung unten.'
 }
 en=@{
  ClearSource='Clear selection'
  SettingsReadOnly='The settings.json file is read-only. Check its permissions to save the new game folder.'
  Title='The Run Co-op – Setup'
  Heading='Get ready for a shared run'
  Intro='Install or update the co-op mod. Your settings and saves are preserved.'
  Game='Game folder'
  Browse='Browse…'
  Lan='Allow a MEGA download if LAN files are missing (about 16 MB)'
  Import='Choose LAN archive…'
  Folder='Choose LAN folder…'
  Imported='Optional import'
  Credit='LAN Script by Hypercycle, And799 and mRally2. ASI loader and LAN helper included (MIT).'
  Shortcut='Create desktop shortcut'
  Install='Install / update'
  Close='Close'
  Ready='Setup checks local files first. Choose your game folder and start the installation.'
  Checking='Checking files and requirements…'
  Runtime='Checking PowerShell 7 and preparing it if needed…'
  Downloading='Downloading and verifying the original LAN package…'
  Importing='Extracting and checking LAN files…'
  Backup='Backing up your current save…'
  Installing='Installing the co-op mod…'
  Done='Installation complete. You can open the launcher.'
  LanguageWarning='Installation complete. The language setting could not be saved.'
  Launch='Open launcher'
  Failed='Installation did not complete. See the details below.'
  Needs='LAN files are missing. Choose an archive or folder, or allow the MEGA download.'
  Busy='Installation is running. Please wait until it finishes.'
  Details='Details'
  NeedGame='Choose the folder containing Need For Speed The Run.exe.'
  NotStarted='Preview: no installation started.'
  Archive='LAN archive'
  MissingStarter='TheRunCoop-Starter.exe is missing from the package folder. Run setup again.'
  InvalidResult='Setup could not confirm completion. Check the log in the folder below.'
  Installed='Installed'
  PackageFolder='Folder'
  BackupFolder='Backup'
  Rollback='Rollback was incomplete. Keep the backup and review the log before trying again.'
  SaveChanged='The save changed during setup. The backup was kept. No save was restored.'
  SaveLink='The save location contains a link. Check its location in Documents. Keep your save files.'
  CloseGame='Close The Run and the co-op server, then choose Install again.'
  ChooseLan='LAN files are missing. Choose an archive or folder, or allow the MEGA download.'
  FilesChanged='Files changed during setup. Close the game, server and launcher and check the changes.'
  UnpackLan='Setup could not open the LAN archive. Extract it manually, then click “Choose LAN folder…” and select the extracted folder.'
  AudioReadOnly='The file below is read-only. If you want to modify it, clear its read-only attribute and retry setup.'
  AudioDenied='Setup could not access the audio file below. Check your file permissions and try again.'
  AudioBusy='The file below is in use. Close the game and any programs using it, then retry.'
  LanFailed='Could not download or verify the LAN package. Check your connection or select the original archive.'
  RuntimeFailed='Could not prepare PowerShell 7. Check the error below.'
  BackupFailed='Save backup failed. Check the save location and the error below.'
 }
 ru=@{
  ClearSource='Сбросить выбор'
  SettingsReadOnly='Файл settings.json доступен только для чтения. Проверьте права на запись для сохранения новой папки игры.'
  Title='The Run Co-op – Установка'
  Heading='Готовьтесь к совместной гонке'
  Intro='Установите или обновите мод для совместной игры. Настройки и сохранения останутся на месте.'
  Game='Папка игры'
  Browse='Обзор…'
  Lan='Разрешить загрузку с MEGA, если не хватает файлов LAN (около 16 МБ)'
  Import='Выбрать архив LAN…'
  Folder='Выбрать папку LAN…'
  Imported='Импорт вручную'
  Credit='Скрипт LAN от Hypercycle, And799 и mRally2 · Включены утилита и загрузчик ASI (MIT)'
  Shortcut='Создать ярлык на рабочем столе'
  Install='Установить / обновить'
  Close='Закрыть'
  Ready='Сначала проверяются локальные файлы. Выберите папку игры и начните установку.'
  Checking='Проверка файлов и системных требований…'
  Runtime='Проверка и подготовка PowerShell 7…'
  Downloading='Загрузка и проверка исходного пакета LAN…'
  Importing='Распаковка и проверка файлов LAN…'
  Backup='Создание резервной копии текущего сохранения…'
  Installing='Установка мода для совместной игры…'
  Done='Установка завершена. Можно открыть лаунчер.'
  LanguageWarning='Установка завершена. Не удалось сохранить выбранный язык.'
  Launch='Открыть лаунчер'
  Failed='Установка не завершена. Подробности ниже.'
  Needs='Не хватает файлов LAN. Выберите архив или папку либо разрешите загрузку с MEGA.'
  Busy='Идёт установка. Дождитесь её завершения.'
  Details='Подробности'
  NeedGame='Выберите папку с файлом Need For Speed The Run.exe.'
  NotStarted='Предпросмотр. Установка не запущена.'
  Archive='Архив LAN'
  MissingStarter='В папке пакета нет файла TheRunCoop-Starter.exe. Запустите установку ещё раз.'
  InvalidResult='Не удалось подтвердить завершение установки. Проверьте журнал в указанной ниже папке.'
  Installed='Установлено'
  PackageFolder='Папка'
  BackupFolder='Резервная копия'
  Rollback='Не удалось полностью отменить изменения. Сохраните резервную копию и проверьте журнал перед новой попыткой.'
  SaveChanged='Сохранение изменилось во время установки. Резервная копия осталась на месте. Сохранение не восстанавливалось.'
  SaveLink='В папке сохранений обнаружена ссылка. Проверьте путь в «Документах». Не удаляйте сохранения.'
  CloseGame='Закройте The Run и сервер совместной игры. Затем снова запустите установку.'
  ChooseLan='Не хватает файлов LAN. Выберите архив или папку либо разрешите загрузку с MEGA.'
  FilesChanged='Файлы изменились во время установки. Закройте игру, сервер и лаунчер и проверьте изменения.'
  UnpackLan='Распакуйте архив LAN и выберите папку с распакованными файлами.'
  AudioReadOnly='У файла ниже стоит атрибут «Только чтение». Если хотите изменить файл, снимите атрибут и повторите установку.'
  AudioDenied='Не удалось открыть указанный ниже файл для настройки звука. Проверьте права доступа и повторите попытку.'
  AudioBusy='Файл ниже занят. Закройте игру и программы, использующие файл, и повторите попытку.'
  LanFailed='Не удалось загрузить или проверить пакет LAN. Проверьте подключение или выберите исходный архив.'
  RuntimeFailed='Не удалось подготовить PowerShell 7. См. сообщение об ошибке ниже.'
  BackupFailed='Не удалось создать резервную копию. Проверьте папку сохранений и сообщение об ошибке ниже.'
 }
 es=@{
  ClearSource='Borrar selección'
  SettingsReadOnly='El archivo settings.json es de solo lectura. Revisa los permisos para guardar la nueva carpeta del juego.'
  Title='The Run Co-op – Instalación'
  Heading='Prepárate para correr en equipo'
  Intro='Instala o actualiza el mod cooperativo. Se conservarán tus ajustes y partidas guardadas.'
  Game='Carpeta del juego'
  Browse='Examinar…'
  Lan='Permitir la descarga desde MEGA si faltan archivos LAN (unos 16 MB)'
  Import='Elegir archivo LAN…'
  Folder='Elegir carpeta LAN…'
  Imported='Importación manual'
  Credit='Script LAN de Hypercycle, And799 y mRally2 · Incluye la utilidad y el cargador ASI (MIT)'
  Shortcut='Crear un acceso directo en el escritorio'
  Install='Instalar / actualizar'
  Close='Cerrar'
  Ready='Primero se buscan archivos locales. Elige la carpeta del juego e inicia la instalación.'
  Checking='Comprobando archivos y requisitos…'
  Runtime='Comprobando y preparando PowerShell 7…'
  Downloading='Descargando y verificando el paquete LAN original…'
  Importing='Extrayendo y comprobando los archivos LAN…'
  Backup='Creando una copia de seguridad de tu partida actual…'
  Installing='Instalando el mod cooperativo…'
  Done='Instalación completada. Ya puedes abrir el lanzador.'
  LanguageWarning='Instalación completada. No se pudo guardar el idioma elegido.'
  Launch='Abrir lanzador'
  Failed='No se completó la instalación. Consulta los detalles a continuación.'
  Needs='Faltan archivos LAN. Elige un archivo o una carpeta, o permite la descarga desde MEGA.'
  Busy='Espera a que termine la instalación.'
  Details='Detalles'
  NeedGame='Elige la carpeta que contiene Need For Speed The Run.exe.'
  NotStarted='Vista previa. No se ha iniciado la instalación.'
  Archive='Archivo LAN'
  MissingStarter='Falta TheRunCoop-Starter.exe en la carpeta del paquete. Vuelve a ejecutar el instalador.'
  InvalidResult='No se pudo confirmar la instalación. Consulta el registro en la carpeta indicada abajo.'
  Installed='Instalado'
  PackageFolder='Carpeta'
  BackupFolder='Copia de seguridad'
  Rollback='No se pudieron deshacer todos los cambios. Conserva la copia de seguridad y revisa el registro antes de volver a intentarlo.'
  SaveChanged='La partida cambió durante la instalación. Se conservó la copia de seguridad. No se restauró ninguna partida.'
  SaveLink='La carpeta de partidas guardadas contiene un enlace. Comprueba su ubicación en Documentos. No borres las partidas.'
  CloseGame='Cierra The Run y el servidor cooperativo. Vuelve a iniciar la instalación.'
  ChooseLan='Faltan archivos LAN. Elige un archivo o una carpeta, o permite la descarga desde MEGA.'
  FilesChanged='Algunos archivos cambiaron durante la instalación. Cierra el juego, el servidor y el lanzador y revisa los cambios.'
  UnpackLan='Extrae el archivo LAN y elige la carpeta donde lo extrajiste.'
  AudioReadOnly='El archivo indicado es de solo lectura. Si quieres modificarlo, desactiva ese atributo y repite la instalación.'
  AudioDenied='No se puede abrir el archivo de audio indicado. Revisa los permisos de acceso e inténtalo de nuevo.'
  AudioBusy='El archivo indicado está en uso. Cierra el juego y las aplicaciones que lo usen e inténtalo de nuevo.'
  LanFailed='No se pudo descargar o verificar el paquete LAN. Comprueba la conexión o elige el archivo original.'
  RuntimeFailed='No se pudo preparar PowerShell 7. Consulta el error que aparece abajo.'
  BackupFailed='No se pudo crear la copia de seguridad. Comprueba la ubicación de las partidas y el error que aparece abajo.'
 }
 pt=@{
  ClearSource='Limpar seleção'
  SettingsReadOnly='O arquivo settings.json é somente leitura. Confira as permissões para salvar a nova pasta do jogo.'
  Title='The Run Co-op – Instalação'
  Heading='Prepare-se para correr em equipe'
  Intro='Instale ou atualize o mod cooperativo. Suas configurações e seus jogos salvos serão mantidos.'
  Game='Pasta do jogo'
  Browse='Procurar…'
  Lan='Permitir o download do MEGA se faltarem arquivos LAN (cerca de 16 MB)'
  Import='Escolher arquivo LAN…'
  Folder='Escolher pasta LAN…'
  Imported='Importação manual'
  Credit='Script LAN de Hypercycle, And799 e mRally2 · Inclui o utilitário e o carregador ASI (MIT)'
  Shortcut='Criar atalho na área de trabalho'
  Install='Instalar / atualizar'
  Close='Fechar'
  Ready='O instalador procura arquivos locais primeiro. Escolha a pasta do jogo e inicie a instalação.'
  Checking='Verificando arquivos e requisitos…'
  Runtime='Verificando e preparando o PowerShell 7…'
  Downloading='Baixando e verificando o pacote LAN original…'
  Importing='Extraindo e verificando os arquivos LAN…'
  Backup='Criando um backup do jogo salvo atual…'
  Installing='Instalando o mod cooperativo…'
  Done='Instalação concluída. Você já pode abrir o inicializador.'
  LanguageWarning='Instalação concluída. Não foi possível salvar o idioma escolhido.'
  Launch='Abrir inicializador'
  Failed='A instalação não foi concluída. Veja os detalhes abaixo.'
  Needs='Faltam arquivos LAN. Selecione um arquivo ou uma pasta ou permita o download do MEGA.'
  Busy='Aguarde a conclusão da instalação.'
  Details='Detalhes'
  NeedGame='Escolha a pasta que contém o arquivo Need For Speed The Run.exe.'
  NotStarted='Prévia. A instalação não foi iniciada.'
  Archive='Arquivo LAN'
  MissingStarter='O arquivo TheRunCoop-Starter.exe não está na pasta do pacote. Execute o instalador novamente.'
  InvalidResult='Não foi possível confirmar a instalação. Confira o registro na pasta abaixo.'
  Installed='Instalado'
  PackageFolder='Pasta'
  BackupFolder='Backup'
  Rollback='Não foi possível desfazer todas as alterações. Guarde o backup e confira o registro antes de tentar novamente.'
  SaveChanged='O jogo salvo mudou durante a instalação. O backup foi mantido. Nenhum jogo salvo foi restaurado.'
  SaveLink='A pasta de jogos salvos contém um link. Verifique o local em Documentos. Não apague os jogos salvos.'
  CloseGame='Feche o The Run e o servidor cooperativo. Inicie a instalação novamente.'
  ChooseLan='Faltam arquivos LAN. Selecione um arquivo ou uma pasta ou permita o download do MEGA.'
  FilesChanged='Alguns arquivos mudaram durante a instalação. Feche o jogo, o servidor e o inicializador e confira as alterações.'
  UnpackLan='Extraia o arquivo LAN e escolha a pasta com os arquivos extraídos.'
  AudioReadOnly='O arquivo abaixo é somente leitura. Se quiser modificá-lo, remova esse atributo e repita a instalação.'
  AudioDenied='Não foi possível abrir o arquivo de áudio abaixo. Confira as permissões de acesso e tente novamente.'
  AudioBusy='O arquivo abaixo está em uso. Feche o jogo e os programas que usam o arquivo e tente novamente.'
  LanFailed='Não foi possível baixar ou verificar o pacote LAN. Confira a conexão ou escolha o arquivo original.'
  RuntimeFailed='Não foi possível preparar o PowerShell 7. Confira o erro abaixo.'
  BackupFailed='Não foi possível criar o backup. Confira a pasta dos jogos salvos e o erro abaixo.'
 }
}
function T([string]$key){return $words[$script:CoopLanguage][$key]}
$form=[Windows.Forms.Form]::new();$form.Text=T Title;$form.ClientSize=[Drawing.Size]::new(720,650)
$form.FormBorderStyle='FixedDialog';$form.MaximizeBox=$false;$form.StartPosition='CenterScreen'
$form.Font=[Drawing.Font]::new('Segoe UI',10);$form.BackColor=[Drawing.Color]::FromArgb(20,20,24);$form.ForeColor=[Drawing.Color]::FromArgb(238,238,240)
function Label([string]$text,[int]$x,[int]$y,[int]$w,[int]$h){$c=[Windows.Forms.Label]::new();$c.Text=$text;$c.Location=[Drawing.Point]::new($x,$y);$c.Size=[Drawing.Size]::new($w,$h);$form.Controls.Add($c);return $c}
function Button([int]$x,[int]$y,[int]$w){$c=[Windows.Forms.Button]::new();$c.Location=[Drawing.Point]::new($x,$y);$c.Size=[Drawing.Size]::new($w,34);$c.FlatStyle='Flat';$c.BackColor=[Drawing.Color]::FromArgb(35,35,40);$form.Controls.Add($c);return $c}
$heading=Label '' 26 28 466 38;$heading.Font=[Drawing.Font]::new('Segoe UI Semibold',19)
$intro=Label '' 28 78 650 48
$languageBox=[Windows.Forms.ComboBox]::new();$languageBox.DropDownStyle='DropDownList';$languageBox.Items.AddRange([object[]](Get-CoopUiLanguageNames));$languageBox.Location='500,30';$languageBox.Size='192,25';$form.Controls.Add($languageBox)
$gameLabel=Label '' 28 141 620 24
$game=[Windows.Forms.TextBox]::new();$game.Location='28,171';$game.Size='518,26';$game.BackColor=[Drawing.Color]::FromArgb(34,34,39);$game.ForeColor=$form.ForeColor;$form.Controls.Add($game)
$browse=Button 560 167 132
$download=[Windows.Forms.CheckBox]::new();$download.Location='28,222';$download.Size='660,28';$download.Checked=$false;$form.Controls.Add($download)
$credit=Label '' 48 253 644 24;$credit.ForeColor=[Drawing.Color]::FromArgb(160,164,173)
$archive=Button 28 294 220;$folder=Button 258 294 220;$clearSource=Button 488 294 204
$source=Label '' 28 339 664 36;$script:LanSource=''
$shortcut=[Windows.Forms.CheckBox]::new();$shortcut.Location='28,381';$shortcut.Size='650,28';$shortcut.Checked=$true;$form.Controls.Add($shortcut)
$status=Label '' 28 428 664 42;$status.ForeColor=[Drawing.Color]::FromArgb(239,151,61)
$bar=[Windows.Forms.ProgressBar]::new();$bar.Location='28,476';$bar.Size='664,8';$form.Controls.Add($bar)
$details=[Windows.Forms.TextBox]::new();$details.Location='28,499';$details.Size='664,76';$details.Multiline=$true;$details.ReadOnly=$true;$details.ScrollBars='Vertical';$details.BackColor=$game.BackColor;$details.ForeColor=$form.ForeColor;$form.Controls.Add($details)
$install=Button 28 596 318;$install.BackColor=[Drawing.Color]::FromArgb(235,125,30);$install.ForeColor=[Drawing.Color]::Black
$launch=Button 358 596 198;$launch.Enabled=$false;$close=Button 566 596 126
$script:Worker=$null;$script:ResultFile='';$script:InstalledPackage='';$script:Stage='';$script:Busy=$false
function Refresh-SetupLanguage {
 $form.Text=T Title;$heading.Text=T Heading;$intro.Text=T Intro;$gameLabel.Text=T Game;$browse.Text=T Browse;$download.Text=T Lan;$credit.Text=T Credit;$archive.Text=T Import;$folder.Text=T Folder;$clearSource.Text=T ClearSource;$shortcut.Text=T Shortcut;$install.Text=T Install;$launch.Text=T Launch;$close.Text=T Close
 if(!$script:Busy){
  if($script:SetupReport){
   $view=Get-CoopSetupOutcome $script:SetupReport.Record $script:SetupReport.ExitCode $script:Stage $script:SetupTarget
   $status.Text=T $view.Label
   $details.Text=$view.Details
  }elseif($script:SetupError){
   $status.Text=T Failed
   $details.Text=Get-SetupExplanation $script:SetupError
  }else{$status.Text=T Ready}
 }
 $clearSource.Enabled=!$script:Busy -and [bool]$script:LanSource
 $source.Text=$(if($script:LanSource){(T Imported)+': '+$script:LanSource}else{''})
}
function Set-SetupBusy([bool]$value){$script:Busy=$value;foreach($c in @($install,$browse,$archive,$folder,$download,$shortcut,$languageBox,$game)){$c.Enabled=!$value};$clearSource.Enabled=!$value -and [bool]$script:LanSource;$bar.Style=$(if($value){'Marquee'}else{'Blocks'})}
$languageBox.Add_SelectedIndexChanged({
 if($languageBox.SelectedIndex -lt 0){return}
 $script:CoopLanguage=Get-CoopUiLanguageCode $languageBox.SelectedIndex
 Refresh-SetupLanguage
})
$languageBox.SelectedIndex=Get-CoopUiLanguageIndex $script:CoopLanguage
# Windows PowerShell 5.1. The setup worker only considers a download with no manual source.
function Reset-SetupResult {
 $script:SetupReport=$null;$script:SetupError=''
 $launch.Enabled=$false
 $script:InstalledPackage=''
 # A late result for a different folder must also fail the existing outcome check.
 $script:SetupTarget=''
 if(!$script:Busy){$status.Text=T Ready;$details.Text=''}
}

function Set-SetupLanSource([string]$Path) {
 if($script:Busy){return}
 $script:LanSource=$Path
 if($Path){$download.Checked=$false}
 Reset-SetupResult
 Refresh-SetupLanguage
}

function Test-SetupLaunchSelection {
 if($script:Busy -or !$script:InstalledPackage -or !$script:SetupTarget){return $false}
 try{
  $path=$game.Text.Trim().Trim('"')
  return $path -and [IO.Path]::GetFullPath($path) -ieq $script:SetupTarget
 }catch{return $false}
}

$clearSource.Add_Click({Set-SetupLanSource ''})
$game.Add_TextChanged({$download.Checked=$false;Reset-SetupResult})
$download.Add_CheckedChanged({
 if($script:Busy){return}
 if($download.Checked){Set-SetupLanSource ''}
 elseif(!$script:LanSource){Reset-SetupResult}
})
$browse.Add_Click({$dialog=[Windows.Forms.FolderBrowserDialog]::new();$dialog.Description=T Game;try{if($dialog.ShowDialog($form) -eq 'OK'){$game.Text=$dialog.SelectedPath}}finally{$dialog.Dispose()}})
$archive.Add_Click({$dialog=[Windows.Forms.OpenFileDialog]::new();$dialog.Title=T Import;$dialog.Filter=(T Archive)+'|*.7z;*.zip';try{if($dialog.ShowDialog($form) -eq 'OK'){Set-SetupLanSource $dialog.FileName}}finally{$dialog.Dispose()}})
$folder.Add_Click({$dialog=[Windows.Forms.FolderBrowserDialog]::new();$dialog.Description=T Folder;try{if($dialog.ShowDialog($form) -eq 'OK'){Set-SetupLanSource $dialog.SelectedPath}}finally{$dialog.Dispose()}})
$close.Add_Click({$form.Close()})
$launch.Add_Click({if($script:Busy){return};if(!(Test-SetupLaunchSelection)){Reset-SetupResult;return};if($script:InstalledPackage){$starter=Join-Path $script:InstalledPackage 'TheRunCoop-Starter.exe';if(Test-Path -LiteralPath $starter -PathType Leaf){$info=[Diagnostics.ProcessStartInfo]::new($starter);$info.WorkingDirectory=$script:InstalledPackage;$info.UseShellExecute=$false;$info.EnvironmentVariables['THERUN_SETUP_PACKAGE']=$script:InstalledPackage}else{[void][Windows.Forms.MessageBox]::Show($form,(T MissingStarter),'The Run Co-op');return};[void][Diagnostics.Process]::Start($info);$form.Close()}})
$install.Add_Click({
 Reset-SetupResult
 try{
  $path=$game.Text.Trim().Trim('"')
  if(!$path -or !(Test-Path -LiteralPath (Join-Path $path 'Need For Speed The Run.exe') -PathType Leaf)){throw 'NeedGame'}
  $script:SetupTarget=[IO.Path]::GetFullPath($path)
  $script:Stage=Join-Path $env:LOCALAPPDATA ('TheRunStoryCoop\SetupSessions\'+[Guid]::NewGuid().ToString('N'));[void][IO.Directory]::CreateDirectory($script:Stage)
  $script:ResultFile=Join-Path $script:Stage 'result.json';$requestPath=Join-Path $script:Stage 'request.json'
  @{GameDirectory=$path;Language=$script:CoopLanguage;LanSource=$script:LanSource;DownloadLan=[bool]$download.Checked;DesktopShortcut=[bool]$shortcut.Checked;ResultPath=$script:ResultFile}|ConvertTo-Json|Set-Content -LiteralPath $requestPath -Encoding UTF8
  $info=[Diagnostics.ProcessStartInfo]::new();$info.FileName=Join-Path $env:WINDIR 'System32\WindowsPowerShell\v1.0\powershell.exe'
  $info.Arguments='-NoProfile -WindowStyle Minimized -File "'+(Join-Path $PSScriptRoot 'Setup-CoopWorker.ps1')+'" -RequestPath "'+$requestPath+'"'
  # 26.11.: the worker is no hidden process any more: own console, minimized in the taskbar; policy inherited.
  $info.UseShellExecute=$true;$info.WindowStyle='Minimized'
  Set-SetupBusy $true;$download.Checked=$false;$status.Text=T Runtime;$details.Text='';$launch.Enabled=$false
  $script:Worker=[Diagnostics.Process]::Start($info)
 }catch{Set-SetupBusy $false;$download.Checked=$false;$script:SetupError=$_.Exception.Message;Refresh-SetupLanguage}
})
$timer=[Windows.Forms.Timer]::new();$timer.Interval=300
# Windows PowerShell 5.1. A working file can be incomplete while the worker is writing it.
function Get-SetupExplanation([string]$Message){
 if($Message -ceq 'NeedGame'){return (T NeedGame)}
 $text=$Message -replace '\x1b\[[0-9;]*[A-Za-z]',''
 $hint=switch -Regex ($text){
  'Rollback incomplete|Package rollback failed|Ruecknahme unvollstaendig' {T Rollback;break}
  'Save changed; backup retained' {T SaveChanged;break}
  'Save backup links unsupported' {T SaveLink;break}
  'Close the game and server first|Spiel und Server zuerst' {T CloseGame;break}
  'LAN_BASE_REQUIRED|Matching LAN files not found|Passende LAN-Grunddatei fehlt|Select a LAN ZIP|Select an extracted LAN' {T ChooseLan;break}
  'File changed during setup|Personal settings changed|Package changed during cleanup' {T FilesChanged;break}
  'Select the game folder containing Need For Speed' {T NeedGame;break}
  'Starter missing' {T MissingStarter;break}
  'Only the verified original ?7z|Windows tar missing|Original LAN archive listing failed|LAN extraction failed' {T UnpackLan;break}
  'LAN download|LAN archive checksum' {T LanFailed;break}
  'COOP_SETTINGS_READONLY' {T SettingsReadOnly;break}
  'COOP_AUDIO_READONLY' {T AudioReadOnly;break}
  'COOP_AUDIO_DENIED' {T AudioDenied;break}
  'COOP_AUDIO_BUSY' {T AudioBusy;break}
  'Invalid PowerShell|PowerShell (asset|checksum|could not start)|Runtime archive|Invalid Microsoft signature' {T RuntimeFailed;break}
  'Save backup' {T BackupFailed;break}
  default {''}
 }
 if($hint){return ($hint+[Environment]::NewLine+[Environment]::NewLine+$text.Trim())}
 return $text.Trim()
}

function Get-CoopSetupOutcome([object]$Record,[int]$ExitCode,[string]$Stage,[string]$GameFolder){
 $invalid=T InvalidResult
 $answer=@{Label='Failed';Details=($invalid+[Environment]::NewLine+$Stage);Package=''}
 if($Record -isnot [pscustomobject] -or $Record.Status -isnot [string]){return $answer}
 if($Record.Status -ceq 'failed' -and $Record.Error -is [string] -and $Record.Error.Trim()){
  $answer.Details=(Get-SetupExplanation $Record.Error)+[Environment]::NewLine+$Stage
  return $answer
 }
 if($Record.Status -ceq 'needs-lan' -and $ExitCode -eq 2){
  $answer.Label='Needs'
  $answer.Details=@($Record.Files) -join [Environment]::NewLine
  return $answer
 }
 if($Record.Status -cne 'installed' -or $ExitCode -ne 0 -or
    $Record.Version -isnot [string] -or $Record.Version -cne '0.7.25-TEST' -or
    $Record.SaveRestore -isnot [bool] -or $Record.SaveRestore -or
    $Record.PackageDirectory -isnot [string] -or $Record.BackupDirectory -isnot [string] -or
    $Record.BackupDirectory -ine $Stage -or !$GameFolder -or !$Stage){return $answer}
 try{
  $expected=[IO.Path]::GetFullPath([IO.Path]::Combine($GameFolder,('TheRun-Coop-v'+$Record.Version)))
  if($Record.PackageDirectory -ine $expected){return $answer}
 }catch{return $answer}
 $lines=@(
  ((T Installed)+'   '+$Record.Version)
  ((T PackageFolder)+'   '+$expected)
  ((T BackupFolder)+'   '+$Stage)
 )
 $answer.Label='Done'
 if($Record.LanguageWarning){$answer.Label='LanguageWarning';$lines+=[string]$Record.LanguageWarning}
 $answer.Package=$expected
 $answer.Details=$lines -join [Environment]::NewLine
 return $answer
}

function Update-CoopSetupResult {
 if(!$script:Worker){return}
 # Sample the process before reading. A final message cannot be judged on an earlier partial read.
 $exited=$script:Worker.HasExited
 $r=$null
 try{
  $raw=Get-Content -LiteralPath $script:ResultFile -Raw -Encoding UTF8 -ErrorAction Stop
  if($raw -and $raw.TrimStart().StartsWith('{')){$r=$raw|ConvertFrom-Json -ErrorAction Stop}
 }catch{$r=$null}
 if(!$exited){
  if($r -and $r.Status -eq 'working'){
   $status.Text=T $(switch($r.Phase){'checking'{'Checking'};'downloading'{'Downloading'};'importing'{'Importing'};'backup'{'Backup'};'installing'{'Installing'};default{'Runtime'}})
  }
  return
 }
 try{
  $script:SetupReport=@{Record=$r;ExitCode=$script:Worker.ExitCode}
  $outcome=Get-CoopSetupOutcome $r $script:SetupReport.ExitCode $script:Stage $script:SetupTarget
  $status.Text=T $outcome.Label
  $details.Text=$outcome.Details
  $script:InstalledPackage=$outcome.Package
  $launch.Enabled=[bool]$outcome.Package
 }finally{
  $script:Worker.Dispose()
  $script:Worker=$null
  Set-SetupBusy $false
 }
}
$timer.Add_Tick({Update-CoopSetupResult})
$form.Add_FormClosing({param($sender,$eventArgs)if($script:Busy){$eventArgs.Cancel=$true;[void][Windows.Forms.MessageBox]::Show((T Busy),$form.Text)}})
foreach($name in @('launcher.json','settings.json')){
 try{
  $path=Join-Path $env:LOCALAPPDATA ('TheRunStoryCoop\'+$name)
  if(!(Test-Path -LiteralPath $path -PathType Leaf) -or (Get-Item -LiteralPath $path -Force).Length -gt 262144){continue}
  $raw=[IO.File]::ReadAllText($path)
  if(!$raw.TrimStart().StartsWith('{')){continue}
  $saved=$raw|ConvertFrom-Json -ErrorAction Stop
  if($saved.GameDirectory -is [string] -and $saved.GameDirectory.Trim()){$game.Text=$saved.GameDirectory;break}
 }catch{continue}
}
Refresh-SetupLanguage
try{
 if($ValidateForm){
  $status.Text=T NotStarted
  if($Screenshot){$form.ShowInTaskbar=$false;$form.StartPosition='Manual';$form.Location=[Drawing.Point]::new(-20000,-20000);$form.Show();[Windows.Forms.Application]::DoEvents();$bitmap=[Drawing.Bitmap]::new($form.Width,$form.Height);try{$form.DrawToBitmap($bitmap,[Drawing.Rectangle]::new(0,0,$form.Width,$form.Height));$bitmap.Save([IO.Path]::GetFullPath($Screenshot))}finally{$bitmap.Dispose();$form.Hide()}}
  @{Language=$script:CoopLanguage;Controls=$form.Controls.Count;DownloadLan=$download.Checked;StartsWorker=$false;Title=$form.Text}|ConvertTo-Json -Compress
 }else{$timer.Start();[void]$form.ShowDialog()}
}finally{$timer.Stop();$timer.Dispose();$form.Dispose()}
