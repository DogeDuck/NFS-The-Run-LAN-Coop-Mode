#requires -Version 7.0
# Presentation only: does not inspect or modify the game, backups or saves.
function Get-CoopRepairPresentation {
 param([AllowNull()]$Result,[string]$Language=$script:CoopLanguage)
 $de=$Language -like 'de*'
 $code='unknown'
 $done=@()
 $pending=@()
 $blocked=@()
 $backup=''
 $count=0
 try{
  if($null -eq $Result -or $Result -is [array]){throw 'result'}
  $done=@($Result.Confirmed)
  $pending=@($Result.Pending)
  $blocked=@($Result.Blocked)
  $count=$done.Count+$pending.Count+$blocked.Count
  $seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
  foreach($name in @($done+$pending+$blocked)){
   if($name -isnot [string] -or !$name.Trim() -or $name -match '[\x00-\x1f:{}"<>|?*]|(^|[\\/])\.\.([\\/]|$)' -or
      [IO.Path]::IsPathRooted($name) -or !$seen.Add($name)){throw 'names'}
  }
  $verified=($Result.Verified -is [bool] -and $Result.Verified)
  $ready=($Result.Ready -is [bool] -and $Result.Ready)
  $exact=($Result.Expected -is [int] -and $Result.Expected -eq $count)
  if($Result.Status -ceq 'failed' -and $Result.Issue -cin 'package','game','busy','write','verify','read'){
   $code=[string]$Result.Issue
  }elseif($Result.Status -ceq 'incomplete' -and $done.Count -and $exact){
   $code='incomplete'
  }elseif($exact -and $verified){
   if($Result.Status -cin 'blocked','repair-check-only' -and $blocked.Count -and !$ready -and !$done.Count){
    $code='blocked'
   }elseif($ready -and !$blocked.Count){
    if($Result.Status -cin 'healthy','repair-check-only' -and !$count -and !@($Result.Files).Count){
     $code='healthy'
    }elseif($Result.Status -ceq 'repair-check-only' -and $pending.Count -eq $count -and $count){
     $code='preview'
    }elseif($Result.Status -ceq 'repaired' -and $done.Count -eq $count -and $count -and
            @($Result.Files).Count -eq $count -and !(Compare-Object $done @($Result.Files) -CaseSensitive)){
     $code='repaired'
    }
   }
  }
  if($code -in 'repaired','incomplete','write','verify' -and $Result.BackupDirectory -is [string]){
   if([IO.Path]::IsPathFullyQualified($Result.BackupDirectory) -and $Result.BackupDirectory -notmatch '[\x00-\x1f{}]'){
    $backup=$Result.BackupDirectory
   }
  }
 }catch{$code='unknown'}
 if($code -eq 'unknown'){$done=@();$blocked=@();$pending=@();$backup=''}
 $title=if($de){'Moddateien prüfen und reparieren'}elseif($Language -eq 'ru'){'Проверка и восстановление файлов мода'}elseif($Language -eq 'es'){'Verificar y reparar los archivos del mod'}elseif($Language -eq 'pt'){'Verificar e reparar os arquivos do mod'}else{'Check and repair mod files'}
 $again=if($de){'Schließe Spiel und Server. Prüfe die Dateien erneut.'}elseif($Language -eq 'ru'){'Закройте игру и сервер, затем снова проверьте файлы.'}elseif($Language -eq 'es'){'Cierra el juego y el servidor y vuelve a verificar los archivos.'}elseif($Language -eq 'pt'){'Feche o jogo e o servidor e verifique os arquivos de novo.'}else{'Close the game and server, then check the files again.'}
 $summary=$action=$heading=''
 switch($code){
  healthy {
   $heading=if($de){'Moddateien in Ordnung'}elseif($Language -eq 'ru'){'Файлы мода в порядке'}elseif($Language -eq 'es'){'Archivos del mod intactos'}elseif($Language -eq 'pt'){'Arquivos do mod intactos'}else{'Mod files are intact'}
   $summary=if($de){'Die geprüften Dateien stimmen mit dem Paket überein.'}elseif($Language -eq 'ru'){'Проверенные файлы совпадают с пакетом.'}elseif($Language -eq 'es'){'Los archivos verificados coinciden con el paquete.'}elseif($Language -eq 'pt'){'Os arquivos verificados correspondem ao pacote.'}else{'The checked files match the package.'}
   $action=if($de){'Keine Reparatur nötig. Es wurde nichts geändert.'}elseif($Language -eq 'ru'){'Восстановление не требуется. Файлы не изменились.'}elseif($Language -eq 'es'){'No hace falta reparar nada. No se modificó ningún archivo.'}elseif($Language -eq 'pt'){'Nenhum reparo necessário. Nenhum arquivo foi alterado.'}else{'No repair was needed. No files were changed.'}
  }
  preview {
   $heading=if($de){'Reparatur möglich'}elseif($Language -eq 'ru'){'Восстановление доступно'}elseif($Language -eq 'es'){'Reparación disponible'}elseif($Language -eq 'pt'){'Reparo disponível'}else{'Repair available'}
   $summary=if($de){
    if($count -eq 1){'Eine Moddatei fehlt oder weicht vom Paket ab.'}else{"$count Moddateien fehlen oder weichen vom Paket ab."}
   }elseif($Language -eq 'ru'){if($count -eq 1){'Один файл мода отсутствует или отличается от пакета.'}else{'Файлов мода, отсутствующих или отличающихся от пакета: {0}.' -f $count}}elseif($Language -eq 'es'){if($count -eq 1){'Falta un archivo del mod o no coincide con el paquete.'}else{'Faltan {0} archivos del mod o no coinciden con el paquete.' -f $count}}elseif($Language -eq 'pt'){if($count -eq 1){'Um arquivo do mod está ausente ou diferente do pacote.'}else{'Há {0} arquivos do mod ausentes ou diferentes do pacote.' -f $count}}else{
    if($count -eq 1){'One mod file is missing or differs from the package.'}else{"$count mod files are missing or differ from the package."}
   }
   $action=if($de){'Es wurde nichts geändert. Starte die Reparatur im Launcher.'}elseif($Language -eq 'ru'){'Файлы не изменились. Запустите восстановление в лаунчере.'}elseif($Language -eq 'es'){'No se modificó ningún archivo. Inicia la reparación desde el lanzador.'}elseif($Language -eq 'pt'){'Nenhum arquivo foi alterado. Inicie o reparo no inicializador.'}else{'No files were changed. Start the repair in the launcher.'}
  }
  repaired {
   $heading=if($de){'Reparatur abgeschlossen'}elseif($Language -eq 'ru'){'Восстановление завершено'}elseif($Language -eq 'es'){'Reparación completada'}elseif($Language -eq 'pt'){'Reparo concluído'}else{'Repair complete'}
   $summary=if($de){
    if($count -eq 1){'Eine Moddatei wurde repariert und erneut geprüft.'}else{"$count Moddateien wurden repariert und erneut geprüft."}
   }elseif($Language -eq 'ru'){if($count -eq 1){'Один файл мода восстановлен и проверен повторно.'}else{'Восстановлено и повторно проверено файлов мода: {0}.' -f $count}}elseif($Language -eq 'es'){if($count -eq 1){'Se reparó un archivo del mod y se volvió a verificar.'}else{'Se repararon {0} archivos del mod y se volvieron a verificar.' -f $count}}elseif($Language -eq 'pt'){if($count -eq 1){'Um arquivo do mod foi reparado e verificado de novo.'}else{'Foram reparados e verificados de novo {0} arquivos do mod.' -f $count}}else{
    if($count -eq 1){'One mod file was repaired and checked again.'}else{"$count mod files were repaired and checked again."}
   }
   $action=if($de){'Spielstände und persönliche Einstellungen bleiben erhalten.'}elseif($Language -eq 'ru'){'Сохранения и личные настройки остались без изменений.'}elseif($Language -eq 'es'){'Tus partidas guardadas y ajustes personales siguen intactos.'}elseif($Language -eq 'pt'){'Seus jogos salvos e ajustes pessoais permanecem intactos.'}else{'Your game saves and personal settings are unchanged.'}
  }
  blocked {
   $heading=if($de){'Reparatur nicht möglich'}elseif($Language -eq 'ru'){'Восстановление недоступно'}elseif($Language -eq 'es'){'Reparación no disponible'}elseif($Language -eq 'pt'){'Reparo indisponível'}else{'Repair unavailable'}
   $summary=if($de){
    if($blocked.Count -eq 1){'Für eine Datei fehlt eine geprüfte Quelle. Es wurde nichts geändert.'}else{"Für $($blocked.Count) Dateien fehlen geprüfte Quellen. Es wurde nichts geändert."}
   }elseif($Language -eq 'ru'){if($blocked.Count -eq 1){'Нет проверенной копии одного файла. Файлы не изменились.'}else{'Нет проверенных копий для {0} файлов. Файлы не изменились.' -f $($blocked.Count)}}elseif($Language -eq 'es'){if($blocked.Count -eq 1){'Falta una copia verificada de un archivo. No se modificó ningún archivo.'}else{'Faltan copias verificadas de {0} archivos. No se modificó ninguno.' -f $($blocked.Count)}}elseif($Language -eq 'pt'){if($blocked.Count -eq 1){'Falta uma cópia verificada de um arquivo. Nenhum arquivo foi alterado.'}else{'Faltam cópias verificadas de {0} arquivos. Nenhum foi alterado.' -f $($blocked.Count)}}else{
    if($blocked.Count -eq 1){'A verified copy is missing for one file. No files were changed.'}else{"Verified copies are missing for $($blocked.Count) files. No files were changed."}
   }
   $action=if($de){'Verwende das passende Grundpaket. Die betroffenen Dateien stehen in den Details.'}elseif($Language -eq 'ru'){'Используйте подходящий базовый пакет. Список файлов приведён в подробностях.'}elseif($Language -eq 'es'){'Usa el paquete base correspondiente. Consulta los archivos en los detalles.'}elseif($Language -eq 'pt'){'Use o pacote base correspondente. Veja os arquivos nos detalhes.'}else{'Use the matching base package. See details for the affected files.'}
  }
  incomplete {
   $heading=if($de){'Reparatur unvollständig'}elseif($Language -eq 'ru'){'Восстановление не завершено'}elseif($Language -eq 'es'){'Reparación incompleta'}elseif($Language -eq 'pt'){'Reparo incompleto'}else{'Repair incomplete'}
   $summary=if($de){
    if($pending.Count){"$($done.Count) von $count Dateien stimmen jetzt mit dem Paket überein."}else{'Die Änderungen konnten nicht vollständig bestätigt werden.'}
   }elseif($Language -eq 'ru'){if($pending.Count){'Совпадают с пакетом: {0} из {1}.' -f $($done.Count),$count}else{'Не удалось подтвердить все изменения.'}}elseif($Language -eq 'es'){if($pending.Count){'Ahora coinciden con el paquete {0} de {1} archivos.' -f $($done.Count),$count}else{'No se pudieron confirmar todos los cambios.'}}elseif($Language -eq 'pt'){if($pending.Count){'Agora {0} de {1} arquivos correspondem ao pacote.' -f $($done.Count),$count}else{'Não foi possível confirmar todas as alterações.'}}else{
    if($pending.Count){"$($done.Count) of $count files now match the package."}else{'The changes could not be fully confirmed.'}
   }
   $action=$again
  }
  package {
   $heading=if($de){'Paketprüfung fehlgeschlagen'}elseif($Language -eq 'ru'){'Ошибка проверки пакета'}elseif($Language -eq 'es'){'Error al verificar el paquete'}elseif($Language -eq 'pt'){'Falha ao verificar o pacote'}else{'Package check failed'}
   $summary=if($de){'Das Modpaket ließ sich nicht vollständig prüfen. Es wurde nichts geändert.'}elseif($Language -eq 'ru'){'Не удалось проверить весь пакет мода. Файлы не изменились.'}elseif($Language -eq 'es'){'No se pudo verificar todo el paquete del mod. No se modificó ningún archivo.'}elseif($Language -eq 'pt'){'Não foi possível verificar todo o pacote do mod. Nenhum arquivo foi alterado.'}else{'The mod package could not be fully checked. No files were changed.'}
   $action=if($de){'Entpacke das vollständige Paket erneut und starte den Launcher aus diesem Ordner.'}elseif($Language -eq 'ru'){'Снова распакуйте весь пакет и откройте лаунчер из этой папки.'}elseif($Language -eq 'es'){'Vuelve a extraer el paquete completo y abre el lanzador desde esa carpeta.'}elseif($Language -eq 'pt'){'Extraia o pacote completo de novo e abra o inicializador nessa pasta.'}else{'Extract the full package again and start the launcher from that folder.'}
  }
  game {
   $heading=if($de){'Spielordner prüfen'}elseif($Language -eq 'ru'){'Проверьте папку игры'}elseif($Language -eq 'es'){'Comprueba la carpeta del juego'}elseif($Language -eq 'pt'){'Verifique a pasta do jogo'}else{'Check the game folder'}
   $summary=if($de){'Der gewählte Ordner kann nicht für die Reparatur verwendet werden.'}elseif($Language -eq 'ru'){'Выбранная папка не подходит для восстановления.'}elseif($Language -eq 'es'){'No se puede usar la carpeta elegida para la reparación.'}elseif($Language -eq 'pt'){'A pasta escolhida não pode ser usada para o reparo.'}else{'The selected folder cannot be used for repair.'}
   $action=if($de){'Wähle den Ordner deiner Spielinstallation und prüfe die Dateien erneut.'}elseif($Language -eq 'ru'){'Выберите папку установленной игры и снова проверьте файлы.'}elseif($Language -eq 'es'){'Elige la carpeta de instalación del juego y vuelve a verificar los archivos.'}elseif($Language -eq 'pt'){'Escolha a pasta de instalação do jogo e verifique os arquivos de novo.'}else{'Select your game installation folder and check the files again.'}
  }
  busy {
   $heading=if($de){'Spiel oder Server läuft'}elseif($Language -eq 'ru'){'Игра или сервер запущены'}elseif($Language -eq 'es'){'El juego o el servidor está activo'}elseif($Language -eq 'pt'){'Jogo ou servidor em execução'}else{'Game or server is running'}
   $summary=if($de){'Die Reparatur konnte nicht abgeschlossen werden.'}elseif($Language -eq 'ru'){'Не удалось завершить восстановление.'}elseif($Language -eq 'es'){'No se pudo terminar la reparación.'}elseif($Language -eq 'pt'){'Não foi possível concluir o reparo.'}else{'The repair could not finish.'}
   $action=$again
  }
  read {
   $heading=if($de){'Prüfung unterbrochen'}elseif($Language -eq 'ru'){'Проверка прервана'}elseif($Language -eq 'es'){'Verificación interrumpida'}elseif($Language -eq 'pt'){'Verificação interrompida'}else{'Check interrupted'}
   $summary=if($de){'Die Dateien waren nicht vollständig lesbar. Es wurde nichts geändert.'}elseif($Language -eq 'ru'){'Не удалось прочитать все файлы. Изменения не внесены.'}elseif($Language -eq 'es'){'No se pudieron leer todos los archivos. No se modificó ninguno.'}elseif($Language -eq 'pt'){'Não foi possível ler todos os arquivos. Nenhum foi alterado.'}else{'Some files could not be read. No files were changed.'}
   $action=if($de){'Prüfe den Spielordner und das entpackte Modpaket.'}elseif($Language -eq 'ru'){'Проверьте папку игры и распакованный пакет мода.'}elseif($Language -eq 'es'){'Comprueba la carpeta del juego y el paquete extraído del mod.'}elseif($Language -eq 'pt'){'Verifique a pasta do jogo e o pacote extraído do mod.'}else{'Check the game folder and the extracted mod package.'}
  }
  write {
   $heading=if($de){'Reparatur fehlgeschlagen'}elseif($Language -eq 'ru'){'Ошибка восстановления'}elseif($Language -eq 'es'){'Error de reparación'}elseif($Language -eq 'pt'){'Falha no reparo'}else{'Repair failed'}
   $summary=if($de){'Die Dateien konnten nicht wie geplant repariert werden.'}elseif($Language -eq 'ru'){'Не удалось восстановить файлы по плану.'}elseif($Language -eq 'es'){'No se pudieron reparar los archivos según lo previsto.'}elseif($Language -eq 'pt'){'Não foi possível reparar os arquivos como previsto.'}else{'The files could not be repaired as planned.'}
   $action=if($de){'Prüfe den freien Speicherplatz und schließe Spiel und Server. Versuche es erneut.'}elseif($Language -eq 'ru'){'Проверьте место на диске, закройте игру и сервер и повторите попытку.'}elseif($Language -eq 'es'){'Comprueba el espacio libre, cierra el juego y el servidor e inténtalo de nuevo.'}elseif($Language -eq 'pt'){'Confira o espaço livre, feche o jogo e o servidor e tente de novo.'}else{'Check free disk space, close the game and server, then try again.'}
  }
  default {
   $heading=if($de){'Ergebnis offen'}elseif($Language -eq 'ru'){'Результат не подтверждён'}elseif($Language -eq 'es'){'Resultado sin confirmar'}elseif($Language -eq 'pt'){'Resultado não confirmado'}else{'Result unconfirmed'}
   $summary=if($de){'Der Zustand der Moddateien konnte nicht bestätigt werden.'}elseif($Language -eq 'ru'){'Не удалось подтвердить состояние файлов мода.'}elseif($Language -eq 'es'){'No se pudo confirmar el estado de los archivos del mod.'}elseif($Language -eq 'pt'){'Não foi possível confirmar o estado dos arquivos do mod.'}else{'The state of the mod files could not be confirmed.'}
   $action=$again
  }
 }
 $lines=@($heading,$summary,$action)
 foreach($group in 'done','pending','blocked'){
  $names=switch($group){done {$done} pending {$pending} blocked {$blocked}}
  if(!$names){continue}
  $lines+=''
  $lines+=switch($group){
   done {if($de){'Erneut geprüft und passend'}elseif($Language -eq 'ru'){'Повторно проверены и совпадают'}elseif($Language -eq 'es'){'Verificados de nuevo y correctos'}elseif($Language -eq 'pt'){'Verificados de novo e corretos'}else{'Checked again and matching'}}
   pending {if($de){'Noch zu prüfen oder zu reparieren'}elseif($Language -eq 'ru'){'Ещё нужно проверить или восстановить'}elseif($Language -eq 'es'){'Pendientes de verificar o reparar'}elseif($Language -eq 'pt'){'Ainda precisam de verificação ou reparo'}else{'Still to check or repair'}}
   blocked {if($de){'Geprüfte Quelle fehlt'}elseif($Language -eq 'ru'){'Нет проверенной копии'}elseif($Language -eq 'es'){'Falta una copia verificada'}elseif($Language -eq 'pt'){'Falta uma cópia verificada'}else{'Verified copy missing'}}
  }
  $lines+=@($names|ForEach-Object {'  '+$_})
 }
 if($backup){$lines+='';$lines+=$(if($de){'Sicherungsordner'}elseif($Language -eq 'ru'){'Папка резервных копий'}elseif($Language -eq 'es'){'Carpeta de copias'}elseif($Language -eq 'pt'){'Pasta de backup'}else{'Backup folder'});$lines+=$backup}
 [pscustomobject]@{
  Title=$title;Code=$code;Heading=$heading;Summary=$summary;Preservation=$action
  Files=$done;Affected=@($done+$pending+$blocked);BackupDirectory=$backup;Changed=($done.Count -gt 0)
  Success=($code -in 'healthy','repaired');Details=($lines -join [Environment]::NewLine)
 }
}

function New-CoopRepairResultDialog {
 param([Parameter(Mandatory)]$Result)
 Add-Type -AssemblyName System.Windows.Forms,System.Drawing
 $model=Get-CoopRepairPresentation $Result
 $dialog=[Windows.Forms.Form]::new()
 $dialog.Text=$model.Title;$dialog.ClientSize=[Drawing.Size]::new(580,294)
 $dialog.FormBorderStyle='FixedDialog';$dialog.StartPosition='CenterParent'
 $dialog.MaximizeBox=$false;$dialog.MinimizeBox=$false;$dialog.ShowInTaskbar=$false
 $dialog.BackColor=[Drawing.Color]::FromArgb(22,22,26)
 $dialog.ForeColor=[Drawing.Color]::FromArgb(242,242,244)
 $dialog.Font=[Drawing.Font]::new('Segoe UI',10)
 $icon=[Windows.Forms.Label]::new();$icon.Text=if($model.Success){[char]0x2713}else{'!'}
 $icon.Location='24,22';$icon.Size='40,40';$icon.Font=[Drawing.Font]::new('Segoe UI',22)
 $icon.ForeColor=if($model.Success){[Drawing.Color]::FromArgb(103,211,151)}else{[Drawing.Color]::FromArgb(245,174,79)};$dialog.Controls.Add($icon)
 $heading=[Windows.Forms.Label]::new();$heading.Text=$model.Heading
 $heading.Location='76,27';$heading.Size='480,36';$heading.Font=[Drawing.Font]::new('Segoe UI Semibold',16)
 $dialog.Controls.Add($heading)
 $summary=[Windows.Forms.Label]::new();$summary.Text=$model.Summary
 $summary.Location='28,83';$summary.Size='524,48';$dialog.Controls.Add($summary)
 $preserved=[Windows.Forms.Label]::new();$preserved.Text=$model.Preservation
 $preserved.Location='28,144';$preserved.Size='524,46'
 $preserved.ForeColor=[Drawing.Color]::FromArgb(181,184,191);$dialog.Controls.Add($preserved)
 $details=[Windows.Forms.TextBox]::new();$details.Location='28,286';$details.Size='524,174'
 $details.Multiline=$true;$details.ReadOnly=$true;$details.ScrollBars='Both';$details.WordWrap=$false
 $details.BackColor=[Drawing.Color]::FromArgb(31,31,36);$details.ForeColor=$dialog.ForeColor
 $details.BorderStyle='FixedSingle';$details.Visible=$false;$details.AccessibleName=Get-CoopText RepairDetails
 $details.Text=$model.Details;$dialog.Controls.Add($details)
 $toggle=[Windows.Forms.Button]::new();$toggle.Text=Get-CoopText RepairShowDetails
 $toggle.Location='28,225';$toggle.Size='148,34';$toggle.FlatStyle='Flat'
 $toggle.BackColor=[Drawing.Color]::FromArgb(32,32,37);$dialog.Controls.Add($toggle)
 $toggle.Tag=@{Form=$dialog;Details=$details}
 $toggle.Add_Click({
  $expanded=!$this.Tag.Details.Visible
  $this.Tag.Details.Visible=$expanded
  $this.Tag.Form.ClientSize=[Drawing.Size]::new(580,$(if($expanded){486}else{294}))
  $this.Text=Get-CoopText $(if($expanded){'RepairHideDetails'}else{'RepairShowDetails'})
 })
 if($model.BackupDirectory){
  $open=[Windows.Forms.Button]::new();$open.Text=Get-CoopText RepairOpenBackup
  $open.Location='186,225';$open.Size='198,34';$open.FlatStyle='Flat'
  $open.BackColor=$toggle.BackColor;$open.Tag=$model.BackupDirectory
  $open.Add_Click({
   try{
    if(!(Test-Path -LiteralPath ([string]$this.Tag) -PathType Container)){throw 'folder'}
    $info=[Diagnostics.ProcessStartInfo]::new()
    $info.FileName=[string]$this.Tag
    $info.UseShellExecute=$true
    [void][Diagnostics.Process]::Start($info)
   }catch{
    $message=if($script:CoopLanguage -eq 'de'){'Der Sicherungsordner lässt sich nicht öffnen.'}elseif($script:CoopLanguage -eq 'ru'){'Не удалось открыть папку резервных копий.'}elseif($script:CoopLanguage -eq 'es'){'No se pudo abrir la carpeta de copias.'}elseif($script:CoopLanguage -eq 'pt'){'Não foi possível abrir a pasta de backup.'}else{'The backup folder could not be opened.'}
    [void][Windows.Forms.MessageBox]::Show($message,(Get-CoopText RepairFiles))
   }
  });$dialog.Controls.Add($open)
 }
 $close=[Windows.Forms.Button]::new();$close.Text=Get-CoopText RepairClose
 $close.Location='410,225';$close.Size='142,34';$close.FlatStyle='Flat'
 $close.BackColor=[Drawing.Color]::FromArgb(235,125,30);$close.ForeColor=[Drawing.Color]::Black
 $close.DialogResult='OK';$dialog.Controls.Add($close);$dialog.AcceptButton=$close;$dialog.CancelButton=$close
 [pscustomobject]@{Form=$dialog;Model=$model;Details=$details;Toggle=$toggle}
}

function Show-CoopRepairResultDialog {
 param([Parameter(Mandatory)]$Result,$Owner)
 $view=New-CoopRepairResultDialog $Result
 try{
  if($Owner){[void]$view.Form.ShowDialog($Owner)}else{[void]$view.Form.ShowDialog()}
 }finally{
  foreach($control in $view.Form.Controls){if($control -is [Windows.Forms.Label] -and $control.Font -ne $view.Form.Font){$control.Font.Dispose()}}
  $view.Form.Font.Dispose();$view.Form.Dispose()
 }
}
