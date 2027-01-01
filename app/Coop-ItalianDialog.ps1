#requires -Version 7.0
# Launcher tools. Only the two confirmed buttons call the local installer.
function Get-CoopItalianDialogText([string]$Language) {
    switch (($Language -split '[-_]')[0]) {
        'de' {return @{
            Base='Nicht installiert'; Active='Aktiv'; Partial='Prüfung unvollständig'
            Locked='Eine Sicherung liegt bereits vor oder lässt sich nicht prüfen. Eine neue Installation ist gesperrt.'; Game='Spielordner'; Source='Zur Autorenseite'; Release='Zum Download'; Download='Unter „Assets“ die ZIP mit rund 310 MB laden. Danach die ZIP oder den Ordner mit Data und Update auswählen.'
            Drop='ZIP-Datei oder entpackten Ordner hier ablegen'; Empty='Noch keine Quelle gewählt'
            Zip='ZIP wählen'; Folder='Ordner wählen'; Bad='Wähle genau eine lokale ZIP-Datei oder einen Ordner ohne Verknüpfungen.'
            Rules='Schließe Spiel und Server. Alle Mitspieler brauchen denselben Stand. Neue Audioeinstellungen greifen erst nach dem Entfernen des Pakets.'
            Ready='Vor der Installation werden 126 Dateien geprüft und die bisherigen Dateien neu gesichert.'
            Mixed='Ein Teil des Pakets fehlt, weicht ab oder kann nicht geprüft werden. Benutze die vollständige Version 1.2.0.'
            Installed='Alle 126 Dateien stimmen mit Version 1.2.0 überein.'
            NoBackup='Ohne passende Sicherung ist die Rücknahme hier nicht verfügbar.'
            Install='Paket installieren'; Remove='Paket entfernen'; Close='Schließen'
            ConfirmInstall='Das Paket prüfen, eine neue Sicherung anlegen und die betroffenen Dateien ersetzen?'
            ConfirmRemove='Das Paket entfernen und die zuvor gesicherten Spieldateien wiederherstellen?'
            Working='Dateien werden geprüft. Bitte warte einen Moment …'
            Saved='Sicherung'; Removed='Paket entfernt.'; Failed='Vorgang nicht abgeschlossen.'
        }}
        'ru' {return @{
            Base='Не установлен'; Active='Активен'; Partial='Проверка не завершена'
            Locked='Резервная копия уже есть или недоступна для проверки. Установка заблокирована.'; Game='Папка игры'; Source='Страница автора'; Release='Скачать'; Download='В разделе Assets скачайте ZIP около 310 МБ. Выберите ZIP или папку с Data и Update.'
            Drop='Перетащите сюда ZIP-файл или папку с распакованными файлами'; Empty='Источник не выбран'
            Zip='Выбрать ZIP'; Folder='Выбрать папку'; Bad='Выберите один локальный ZIP-файл или папку без ссылок.'
            Rules='Закройте игру и сервер. У всех игроков должна быть одна версия. Новые настройки звука применятся после удаления пакета.'
            Ready='Перед установкой будут проверены 126 файлов и создана новая резервная копия заменяемых файлов.'
            Mixed='Часть пакета отсутствует, отличается или недоступна для проверки. Используйте полную версию 1.2.0.'
            Installed='Все 126 файлов соответствуют версии 1.2.0.'
            NoBackup='Удаление недоступно без подходящей резервной копии.'
            Install='Установить пакет'; Remove='Удалить пакет'; Close='Закрыть'
            ConfirmInstall='Проверить пакет, создать резервную копию и заменить файлы игры?'
            ConfirmRemove='Удалить пакет и восстановить файлы игры из резервной копии?'
            Working='Проверяем файлы. Подождите …'
            Saved='Резервная копия'; Removed='Пакет удалён.'; Failed='Операция не завершена.'
        }}
        'es' {return @{
            Base='Sin instalar'; Active='Activo'; Partial='Verificación incompleta'
            Locked='Ya existe una copia de seguridad o no se puede comprobar. Instalación bloqueada.'; Game='Carpeta del juego'; Source='Página del autor'; Release='Descargar'; Download='En Assets descarga el ZIP de unos 310 MB. Selecciona ese ZIP o la carpeta que contiene Data y Update.'
            Drop='Arrastra aquí el ZIP o la carpeta con los archivos extraídos'; Empty='Sin archivo ni carpeta'
            Zip='Elegir ZIP'; Folder='Elegir carpeta'; Bad='Elige un único ZIP local o una carpeta sin enlaces.'
            Rules='Cierra el juego y el servidor. Todos los jugadores deben tener la misma versión. Los ajustes nuevos de audio se aplicarán al quitar el paquete.'
            Ready='Se verificarán 126 archivos y se creará una copia de seguridad antes de la instalación.'
            Mixed='Faltan archivos, se han modificado o no se pueden verificar. Usa la versión completa 1.2.0.'
            Installed='Los 126 archivos coinciden con la versión 1.2.0.'
            NoBackup='No puedes desinstalar desde aquí sin una copia de seguridad válida.'
            Install='Instalar paquete'; Remove='Desinstalar paquete'; Close='Cerrar'
            ConfirmInstall='¿Verificar el paquete, crear una copia de seguridad y reemplazar los archivos afectados?'
            ConfirmRemove='¿Desinstalar el paquete y recuperar los archivos del juego desde la copia de seguridad?'
            Working='Verificando los archivos. Espera un momento …'
            Saved='Copia de seguridad'; Removed='Paquete desinstalado.'; Failed='No se completó la operación.'
        }}
        'pt' {return @{
            Base='Não instalado'; Active='Ativo'; Partial='Verificação incompleta'
            Locked='Já existe um backup ou não foi possível verificá-lo. Instalação bloqueada.'; Game='Pasta do jogo'; Source='Página do autor'; Release='Baixar'; Download='Em Assets, baixe o ZIP de cerca de 310 MB. Selecione o ZIP ou a pasta que contém Data e Update.'
            Drop='Arraste aqui o ZIP ou a pasta com os arquivos extraídos'; Empty='Nenhuma fonte selecionada'
            Zip='Escolher ZIP'; Folder='Escolher pasta'; Bad='Escolha apenas um ZIP local ou uma pasta sem links.'
            Rules='Feche o jogo e o servidor. Todos os jogadores precisam da mesma versão. Os novos ajustes de áudio serão aplicados após remover o pacote.'
            Ready='Antes da instalação, 126 arquivos serão verificados e será feito um novo backup dos arquivos afetados.'
            Mixed='Alguns arquivos estão ausentes, diferentes ou indisponíveis para verificação. Use a versão 1.2.0 completa.'
            Installed='Os 126 arquivos correspondem à versão 1.2.0.'
            NoBackup='Sem um backup compatível, a remoção por aqui não está disponível.'
            Install='Instalar pacote'; Remove='Remover pacote'; Close='Fechar'
            ConfirmInstall='Verificar o pacote, fazer um novo backup e substituir os arquivos afetados?'
            ConfirmRemove='Remover o pacote e restaurar os arquivos do jogo a partir do backup?'
            Working='Verificando arquivos. Aguarde …'
            Saved='Backup'; Removed='Pacote removido.'; Failed='A operação não foi concluída.'
        }}
        default {return @{
            Base='Not installed'; Active='Active'; Partial='Check incomplete'
            Locked='A backup is already active or could not be checked. Installation is blocked.'; Game='Game folder'; Source='Author page'; Release='Download'; Download='Under Assets, download the ZIP of about 310 MB. Choose that ZIP or the folder containing Data and Update.'
            Drop='Drop the ZIP file or the extracted folder here'; Empty='No source selected'
            Zip='Choose ZIP'; Folder='Choose folder'; Bad='Choose one local ZIP file or folder without links.'
            Rules='Close the game and server. Every player needs the same version. Changes to the audio mix take effect after removing this pack.'
            Ready='Setup will check 126 files and create a fresh backup of the affected files before installing.'
            Mixed='Some files are missing, different or unreadable. Use the complete 1.2.0 package.'
            Installed='All 126 files match version 1.2.0.'
            NoBackup='Removal here requires a matching backup.'
            Install='Install pack'; Remove='Remove pack'; Close='Close'
            ConfirmInstall='Check this pack, create a fresh backup and replace the affected files?'
            ConfirmRemove='Remove the pack and restore the original game files from the backup?'
            Working='Checking files. Please wait …'
            Saved='Backup'; Removed='Pack removed.'; Failed='Operation did not finish.'
        }}
    }
}

function Update-CoopItalianDialog($View) {
    $msg=$View.Texts
    $View.Install.Enabled=$false
    $View.Remove.Enabled=$false
    $View.HasBackup=$null
    if($View.GameDirectory){
        try {
            $saved=Test-CoopItalianBackup -GameDirectory $View.GameDirectory
            if($saved -is [bool]){$View.HasBackup=$saved}
        } catch { $View.HasBackup=$null }
    }
    $canAdd=$View.Status -eq 'base' -and $View.HasBackup -eq $false
    $View.Zip.Enabled=$View.Folder.Enabled=$canAdd
    foreach($part in $View.Box,$View.Selected,$View.Hint){$part.AllowDrop=$canAdd -and $View.DragEnabled}
    $View.Feedback.ScrollBars='None'
    $View.Hint.Text=$msg.Drop
    switch ($View.Status) {
        'it120' {
            $View.Badge.Text=$msg.Active
            $View.Badge.ForeColor=[Drawing.Color]::FromArgb(118,218,162)
            $View.Feedback.Text=$msg.Installed
        }
        'base' {
            $View.Badge.Text=$msg.Base
            $View.Badge.ForeColor=$View.Muted
            $View.Feedback.Text=$msg.Ready
        }
        default {
            $View.Badge.Text=$msg.Partial
            $View.Badge.ForeColor=$View.Orange
            $View.Feedback.Text=$msg.Mixed
        }
    }
    if($View.Status -eq 'it120'){
        $View.Remove.Enabled=$View.HasBackup -eq $true
        if(!$View.Remove.Enabled){$View.Feedback.Text+=' '+$msg.NoBackup}
    }elseif($View.Status -eq 'base' -and !$canAdd){$View.Feedback.Text=$msg.Locked}
    $View.SourcePath=''
    $View.Selected.Text=$msg.Empty
    if(!$canAdd){
        $View.Hint.Text=if($View.Status -eq 'it120'){$msg.Installed}else{$View.Badge.Text}
        $View.Selected.Text='Community Patch 1.2.0'
    }elseif(!$View.DragEnabled){$View.Hint.Text=$msg.Empty}
}

function Set-CoopItalianDialogSource($View,[string[]]$Paths) {
    if($View.Busy -or $View.Status -ne 'base' -or $View.HasBackup -ne $false){return}
    $View.SourcePath=''
    $View.Install.Enabled=$false
    $View.Selected.Text=$View.Texts.Empty
    $View.Feedback.Text=$View.Texts.Bad
    $pathsToCheck=$null
    # Explorer may provide both top-level folders from the same extraction.
    if($Paths.Count -eq 2){
        try {
            $pathsToCheck=@(foreach($p in $Paths){
                if($p -notmatch '^[A-Za-z]:[\\/][^:]*$' -or $p -match '(?:^|[\\/])\.\.(?:$|[\\/])'){return}
                [IO.Path]::GetFullPath($p).TrimEnd('\')
            })
            $parent=[IO.Path]::GetDirectoryName($pathsToCheck[0])
            if(!$parent -or $parent -ine [IO.Path]::GetDirectoryName($pathsToCheck[1]) -or
                (Join-Path $parent 'Data') -notin $pathsToCheck -or
                (Join-Path $parent 'Update') -notin $pathsToCheck){return}
            $Paths=@($parent)
        }catch{return}
    }
    if($Paths.Count -ne 1 -or $Paths[0] -notmatch '^[A-Za-z]:[\\/][^:]*$' -or
       $Paths[0] -match '(?:^|[\\/])\.\.(?:$|[\\/])'){return}
    try {
        $path=[IO.Path]::GetFullPath($Paths[0])
        $node=[IO.Path]::GetPathRoot($path)
        foreach($piece in $path.Substring($node.Length).Split([IO.Path]::DirectorySeparatorChar)){
            if(!$piece){continue}
            $node=[IO.Path]::Combine($node,$piece)
            $attr=[IO.File]::GetAttributes($node)
            if($attr -band [IO.FileAttributes]::ReparsePoint){return}
        }
        if($node -eq [IO.Path]::GetPathRoot($path)){return}
        if(!($attr -band [IO.FileAttributes]::Directory) -and [IO.Path]::GetExtension($node) -ine '.zip'){return}
        if($pathsToCheck){
            foreach($child in $pathsToCheck){
                $flags=[IO.File]::GetAttributes($child)
                if(!($flags -band [IO.FileAttributes]::Directory) -or ($flags -band [IO.FileAttributes]::ReparsePoint)){return}
            }
        }
        $View.SourcePath=$node
        $View.Selected.Text=$node
        $View.Feedback.Text=$View.Texts.Ready
        $View.Install.Enabled=[bool]$View.GameDirectory
    } catch {return}
}

function Confirm-CoopItalianDialogAction($View,[string]$Prompt){
    return [Windows.Forms.MessageBox]::Show($View.Form,$Prompt,$View.Form.Text,'YesNo','Question','Button2') -eq 'Yes'
}

function Invoke-CoopItalianDialogAction($View,[ValidateSet('install','remove')]$Action) {
    if($View.Busy){return}
    $msg=$View.Texts
    $doInstall=$Action -eq 'install'
    $origin=$View.SourcePath
    if($doInstall){
        if(!$View.Install.Enabled -or !$origin -or $View.Status -ne 'base' -or $View.HasBackup -ne $false){return}
        $prompt=@($msg.ConfirmInstall,$origin)
    }else{
        if(!$View.Remove.Enabled -or $View.Status -ne 'it120' -or $View.HasBackup -ne $true){return}
        $prompt=@($msg.ConfirmRemove)
    }
    $prompt+=@($View.GameDirectory,$msg.Rules)
    if(!(Confirm-CoopItalianDialogAction $View ($prompt -join ([Environment]::NewLine*2)))){return}
    $View.Busy=$true
    $View.Form.UseWaitCursor=$true
    $View.Form.Enabled=$false
    $View.Feedback.Text=$msg.Working
    $View.Form.Refresh()
    try {
        if($doInstall){
            $outcome=Install-CoopItalianPack -GameDirectory $View.GameDirectory -Source $origin
            if($outcome.Status -ne 'it120'){throw $msg.Failed}
            $notice=$msg.Installed
        }else{
            $outcome=Uninstall-CoopItalianPack -GameDirectory $View.GameDirectory
            if($outcome.Status -ne 'base'){throw $msg.Failed}
            $notice=$msg.Removed
        }
        $View.Status=$outcome.Status
        if($outcome.Backup){$notice+=[Environment]::NewLine+$msg.Saved+' · '+$outcome.Backup}
    } catch {
        $notice=$msg.Failed+' '+$_.Exception.Message
        try{$View.Status=Get-CoopItalianStatus -GameDirectory $View.GameDirectory}
        catch{$View.Status='incomplete'}
    } finally {
        $View.Form.Enabled=$true
        $View.Form.UseWaitCursor=$false
        $View.Busy=$false
    }
    Update-CoopItalianDialog $View
    $View.Feedback.ScrollBars='Vertical'
    $View.Feedback.Text=$notice
}

function New-CoopItalianView([string]$GameDirectory,[string]$Language) {
    Add-Type -AssemblyName System.Windows.Forms,System.Drawing
    $msg=Get-CoopItalianDialogText $Language
    $orange=[Drawing.Color]::FromArgb(242,135,35)
    $muted=[Drawing.Color]::FromArgb(190,191,200)
    $field=[Drawing.Color]::FromArgb(33,33,40)
    $edge=[Drawing.Color]::FromArgb(78,79,89)
    $font=[Drawing.Font]::new('Segoe UI',14,[Drawing.GraphicsUnit]::Pixel)
    $bold=[Drawing.Font]::new('Segoe UI Semibold',14,[Drawing.GraphicsUnit]::Pixel)
    $title=[Drawing.Font]::new('Segoe UI Semibold',26,[Drawing.GraphicsUnit]::Pixel)
    $dialog=[Windows.Forms.Form]::new()
    $dialog.SuspendLayout()
    $dialog.Text='The Run Co-op  ·  Italian Pack'
    $dialog.AutoScaleMode='None'
    $dialog.ClientSize=[Drawing.Size]::new(704,512)
    $dialog.FormBorderStyle='FixedDialog'
    $dialog.StartPosition='CenterParent'
    $dialog.MinimizeBox=$dialog.MaximizeBox=$dialog.ShowInTaskbar=$false
    $dialog.ForeColor=[Drawing.Color]::FromArgb(241,241,245)
    $dialog.BackColor=[Drawing.Color]::FromArgb(21,21,26)
    $dialog.Font=$font

    function New-ItalianLabel($Parent,$Name,$Value,$Left,$Top,$Width,$Height){
        $l=[Windows.Forms.Label]::new()
        $l.Name=$Name
        $l.UseMnemonic=$false
        $l.Text=$Value
        $l.TextAlign='MiddleLeft'
        $l.SetBounds($Left,$Top,$Width,$Height)
        $Parent.Controls.Add($l)
        return $l
    }
    function New-ItalianButton($Parent,$Name,$Value,$Left,$Top,$Width,$Height){
        $b=[Windows.Forms.Button]::new()
        $b.Name=$Name
        $b.Text=$Value
        $b.FlatStyle='Flat'
        $b.FlatAppearance.BorderColor=$edge
        $b.BackColor=$field
        # A disabled orange action still looks clickable in WinForms. Use
        # the same legible muted state for all unavailable controls.
        $b.Add_Paint({
            param($sender,$eventArgs)
            if($sender.Enabled){return}
            $eventArgs.Graphics.Clear([Drawing.Color]::FromArgb(30,30,36))
            [Windows.Forms.TextRenderer]::DrawText($eventArgs.Graphics,$sender.Text,$sender.Font,
                $sender.ClientRectangle,[Drawing.Color]::FromArgb(145,145,156),
                [Windows.Forms.TextFormatFlags]'HorizontalCenter,VerticalCenter,NoPrefix,SingleLine')
        })
        $b.SetBounds($Left,$Top,$Width,$Height)
        $Parent.Controls.Add($b)
        return $b
    }
    $banner=[Windows.Forms.Panel]::new()
    $banner.SetBounds(0,0,704,86)
    $banner.BackColor=[Drawing.Color]::FromArgb(13,13,17)
    $dialog.Controls.Add($banner)
    $by=New-ItalianLabel $banner 'By' 'D3M1EN  /  ShifterSc    ·    COMMUNITY PATCH 1.2.0' 24 11 408 24
    $by.Font=$bold
    $by.ForeColor=$orange
    $heading=New-ItalianLabel $banner 'Heading' 'Italian Pack' 22 33 408 40
    $heading.Font=$title
    $badge=New-ItalianLabel $banner 'Badge' '' 444 26 236 34
    $badge.Font=$bold
    $badge.TextAlign='MiddleCenter'
    $badge.BackColor=$field

    $GameDirectory=$GameDirectory.Trim().Trim('"')
    $game=New-ItalianLabel $dialog 'Game' ($msg.Game+'  ·  '+$GameDirectory) 24 93 656 25
    $game.AutoEllipsis=$true
    $game.ForeColor=$muted
    $help=New-ItalianLabel $dialog 'Instructions' $msg.Download 24 124 440 60
    $release=New-ItalianButton $dialog 'Release' ($msg.Release+'   ↗') 480 115 200 34
    $release.ForeColor=$orange
    $link=New-ItalianButton $dialog 'Author' ($msg.Source+'   ↗') 480 153 200 32
    $link.ForeColor=$muted
    $box=[Windows.Forms.Panel]::new()
    $box.SetBounds(24,194,656,96)
    $box.BackColor=$field
    $dialog.Controls.Add($box)
    $hint=New-ItalianLabel $box 'Drop' $msg.Drop 14 8 626 28
    $hint.Font=$bold
    $selected=New-ItalianLabel $box 'Selection' '' 14 43 323 36
    $selected.AutoEllipsis=$true
    $selected.ForeColor=$muted
    $zip=New-ItalianButton $box 'Zip' $msg.Zip 344 43 140 36
    $folder=New-ItalianButton $box 'Folder' $msg.Folder 492 43 150 36
    $rules=New-ItalianLabel $dialog 'Rules' $msg.Rules 24 296 656 62
    $rules.ForeColor=$muted
    $feedback=[Windows.Forms.TextBox]::new()
    $feedback.Name='Feedback'
    $feedback.Multiline=$true
    $feedback.ReadOnly=$true
    $feedback.ScrollBars='None'
    $feedback.BorderStyle='None'
    $feedback.BackColor=$dialog.BackColor
    $feedback.ForeColor=$dialog.ForeColor
    $feedback.SetBounds(26,371,652,62)
    $dialog.Controls.Add($feedback)
    $install=New-ItalianButton $dialog 'Install' $msg.Install 24 449 234 40
    $install.BackColor=$orange
    $install.FlatAppearance.BorderColor=$orange
    $install.ForeColor=[Drawing.Color]::Black
    $install.Font=$bold
    $remove=New-ItalianButton $dialog 'Remove' $msg.Remove 270 449 224 40
    $close=New-ItalianButton $dialog 'Close' $msg.Close 516 449 164 40
    $close.DialogResult='Cancel'
    $dialog.CancelButton=$close
    $dialog.ActiveControl=$close
    $view=[pscustomobject]@{
        Form=$dialog; Texts=$msg; GameDirectory=$GameDirectory
        Badge=$badge; Feedback=$feedback; Orange=$orange; Muted=$muted
        Box=$box; Hint=$hint; Selected=$selected; Zip=$zip; Folder=$folder
        Install=$install; Remove=$remove; SourcePath=''; Status='incomplete'
        Busy=$false; HasBackup=$null; Fonts=@($font,$bold,$title)
        SourceUrl='https://nfsmods.xyz/mod/8366'
        ReleaseUrl='https://github.com/D3M1EN/DLC-ITALIAN-PACK/releases/tag/v1.2.0'
        DragEnabled=[Threading.Thread]::CurrentThread.GetApartmentState() -eq 'STA'
        StaticText=@($by,$heading,$badge,$help,$link,$release,$hint,$zip,$folder,$rules,$install,$remove,$close)
    }
    foreach($part in $link,$release,$box,$hint,$selected,$zip,$folder,$install,$remove){$part.Tag=$view}
    $link.AccessibleDescription=$view.SourceUrl
    $release.AccessibleDescription=$view.ReleaseUrl
    $openPage={
        $v=$this.Tag
        $url=if($this.Name -eq 'Release'){$v.ReleaseUrl}else{$v.SourceUrl}
        try{
            $info=[Diagnostics.ProcessStartInfo]::new($url)
            $info.UseShellExecute=$true
            [void][Diagnostics.Process]::Start($info)
        }catch{$v.Feedback.Text=$v.Texts.Failed+' '+$url}
    }
    $link.Add_Click($openPage)
    $release.Add_Click($openPage)
    $zip.Add_Click({
        $v=$this.Tag
        $file=[Windows.Forms.OpenFileDialog]::new()
        try {
            $file.Title=$v.Texts.Zip
            $file.Filter='ZIP (*.zip)|*.zip'
            $file.RestoreDirectory=$true
            $file.DereferenceLinks=$false
            if($file.ShowDialog($v.Form) -eq 'OK'){Set-CoopItalianDialogSource $v @($file.FileName)}
        }finally{$file.Dispose()}
    })
    $folder.Add_Click({
        $v=$this.Tag
        $picker=[Windows.Forms.FolderBrowserDialog]::new()
        try{
            $picker.Description=$v.Texts.Folder
            $picker.ShowNewFolderButton=$false
            if($picker.ShowDialog($v.Form) -eq 'OK'){Set-CoopItalianDialogSource $v @($picker.SelectedPath)}
        }finally{$picker.Dispose()}
    })
    foreach($part in $box,$hint,$selected) {
        $part.Add_DragEnter({
            param($sender,$eventArgs)
            $eventArgs.Effect='None'
            if($eventArgs.Data.GetDataPresent([Windows.Forms.DataFormats]::FileDrop) -and
               ($eventArgs.AllowedEffect -band [Windows.Forms.DragDropEffects]::Copy)){
                $eventArgs.Effect='Copy'
            }
        })
        $part.Add_DragDrop({
            param($sender,$eventArgs)
            if($eventArgs.Data.GetDataPresent([Windows.Forms.DataFormats]::FileDrop)){
                Set-CoopItalianDialogSource $sender.Tag ($eventArgs.Data.GetData([Windows.Forms.DataFormats]::FileDrop))
            }
        })
    }
    $install.Add_Click({Invoke-CoopItalianDialogAction $this.Tag 'install'})
    $remove.Add_Click({Invoke-CoopItalianDialogAction $this.Tag 'remove'})
    $dialog.Tag=$view
    $dialog.ResumeLayout($true)
    if($GameDirectory){
        try{$view.Status=Get-CoopItalianStatus -GameDirectory $GameDirectory}
        catch{$view.Status='incomplete'}
    }
    Update-CoopItalianDialog $view
    return $view
}

function Show-CoopItalianDialog($Owner,[string]$GameDirectory,[string]$Language='en',[switch]$ValidateOnly) {
    $view=New-CoopItalianView $GameDirectory $Language
    try {
        if($ValidateOnly){
            $overflow=foreach($part in $view.StaticText){
                $width=$part.Width
                if($part -is [Windows.Forms.Button]){$width-=12}
                $size=[Windows.Forms.TextRenderer]::MeasureText($part.Text,$part.Font,
                    [Drawing.Size]::new($width,1024),[Windows.Forms.TextFormatFlags]'WordBreak,NoPrefix')
                if($size.Width -gt $width -or $size.Height -gt $part.Height){$part.Name}
            }
            return [pscustomobject]@{
                Language=$Language; Status=$view.Status; SourceUrl=$view.SourceUrl; ReleaseUrl=$view.ReleaseUrl
                CanSelect=$view.Zip.Enabled; CanRemove=$view.Remove.Enabled
                CanInstall=$view.Install.Enabled; CanDrop=$view.Box.AllowDrop
                InstallText=$view.Install.Text; StatusText=$view.Badge.Text
                Overflow=@($overflow)
            }
        }
        if($Owner){[void]$view.Form.ShowDialog($Owner)}else{[void]$view.Form.ShowDialog()}
    }finally{
        $view.Form.Dispose()
        foreach($f in $view.Fonts){$f.Dispose()}
    }
}
