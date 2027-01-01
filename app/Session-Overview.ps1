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
function Format-SessionFlag($Value){
 if($Value -is [bool] -and $Value){return $(if($de){'Ja'}elseif($script:CoopLanguage -eq 'ru'){'Да'}elseif($script:CoopLanguage -eq 'es'){'Sí'}elseif($script:CoopLanguage -eq 'pt'){'Sim'}else{'Yes'})}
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
    $checks=[long]$t.Full+[long]$t.Partial+[long]$t.Unavailable
    if($t.Full -gt 0){
        $(if($de){'Vollständige Launcher-Runde bei {0} von {1} Prüfungen.'}elseif($Language -eq 'ru'){'Все игроки были в списке лаунчера при {0} из {1} проверок.'}elseif($Language -eq 'es'){'Lista del lanzador completa en {0} de {1} comprobaciones.'}elseif($Language -eq 'pt'){'Lista do inicializador completa em {0} de {1} verificações.'}else{'Full launcher roster at {0} of {1} checks.'}) -f $t.Full,$checks
        if($t.Drops){
            $(if($de){'Kontaktunterbrechungen   {0}   ·   Wieder vollständig   {1}'}elseif($Language -eq 'ru'){'Разрывы связи   {0}   ·   Полный состав восстановлен   {1}'}elseif($Language -eq 'es'){'Interrupciones   {0}   ·   Lista completa de nuevo   {1}'}elseif($Language -eq 'pt'){'Interrupções   {0}   ·   Lista completa de novo   {1}'}else{'Contact interruptions   {0}   ·   Full roster restored   {1}'}) -f $t.Drops,$t.Returns
        }
    }elseif($t.Partial -gt 0){
        if($de){'Nach dem Start war die Kontaktliste durchgehend unvollständig.'}elseif($Language -eq 'ru'){'После старта в списке постоянно не хватало игроков.'}elseif($Language -eq 'es'){'La lista de contactos siguió incompleta tras el inicio.'}elseif($Language -eq 'pt'){'A lista de contatos continuou incompleta após o início.'}else{'The contact list stayed incomplete after Start.'}
    }else{
        if($de){'Keine bestätigte Launcher-Runde nach dem Start erfasst.'}elseif($Language -eq 'ru'){'После старта лаунчер не подтвердил состав игроков.'}elseif($Language -eq 'es'){'No hay lista confirmada del lanzador tras el inicio.'}elseif($Language -eq 'pt'){'O inicializador não confirmou a lista após o início.'}else{'No confirmed launcher roster recorded after Start.'}
    }
    if($t.Unavailable -gt 0){
        $format=switch($Language){
         'de' {'Prüfungen ohne bestätigte Liste   {0}'}
         'ru' {'Проверки без подтверждённого списка   {0}'}
         'es' {'Comprobaciones sin lista confirmada   {0}'}
         'pt' {'Verificações sem lista confirmada   {0}'}
         default {'Checks without a confirmed roster   {0}'}
        }
        $format -f $t.Unavailable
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
    $activePath=$null
    try{
        $index=Join-Path $StateRoot 'active-session.json'
        $file=Get-Item -LiteralPath $index -Force -ErrorAction SilentlyContinue
        if($file -and !($file.Attributes -band [IO.FileAttributes]::ReparsePoint)){
            $item=Read-CoopJsonObject $index
            if($item.Status -ine 'stopped' -and $item.SessionDirectory -is [string] -and
               [IO.Path]::IsPathFullyQualified($item.SessionDirectory)){
                $activePath=[IO.Path]::GetFullPath($item.SessionDirectory).TrimEnd([char[]]'\/')
            }
        }
    }catch{$activePath=$null}
    Get-ChildItem -LiteralPath $root -Directory -ErrorAction SilentlyContinue |
        Where-Object {$_.FullName -ine $activePath -and $_.Name -cmatch '^[0-9]{8}-[0-9]{6}-[a-f0-9]{8}\z' -and !($_.Attributes -band [IO.FileAttributes]::ReparsePoint)} |
        Sort-Object Name -Descending | Select-Object -First 24 | ForEach-Object {
            $path=Join-Path $_.FullName 'session-status.json'
            $f=Get-Item -LiteralPath $path -ErrorAction SilentlyContinue
            if($f -and !$f.PSIsContainer -and $f.Length -le 262144 -and !($f.Attributes -band [IO.FileAttributes]::ReparsePoint)){$_.Name}
        }
}
# Selection reads the existing local status files. Exports never contain the source record.
$script:RunSource=$null
$strip=[Windows.Forms.FlowLayoutPanel]::new()
$strip.Dock='Top';$strip.Height=46;$strip.Padding='8,8,8,4';$strip.WrapContents=$false
$previous=[Windows.Forms.ComboBox]::new()
$previous.DropDownStyle='DropDownList';$previous.Width=260
[void]$previous.Items.Add((Get-RunHistoryString current $script:CoopLanguage))
foreach($key in @(Get-RunPreviousSessions $state)){[void]$previous.Items.Add($key)}
$previous.SelectedIndex=0
$export=[Windows.Forms.Button]::new()
$export.Width=235;$export.Height=28;$export.Enabled=$false
$export.Text=Get-RunHistoryString export $script:CoopLanguage
$export.BackColor=[Drawing.Color]::FromArgb(242,135,35);$export.ForeColor=[Drawing.Color]::Black
$hint=[Windows.Forms.ToolTip]::new()
$hint.SetToolTip($export,(Get-RunHistoryString private $script:CoopLanguage))
$strip.Controls.Add($previous);$strip.Controls.Add($export);$form.Controls.Add($strip)
$form.ClientSize='700,480';$form.MinimumSize='600,380'
$text.WordWrap=$true;$text.BorderStyle='None'
$previous.add_SelectedIndexChanged({Update-SessionOverview})
$export.add_Click({
 if(!$script:RunSource){return}
 $dialog=[Windows.Forms.SaveFileDialog]::new()
 try{
    $body=New-RunSupportReport $script:RunSource | ConvertTo-Json -Depth 8
    $dialog.Title=Get-RunHistoryString private $script:CoopLanguage
    $dialog.FileName='TheRun-Coop-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'.json'
    $dialog.Filter='JSON (*.json)|*.json';$dialog.DefaultExt='json'
    if($dialog.ShowDialog($form) -eq 'OK'){
        if([IO.Path]::GetExtension($dialog.FileName) -ine '.json'){throw 'JSON only'}
        $out=[IO.File]::Open($dialog.FileName,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write)
        try{$bytes=[Text.Encoding]::UTF8.GetBytes($body);$out.Write($bytes,0,$bytes.Length)}finally{$out.Dispose()}
    }
 }catch{[void][Windows.Forms.MessageBox]::Show($form,(Get-RunHistoryString error $script:CoopLanguage))}
 finally{$dialog.Dispose()}
})
$form.add_Disposed({$hint.Dispose()})
function Update-SessionOverview{
 $script:RunSource=$null
 $export.Enabled=$false
 try{

  $past=$previous.SelectedIndex -gt 0
  if($past){
    $id=[string]$previous.SelectedItem
    if($id -cnotin @(Get-RunPreviousSessions $state)){throw 'none'}
    $path=Join-Path (Join-Path $state 'Sessions') $id
    $session=@{SessionDirectory=$path;Status='unknown'}
  }else{
    $session=Read-CoopJsonObject (Join-Path $state 'active-session.json')
  }
  if(!$session.SessionDirectory){throw 'none'}
  $row=Read-CoopJsonObject (Join-Path $session.SessionDirectory 'session-status.json')
  if(!$row.Count){throw 'none'}
  if($past){
    if($row.Active -is [bool] -and !$row.Active){$session.Status='stopped'}
    $session.Version=$row.Version;$session.Nickname=$row.Nickname;$session.Role=$row.Role
  }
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
  if($row.DiagnosticsEnabled -is [bool] -and $row.DiagnosticsEnabled){
    if($row.DiagnosticDirectory){$lines+=$row.DiagnosticDirectory}
    $lines+=@(Format-CoopSessionReport $row $script:CoopLanguage)
  }elseif($null -ne $row.ExitCode){
    $lines+= ($(if($de){'Spiel-Endcode   '}elseif($script:CoopLanguage -eq 'ru'){'Код завершения игры   '}elseif($script:CoopLanguage -eq 'es'){'Código de salida del juego   '}elseif($script:CoopLanguage -eq 'pt'){'Código de saída do jogo   '}else{'Game exit code   '})+[string]$row.ExitCode)
  }

  $lines+=@(Format-RunHistory $row $script:CoopLanguage)
  if($row.DiagnosticsEnabled -is [bool] -and $row.DiagnosticsEnabled){
    $script:RunSource=$row;$export.Enabled=$true
  }
  $newText=$lines -join [Environment]::NewLine
  if($text.Text -cne $newText){$text.Text=$newText}
 }catch{$text.Text=if($de){'Noch keine Sitzung. Starte Host, Beitreten oder Einzelspieler über den Launcher.'}elseif($script:CoopLanguage -eq 'ru'){'Сеанса пока нет. Создайте игру, присоединитесь к ней или начните одиночную игру в лаунчере.'}elseif($script:CoopLanguage -eq 'es'){'Aún no hay sesión. Crea una partida, únete o juega en solitario desde el lanzador.'}elseif($script:CoopLanguage -eq 'pt'){'Ainda não há sessão. Crie uma partida, entre em uma ou jogue sozinho pelo inicializador.'}else{'No session yet. Start Host, Join or Single player from the launcher.'}}
}
Update-SessionOverview
if($SelfTest){[ordered]@{Title=$form.Text;Text=$text.Text;StartsGame=$false;WritesGame=$false}|ConvertTo-Json;$form.Dispose();return}
$timer=[Windows.Forms.Timer]::new();$timer.Interval=2000;$timer.Add_Tick({if($previous.SelectedIndex -eq 0){Update-SessionOverview}});$form.Add_Shown({$timer.Start()});$form.Add_FormClosed({$timer.Stop();$timer.Dispose()});[void]$form.ShowDialog();$form.Dispose()
