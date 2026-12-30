#requires -Version 7.0
param([ValidateSet('auto','de','en','ru','es','pt')][string]$Language='auto',[switch]$SelfTest,[string]$StateDirectory)
. (Join-Path $PSScriptRoot 'Coop-Language.ps1')
. (Join-Path $PSScriptRoot 'Coop-UserData.ps1')
. (Join-Path $PSScriptRoot 'Coop-Lobby.ps1')
$script:CoopLanguage=Get-CoopLanguage $Language
$de=$script:CoopLanguage -eq 'de'
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
$form=[Windows.Forms.Form]::new();$form.Text=if($de){'Koop-Sitzung'}elseif($script:CoopLanguage -eq 'ru'){'Совместная игра'}elseif($script:CoopLanguage -eq 'es'){'Sesión cooperativa'}elseif($script:CoopLanguage -eq 'pt'){'Sessão cooperativa'}else{'Co-op session'};$form.ClientSize='620,360';$form.StartPosition='CenterScreen';$form.BackColor=[Drawing.Color]::FromArgb(24,24,27);$form.ForeColor=[Drawing.Color]::White
$text=[Windows.Forms.TextBox]::new();$text.Multiline=$true;$text.ReadOnly=$true;$text.ScrollBars='Vertical';$text.Dock='Fill';$text.Font=[Drawing.Font]::new('Segoe UI',11);$text.BackColor=$form.BackColor;$text.ForeColor=$form.ForeColor;$form.Controls.Add($text)
$state=if($StateDirectory){$StateDirectory}else{Get-CoopPersonalStateRoot}
function Format-SessionRole([string]$Role){
 if($Role -eq 'Guest'){return $(if($de){'Gast'}elseif($script:CoopLanguage -eq 'ru'){'Гость'}elseif($script:CoopLanguage -eq 'es'){'Invitado'}elseif($script:CoopLanguage -eq 'pt'){'Convidado'}else{'Guest'})}
 if($Role -eq 'Solo'){return $(if($de){'Einzelspieler'}elseif($script:CoopLanguage -eq 'ru'){'Одиночная игра'}elseif($script:CoopLanguage -eq 'es'){'Un jugador'}elseif($script:CoopLanguage -eq 'pt'){'Um jogador'}else{'Single player'})}
 if($Role -eq 'Host'){return $(if($de){'Host'}elseif($script:CoopLanguage -eq 'ru'){'Хост'}elseif($script:CoopLanguage -eq 'es'){'Anfitrión'}elseif($script:CoopLanguage -eq 'pt'){'Anfitrião'}else{'Host'})}
 return $Role
}
function Format-SessionFlag([bool]$Value){
 if($Value){return $(if($de){'Ja'}elseif($script:CoopLanguage -eq 'ru'){'Да'}elseif($script:CoopLanguage -eq 'es'){'Sí'}elseif($script:CoopLanguage -eq 'pt'){'Sim'}else{'Yes'})}
 if($de){'Nein'}elseif($script:CoopLanguage -eq 'ru'){'Нет'}elseif($script:CoopLanguage -eq 'es'){'No'}elseif($script:CoopLanguage -eq 'pt'){'Não'}else{'No'}
}
function Format-SessionPeerStatus([string]$Value){
 $labels=@{waiting=@('Wartet','Waiting','Ожидание','Esperando','Aguardando');compatible=@('Passende Version','Matching version','Версии совпадают','Versión compatible','Versão compatível');unavailable=@('Nicht erreichbar','Unavailable','Нет связи','No disponible','Indisponível');'port-unavailable'=@('Sitzungsport belegt','Session port unavailable','Порт сеанса недоступен','Puerto de sesión no disponible','Porta da sessão indisponível');full=@('Sitzung voll','Session full','Нет свободных мест','Sesión llena','Sessão lotada');mismatch=@('Andere Modversion','Different mod version','Другая версия мода','Versión del mod distinta','Versão diferente do mod');'duplicate-name'=@('Spielername bereits belegt','Nickname already in use','Имя уже занято','Nombre en uso','Nome já em uso');solo=@('Einzelspieler','Single player','Одиночная игра','Un jugador','Um jogador')}
 if($labels.ContainsKey($Value)){return $labels[$Value][(Get-CoopUiLanguageIndex $script:CoopLanguage)]};return $Value
}
function Format-CoopSessionReport($Status,[string]$Language) {
 if($Status.DiagnosticsEnabled -isnot [bool] -or !$Status.DiagnosticsEnabled){return}
 $de=$Language -ceq 'de'
 $t=$Status.ContactSummary
 if($t -is [Collections.IDictionary] -and $t.Samples -gt 0){
    if($t.Full -gt 0){
        $(if($de){'Vollständige Launcher-Runde bei {0} von {1} Prüfungen.'}elseif($Language -eq 'ru'){'Все игроки были в списке лаунчера при {0} из {1} проверок.'}elseif($Language -eq 'es'){'Lista del lanzador completa en {0} de {1} comprobaciones.'}elseif($Language -eq 'pt'){'Lista do inicializador completa em {0} de {1} verificações.'}else{'Full launcher roster at {0} of {1} checks.'}) -f $t.Full,$t.Samples
        if($t.Drops){
            $(if($de){'Kontaktunterbrechungen   {0}   ·   Wieder vollständig   {1}'}elseif($Language -eq 'ru'){'Разрывы связи   {0}   ·   Полный состав восстановлен   {1}'}elseif($Language -eq 'es'){'Interrupciones   {0}   ·   Lista completa de nuevo   {1}'}elseif($Language -eq 'pt'){'Interrupções   {0}   ·   Lista completa de novo   {1}'}else{'Contact interruptions   {0}   ·   Full roster restored   {1}'}) -f $t.Drops,$t.Returns
        }
    }elseif($t.Partial -gt 0){
        if($de){'Nach dem Start war die Kontaktliste durchgehend unvollständig.'}elseif($Language -eq 'ru'){'После старта в списке постоянно не хватало игроков.'}elseif($Language -eq 'es'){'La lista de contactos siguió incompleta tras el inicio.'}elseif($Language -eq 'pt'){'A lista de contatos continuou incompleta após o início.'}else{'The contact list stayed incomplete after Start.'}
    }else{
        if($de){'Keine bestätigte Launcher-Runde nach dem Start erfasst.'}elseif($Language -eq 'ru'){'После старта лаунчер не подтвердил состав игроков.'}elseif($Language -eq 'es'){'No hay lista confirmada del lanzador tras el inicio.'}elseif($Language -eq 'pt'){'O inicializador não confirmou a lista após o início.'}else{'No confirmed launcher roster recorded after Start.'}
    }
    if($t.Mismatch -gt 0){
        if($de){'Paketabweichung erkannt. Vergleicht eure Paketkennungen.'}elseif($Language -eq 'ru'){'Пакеты не совпадают. Сравните их коды.'}elseif($Language -eq 'es'){'Los paquetes no coinciden. Comparad los códigos de paquete.'}elseif($Language -eq 'pt'){'Os pacotes não coincidem. Comparem os códigos dos pacotes.'}else{'Package mismatch. Compare your package codes.'}
    }
 }
 if($Status.DiagnosticErrors -gt 0 -or $Status.StatusWriteErrors -gt 0 -or $Status.ContactSummaryError -or $Status.DiagnosticError){
    if($de){'Einige Meldungen fehlen möglicherweise.'}elseif($Language -eq 'ru'){'Некоторые записи могут отсутствовать.'}elseif($Language -eq 'es'){'Puede que falten algunos registros.'}elseif($Language -eq 'pt'){'Alguns registros podem estar faltando.'}else{'Some records may be missing.'}
 }
 if($Status.Active -is [bool] -and !$Status.Active){
    if($Status.EndReason -ceq 'game-exited' -and ($Status.ExitCode -is [int] -or $Status.ExitCode -is [long])){
        if($Status.ExitCode -eq 0){
            if($de){'Spiel mit Code 0 beendet.'}elseif($Language -eq 'ru'){'Игра завершилась с кодом 0.'}elseif($Language -eq 'es'){'El juego se cerró con el código 0.'}elseif($Language -eq 'pt'){'O jogo encerrou com o código 0.'}else{'Game exited with code 0.'}
        }else{
            $number='0x{0:X8}' -f ([long]$Status.ExitCode -band 0xffffffffL)
            if($de){"Spiel mit Code $number beendet. Die Ursache bleibt offen."}elseif($Language -eq 'ru'){'Игра завершилась с кодом {0}. Причина неизвестна.' -f $number}elseif($Language -eq 'es'){'El juego se cerró con el código {0}. Se desconoce la causa.' -f $number}elseif($Language -eq 'pt'){'O jogo encerrou com o código {0}. Causa desconhecida.' -f $number}else{"Game exited with code $number. Cause unknown."}
        }
    }else{
        if($de){'Aufzeichnung beendet. Kein bestätigter Spiel-Endcode.'}elseif($Language -eq 'ru'){'Запись остановлена. Код завершения игры не подтверждён.'}elseif($Language -eq 'es'){'Grabación detenida. No se confirmó el código de salida del juego.'}elseif($Language -eq 'pt'){'Gravação encerrada. O código de saída do jogo não foi confirmado.'}else{'Recording stopped. No confirmed game exit code.'}
    }
 }
}

function Update-SessionOverview{
 try{
  $session=Read-CoopJsonObject (Join-Path $state 'active-session.json')
  if(!$session.SessionDirectory){throw 'none'}
  $row=Read-CoopJsonObject (Join-Path $session.SessionDirectory 'session-status.json')
  if(!$row.Count){throw 'none'}
  $contact=Get-CoopContactView $session $row $script:CoopLanguage
  $lines=@(($(if($de){'Version'}elseif($script:CoopLanguage -eq 'ru'){'Версия'}elseif($script:CoopLanguage -eq 'es'){'Versión'}elseif($script:CoopLanguage -eq 'pt'){'Versão'}else{'Version'})+'   '+$session.Version),($session.Nickname+'  ·  '+(Format-SessionRole $session.Role)),'',$contact.Message)
  foreach($p in $contact.Players){$lines+='  '+$p.Nickname+'  ·  '+(Format-SessionRole $p.Role)}
  if($contact.Code -eq 'partial' -and $session.Role -eq 'Host'){
    $lines+=if($de){'Der Platz bleibt für denselben Namen und dieselbe IP reserviert.'}elseif($script:CoopLanguage -eq 'ru'){'Место сохраняется за тем же именем и IP-адресом.'}elseif($script:CoopLanguage -eq 'es'){'La plaza sigue reservada para el mismo nombre e IP.'}elseif($script:CoopLanguage -eq 'pt'){'A vaga fica reservada para o mesmo nome e IP.'}else{'The seat stays reserved for the same name and IP.'}
  }
  if($contact.Active -and $session.Role -ne 'Solo'){
    $lines+=if($de){'Der Kontakt bestätigt nur den Launcher. Die Rennverbindung kann abweichen.'}elseif($script:CoopLanguage -eq 'ru'){'Проверяется только связь с лаунчером. В гонке соединение может отличаться.'}elseif($script:CoopLanguage -eq 'es'){'Solo se comprueba el lanzador. La conexión en carrera puede ser distinta.'}elseif($script:CoopLanguage -eq 'pt'){'Só o inicializador é verificado. A conexão na corrida pode ser diferente.'}else{'This checks the launcher only. The race connection can differ.'}
  }
  $lines+=''
  $lines+= ($(if($de){'Diagnose: '}elseif($script:CoopLanguage -eq 'ru'){'Диагностика: '}elseif($script:CoopLanguage -eq 'es'){'Diagnóstico: '}elseif($script:CoopLanguage -eq 'pt'){'Diagnóstico: '}else{'Diagnostics: '})+(Format-SessionFlag $row.DiagnosticsEnabled))
  if($row.DiagnosticDirectory){$lines+=$row.DiagnosticDirectory}
  if($row.DiagnosticsEnabled -is [bool] -and $row.DiagnosticsEnabled){
    $lines+=@(Format-CoopSessionReport $row $script:CoopLanguage)
  }elseif($null -ne $row.ExitCode){
    $lines+= ($(if($de){'Spiel-Endcode   '}elseif($script:CoopLanguage -eq 'ru'){'Код завершения игры   '}elseif($script:CoopLanguage -eq 'es'){'Código de salida del juego   '}elseif($script:CoopLanguage -eq 'pt'){'Código de saída do jogo   '}else{'Game exit code   '})+[string]$row.ExitCode)
  }
  $text.Text=$lines -join "`r`n"
 }catch{$text.Text=if($de){'Noch keine Sitzung. Starte Host, Beitreten oder Einzelspieler über den Launcher.'}elseif($script:CoopLanguage -eq 'ru'){'Сеанса пока нет. Создайте игру, присоединитесь к ней или начните одиночную игру в лаунчере.'}elseif($script:CoopLanguage -eq 'es'){'Aún no hay sesión. Crea una partida, únete o juega en solitario desde el lanzador.'}elseif($script:CoopLanguage -eq 'pt'){'Ainda não há sessão. Crie uma partida, entre em uma ou jogue sozinho pelo inicializador.'}else{'No session yet. Start Host, Join or Single player from the launcher.'}}
}
Update-SessionOverview
if($SelfTest){[ordered]@{Title=$form.Text;Text=$text.Text;StartsGame=$false;WritesGame=$false}|ConvertTo-Json;$form.Dispose();return}
$timer=[Windows.Forms.Timer]::new();$timer.Interval=2000;$timer.Add_Tick({Update-SessionOverview});$form.Add_Shown({$timer.Start()});$form.Add_FormClosed({$timer.Stop();$timer.Dispose()});[void]$form.ShowDialog();$form.Dispose()
