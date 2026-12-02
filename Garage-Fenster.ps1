#requires -Version 7.0
# Koop-Garage: Auto, Style-Pack und Variante fuer das EIGENE laufende Spiel waehlen.
# Wirkung beim naechsten Fahrzeug-Spawn (naechstes Rennen / Retry). -SelfTest baut nur das Fenster.
param([switch]$SelfTest,[string]$Screenshot,[int]$GamePid=0,[switch]$RelayOnly,[ValidateSet('auto','de','en')][string]$Language='auto',[switch]$JsonSelfTest,
      [string]$ServerGarageShm=[string]$env:THERUN_COOP_SERVER_GARAGE_SHM,[string]$SessionDirectory=[string]$env:THERUN_COOP_SESSION_DIRECTORY)
# 29.11.2026 spaet (Code F, GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md): mit F an gibt Start-Coop.ps1 dem Host-Fenster den Seitennamen
# (THERUN_COOP_SERVER_GARAGE_SHM) und den Sitzungsordner (launcher.log). Der Host schreibt die Wuensche dann in die Seite statt per
# WriteProcessMemory; Rueckfall automatisch (Garage-ServerWrite.ps1, Step-GarageServerShm). Der Gast (-RelayOnly) ignoriert beides.
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Coop-GarageLanguage.ps1')
$script:CoopLanguage=Get-CoopLanguage $Language
trap {
    $message=Get-GarageUiText $_.Exception.Message
    if(!$SelfTest){Add-Type -AssemblyName System.Windows.Forms;[void][Windows.Forms.MessageBox]::Show($message,(Get-GarageUiText 'The Run Koop – Garage'))}
    throw $message
}
. (Join-Path $PSScriptRoot 'Garage-Core.ps1')
. (Join-Path $PSScriptRoot 'Garage-PhotoDownload.ps1')
# 29.11.2026: Schreibteil fuer den Server nur ohne -RelayOnly (Host); der Gast kompiliert keine Schreibdeklaration.
if(!$RelayOnly){. (Join-Path $PSScriptRoot 'Garage-ServerWrite.ps1')}
. (Join-Path $PSScriptRoot 'Coop-GarageProfiles.ps1')
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()

$catalog=Get-GarageCatalog
foreach($car in $catalog.Cars){$label=if($car.Category -eq 'fun'){'★ Spaß · '+$car.Name}elseif($car.Tier){'Tier '+$car.Tier+' · '+$car.Name}else{$car.Name};$car|Add-Member -NotePropertyName Label -NotePropertyValue $label -Force}
$state=[ordered]@{Car=$null;Pack=$null;Variant=$null;GamePid=$GamePid;Slot=$null;HostIp=$null;LocalServer=$null;Listener=$null;Desired=@{};Current='';Fetching=@{};ServerShm=$null}
$C=@{Bg=[Drawing.Color]::FromArgb(24,24,27);Panel=[Drawing.Color]::FromArgb(36,36,40);Text=[Drawing.Color]::FromArgb(235,235,235)
     Muted=[Drawing.Color]::FromArgb(150,150,155);Accent=[Drawing.Color]::FromArgb(230,120,30);Ok=[Drawing.Color]::FromArgb(90,190,110);Bad=[Drawing.Color]::FromArgb(230,90,80)}
$font=New-Object Drawing.Font('Segoe UI',10)

function New-Btn([string]$Text,[int]$W=110){
    $b=New-Object Windows.Forms.Button
    $b.Text=Get-GarageUiText $Text;$b.Width=$W;$b.Height=32;$b.FlatStyle='Flat';$b.ForeColor=$C.Text;$b.BackColor=$C.Panel
    $b.FlatAppearance.BorderColor=[Drawing.Color]::FromArgb(70,70,75);$b.Margin='3,3,3,3';$b.Font=$font
    return $b
}
function Set-On($b,[bool]$on){$b.BackColor=if($on){$C.Accent}else{$C.Panel};$b.ForeColor=if($on){[Drawing.Color]::Black}else{$C.Text}}

$form=New-Object Windows.Forms.Form
$form.Text=Get-GarageUiText 'The Run Koop – Garage';$form.Size='980,860';$form.MinimumSize='860,640';$form.BackColor=$C.Bg;$form.ForeColor=$C.Text;$form.Font=$font;$form.StartPosition='CenterScreen'

# Kopfzeile: wer bin ich, wo ist der Server (alles automatisch)
$top=New-Object Windows.Forms.TableLayoutPanel;$top.Dock='Top';$top.Height=58;$top.Padding='12,6,12,6';$top.BackColor=$C.Panel;$top.ColumnCount=2;$top.RowCount=2
$lblWho=New-Object Windows.Forms.Label;$lblWho.AutoSize=$true;$lblWho.Font=New-Object Drawing.Font('Segoe UI',11,[Drawing.FontStyle]::Bold);$lblWho.Text='Suche dein Spiel ...'
$lblStatus=New-Object Windows.Forms.Label;$lblStatus.AutoSize=$true;$lblStatus.ForeColor=$C.Muted
$top.Controls.Add($lblWho,0,0);$top.Controls.Add($lblStatus,0,1)
[void]$top.ColumnStyles.Add([Windows.Forms.ColumnStyle]::new([Windows.Forms.SizeType]::Percent,100))
[void]$top.ColumnStyles.Add([Windows.Forms.ColumnStyle]::new([Windows.Forms.SizeType]::Absolute,140))
$languageBox=[Windows.Forms.ComboBox]::new();$languageBox.DropDownStyle='DropDownList';$languageBox.Width=130
$languageBox.BackColor=$C.Panel;$languageBox.ForeColor=$C.Text;$languageBox.FlatStyle='Flat'
[void]$languageBox.Items.AddRange(@('Deutsch','English'));$languageBox.SelectedIndex=if($script:CoopLanguage -eq 'de'){0}else{1}
$top.Controls.Add($languageBox,1,0);$top.SetRowSpan($languageBox,2)

# Links: Suche + Liste
$left=New-Object Windows.Forms.Panel;$left.Dock='Left';$left.Width=270;$left.Padding='8,8,4,8'
$left.BackColor=$C.Bg;$left.ForeColor=$C.Text
$txtSearch=New-Object Windows.Forms.TextBox;$txtSearch.Dock='Top';$txtSearch.PlaceholderText='Auto suchen';$txtSearch.BackColor=$C.Panel;$txtSearch.ForeColor=$C.Text;$txtSearch.BorderStyle='FixedSingle'
$lst=New-Object Windows.Forms.ListBox;$lst.Dock='Fill';$lst.BackColor=$C.Panel;$lst.ForeColor=$C.Text;$lst.BorderStyle='None';$lst.IntegralHeight=$false;$lst.ItemHeight=22
$left.Controls.Add($lst);$left.Controls.Add($txtSearch)
$favoritesBar=[Windows.Forms.FlowLayoutPanel]::new();$favoritesBar.Dock='Top';$favoritesBar.Height=38
$btnFavorite=New-Btn 'Favorit' 112
$onlyFavorites=[Windows.Forms.CheckBox]::new();$onlyFavorites.Text='Nur Favoriten';$onlyFavorites.AutoSize=$true;$onlyFavorites.Margin='3,8,3,3'
$favoritesBar.Controls.AddRange(@($btnFavorite,$onlyFavorites));$left.Controls.Add($favoritesBar)
$script:GarageProfiles=Read-CoopGarageProfiles

# Rechts: Vorschau + Auswahl
$right=New-Object Windows.Forms.FlowLayoutPanel;$right.Dock='Fill';$right.FlowDirection='TopDown';$right.WrapContents=$false;$right.Padding='12,8,8,8';$right.AutoScroll=$true
$right.BackColor=$C.Bg;$right.ForeColor=$C.Text;$top.ForeColor=$C.Text
$pic=New-Object Windows.Forms.PictureBox;$pic.Size='620,260';$pic.SizeMode='Zoom';$pic.BackColor=$C.Panel
$lblName=New-Object Windows.Forms.Label;$lblName.AutoSize=$true;$lblName.Font=New-Object Drawing.Font('Segoe UI',13,[Drawing.FontStyle]::Bold);$lblName.Margin='3,8,3,2'
$lblPreview=New-Object Windows.Forms.Label;$lblPreview.AutoSize=$true;$lblPreview.ForeColor=$C.Muted
$lblSource=New-Object Windows.Forms.Label;$lblSource.AutoSize=$true;$lblSource.MaximumSize='620,0';$lblSource.ForeColor=$C.Accent
$lblPack=New-Object Windows.Forms.Label;$lblPack.Text='Paket';$lblPack.AutoSize=$true;$lblPack.ForeColor=$C.Muted;$lblPack.Margin='3,10,3,0'
$packs=New-Object Windows.Forms.FlowLayoutPanel;$packs.AutoSize=$true;$packs.WrapContents=$true;$packs.MaximumSize='620,0'
$lblVar=New-Object Windows.Forms.Label;$lblVar.Text='Variante / Lack';$lblVar.AutoSize=$true;$lblVar.ForeColor=$C.Muted;$lblVar.Margin='3,8,3,0'
$vars=New-Object Windows.Forms.FlowLayoutPanel;$vars.AutoSize=$true;$vars.WrapContents=$true;$vars.MaximumSize='620,0'
$actions=New-Object Windows.Forms.FlowLayoutPanel;$actions.AutoSize=$true;$actions.Margin='0,14,0,0'
$btnApply=New-Btn 'Fürs nächste Rennen übernehmen' 290;$btnApply.BackColor=$C.Accent;$btnApply.ForeColor=[Drawing.Color]::Black
$btnStory=New-Btn 'Story-Auto' 110
$btnImage=New-Btn 'Vorschaubild...' 130
$btnShot=New-Btn 'Foto aus Spiel' 130
$actions.Controls.AddRange(@($btnApply,$btnStory,$btnShot,$btnImage))
$lblKey=New-Object Windows.Forms.Label;$lblKey.AutoSize=$true;$lblKey.ForeColor=$C.Muted;$lblKey.Margin='3,6,3,3'
$lblHint=New-Object Windows.Forms.Label;$lblHint.AutoSize=$true;$lblHint.MaximumSize='620,0';$lblHint.ForeColor=$C.Muted
$lblHint.Text='Du wählst nur dein eigenes Auto. Es kommt beim nächsten Etappenstart und bleibt auch nach Retry, solange dieses Fenster offen ist. Der Host muss sein Garage-Fenster ebenfalls offen haben.'
$right.Controls.AddRange(@($pic,$lblName,$lblSource,$lblPreview,$lblPack,$packs,$lblVar,$vars,$actions,$lblKey,$lblHint))
$presetBar=[Windows.Forms.FlowLayoutPanel]::new();$presetBar.AutoSize=$true;$presetBar.MaximumSize='620,0';$presetBar.WrapContents=$true
$presetName=[Windows.Forms.ComboBox]::new();$presetName.Width=205;$presetName.DropDownStyle='DropDown';$presetName.BackColor=$C.Panel;$presetName.ForeColor=$C.Text
$btnPresetSave=New-Btn 'Set speichern' 120;$btnPresetLoad=New-Btn 'Set laden' 105;$btnPresetDelete=New-Btn 'Set löschen' 110
$presetBar.Controls.AddRange(@($presetName,$btnPresetSave,$btnPresetLoad,$btnPresetDelete));$right.Controls.Add($presetBar)
function Update-GarageProfilesUi{
 $script:GarageProfiles=Read-CoopGarageProfiles
 $text=$presetName.Text;$presetName.Items.Clear();foreach($name in @($script:GarageProfiles.Presets.Keys|Sort-Object)){[void]$presetName.Items.Add([string]$name)};$presetName.Text=$text
 if($state.Car){Set-On $btnFavorite ($script:GarageProfiles.Favorites -ccontains $state.Car.Id)}
}

$form.Controls.Add($right);$form.Controls.Add($left);$form.Controls.Add($top)

$script:GarageStatusRaw='';$script:GarageWhoRaw='Suche dein Spiel ...'
function Set-Status([string]$Text,$Color){$script:GarageStatusRaw=$Text;$lblStatus.Text=Get-GarageUiText $Text;$lblStatus.ForeColor=$Color}
function Set-GarageWho([string]$Text){$script:GarageWhoRaw=$Text;$lblWho.Text=Get-GarageUiText $Text}

function Show-Preview{
    $v=$state.Variant
    if($pic.Image){$old=$pic.Image;$pic.Image=$null;$old.Dispose()}
    $path=if($v){Get-GaragePreviewPath $v.DatabaseEntry $state.Car.Id}else{$null}
    if($path){
        $bytes=[IO.File]::ReadAllBytes($path);$ms=New-Object IO.MemoryStream(,$bytes)
        $pic.Image=[Drawing.Image]::FromStream($ms);$lblPreview.Text=Get-GarageUiText (Get-GaragePreviewCredit $path)
    }else{
        $car=$state.Car
        if(!$SelfTest -and $car -and !$state.Fetching.ContainsKey($car.Id) -and (Start-GaragePhotoDownload $car {if($state.Car -eq $car){Show-Preview}}.GetNewClosure())){
            $state.Fetching[$car.Id]=$true;$lblPreview.Text=Get-GarageUiText 'Lade Foto von Wikimedia Commons ...'
        }elseif($state.Fetching.ContainsKey($car.Id)){$lblPreview.Text=Get-GarageUiText 'Kein Foto gefunden – "Foto aus Spiel" oder eigenes Bild hineinziehen.'}
        else{$lblPreview.Text=Get-GarageUiText 'Kein Vorschaubild – "Foto aus Spiel" klicken oder ein Bild ins Fenster ziehen.'}
    }
}

function Show-Variants{
    $vars.Controls.Clear()
    foreach($v in $state.Pack.Variants){
        $b=New-Btn ([string]$v.N) 44;$b.Tag=$v
        Set-On $b ($v -eq $state.Variant)
        $b.Add_Click({param($s,$e)$state.Variant=$s.Tag;Show-Variants;Show-Preview})
        $vars.Controls.Add($b)
    }
    $lblKey.Text=if($state.Variant){Get-GarageUiText ('Kennung: {0}  (0x{1:X8})' -f $state.Variant.DatabaseEntry,[uint32]$state.Variant.VehicleKey)}else{''}
}

function Show-Packs{
    $packs.Controls.Clear()
    foreach($p in $state.Car.Packs){
        $b=New-Btn $p.Label 120;$b.Tag=$p
        Set-On $b ($p -eq $state.Pack)
        $b.Add_Click({param($s,$e)$state.Pack=$s.Tag;$state.Variant=$s.Tag.Variants[0];Show-Packs;Show-Variants;Show-Preview})
        $packs.Controls.Add($b)
    }
}

function Select-Car($car,[string]$PackId,[int]$N){
    $state.Car=$car
    $state.Pack=@($car.Packs|Where-Object Pack -eq $PackId)[0]; if(!$state.Pack){$state.Pack=$car.Packs[0]}
    $state.Variant=@($state.Pack.Variants|Where-Object N -eq $N)[0]; if(!$state.Variant){$state.Variant=$state.Pack.Variants[0]}
    $lblName.Text=$car.Name
    $lblSource.Text=Get-GarageUiText $(if($car.Category -eq 'fun'){'Spaß (experimentell, nicht offiziell fahrbar) – Liste aus: '+$car.Source}elseif($car.Tier){'Tier '+$car.Tier+' von 6 (Serienversion laut NFS-Wiki)'}else{''})
    Show-Packs;Show-Variants;Show-Preview
    if($null -ne $btnFavorite){Set-On $btnFavorite ($script:GarageProfiles.Favorites -ccontains $car.Id)}
}

function Fill-List{
    $q=$txtSearch.Text.Trim()
    $lst.BeginUpdate();$lst.Items.Clear()
    foreach($car in $catalog.Cars){if((!$q -or $car.Name -like "*$q*") -and (!$onlyFavorites.Checked -or $script:GarageProfiles.Favorites -ccontains $car.Id)){[void]$lst.Items.Add($car)}}
    $lst.DisplayMember='Label';$lst.EndUpdate()
    if($state.Car -and $lst.Items.Contains($state.Car)){$lst.SelectedItem=$state.Car}
}

function Get-OwnGame{
    if($state.GamePid){$p=Get-Process -Id $state.GamePid -ErrorAction SilentlyContinue;if($p -and $p.ProcessName -eq 'Need For Speed The Run'){return $p};return $null}
    $all=@(Get-GarageGameProcesses);if($all.Count -eq 1){$state.GamePid=$all[0].Id;return $all[0]}
    return $null
}

function Update-Identity{
    # Laeuft im Hintergrund: eigenes Spiel, eigene Spieler-Nummer, Server lokal oder beim Host.
    $g=Get-OwnGame
    if(!$g -and $state.GamePid){$form.Close();return}   # auch nach manuellem Oeffnen ans eigene Spiel binden
    if(!$g){Set-GarageWho 'Warte auf dein Spiel ...';$state.Slot=$null;return}
    if($state.HostIp -eq $null){$state.HostIp=Get-GarageClientServerIp $g.Id}
    $slot=Get-GarageClientPlayerId $g.Id
    $state.Slot=$slot
    # A local guest must use the same host relay as a guest on another PC.
    $sp=if(!$RelayOnly){@(Get-GarageServerProcesses)[0]}else{$null}
    # 29.11. (REVIEW-2026-11-29.md B3): Server binnen eines Takts neu gestartet (andere PID) -> von der alten PID loesen
    # (Relay-Listener stoppen, gehaltenes Handle schliessen), dann wie beim ersten Server an die neue binden.
    if($sp -and $state.LocalServer -and $sp.Id -ne $state.LocalServer){
        if($state.Listener){$state.Listener.Stop();$state.Listener=$null};Close-GarageServerSession;$state.LocalServer=$null
    }
    if($sp -and !$state.LocalServer){try{$state.LocalServer=$sp.Id;$state.Listener=Start-GarageRelayListener}catch{Set-Status ('Gast-Anfragen nicht moeglich: '+$_.Exception.Message) $C.Bad}}
    # 29.11. spaet (REVIEW-2026-11-29.md N4): scheiterte der Listener-Start (Port noch belegt), im naechsten Takt erneut versuchen
    elseif($sp -and $state.LocalServer -and !$state.Listener){try{$state.Listener=Start-GarageRelayListener}catch{}}
    if(!$sp -and $state.LocalServer){$state.LocalServer=$null;if($state.Listener){$state.Listener.Stop();$state.Listener=$null};Close-GarageServerSession}
    $role=if($state.LocalServer){'Host'}else{'Gast'}
    if($slot -eq $null){Set-GarageWho ('Dein Auto ({0}) – warte, bis du im Rennen bist ...' -f $role);return}
    $cur=''
    if($state.LocalServer){
        if($state.ServerShm -and ($state.ServerShm.Mode -eq 'shm' -or $state.ServerShm.Mode -eq 'pending')){$cur=Get-GarageServerShmCurrent $state.ServerShm $slot $catalog}   # 29.11. spaet (Code F)
        else{try{$srv=Get-GarageServerSession $state.LocalServer;$pl=@(Get-GarageServerPlayers $srv $catalog|Where-Object Slot -eq $slot)[0];if($pl){$cur=$pl.Current}}catch{}}
    }elseif($state.Current){$cur=$state.Current}
    $hold=if($state.Desired.ContainsKey($slot)){' · wird gehalten'}else{''}
    Set-GarageWho ('Dein Auto · Spieler {0} ({1}){2}{3}' -f $slot,$role,$(if($cur){' · aktuell '+$cur}else{''}),$hold)
}

function Set-ServerSlot([int]$Slot,[uint32]$Key){
    # 29.11. spaet (Code F): ohne Seitenweg oder nach dem Rueckfall wie bisher per WriteProcessMemory (zuerst, damit ein Fehler
    # nichts auf der Seite hinterlaesst); die Seite bekommt jeden Wunsch, damit Seite und Rueckfall dasselbe Auto halten.
    if(Test-GarageServerWpm $state.ServerShm){
        $srv=Get-GarageServerSession $state.LocalServer   # 29.11.: gehaltenes Handle (Garage-ServerWrite.ps1) statt jedes Mal neu
        $pl=@(Get-GarageServerPlayers $srv $catalog|Where-Object Slot -eq $Slot)[0]
        if(!$pl){throw ('Spieler {0} ist gerade nicht im Rennen.' -f $Slot)}
        if($pl.Key -ne $Key){[void](Set-GarageServerPlayerCar $srv $pl $Key $catalog)}
    }
    if($state.ServerShm -and $state.ServerShm.Page){Set-GarageServerWish $state.ServerShm.Page $Slot $Key $catalog}
    $state.Desired[$Slot]=$Key
}

function Apply-Key([uint32]$Key,[string]$Label){
    try{
        Update-Identity
        if($state.Slot -eq $null){throw 'Dein Spieler ist noch nicht im Rennen.'}
        if($Key -eq 0){
            if($state.LocalServer){$state.Desired.Remove($state.Slot);if($state.ServerShm){Clear-GarageServerWish $state.ServerShm.Page ([int]$state.Slot)};Set-Status 'Auto wird nicht mehr gehalten – die Story wählt wieder selbst.' $C.Ok}
            else{Set-Status 'Story-Auto: nur der Host kann das Halten beenden (oder einfach ein anderes Auto wählen).' $C.Muted}
            return
        }
        if($state.LocalServer){Set-ServerSlot $state.Slot $Key}
        elseif($state.HostIp){Send-GarageRelayRequest $state.HostIp $state.Slot $Key;$state.Desired[$state.Slot]=$Key;$state.Current=$state.Variant.DatabaseEntry}
        else{throw 'Host-Adresse unbekannt.'}
        Save-GarageLastSelection $state.Car.Id $state.Pack.Pack $state.Variant.N
        Set-Status ('Übernommen: '+$Label+' – kommt beim nächsten Etappenstart und wird gehalten (Fenster offen lassen).') $C.Ok
        Update-Identity
    }catch{Set-Status $_.Exception.Message $C.Bad}
}

$txtSearch.Add_TextChanged({Fill-List})
$onlyFavorites.Add_CheckedChanged({Fill-List})
$btnFavorite.Add_Click({try{if($state.Car){Set-CoopGarageFavorite $state.Car.Id (!$script:GarageProfiles.Favorites.Contains($state.Car.Id));Update-GarageProfilesUi;Fill-List}}catch{Set-Status $_.Exception.Message $C.Bad}})
$btnPresetSave.Add_Click({try{if($state.Variant){Save-CoopGaragePreset $presetName.Text ([ordered]@{CarId=$state.Car.Id;Pack=$state.Pack.Pack;N=$state.Variant.N}) $catalog;Update-GarageProfilesUi;Set-Status 'Fahrzeugset gespeichert.' $C.Ok}}catch{Set-Status $_.Exception.Message $C.Bad}})
$btnPresetLoad.Add_Click({try{$script:GarageProfiles=Read-CoopGarageProfiles;if(!$script:GarageProfiles.Presets.Contains($presetName.Text)){throw 'Fahrzeugset nicht gefunden.'};$chosen=Resolve-CoopGarageSelection $catalog $script:GarageProfiles.Presets[$presetName.Text];Select-Car $chosen.Car $chosen.Pack.Pack $chosen.Variant.N;$lst.SelectedItem=$chosen.Car;Set-Status 'Fahrzeugset ausgewählt – mit Übernehmen bestätigen.' $C.Ok}catch{Set-Status $_.Exception.Message $C.Bad}})
$btnPresetDelete.Add_Click({try{Remove-CoopGaragePreset $presetName.Text;$presetName.Text='';Update-GarageProfilesUi;Set-Status 'Fahrzeugset gelöscht.' $C.Ok}catch{Set-Status $_.Exception.Message $C.Bad}})
$lst.Add_SelectedIndexChanged({if($lst.SelectedItem -and $lst.SelectedItem -ne $state.Car){Select-Car $lst.SelectedItem 'stock' 1}})
$btnApply.Add_Click({if($state.Variant){Apply-Key ([uint32]$state.Variant.VehicleKey) ($state.Car.Name+' · '+$state.Pack.Label+' '+$state.Variant.N)}})
$btnStory.Add_Click({Apply-Key 0 'Story-Auto'})
$btnImage.Add_Click({
    if(!$state.Variant){return}
    $dlg=New-Object Windows.Forms.OpenFileDialog;$dlg.Filter=Get-CoopText ImageFilter
    if($dlg.ShowDialog($form) -eq 'OK'){
        try{[void](Save-GaragePreview $dlg.FileName $state.Variant.DatabaseEntry);Show-Preview}catch{Set-Status $_.Exception.Message $C.Bad}
    }
})
$btnShot.Add_Click({
    if(!$state.Variant){return}
    $g=Get-OwnGame
    if(!$g){Set-Status 'Kein Spiel gefunden.' $C.Bad;return}
    try{[void](Save-GarageGameCapture $g.Id $state.Variant.DatabaseEntry);Show-Preview;Set-Status 'Vorschaubild aus dem Spiel gespeichert.' $C.Ok}catch{Set-Status $_.Exception.Message $C.Bad}
})
$form.AllowDrop=$true;$pic.AllowDrop=$true
$dragEnter={param($s,$e)if($e.Data.GetDataPresent([Windows.Forms.DataFormats]::FileDrop)){$e.Effect='Copy'}}
$dragDrop={param($s,$e)
    try{
        $file=@($e.Data.GetData([Windows.Forms.DataFormats]::FileDrop))[0]
        if($state.Car -and $file){[void](Save-GaragePreview $file $state.Car.Id);Remove-Item -LiteralPath (Join-Path (Join-Path (Get-GarageDataDirectory) 'previews') ($state.Car.Id+'.credit.txt')) -ErrorAction SilentlyContinue;Show-Preview;Set-Status 'Eigenes Vorschaubild gespeichert.' $C.Ok}
    }catch{Set-Status $_.Exception.Message $C.Bad}}
$form.Add_DragEnter($dragEnter);$form.Add_DragDrop($dragDrop);$pic.Add_DragEnter($dragEnter);$pic.Add_DragDrop($dragDrop)
$form.Add_FormClosed({if($state.Listener){$state.Listener.Stop()};if(!$RelayOnly){Close-GarageServerSession};if($state.ServerShm){Close-GarageServerShmState $state.ServerShm};if($pic.Image){$pic.Image.Dispose()}})


function Update-GarageLanguage {
    $form.Text=Get-GarageUiText 'The Run Koop – Garage'
    $txtSearch.PlaceholderText=Get-GarageUiText 'Auto suchen'
    $lblPack.Text=Get-GarageUiText 'Paket';$lblVar.Text=Get-GarageUiText 'Variante / Lack'
    $btnApply.Text=Get-GarageUiText 'Fürs nächste Rennen übernehmen';$btnStory.Text=Get-GarageUiText 'Story-Auto'
    $btnImage.Text=Get-GarageUiText 'Vorschaubild...';$btnShot.Text=Get-GarageUiText 'Foto aus Spiel'
    $btnFavorite.Text=Get-GarageUiText 'Favorit';$onlyFavorites.Text=Get-GarageUiText 'Nur Favoriten'
    $btnPresetSave.Text=Get-GarageUiText 'Set speichern';$btnPresetLoad.Text=Get-GarageUiText 'Set laden';$btnPresetDelete.Text=Get-GarageUiText 'Set löschen'
    $lblHint.Text=Get-GarageUiText 'Du wählst nur dein eigenes Auto. Es kommt beim nächsten Etappenstart und bleibt auch nach Retry, solange dieses Fenster offen ist. Der Host muss sein Garage-Fenster ebenfalls offen haben.'
    $lblWho.Text=Get-GarageUiText $script:GarageWhoRaw
    $lblStatus.Text=Get-GarageUiText $script:GarageStatusRaw
    foreach($car in $catalog.Cars){$car.Label=Get-GarageUiText $(if($car.Category -eq 'fun'){'★ Spaß · '+$car.Name}elseif($car.Tier){'Tier '+$car.Tier+' · '+$car.Name}else{$car.Name})}
    Fill-List
    if($state.Car){Select-Car $state.Car $state.Pack.Pack $state.Variant.N}
}
$languageBox.Add_SelectedIndexChanged({
    $script:CoopLanguage=if($languageBox.SelectedIndex -eq 0){'de'}else{'en'}
    Update-GarageLanguage
    try{Save-CoopLanguage $script:CoopLanguage}catch{Set-Status $_.Exception.Message $C.Bad}
})
Update-GarageLanguage
Update-GarageProfilesUi
Fill-List
$last=Read-GarageLastSelection
$startCar=if($last){@($catalog.Cars|Where-Object Id -eq $last.CarId)[0]}else{$null}
if(!$startCar){$startCar=$catalog.Cars[0]}
Select-Car $startCar ($(if($last){[string]$last.Pack}else{'stock'})) ($(if($last){[int]$last.N}else{1}))
$lst.SelectedItem=$startCar

if($SelfTest){
    $total=($catalog.Cars|ForEach-Object{$_.Packs}|ForEach-Object{$_.Variants}).Count
    if(!$JsonSelfTest){"SELFTEST ok cars=$($catalog.Cars.Count) variants=$total packs=$($packs.Controls.Count) variantButtons=$($vars.Controls.Count) selected=$($state.Variant.DatabaseEntry)"}
    if($JsonSelfTest){
        $states=[ordered]@{};$originalLanguage=$script:CoopLanguage
        foreach($code in 'de','en'){
            $script:CoopLanguage=$code;Update-GarageLanguage
            $states[$code]=[ordered]@{Title=$form.Text;Apply=$btnApply.Text;Story=$btnStory.Text;Search=$txtSearch.PlaceholderText;Hint=$lblHint.Text;Pack=$packs.Controls[0].Text;Selected=$state.Variant.DatabaseEntry}
        }
        $script:CoopLanguage=$originalLanguage;Update-GarageLanguage
        [ordered]@{Language=$script:CoopLanguage;Cars=$catalog.Cars.Count;Variants=$total;Languages=$states;StartsGame=$false;TouchesGame=$false}|ConvertTo-Json -Depth 5
    }
    if($Screenshot){
        $bmp=[Drawing.Bitmap]::new($form.Width,$form.Height)
        $form.PerformLayout();$border=[int](($form.Width-$form.ClientSize.Width)/2);$titleHeight=$form.Height-$form.ClientSize.Height-$border
        $roots=@($form.Controls)
        $rootBounds=@{};foreach($root in $roots){$rootBounds[$root.GetHashCode()]=$root.Bounds}
        $form.SuspendLayout()
        try{
            $form.DrawToBitmap($bmp,[Drawing.Rectangle]::new(0,0,$form.Width,$form.Height))
            $graphics=[Drawing.Graphics]::FromImage($bmp)
            try{
                foreach($root in @($left,$right,$top)){
                    $bounds=$rootBounds[$root.GetHashCode()];$form.Controls.Remove($root);$root.Bounds=$bounds
                    $part=[Drawing.Bitmap]::new($bounds.Width,$bounds.Height)
                    try{$root.DrawToBitmap($part,[Drawing.Rectangle]::new(0,0,$bounds.Width,$bounds.Height));$graphics.DrawImageUnscaled($part,$bounds.Left+$border,$bounds.Top+$titleHeight)}finally{$part.Dispose()}
                }
                $fieldBrush=[Drawing.SolidBrush]::new($languageBox.BackColor);$textBrush=[Drawing.SolidBrush]::new($languageBox.ForeColor)
                try{
                    $x=$top.Left+$languageBox.Left+$border;$y=$top.Top+$languageBox.Top+$titleHeight
                    $graphics.FillRectangle($fieldBrush,$x+2,$y+2,$languageBox.Width-21,$languageBox.Height-4)
                    $graphics.DrawString($languageBox.Text,$languageBox.Font,$textBrush,$x+4,$y+3)
                }finally{$fieldBrush.Dispose();$textBrush.Dispose()}
            }finally{$graphics.Dispose()}
            $bmp.Save([IO.Path]::GetFullPath($Screenshot),[Drawing.Imaging.ImageFormat]::Png)
        }finally{foreach($root in $roots){$form.Controls.Add($root)};$form.ResumeLayout();$bmp.Dispose()}
    }
    $form.Dispose();exit 0
}
# 29.11. spaet (Code F): Seite anlegen/oeffnen, solange das Fenster offen ist (Wuensche aus der Lobby bleiben bis zum ersten Spawn)
if(!$RelayOnly -and $ServerGarageShm){$state.ServerShm=New-GarageServerShmState $ServerGarageShm $SessionDirectory}
$timer=New-Object Windows.Forms.Timer;$timer.Interval=1000
$timer.Add_Tick({
    try{
        $script:tick=1+[int]$script:tick
        if($script:tick % 3 -eq 1){Update-Identity}
        if($state.ServerShm){Step-GarageServerShm $state.ServerShm ([int]$state.LocalServer) $state.Slot}   # 29.11. spaet (Code F): shm/Rueckfall
        if($state.LocalServer){
            if($state.Listener){
                $own=if($state.Slot -ne $null){[int]$state.Slot}else{-1}
                [void](Receive-GarageRelayRequests $state.Listener $own {
                    param($slot,$key)
                    try{Set-ServerSlot $slot $key;Set-Status ('Gast (Spieler '+$slot+') hat ein Auto gewählt.') $C.Ok;'OK'}catch{$_.Exception.Message}
                })
            }
            if($state.Desired.Count -and (Test-GarageServerWpm $state.ServerShm)){   # 29.11. spaet: mit der Seite haelt der Server selbst
                $fix=Sync-GarageServerDesired (Get-GarageServerSession $state.LocalServer) $state.Desired $catalog
                if($fix.Count){Set-Status ('Auto für Spieler '+($fix -join ', ')+' erneut gesetzt (Retry/Checkpoint).') $C.Ok}
            }
        }
    }catch{Set-Status $_.Exception.Message $C.Bad}
})
$form.Add_Shown({Update-Identity;$timer.Start()})
$form.Add_FormClosing({$timer.Stop()})
[void]$form.ShowDialog()
