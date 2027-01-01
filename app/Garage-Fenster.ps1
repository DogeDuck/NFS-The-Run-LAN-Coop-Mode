#requires -Version 7.0
# Koop-Garage: Auto, Style-Pack und Variante fuer das EIGENE laufende Spiel waehlen.
# Wirkung beim naechsten Fahrzeug-Spawn (naechstes Rennen / Retry). -SelfTest baut nur das Fenster.
param([switch]$SelfTest,[string]$Screenshot,[int]$GamePid=0,[switch]$RelayOnly,[ValidateSet('auto','de','en','ru','es','pt')][string]$Language='auto',[switch]$JsonSelfTest,
      [string]$ServerGarageShm=[string]$env:THERUN_COOP_SERVER_GARAGE_SHM,[string]$SessionDirectory=[string]$env:THERUN_COOP_SESSION_DIRECTORY)
# 29.11.2026 spaet (Code F, GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md): mit F an gibt Start-Coop.ps1 dem Host-Fenster den Seitennamen
# (THERUN_COOP_SERVER_GARAGE_SHM) und den Sitzungsordner (launcher.log). Der Host schreibt die Wuensche dann in die Seite statt per
# Both windows receive the session directory. The server page remains host-only.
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
. (Join-Path $PSScriptRoot 'Coop-Lobby.ps1')
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
# 03.12.2026 (G1, ROADMAP-LAUNCHER-GARAGE-2026-12-03.md): gemeinsame Optik mit dem Launcher (Titelleiste, Auswahlfelder, Bild).
. (Join-Path $PSScriptRoot 'Coop-UiTheme.ps1')

$catalog=Get-GarageCatalog
# 03.12.2026 (G1): die Liste zeigt nur den Namen; Tier und Spass stehen in eigenen Gruppenzeilen (Fill-List).
foreach($car in $catalog.Cars){$car|Add-Member -NotePropertyName Label -NotePropertyValue ([string]$car.Name) -Force}
$state=[ordered]@{Car=$null;Pack=$null;Variant=$null;GamePid=$GamePid;Slot=$null;HostIp=$null;LocalServer=$null;Listener=$null;Desired=@{};Owners=@{};Bindings=@{};Parked=@{};ServerTicks=0;Current='';Fetching=@{};ServerShm=$null}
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
$script:GarageDarkTitle=Set-CoopDarkTitleBar $form
$tips=[Windows.Forms.ToolTip]::new()

# Kopfzeile: wer bin ich, wo ist der Server (alles automatisch)
$top=New-Object Windows.Forms.TableLayoutPanel;$top.Dock='Top';$top.Height=112;$top.Padding='12,6,12,6';$top.BackColor=$C.Panel;$top.ColumnCount=2;$top.RowCount=3
$lblWho=New-Object Windows.Forms.Label;$lblWho.AutoSize=$true;$lblWho.Font=New-Object Drawing.Font('Segoe UI',11,[Drawing.FontStyle]::Bold);$lblWho.Text='Suche dein Spiel ...'
$lblStatus=New-Object Windows.Forms.Label;$lblStatus.AutoSize=$true;$lblStatus.ForeColor=$C.Muted
$top.Controls.Add($lblWho,0,0);$top.Controls.Add($lblStatus,0,1)
[void]$top.ColumnStyles.Add([Windows.Forms.ColumnStyle]::new([Windows.Forms.SizeType]::Percent,100))
[void]$top.ColumnStyles.Add([Windows.Forms.ColumnStyle]::new([Windows.Forms.SizeType]::Absolute,200))
$languageBox=[Windows.Forms.ComboBox]::new();$languageBox.DropDownStyle='DropDownList';$languageBox.Width=190
$languageBox.BackColor=$C.Panel;$languageBox.ForeColor=$C.Text;$languageBox.FlatStyle='Flat'
[void]$languageBox.Items.AddRange((Get-CoopUiLanguageNames))
$languageBox.SelectedIndex=Get-CoopUiLanguageIndex $script:CoopLanguage
Enable-CoopDarkComboBox $languageBox $C.Panel $C.Text
$top.Controls.Add($languageBox,1,0);$top.SetRowSpan($languageBox,2)
foreach($height in 28,24,48){
    [void]$top.RowStyles.Add([Windows.Forms.RowStyle]::new([Windows.Forms.SizeType]::Absolute,$height))
}
$lblComparison=[Windows.Forms.Label]::new()
$lblComparison.Dock='Fill';$lblComparison.AutoEllipsis=$true;$lblComparison.UseMnemonic=$false
$lblComparison.ForeColor=$C.Muted;$lblComparison.TextAlign='MiddleLeft'
$top.Controls.Add($lblComparison,0,2)
$btnRevisit=New-Btn '' 190
$btnRevisit.Visible=$false
$btnRevisit.Add_Click({Select-GarageChoiceAgain})
$top.Controls.Add($btnRevisit,1,2)

# Links: Suche + Liste
$left=New-Object Windows.Forms.Panel;$left.Dock='Left';$left.Width=270;$left.Padding='8,8,4,8'
$left.BackColor=$C.Bg;$left.ForeColor=$C.Text
$txtSearch=New-Object Windows.Forms.TextBox;$txtSearch.Dock='Top';$txtSearch.PlaceholderText='Auto suchen';$txtSearch.BackColor=$C.Panel;$txtSearch.ForeColor=$C.Text;$txtSearch.BorderStyle='FixedSingle'
$lst=New-Object Windows.Forms.ListBox;$lst.Dock='Fill';$lst.BackColor=$C.Panel;$lst.ForeColor=$C.Text;$lst.BorderStyle='None';$lst.IntegralHeight=$false
$filterBar=[Windows.Forms.Panel]::new()
$filterBar.Dock='Top'
$filterBar.Height=39
$filterBar.Padding='0,3,0,4'
$btnClearFilters=New-Btn 'Filter löschen' 120
$btnClearFilters.Dock='Right'
$lblMatches=[Windows.Forms.Label]::new()
$lblMatches.Dock='Fill'
$lblMatches.TextAlign='MiddleLeft'
$lblMatches.ForeColor=$C.Muted
$lblMatches.AutoEllipsis=$true
$filterBar.Controls.AddRange(@($lblMatches,$btnClearFilters))
$left.Controls.Add($lst)
$left.Controls.Add($filterBar)
$left.Controls.Add($txtSearch)
# 03.12.2026 (G1): Autoliste selbst gezeichnet. Gruppenzeilen (Tier 1-6, weitere Autos, Spass) nur fuer Gruppen mit Treffern,
# Stern fuer Favoriten, Akzent fuer die Auswahl. Gruppenzeilen sind nie die Auswahl: ein Klick laesst das Auto stehen,
# Pfeil-, Bild-, Pos1- und Ende-Tasten springen ueber sie hinweg.
$lst.DrawMode='OwnerDrawVariable'
$script:GarageRowHeight=[int][Math]::Ceiling($font.GetHeight())+5
$script:GarageHeaderHeight=$script:GarageRowHeight+8
$script:GarageHeaderFont=New-Object Drawing.Font('Segoe UI',8.5,[Drawing.FontStyle]::Bold)
$script:GarageGroups=[ordered]@{}
function New-GarageHeader([string]$Key,[string]$Raw){$script:GarageGroups[$Key]=[pscustomobject]@{GarageHeader=$true;Key=$Key;Raw=$Raw;Label=(Get-GarageUiText $Raw)}}
foreach($tier in @($catalog.Cars|Where-Object{$_.Category -ne 'fun' -and $_.Tier}|ForEach-Object{[int]$_.Tier}|Sort-Object -Unique)){New-GarageHeader ('tier'+$tier) ('Tier '+$tier)}
New-GarageHeader 'other' 'Weitere Autos';if($catalog.ItalianCars.Count){New-GarageHeader 'it120' 'Italian Pack · gesperrt'};New-GarageHeader 'fun' 'Spaß (experimentell)'
function Get-GarageCarGroup($car){if($car.Category -eq 'it120'){return 'it120'};if($car.Category -eq 'fun'){return 'fun'};if($car.Tier){return 'tier'+[int]$car.Tier};return 'other'}
function Test-GarageHeader($item){return [bool]($null -ne $item -and $item.PSObject.Properties['GarageHeader'])}
function Find-GarageCarIndex([int]$From,[int]$Step){
    for($i=$From;$i -ge 0 -and $i -lt $lst.Items.Count;$i+=$Step){if(!(Test-GarageHeader $lst.Items[$i]) -and !$lst.Items[$i].ItalianLocked){return $i}}
    return -1
}
function Move-GarageListSelection([string]$Key){
    $count=$lst.Items.Count;if(!$count){return}
    $cur=$lst.SelectedIndex;$page=[Math]::Max(1,[int][Math]::Floor($lst.ClientSize.Height/$script:GarageRowHeight)-1)
    switch($Key){
        'Down'{$target=Find-GarageCarIndex ($cur+1) 1}
        'Up'{$target=if($cur -lt 0){Find-GarageCarIndex 0 1}else{Find-GarageCarIndex ($cur-1) -1}}
        'PageDown'{$from=[Math]::Min($count-1,$cur+$page);$target=Find-GarageCarIndex $from 1;if($target -lt 0){$target=Find-GarageCarIndex $from -1}}
        'PageUp'{$from=[Math]::Max(0,$cur-$page);$target=Find-GarageCarIndex $from -1;if($target -lt 0){$target=Find-GarageCarIndex $from 1}}
        'Home'{$target=Find-GarageCarIndex 0 1}
        'End'{$target=Find-GarageCarIndex ($count-1) -1}
        default{return}
    }
    if($target -lt 0){if($Key -eq 'Up'){$lst.TopIndex=0};return}
    if($target -ne $cur){$lst.SelectedIndex=$target}
    # Erstes Auto einer Gruppe: die Gruppenzeile darueber mit ins Bild holen.
    if($target -gt 0 -and (Test-GarageHeader $lst.Items[$target-1]) -and $lst.TopIndex -ge $target){$lst.TopIndex=$target-1}
}
function Test-GarageListShape{
    # Jede Gruppenzeile steht direkt vor mindestens einem Auto (keine leeren Gruppen, keine Gruppenzeile am Ende).
    for($i=0;$i -lt $lst.Items.Count;$i++){if((Test-GarageHeader $lst.Items[$i]) -and ($i+1 -ge $lst.Items.Count -or (Test-GarageHeader $lst.Items[$i+1]))){return $false}}
    return $true
}
$lst.Add_MeasureItem({param($s,$e)$e.ItemHeight=if(Test-GarageHeader $s.Items[$e.Index]){$script:GarageHeaderHeight}else{$script:GarageRowHeight}})
$lst.Add_DrawItem({param($s,$e)
    if($e.Index -lt 0 -or $e.Index -ge $s.Items.Count){return}
    $item=$s.Items[$e.Index];$g=$e.Graphics;$box=$e.Bounds
    $flags=[Windows.Forms.TextFormatFlags]'Left,VerticalCenter,EndEllipsis,NoPrefix,SingleLine'
    $fill=[Drawing.SolidBrush]::new($C.Panel)
    try{
        if(Test-GarageHeader $item){
            $g.FillRectangle($fill,$box)
            $text=[string]$item.Label;$area=[Drawing.Rectangle]::new($box.X+8,$box.Y+7,$box.Width-14,$box.Height-7)
            [Windows.Forms.TextRenderer]::DrawText($g,$text,$script:GarageHeaderFont,$area,$C.Accent,$flags)
            $width=[Windows.Forms.TextRenderer]::MeasureText($g,$text,$script:GarageHeaderFont,$area.Size,$flags).Width
            $lineY=$area.Y+[int]($area.Height/2);$lineX=$area.X+$width+4
            if($lineX -lt $box.Right-10){$pen=[Drawing.Pen]::new([Drawing.Color]::FromArgb(70,70,75));try{$g.DrawLine($pen,$lineX,$lineY,$box.Right-10,$lineY)}finally{$pen.Dispose()}}
            return
        }
        $selected=($e.State -band [Windows.Forms.DrawItemState]::Selected) -ne 0
        if($selected){$fill.Color=$script:CoopUiColors.Select}
        $g.FillRectangle($fill,$box)
        if($selected){$fill.Color=$C.Accent;$g.FillRectangle($fill,$box.X,$box.Y,4,$box.Height)}
        $favorite=!$item.ItalianLocked -and $script:GarageProfiles.Favorites -ccontains $item.Id
        $reserve=if($favorite){24}else{6}
        $color=if($item.ItalianLocked){$C.Muted}elseif($selected){[Drawing.Color]::White}else{$C.Text}
        [Windows.Forms.TextRenderer]::DrawText($g,[string]$item.Label,$e.Font,[Drawing.Rectangle]::new($box.X+14,$box.Y,$box.Width-14-$reserve,$box.Height),$color,$flags)
        if($favorite){[Windows.Forms.TextRenderer]::DrawText($g,[string][char]0x2605,$e.Font,[Drawing.Rectangle]::new($box.Right-24,$box.Y,20,$box.Height),$C.Accent,[Windows.Forms.TextFormatFlags]'HorizontalCenter,VerticalCenter,NoPrefix,SingleLine')}
    }finally{$fill.Dispose()}
})
$lst.Add_Resize({$lst.Invalidate()})
$lst.Add_KeyDown({param($s,$e)
    if($e.Modifiers -ne [Windows.Forms.Keys]::None){return}
    $move=switch([int]$e.KeyCode){40{'Down'}38{'Up'}34{'PageDown'}33{'PageUp'}36{'Home'}35{'End'}default{$null}}
    if($move){Move-GarageListSelection $move;$e.Handled=$true}
})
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
# 03.12.2026 (Entwurf Launcher/Garage): Tier-Chip neben dem Namen; Spass-Autos bekommen einen eigenen Chip.
$nameRow=[Windows.Forms.FlowLayoutPanel]::new();$nameRow.AutoSize=$true;$nameRow.WrapContents=$false;$nameRow.Margin='0,0,0,0';$nameRow.Controls.Add($lblName)
$tierChip=New-CoopChip $nameRow;$tierChip.Margin='8,12,3,2';$tierChip.Visible=$false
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
$actions.Controls.AddRange(@($btnApply,$btnStory,$btnImage))
$lblKey=New-Object Windows.Forms.Label;$lblKey.AutoSize=$true;$lblKey.ForeColor=$C.Muted;$lblKey.Margin='3,6,3,3'
$lblHint=New-Object Windows.Forms.Label;$lblHint.AutoSize=$true;$lblHint.MaximumSize='620,0';$lblHint.ForeColor=$C.Muted
$lblHint.Text='Du wählst nur dein eigenes Auto. Es kommt beim nächsten Etappenstart und bleibt auch nach Retry, solange dieses Fenster offen ist. Der Host muss sein Garage-Fenster ebenfalls offen haben.'
$right.Controls.AddRange(@($pic,$nameRow,$lblSource,$lblPreview,$lblPack,$packs,$lblVar,$vars,$actions,$lblKey,$lblHint))
# 03.12.2026 (G1): Fahrzeugsets als eigene Zeile mit Ueberschrift, Namensfeld und Symbolknoepfen (Segoe MDL2 Assets, auf
# Windows 10 und 11 vorhanden). Fehlt die Schrift, bleiben es Textknoepfe. Der volle Text steht im Tooltip.
$lblPresets=New-Object Windows.Forms.Label;$lblPresets.Text='Fahrzeugsets';$lblPresets.AutoSize=$true;$lblPresets.ForeColor=$C.Muted;$lblPresets.Margin='3,12,3,0'
$presetBar=[Windows.Forms.FlowLayoutPanel]::new();$presetBar.AutoSize=$true;$presetBar.MaximumSize='620,0';$presetBar.WrapContents=$false
$presetName=[Windows.Forms.ComboBox]::new();$presetName.Width=290;$presetName.DropDownStyle='DropDown';$presetName.Margin='3,4,6,3'
Enable-CoopDarkComboBox $presetName $C.Panel $C.Text
$script:GarageIconFont=$null
$installedFonts=[Drawing.Text.InstalledFontCollection]::new()
try{if(@($installedFonts.Families|Where-Object Name -eq 'Segoe MDL2 Assets').Count){$script:GarageIconFont=New-Object Drawing.Font('Segoe MDL2 Assets',11)}}finally{$installedFonts.Dispose()}
function New-GarageIconBtn([string]$Text,[int]$Glyph,[int]$TextWidth){
    $b=New-Btn $Text $TextWidth;$b.Tag=@{GarageText=$Text};$b.AccessibleName=$b.Text
    if($script:GarageIconFont){$b.Text=[string][char]$Glyph;$b.Font=$script:GarageIconFont;$b.Width=42}
    $tips.SetToolTip($b,(Get-GarageUiText $Text))
    return $b
}
$btnPresetSave=New-GarageIconBtn 'Set speichern' 0xE74E 120;$btnPresetLoad=New-GarageIconBtn 'Set laden' 0xE8E5 105;$btnPresetDelete=New-GarageIconBtn 'Set löschen' 0xE74D 110
if(!$script:GarageIconFont){$presetName.Width=205}   # Textknoepfe brauchen die alte Breite, damit die Zeile nicht abschneidet
$presetBar.Controls.AddRange(@($presetName,$btnPresetSave,$btnPresetLoad,$btnPresetDelete));$right.Controls.AddRange(@($lblPresets,$presetBar))
$lblHidden=[Windows.Forms.Label]::new()
$lblHidden.AutoSize=$true
$lblHidden.MaximumSize='620,0'
$lblHidden.ForeColor=$C.Accent
$lblHidden.Visible=$false
$right.Controls.Add($lblHidden)
$right.Controls.SetChildIndex($lblHidden,2)
$lblSetInfo=[Windows.Forms.Label]::new()
$lblSetInfo.AutoSize=$true
$lblSetInfo.MaximumSize='620,0'
$lblSetInfo.ForeColor=$C.Muted
$lblSetInfo.UseMnemonic=$false
$right.Controls.Add($lblSetInfo)
$presetName.DropDownWidth=450


function Update-GarageItalianAccess([bool]$Ready){
    if(!$catalog.ItalianCars.Count -or $catalog.ItalianReady -eq $Ready){return}
    Set-GarageItalianAccess $catalog $Ready
    $group=$script:GarageGroups.it120
    $group.Raw=if($Ready){'Italian Pack · 1.2.0'}else{'Italian Pack · gesperrt'}
    $group.Label=Get-GarageUiText $group.Raw
    if($state.Car.ItalianLocked){
        Select-Car $catalog.Cars[0] 'stock' 1
    }elseif($Ready -and $script:GarageItalianLast){
        # A remembered choice is a preview, never a request. Don't replace a
        # manual selection or resurrect a previous wish after a reconnect.
        $remember=$script:GarageItalianLast
        $script:GarageItalianLast=$null
        if($state.Car -eq $catalog.Cars[0] -and !$txtSearch.Text -and !$onlyFavorites.Checked){
            Select-Car $remember 'stock' 1
        }
    }
    Fill-List
    $lst.Invalidate()
}

function Test-GarageVisibleCar {
    return [bool]($state.Variant -and $state.Car -and !$state.Car.ItalianLocked -and $lst.SelectedItem -and
                  !(Test-GarageHeader $lst.SelectedItem) -and $lst.SelectedItem.Id -ceq $state.Car.Id)
}
function Format-GaragePresetCar($Chosen){
    $paint=Get-GaragePaintName $Chosen.Variant
    $label=('{0} · {1} · {2} {3}' -f $Chosen.Car.Name,(Get-GarageUiText $Chosen.Pack.Label),
            (Get-GarageUiText 'Lack'),$Chosen.Variant.N)
    if($paint){$label+=' '+$paint}
    return $label
}
function Update-GaragePresetInfo {
    $btnPresetLoad.Enabled=$false
    $btnPresetDelete.Enabled=$false
    $btnPresetSave.Enabled=$false
    $lblSetInfo.ForeColor=$C.Muted
    if(!$presetName.Text.Trim()){
        $lblSetInfo.Text=Get-GarageUiText 'Gib einen neuen Namen ein oder wähle ein gespeichertes Set.'
        return
    }
    try{
        $entry=Find-CoopGaragePreset $script:GarageProfiles $presetName.Text
        if(!$entry.Exists -and $script:GarageProfiles.Presets.psbase.Count -ge 32){
            throw 'Du kannst bis zu 32 Sets speichern.'
        }
        $btnPresetSave.Enabled=Test-GarageVisibleCar
        if(!$entry.Exists){$lblSetInfo.Text=Get-GarageUiText 'Neues Set';return}
        $btnPresetDelete.Enabled=$true
        $chosen=Resolve-CoopGarageSelection $catalog $entry.Value
        $lblSetInfo.Text=(Get-GarageUiText 'Gespeichert')+' · '+(Format-GaragePresetCar $chosen)
        $btnPresetLoad.Enabled=$true
    }catch{
        $lblSetInfo.Text=Get-GarageUiText $_.Exception.Message
        $lblSetInfo.ForeColor=$C.Bad
    }
}
function Update-GarageSelectionUi {
    $visible=Test-GarageVisibleCar
    $lblHidden.Visible=[bool]($state.Car -and !$visible)
    foreach($control in @($btnApply,$btnFavorite,$packs,$vars,$btnImage)){$control.Enabled=$visible}
    $favorite=[bool]($state.Car -and $script:GarageProfiles.Favorites -ccontains $state.Car.Id)
    Set-On $btnFavorite $favorite
    $btnFavorite.Text=$(if($favorite){'★ '}else{'☆ '})+(Get-GarageUiText 'Favorit')
    $btnFavorite.AccessibleName=Get-GarageUiText $(if($favorite){'Aus Favoriten entfernen'}else{'Als Favorit markieren'})
    $tips.SetToolTip($btnFavorite,$btnFavorite.AccessibleName)
    Update-GaragePresetInfo
}
function Update-GarageProfilesUi {
    $script:GarageProfiles=Read-CoopGarageProfiles
    $text=$presetName.Text
    $presetName.Items.Clear()
    foreach($name in @($script:GarageProfiles.Presets.psbase.Keys|Sort-Object)){
        [void]$presetName.Items.Add([string]$name)
    }
    $presetName.Text=$text
    Update-GarageSelectionUi
}
function Confirm-GaragePresetAction([string]$Prompt){
    $answer=[Windows.Forms.MessageBox]::Show($form,$Prompt,(Get-GarageUiText 'Fahrzeugsets'),
        [Windows.Forms.MessageBoxButtons]::YesNo,[Windows.Forms.MessageBoxIcon]::Question,
        [Windows.Forms.MessageBoxDefaultButton]::Button2)
    return $answer -eq [Windows.Forms.DialogResult]::Yes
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
        }elseif($state.Fetching.ContainsKey($car.Id)){$lblPreview.Text=Get-GarageUiText 'Kein Foto gefunden – eigenes Bild hineinziehen oder "Vorschaubild..." wählen.'}
        else{$lblPreview.Text=Get-GarageUiText 'Kein Vorschaubild – ein Bild ins Fenster ziehen oder "Vorschaubild..." wählen.'}
    }
}

# 05.12.2026 (G2, GARAGE-LACKFARBEN-2026-12-05.md): Lackvarianten als Farbfelder. PaintRgb (sRGB 'RRGGBB') und der grobe
# Farbname PaintDe/PaintEn kommen aus Garage-Cars.json (build_paint_colours.py: paintColor der Lackierung im Spiel).
# Ohne gueltigen Wert bleibt die Zahl. Nummer, Name und Wert stehen im Tooltip; die Auswahl zeigt Akzentrahmen und Haken.
function Get-GaragePaintColor($v){
    $rgb=[string]$v.PaintRgb
    if($rgb -notmatch '^[0-9A-Fa-f]{6}$'){return $null}
    return [Drawing.Color]::FromArgb([Convert]::ToInt32($rgb.Substring(0,2),16),[Convert]::ToInt32($rgb.Substring(2,2),16),[Convert]::ToInt32($rgb.Substring(4,2),16))
}
function Get-GaragePaintName($v){
    if(!(Get-GaragePaintColor $v)){return ''}
    $name=if($script:CoopLanguage -eq 'de'){[string]$v.PaintDe}else{Get-GarageTranslation ([string]$v.PaintEn) $script:CoopLanguage}
    if($name){return $name};return '#'+([string]$v.PaintRgb).ToUpperInvariant()
}
function Get-GaragePaintTip($v){
    if(!(Get-GaragePaintColor $v)){return Get-GarageUiText ('Lack {0}: Farbe unbekannt' -f $v.N)}
    return Get-GarageUiText ('Lack {0}: {1} (#{2})' -f $v.N,(Get-GaragePaintName $v),([string]$v.PaintRgb).ToUpperInvariant())
}
function Set-GarageSwatchBorder($b,[bool]$Hover=$false){
    $selected=$b.Tag -eq $state.Variant
    $b.FlatAppearance.BorderSize=if($selected){3}else{1}
    $b.FlatAppearance.BorderColor=if($selected){$C.Accent}elseif($Hover){$C.Text}else{[Drawing.Color]::FromArgb(70,70,75)}
}
function Show-Variants{
    $vars.Controls.Clear()
    foreach($v in $state.Pack.Variants){
        $color=Get-GaragePaintColor $v
        if($color){
            $b=New-Btn '' 44;$b.Tag=$v;$b.Cursor=[Windows.Forms.Cursors]::Hand
            $b.BackColor=$color;$b.FlatAppearance.MouseOverBackColor=$color;$b.FlatAppearance.MouseDownBackColor=$color
            $b.ForeColor=if(0.299*$color.R+0.587*$color.G+0.114*$color.B -gt 140){[Drawing.Color]::Black}else{[Drawing.Color]::White}
            if($v -eq $state.Variant){$b.Text=[string][char]0x2713}
            $b.Add_MouseEnter({param($s,$e)Set-GarageSwatchBorder $s $true});$b.Add_MouseLeave({param($s,$e)Set-GarageSwatchBorder $s $false})
            Set-GarageSwatchBorder $b
        }else{
            $b=New-Btn ([string]$v.N) 44;$b.Tag=$v
            Set-On $b ($v -eq $state.Variant)
        }
        $tip=Get-GaragePaintTip $v;$tips.SetToolTip($b,$tip);$b.AccessibleName=$tip
        $b.Add_Click({param($s,$e)$state.Variant=$s.Tag;Show-Variants;Show-Preview})
        $vars.Controls.Add($b)
    }
    $caption=Get-GarageUiText 'Variante / Lack'
    if($state.Variant){$name=Get-GaragePaintName $state.Variant;$caption+=' · '+$state.Variant.N+$(if($name){' '+$name}else{''})}
    $lblVar.Text=$caption
    $lblKey.Text=if($state.Variant){Get-GarageUiText ('Kennung: {0}  (0x{1:X8})' -f $state.Variant.DatabaseEntry,[uint32]$state.Variant.VehicleKey)}else{''}
}

function Show-Packs{
    $packs.Controls.Clear()
    foreach($p in $state.Car.Packs){
        $b=New-Btn $p.Label 120;$b.Tag=$p
        $b.Margin=if($packs.Controls.Count){'0,3,0,3'}else{'3,3,0,3'}   # 03.12. (Entwurf): Pakete als Segment-Schalter ohne Luecke
        Set-On $b ($p -eq $state.Pack)
        $b.Add_Click({param($s,$e)$state.Pack=$s.Tag;$state.Variant=$s.Tag.Variants[0];Show-Packs;Show-Variants;Show-Preview})
        $packs.Controls.Add($b)
    }
}

function Select-Car($car,[string]$PackId,[int]$N){
    if($car.ItalianLocked){return}
    $state.Car=$car
    $state.Pack=@($car.Packs|Where-Object Pack -eq $PackId)[0]; if(!$state.Pack){$state.Pack=$car.Packs[0]}
    $state.Variant=@($state.Pack.Variants|Where-Object N -eq $N)[0]; if(!$state.Variant){$state.Variant=$state.Pack.Variants[0]}
    $lblName.Text=$car.Name
    if($car.Category -eq 'fun'){Set-CoopChip $tierChip (Get-GarageUiText 'Spaß (experimentell)') 'info';$tierChip.Visible=$true}
    elseif($car.Tier){Set-CoopChip $tierChip (Get-GarageUiText ('Tier '+$car.Tier)) 'warn';$tierChip.Visible=$true}else{$tierChip.Visible=$false}
    if($car.Category -ne 'fun' -and $car.Tier){$tierChip.BackColor=[Drawing.Color]::FromArgb(51,40,15);$tierChip.ForeColor=[Drawing.Color]::FromArgb(240,196,106)}   # gedeckt wie im Entwurf
    $lblSource.Text=Get-GarageUiText $(if($car.Category -eq 'fun'){'Spaß (experimentell, nicht offiziell fahrbar) – Liste aus: '+$car.Source}elseif($car.Tier){'Tier '+$car.Tier+' von 6 (Serienversion laut NFS-Wiki)'}else{''})
    Show-Packs;Show-Variants;Show-Preview
    Update-GarageSelectionUi
}

function Fill-List {
    if($script:GarageFilling){return}
    $words=@(Get-CoopGarageSearchWords $txtSearch.Text)
    $groups=[ordered]@{}
    foreach($key in $script:GarageGroups.Keys){$groups[$key]=[Collections.Generic.List[object]]::new()}
    $hits=0
    foreach($car in $catalog.Cars){
        if($onlyFavorites.Checked -and $script:GarageProfiles.Favorites -cnotcontains $car.Id){continue}
        if(!(Test-CoopGarageSearch $car $words)){continue}
        $groups[(Get-GarageCarGroup $car)].Add($car)
        $hits++
    }
    $script:GarageFilling=$true
    $lst.BeginUpdate()
    try{
        $lst.Items.Clear()
        foreach($key in $groups.Keys){
            if(!$groups[$key].Count){continue}
            [void]$lst.Items.Add($script:GarageGroups[$key])
            foreach($car in $groups[$key]){[void]$lst.Items.Add($car)}
        }
        $lst.DisplayMember='Label'
        if($state.Car -and $lst.Items.Contains($state.Car)){$lst.SelectedItem=$state.Car}
    }finally{
        $lst.EndUpdate()
        $script:GarageFilling=$false
    }
    $lblMatches.Text=if($hits){(Get-GarageUiText '{0} von {1} Autos') -f $hits,$catalog.Cars.Count}
        elseif($onlyFavorites.Checked -and !$words.Count){Get-GarageUiText 'Keine Favoriten'}
        else{Get-GarageUiText 'Keine Treffer'}
    $btnClearFilters.Enabled=[bool]($txtSearch.Text.Length -or $onlyFavorites.Checked)
    Update-GarageSelectionUi
}

function Clear-GarageFilters {
    $script:GarageFilling=$true
    try{$txtSearch.Clear();$onlyFavorites.Checked=$false}finally{$script:GarageFilling=$false}
    Fill-List
}

function Get-OwnGame{
    if($state.GamePid){$p=Get-Process -Id $state.GamePid -ErrorAction SilentlyContinue;if($p -and $p.ProcessName -eq 'Need For Speed The Run'){return $p};return $null}
    $all=@(Get-GarageGameProcesses);if($all.Count -eq 1){$state.GamePid=$all[0].Id;return $all[0]}
    return $null
}

# Rebuild from confirmed launcher contacts plus the current human game roster.
# A launcher contact alone never authorizes a car change.
function Test-GarageProcessRecord($Record,$Process){
    return $Process -and $Process.Id -gt 0 -and $Record.Id -eq $Process.Id -and
        $Record.StartTicks -eq $Process.StartTime.ToUniversalTime().Ticks
}

function Get-GarageContacts($Game,$Server,[string]$Name,$Identity=$null){
    if($state.ServerShm.Reason -ceq 'foreign-page'){return}
    $directory=$SessionDirectory
    if(!$directory){
        $active=Read-CoopJsonObject (Join-Path (Get-GarageDataDirectory) 'active-session.json')
        if(!(Test-GarageProcessRecord $active.Client $Game)){return}
        $directory=$active.SessionDirectory
    }
    if(!$directory){return}
    $record=Read-CoopJsonObject (Join-Path $directory 'session.json')
    if($record.Status -cne 'running' -or $record.Nickname -cne $Name -or $record.HostAddress -cne $state.HostIp -or
       !(Test-GarageProcessRecord $record.Client $Game)){return}
    $status=Read-CoopJsonObject (Join-Path $directory 'session-status.json')
    if($status.Role -cne $record.Role -or $status.Nickname -cne $Name -or $status.Version -cne $record.Version -or
       !$status.Active -or $status.Active -isnot [bool] -or $status.PeerStatus -cne 'compatible'){return}
    # Session and status are separate snapshots. Never act on the earlier waiting list
    # after Start-Coop has written 'running' but before the next confirmed peer sample.
    if($status.Phase -cne 'running' -or $status.LobbyClientId -ne $record.Client.Id -or
       $status.LobbyClientStartTicks -ne $record.Client.StartTicks -or
       $status.LobbySession -isnot [string] -or $status.LobbySession -cnotmatch '\A[a-f0-9]{32}\z'){return}
    $expected=if($record.Role -ceq 'Host'){$record.MaxPlayers}else{$record.ExpectedPlayers}
    if(($expected -isnot [int] -and $expected -isnot [long]) -or $expected -lt 1 -or $expected -gt 4 -or
       $status.ExpectedPlayers -ne $expected){return}
    $view=Get-CoopLobbyStatus $status $expected
    if(!$view.Fresh){return}
    $italian=[bool]($catalog.ItalianCars.Count -and (Test-GarageItalianSession $record $status $view $Game $Identity))
    if($record.Role -ceq 'Guest' -and !$Server){
        # SeenAt is in host time. The guest trusts the local, session-checked hello result.
        if($status.LobbySession -cne $record.ExpectedSession -or !(Test-GarageLanName $record.ExpectedHost) -or
           $status.HostNickname -cne $record.ExpectedHost){return}
        $self=@($view.Players|Where-Object {$_.Nickname -ieq $Name})
        if($self.Count -eq 1 -and $self[0].Role -ceq 'Guest' -and $self[0].Nickname -ceq $Name){
            $revision=if($status.GarageRevision -is [string] -and
                $status.GarageRevision -cmatch '\A[a-f0-9]{32}\z'){$status.GarageRevision}else{''}
            return @{Name=$Name;Address='';Session=$record.ExpectedSession;GarageRevision=$revision;ItalianReady=$italian}
        }
        return
    }
    if($record.Role -cne 'Host' -or $RelayOnly -or !(Test-GarageProcessRecord $record.Server $Server) -or
       $status.GarageSession -cne $status.LobbySession){return}
    $approved=$record.LobbyApproved
    if($approved -isnot [System.Collections.IDictionary] -or $approved.Host -cne $Name -or
       $approved.Session -cne $status.LobbySession -or !$approved.Contains('Count') -or
       $approved.Count -ne $expected -or $approved.Guests -isnot [array] -or
       @($approved.Guests).Count -ne $expected-1){return}
    $hosts=@($view.Players|Where-Object {$_.Role -ceq 'Host'})
    if($hosts.Count -ne 1 -or $hosts[0].Nickname -cne $Name -or $view.Count -gt 4 -or
       @($view.Players|Where-Object {$_.Nickname -ieq $Name}).Count -ne 1){return}
    if($italian){
        foreach($guest in $view.Players){
            if($guest.Role -cne 'Guest'){continue}
            $known=@($approved.Guests|Where-Object {$_.Nickname -ceq $guest.Nickname -and $_.Address -ceq $guest.Address})
            if($known.Count -ne 1){$italian=$false;break}
        }
    }
    @{Name=$Name;Address='';Session=$status.GarageSession;ItalianReady=$italian}
    foreach($peer in $view.Players){
        if($peer.Role -cne 'Guest' -or !(Test-GarageLanName $peer.Nickname) -or !$peer.SeenAt -or
           $peer.Version -cne $record.Version -or $peer.Address -isnot [string] -or
           $peer.Address -cnotmatch '\A[0-9]{1,3}(?:\.[0-9]{1,3}){3}\z'){continue}
        $ip=$null
        if(![Net.IPAddress]::TryParse($peer.Address,[ref]$ip) -or $ip.ToString() -cne $peer.Address){continue}
        if(@($view.Players|Where-Object {$_.Nickname -ieq $peer.Nickname -or $_.Address -ceq $peer.Address}).Count -ne 1){continue}
        if(@($approved.Guests|Where-Object {$_.Nickname -ceq $peer.Nickname -and $_.Address -ceq $peer.Address}).Count -ne 1){continue}
        @{Name=$peer.Nickname;Address=$peer.Address;Session=$status.GarageSession;ItalianReady=$italian}
    }
}

function Get-GarageBindings($Game,$Server,$Identity){
    $result=@{}
    if(!$Identity){return $result}
    $mine=$Identity.Rows[$Identity.Slot]
    if(!$mine){return $result}
    $contacts=@(Get-GarageContacts $Game $Server $mine.Name $Identity)
    $prefix='{0}/{1}/{2}/{3}' -f $Game.Id,$Game.StartTime.ToUniversalTime().Ticks,$state.LocalServer,$state.ServerTicks
    foreach($row in $Identity.Rows.Values){
        $match=@($contacts|Where-Object {$_.Name -ceq $row.Name})
        if($match.Count -ne 1){continue}
        $m=$match[0]
        $tag='{0}/{1}/{2}/{3}/{4}' -f $prefix,$m.Session,$m.Address,$m.Name,$row.Slot
        $result[$row.Slot]=[pscustomobject]@{Tag=$tag;Name=$m.Name;Slot=$row.Slot;Address=$m.Address;Session=$m.Session;Server=$state.LocalServer;PageSeq=$null;HostName=$mine.Name;HostSlot=$Identity.Slot;HostAddress=$state.HostIp;GarageRevision=$m.GarageRevision;ItalianReady=$m.ItalianReady}
    }
    if(!$result.ContainsKey($Identity.Slot)){return @{}}
    return $result
}

function Remove-GarageChoice([int]$Slot){
    $owner=$state.Owners[$Slot]
    if(!$owner){return}
    if($null -ne $owner.PageSeq -and $state.ServerShm.Page){
        $page=$state.ServerShm.Page
        if(Test-GarageOwnedWish $page $owner.Server $Slot $owner.PageSeq $state.Desired[$Slot]){Clear-GarageServerWish $page $Slot}
    }
    if($state.Slot -eq $Slot){$state.Current=''}
    $state.Desired.Remove($Slot)
    $state.Owners.Remove($Slot)
}

# pending choices are inert, memory-only and never published to F.
# Only the same guest process may renew its own acknowledged selection.
# A host never assigns an absent remote driver's old car to a returning name.
function Get-GarageChoicePhase {
    if($state.ServerShm){return ''}
    foreach($slot in $state.Owners.Keys){
        if(!$state.Owners[$slot].Address -and $state.Desired.ContainsKey($slot)){return 'held'}
    }
    foreach($slot in $state.Parked.Keys){
        if(!$state.Parked[$slot].Owner.Address){return 'pending'}
    }
    return ''
}

function Resume-GarageGuest {
    $slot=$state.Slot
    if(!$RelayOnly -or $null -eq $slot){return}
    $current=$state.Bindings[$slot]
    $previous=$state.Owners[$slot]
    if($current -and $previous -and $current.GarageRevision -and
       $current.GarageRevision -cne $previous.GarageRevision -and
       $previous.Tag -ceq $current.Tag -and $previous.HostAddress -ceq $state.HostIp -and
       $state.Desired.ContainsKey($slot)){
        Suspend-GarageChoice $slot (Get-OwnGame) $null
    }
    if(!$state.Parked.Count){return}
    $item=$state.Parked[$slot]
    $binding=$state.Bindings[$slot]
    $now=[Environment]::TickCount64
    if(!$item -or $item.RetryAt -gt $now){return}
    if(!$catalog.Keys.ContainsKey([uint32]$item.Key) -or !$binding -or $binding.Tag -cne $item.Owner.Tag -or $state.HostIp -cne $item.Owner.HostAddress -or
       $state.Desired.ContainsKey($slot) -or $now -ge $item.Until){
        $state.Parked.Remove($slot)
        return
    }
    try{
        Send-GarageRelayRequest $state.HostIp $slot $item.Key $binding.Name $binding.Session
    }catch{
        $item.Attempts++
        $item.RetryAt=[Environment]::TickCount64+1000
        if($item.Attempts -ge 5 -or $item.RetryAt -ge $item.Until){
            $state.Parked.Remove($slot)
            Set-Status $_.Exception.Message $C.Bad
        }
        return
    }
    $state.Parked.Remove($slot)
    $state.Owners[$slot]=$binding
    $state.Desired[$slot]=$item.Key
    $state.Current=$catalog.Keys[[uint32]$item.Key].DatabaseEntry
    Set-Status ('Auto für Spieler '+$slot+' erneut gesetzt (Retry/Checkpoint).') $C.Ok
}

function Test-GarageContinuity($Owner,$Game,$Server){
    if(!$Owner -or !$Game -or $state.HostIp -cne $Owner.HostAddress){return $false}
    if($RelayOnly){
        if($Server -or $state.LocalServer -or $Owner.Address -or $null -ne $Owner.PageSeq -or
           $Owner.Name -cne $Owner.HostName -or $Owner.Slot -ne $Owner.HostSlot){return $false}
        $self=@(Get-GarageContacts $Game $null $Owner.Name)
        if($self.Count -ne 1 -or $self[0].Name -cne $Owner.Name -or $self[0].Session -cne $Owner.Session){return $false}
        $expected='{0}/{1}/{2}/{3}/{4}/{5}/{6}/{7}' -f $Game.Id,$Game.StartTime.ToUniversalTime().Ticks,
            $state.LocalServer,$state.ServerTicks,$self[0].Session,$self[0].Address,$Owner.Name,$Owner.Slot
        return $expected -ceq $Owner.Tag
    }
    if(!$Server -or $state.ServerShm -or
       $null -ne $Owner.PageSeq -or $Server.Id -ne $state.LocalServer -or
       $Server.StartTime.ToUniversalTime().Ticks -ne $state.ServerTicks){return $false}
    if($Owner.Address){return $false}
    $contacts=@(Get-GarageContacts $Game $Server $Owner.HostName)
    $found=@($contacts|Where-Object {$_.Name -ceq $Owner.Name -and $_.Session -ceq $Owner.Session -and $_.Address -ceq $Owner.Address})
    if($found.Count -ne 1){return $false}
    $expected='{0}/{1}/{2}/{3}/{4}/{5}/{6}/{7}' -f $Game.Id,$Game.StartTime.ToUniversalTime().Ticks,
        $Server.Id,$state.ServerTicks,$found[0].Session,$found[0].Address,$found[0].Name,$Owner.Slot
    if($expected -cne $Owner.Tag){return $false}
    return $true
}

function Suspend-GarageChoice([int]$Slot,$Game,$Server){
    $owner=$state.Owners[$Slot]
    $key=$state.Desired[$Slot]
    Remove-GarageChoice $Slot
    # No car, name or address is transferred. Only the local helper of
    # this lobby can announce the revision in its next regular reply.
    if($key -and !$RelayOnly -and !$state.ServerShm -and $Server -and $Game -and
       $owner.Address -and $owner.Session -cmatch '\A[a-f0-9]{32}\z' -and
       $owner.Server -eq $Server.Id -and $Server.Id -eq $state.LocalServer -and
       $Server.StartTime.ToUniversalTime().Ticks -eq $state.ServerTicks){
        $signal=$null
        try{
            $signal=[Threading.EventWaitHandle]::OpenExisting('Local\TheRunGarageRefresh-'+$owner.Session)
            [void]$signal.Set()
        }catch{
            # The helper may have exited. Never replay a remote choice on its behalf.
        }finally{if($signal){$signal.Dispose()}}
        return
    }
    if($key -and (Test-GarageContinuity $owner $Game $Server)){
        $state.Parked[$Slot]=@{Owner=$owner;Key=$key;RetryAt=0;Attempts=0;Until=[Environment]::TickCount64+45000}
    }
}

function Update-GarageBindings($Game,$Server){
    if(!$state.Contains('Parked')){$state.Parked=@{}}
    $state.Bindings=@{}
    $state.Slot=$null
    $complete=$false
    try{
        if(!$Game){return}
        $identity=Get-GarageClientIdentity $Game.Id
        $state.Bindings=Get-GarageBindings $Game $Server $identity
        if($state.Bindings.Count){$state.Slot=$identity.Slot}
        $complete=$true
    }finally{
        $approvedItalian=[bool]($complete -and $null -ne $state.Slot -and $state.Bindings[$state.Slot].ItalianReady)
        if($catalog.ItalianCars.Count){
            Update-GarageItalianAccess $approvedItalian
            if(!$approvedItalian -and $identity){
                foreach($old in @($state.Owners.Keys)){
                    if($catalog.ItalianKeys.ContainsKey([uint32]$state.Desired[$old])){Remove-GarageChoice $old}
                }
                foreach($old in @($state.Parked.Keys)){
                    if($catalog.ItalianKeys.ContainsKey([uint32]$state.Parked[$old].Key)){$state.Parked.Remove($old)}
                }
            }
        }
        # An empty identity during loading is different from a roster that
        # contradicts our previous binding. Partial rows must never migrate.
        foreach($old in @($state.Parked.Keys)){
            $item=$state.Parked[$old]
            if(!$complete -or [Environment]::TickCount64 -ge $item.Until -or
               ($identity -and ($item.Owner.Tag -cne $state.Bindings[$old].Tag -or
                 $item.Owner.HostSlot -ne $state.Slot -or $item.Owner.HostName -cne $state.Bindings[$state.Slot].Name)) -or
               !(Test-GarageContinuity $item.Owner $Game $Server)){$state.Parked.Remove($old)}
        }
        foreach($old in @($state.Owners.Keys)){
            if($complete -and !$identity){Suspend-GarageChoice $old $Game $Server}
            elseif($state.Owners[$old].Tag -cne $state.Bindings[$old].Tag){Remove-GarageChoice $old}
        }
        if($null -eq $state.Slot -or !$state.Desired.ContainsKey($state.Slot)){$state.Current=''}
    }
}

function Update-GarageServerRoster($Players){
    if(!$Players.Count){
        if($state.Owners.Count){
            $game=Get-OwnGame
            $servers=@(Get-GarageServerProcesses)
            $server=if($servers.Count -eq 1){$servers[0]}
            foreach($slot in @($state.Owners.Keys)){Suspend-GarageChoice $slot $game $server}
        }
        return
    }
    foreach($slot in @($state.Parked.Keys)){
        $item=$state.Parked[$slot]
        $binding=$state.Bindings[$slot]
        $match=@($Players|Where-Object Slot -eq $slot)
        if($match.Count -ne 1 -or $match[0].Name -cne $item.Owner.Name -or
           !$binding -or $binding.Tag -cne $item.Owner.Tag -or $state.ServerShm -or
           [Environment]::TickCount64 -ge $item.Until){$state.Parked.Remove($slot);continue}
        if(!$catalog.Keys.ContainsKey([uint32]$item.Key)){$state.Parked.Remove($slot);continue}
        if(!$match[0].Key){continue}
        $state.Parked.Remove($slot)
        $state.Owners[$slot]=$binding
        $state.Desired[$slot]=$item.Key
    }
}

# A server field, an accepted wish, and a completed spawn are three different events.
# Index the loaded, key-validated catalogue once. Do not derive a player from a car.
function New-GarageChoiceIndex($Catalog){
    $index=@{}
    foreach($car in $Catalog.Cars){
        foreach($pack in $car.Packs){
            foreach($variant in $pack.Variants){
                $key=[uint32]$variant.VehicleKey
                $index[$key]=[pscustomobject]@{Car=$car;Pack=$pack;Variant=$variant}
            }
        }
    }
    return $index
}

function Get-GarageSpawnReading($Shm,$Owner,[int]$Slot,[uint32]$Key){
    if(!$Shm -or $Shm.Mode -cne 'shm' -or !$Shm.Attached -or !$Owner.Server -or
       $Owner.Server -ne $Shm.ServerPid -or $null -eq $Owner.PageSeq -or $Slot -lt 0 -or $Slot -ge 8){return}
    $page=$Shm.Page
    if(!(Test-GarageOwnedWish $page $Owner.Server $Slot $Owner.PageSeq $Key)){return}
    $v=$page.View
    $at=$script:GarageSrvSlot+0x20*$Slot
    if($v.ReadUInt32(0x18) -ne $Shm.Attached -or $v.ReadUInt32($at) -ne 1 -or $v.ReadUInt32($at+4) -ne 1){return}
    $number=$v.ReadUInt32($at+0x18)
    $spawned=$v.ReadUInt32($at+0x14)
    if($number -ne $v.ReadUInt32($at+0x18) -or $spawned -ne $v.ReadUInt32($at+0x14) -or
       $v.ReadUInt32($at) -ne 1 -or $v.ReadUInt32($at+4) -ne 1 -or
       $v.ReadUInt32(0x18) -ne $Shm.Attached -or !(Test-GarageOwnedWish $page $Owner.Server $Slot $Owner.PageSeq $Key)){return}
    return @{Token=($Owner.Tag+'/'+$Shm.Attached+'/'+$Owner.PageSeq+'/'+$Key);Number=$number;Spawned=$spawned}
}

function Compare-GarageChoice($State,$Index){
    $result=@{Choice=$null;Actual=$null;Kind='unknown'}
    $slot=$State.Slot
    $old=$State.SpawnBaseline
    $State['SpawnBaseline']=$null
    if($null -eq $slot -or !$State.Desired.ContainsKey($slot)){return $result}
    $owner=$State.Owners[$slot]
    $binding=$State.Bindings[$slot]
    $key=[uint32]$State.Desired[$slot]
    if(!$owner.Tag -or $owner.Address -or !$binding -or $binding.Address -or $binding.Tag -cne $owner.Tag -or
       $binding.Slot -ne $slot -or $owner.Slot -ne $slot -or $owner.Name -cne $binding.Name -or
       !$owner.Session -or $owner.Session -cne $binding.Session -or !$Index.ContainsKey($key)){return $result}
    $result.Choice=$Index[$key]
    if(!$State.LocalServer -or $State.LocalServer -ne $owner.Server){return $result}
    try{$read=Get-GarageSpawnReading $State.ServerShm $owner $slot $key}catch{return $result}
    if(!$read){return $result}
    # A previous occupant's last key can survive in the same slot. Wait for a new
    # completion after observing a stable binding and this wish's exact sequence.
    if(!$old -or $old.Token -cne $read.Token -or $read.Number -lt $old.Number){
        $State.SpawnBaseline=$read
        return $result
    }
    $State.SpawnBaseline=$old
    if($read.Number -le $old.Number -or !$read.Spawned -or !$Index.ContainsKey($read.Spawned)){return $result}
    $result.Actual=$Index[$read.Spawned]
    $result.Kind=if($read.Spawned -eq $key){'same'}else{'differs'}
    return $result
}

function Update-GarageComparison {
    if(!$lblComparison){return}
    $btnRevisit.Visible=$false
    $btnRevisit.Tag=$null
    $lblComparison.Text=''
    $lblComparison.ForeColor=$C.Muted
    try{
        $comparison=Compare-GarageChoice $state $script:GarageChoiceIndex
        $tip=Get-CoopDashText story
        $choice=if($comparison.Choice){Format-GaragePresetCar $comparison.Choice}else{'—'}
        $actual=if($comparison.Actual){Format-GaragePresetCar $comparison.Actual}else{Get-CoopDashText unknown}
        $caption=(Get-CoopDashText desired)+'   '+$choice+[Environment]::NewLine+(Get-CoopDashText spawned)+'   '+$actual
        if($comparison.Kind -ceq 'differs'){
            $btnRevisit.Tag=$state.SpawnBaseline.Token
            $btnRevisit.Text=Get-CoopDashText retry
            $btnRevisit.Visible=$true
            $lblComparison.ForeColor=$C.Accent
        }elseif($comparison.Kind -ceq 'same'){$lblComparison.ForeColor=$C.Ok}
        if($comparison.Actual){$caption+='   ·   '+(Get-CoopDashText $comparison.Kind)}
        $lblComparison.Text=$caption
        $tips.SetToolTip($lblComparison,$caption+[Environment]::NewLine+$tip)
        $tips.SetToolTip($btnRevisit,$tip)
    }catch{
        $state['SpawnBaseline']=$null
        $btnRevisit.Visible=$false
        $lblComparison.Text=Get-CoopDashText unknown
    }
}

function Select-GarageChoiceAgain {
    $expected=$btnRevisit.Tag
    if(!$expected){return}
    Update-Identity
    $next=Compare-GarageChoice $state $script:GarageChoiceIndex
    if($next.Kind -cne 'differs' -or $state.SpawnBaseline.Token -cne $expected){return}
    # Preview only. The existing Apply button performs its own fresh ownership checks.
    Clear-GarageFilters
    if($next.Choice.Car.ItalianLocked){Set-Status 'Italian Pack 1.2.0 bei allen Spielern erforderlich.' $C.Muted;return}
    Select-Car $next.Choice.Car $next.Choice.Pack.Pack $next.Choice.Variant.N
    Fill-List
    Set-Status 'Fahrzeugset ausgewählt – mit Übernehmen bestätigen.' $C.Accent
}

$script:GarageChoiceIndex=New-GarageChoiceIndex $catalog

function Update-Identity{
    $g=Get-OwnGame
    if(!$g){Update-GarageBindings $null $null;if($state.GamePid){$form.Close()}else{Set-GarageWho 'Warte auf dein Spiel ...'};return}
    if(!$state.HostIp){$state.HostIp=Get-GarageClientServerIp $g.Id}
    $sp=$null
    if(!$RelayOnly -and $state.HostIp -ceq '127.0.0.1'){
        $found=@(Get-GarageServerProcesses)
        if($found.Count -eq 1){$sp=$found[0]}
    }
    $start=if($sp){$sp.StartTime.ToUniversalTime().Ticks}else{0}
    if($state.LocalServer -and (!$sp -or $state.LocalServer -ne $sp.Id -or $state.ServerTicks -ne $start)){
        if($state.Listener){$state.Listener.Stop();$state.Listener=$null}
        Close-GarageServerSession
        $state.LocalServer=$null
        foreach($slot in @($state.Owners.Keys)){Remove-GarageChoice $slot}
    }
    if($sp){$state.LocalServer=$sp.Id;$state.ServerTicks=$start}
    Update-GarageBindings $g $sp
    if(!$state.Bindings.Count -and $state.Listener){$state.Listener.Stop();$state.Listener=$null}
    if($sp -and $state.Bindings.Count -and !$state.Listener){
        try{$state.Listener=Start-GarageRelayListener}catch{Set-Status ('Gast-Anfragen nicht moeglich: '+$_.Exception.Message) $C.Bad}
    }
    $slot=$state.Slot
    $role=if($state.LocalServer){'Host'}else{'Gast'}
    if($slot -eq $null){Set-GarageWho ('Dein Auto ({0}) – warte, bis du im Rennen bist ...' -f $role);return}
    $cur='' # Comparison is independent of the writable server field and relay acknowledgement.
    $hold=if($state.Desired.ContainsKey($slot)){' · wird gehalten'}else{''}
    Set-GarageWho ('Dein Auto · Spieler {0} ({1}){2}{3}' -f $slot,$role,$(if($cur){' · aktuell '+$cur}else{''}),$hold)
}

function Set-ServerSlot([int]$Slot,[uint32]$Key,$Request=$null,[string]$Address=''){
    # Re-check after reading a line. The roster may have changed since Pending().
    if($Request){
        $game=Get-OwnGame
        $servers=@(Get-GarageServerProcesses)
        if(!$game -or $servers.Count -ne 1 -or $servers[0].Id -ne $state.LocalServer -or
           $servers[0].StartTime.ToUniversalTime().Ticks -ne $state.ServerTicks){throw 'fremder Slot'}
        $id=Get-GarageClientIdentity $game.Id
        $live=Get-GarageBindings $game $servers[0] $id
        if(!$id -or $id.Slot -ne $state.Slot -or $Slot -eq $id.Slot -or !$live[$Slot] -or
           $live[$Slot].Tag -cne $state.Bindings[$Slot].Tag -or $live[$Slot].Name -cne $Request.name -or
           $live[$Slot].Address -cne $Address -or $live[$Slot].Session -cne $Request.session){throw 'fremder Slot'}
    }elseif($null -eq $state.Slot -or $Slot -ne $state.Slot){throw 'fremder Slot'}
    $owner=$state.Bindings[$Slot]
    $old=$state.Owners[$Slot]
    if(!$state.LocalServer -or !$owner -or ($old -and $owner.Tag -cne $old.Tag)){throw 'fremder Slot'}
    if(!$Key){
        if(!$old -and $state.Parked[$Slot].Owner.Tag -ceq $owner.Tag){
            $state.Parked.Remove($Slot)
            return
        }
        if(!$old -or ($null -ne $old.PageSeq -and
           !(Test-GarageOwnedWish $state.ServerShm.Page $old.Server $Slot $old.PageSeq $state.Desired[$Slot]))){throw 'fremder Slot'}
        Remove-GarageChoice $Slot
        return
    }
    if($catalog.ItalianKeys -and $catalog.ItalianKeys.ContainsKey($Key) -and
       (!$owner.ItalianReady -or ($Request -and !$live[$Slot].ItalianReady))){throw 'Italian Pack 1.2.0 bei allen Spielern erforderlich.'}
    if($Key -eq [uint32]::MaxValue -or !$catalog.Keys.ContainsKey($Key)){throw 'Kennung steht nicht im Garage-Katalog.'}
    if(Test-GarageServerWpm $state.ServerShm){
        $srv=Get-GarageServerSession $state.LocalServer
        $pl=@(Get-GarageServerPlayers $srv $catalog|Where-Object Slot -eq $Slot)[0]
        if(!$pl -or !$pl.Key -or $pl.Name -cne $owner.Name){throw ('Spieler {0} ist gerade nicht im Rennen.' -f $Slot)}
        if($pl.Key -ne $Key){[void](Set-GarageServerPlayerCar $srv $pl $Key $catalog)}
    }else{
        $owner.PageSeq=Set-GarageOwnedWish $state.ServerShm $state.LocalServer $Slot $Key $catalog $old $state.Desired[$Slot]
    }
    $state.Parked.Remove($Slot)
    $state.Owners[$Slot]=$owner
    $state.Desired[$Slot]=$Key
}

function Apply-Key([uint32]$Key,[string]$Label){
    try{
        Update-Identity
        if(!$RelayOnly -and !$Key -and $null -eq $state.Slot){
            foreach($pending in @($state.Parked.Keys)){
                if(!$state.Parked[$pending].Owner.Address){
                    $state.Parked.Remove($pending)
                    Set-Status 'Auswahl aufgehoben. Die nächste Fahrzeugwahl der Story gilt wieder.' $C.Ok
                    return
                }
            }
        }
        if($null -eq $state.Slot){throw 'Dein Spieler ist noch nicht im Rennen.'}
        $slot=[int]$state.Slot
        if($Key -and !$catalog.Keys.ContainsKey($Key)){throw 'Italian Pack 1.2.0 bei allen Spielern erforderlich.'}
        if($state.LocalServer){Set-ServerSlot $slot $Key}
        elseif($state.HostIp){
            $owner=$state.Bindings[$slot]
            $state.Parked.Remove($slot)
            Send-GarageRelayRequest $state.HostIp $slot $Key $owner.Name $owner.Session
            if($Key){$state.Owners[$slot]=$owner;$state.Desired[$slot]=$Key;$state.Current=$state.Variant.DatabaseEntry}
            else{Remove-GarageChoice $slot}
        }else{throw 'Host-Adresse unbekannt.'}
        if(!$Key){Set-Status 'Auswahl aufgehoben. Die nächste Fahrzeugwahl der Story gilt wieder.' $C.Ok;Update-Identity;return}
        $state['SpawnBaseline']=$null
        Update-GarageComparison
        Save-GarageLastSelection $state.Car.Id $state.Pack.Pack $state.Variant.N
        Set-Status ((Get-CoopDashText accepted)+'   '+$Label) $C.Ok
        Update-Identity
    }catch{Set-Status $_.Exception.Message $C.Bad}
}

function Show-GarageProfileError([string]$Message) {
    try{Update-GarageProfilesUi;Fill-List}catch{$Message=$_.Exception.Message}
    Set-Status $Message $C.Bad
}

$txtSearch.Add_TextChanged({Fill-List})
$onlyFavorites.Add_CheckedChanged({Fill-List})
$btnClearFilters.Add_Click({Clear-GarageFilters})
$txtSearch.Add_KeyDown({
    param($s,$e)
    if($e.KeyCode -eq [Windows.Forms.Keys]::Escape){
        Clear-GarageFilters
        $e.SuppressKeyPress=$true
    }elseif($e.KeyCode -eq [Windows.Forms.Keys]::Enter){
        if($lst.Items.Count){Move-GarageListSelection 'Home';[void]$lst.Focus()}
        $e.SuppressKeyPress=$true
    }
})
$lst.Add_KeyDown({
    param($s,$e)
    if($e.KeyCode -eq [Windows.Forms.Keys]::Escape){
        Clear-GarageFilters
        $e.SuppressKeyPress=$true
    }
})
$presetName.Add_TextChanged({Update-GaragePresetInfo})
$btnFavorite.Add_Click({
    if(!(Test-GarageVisibleCar)){return}
    try{
        $add=$script:GarageProfiles.Favorites -cnotcontains $state.Car.Id
        Set-CoopGarageFavorite $state.Car.Id $add
        Update-GarageProfilesUi
        Fill-List
        Set-Status $(if($add){'Favorit hinzugefügt.'}else{'Favorit entfernt.'}) $C.Ok
    }catch{Show-GarageProfileError $_.Exception.Message}
})
$btnPresetSave.Add_Click({
    if(!(Test-GarageVisibleCar)){return}
    try{
        $entry=Find-CoopGaragePreset $script:GarageProfiles $presetName.Text
        $selection=[ordered]@{CarId=$state.Car.Id;Pack=$state.Pack.Pack;N=$state.Variant.N}
        if($entry.Exists){
            $prompt=(Get-GarageUiText 'Set „{0}“ überschreiben?') -f $entry.Name
            $prompt+=[Environment]::NewLine+(Format-GaragePresetCar $state)
            if(!(Confirm-GaragePresetAction $prompt)){return}
        }
        Save-CoopGaragePreset $entry.Name $selection $catalog -Expected $entry
        $presetName.Text=$entry.Name
        Update-GarageProfilesUi
        Fill-List
        Set-Status $(if($entry.Exists){'Fahrzeugset aktualisiert.'}else{'Fahrzeugset gespeichert.'}) $C.Ok
    }catch{Show-GarageProfileError $_.Exception.Message}
})
$btnPresetLoad.Add_Click({
    try{
        $prior=Find-CoopGaragePreset $script:GarageProfiles $presetName.Text
        $fresh=Read-CoopGarageProfiles
        $entry=Find-CoopGaragePreset $fresh $presetName.Text
        if(!$entry.Exists){throw 'Fahrzeugset nicht gefunden.'}
        Assert-CoopGaragePresetUnchanged $entry $prior
        $chosen=Resolve-CoopGarageSelection $catalog $entry.Value
        $script:GarageProfiles=$fresh
        $script:GarageFilling=$true
        try{
            if($fresh.Favorites -cnotcontains $chosen.Car.Id){$onlyFavorites.Checked=$false}
            $words=@(Get-CoopGarageSearchWords $txtSearch.Text)
            if(!(Test-CoopGarageSearch $chosen.Car $words)){$txtSearch.Clear()}
        }finally{$script:GarageFilling=$false}
        Select-Car $chosen.Car $chosen.Pack.Pack $chosen.Variant.N
        $presetName.Text=$entry.Name
        Fill-List
        Set-Status 'Fahrzeugset ausgewählt – mit Übernehmen bestätigen.' $C.Ok
    }catch{Show-GarageProfileError $_.Exception.Message}
})
$btnPresetDelete.Add_Click({
    try{
        $entry=Find-CoopGaragePreset $script:GarageProfiles $presetName.Text
        if(!$entry.Exists){throw 'Fahrzeugset nicht gefunden.'}
        $prompt=(Get-GarageUiText 'Set „{0}“ löschen?') -f $entry.Name
        if(!(Confirm-GaragePresetAction $prompt)){return}
        Remove-CoopGaragePreset $entry.Name -Expected $entry
        $presetName.Text=''
        Update-GarageProfilesUi
        Fill-List
        Set-Status 'Fahrzeugset gelöscht.' $C.Ok
    }catch{Show-GarageProfileError $_.Exception.Message}
})

$lst.Add_SelectedIndexChanged({
    if($script:GarageFilling){return}
    if($lst.SelectedItem.ItalianLocked){Set-Status 'Italian Pack 1.2.0 bei allen Spielern erforderlich.' $C.Muted}
    if((Test-GarageHeader $lst.SelectedItem) -or $lst.SelectedItem.ItalianLocked){   # Gruppenzeile angeklickt: Auswahl bleibt beim aktuellen Auto
        if($state.Car -and $lst.Items.Contains($state.Car)){$lst.SelectedItem=$state.Car}else{$lst.ClearSelected()}
        return
    }
    if($lst.SelectedItem -and $lst.SelectedItem -ne $state.Car){$script:GarageItalianLast=$null;Select-Car $lst.SelectedItem 'stock' 1}
    Update-GarageSelectionUi
})
$btnApply.Add_Click({if(Test-GarageVisibleCar){Apply-Key ([uint32]$state.Variant.VehicleKey) ($state.Car.Name+' · '+$state.Pack.Label+' '+$state.Variant.N)}})
$btnStory.Add_Click({Apply-Key 0 'Story-Auto'})
$btnImage.Add_Click({
    if(!(Test-GarageVisibleCar)){return}
    $carId=$state.Car.Id
    $entry=$state.Variant.DatabaseEntry
    $dlg=New-Object Windows.Forms.OpenFileDialog
    try{
        $dlg.Filter=Get-CoopText ImageFilter
        if($dlg.ShowDialog($form) -ne 'OK'){return}
        # A modal dialog can process UI events while the user chooses the file.
        if(!(Test-GarageVisibleCar) -or $state.Car.Id -cne $carId -or $state.Variant.DatabaseEntry -cne $entry){return}
        [void](Save-GaragePreview $dlg.FileName $entry)
        Show-Preview
    }catch{Set-Status $_.Exception.Message $C.Bad}
    finally{$dlg.Dispose()}
})
$form.AllowDrop=$true;$pic.AllowDrop=$true
$dragEnter={param($s,$e)
    $e.Effect='None'
    if((Test-GarageVisibleCar) -and $e.Data.GetDataPresent([Windows.Forms.DataFormats]::FileDrop)){$e.Effect='Copy'}
}
$dragDrop={param($s,$e)
    if(!(Test-GarageVisibleCar)){$e.Effect='None';return}
    $carId=$state.Car.Id
    try{
        $file=@($e.Data.GetData([Windows.Forms.DataFormats]::FileDrop))[0]
        if(!$file -or !(Test-GarageVisibleCar) -or $state.Car.Id -cne $carId){$e.Effect='None';return}
        [void](Save-GaragePreview $file $carId)
        Remove-Item -LiteralPath (Join-Path (Join-Path (Get-GarageDataDirectory) 'previews') ($carId+'.credit.txt')) -ErrorAction SilentlyContinue
        Show-Preview
        Set-Status 'Eigenes Vorschaubild gespeichert.' $C.Ok
    }catch{$e.Effect='None';Set-Status $_.Exception.Message $C.Bad}
}

$form.Add_DragEnter($dragEnter);$form.Add_DragDrop($dragDrop);$pic.Add_DragEnter($dragEnter);$pic.Add_DragDrop($dragDrop)
$form.Add_FormClosed({foreach($slot in @($state.Owners.Keys)){Remove-GarageChoice $slot};if($state.Listener){$state.Listener.Stop()};if(!$RelayOnly){Close-GarageServerSession};if($state.ServerShm){Close-GarageServerShmState $state.ServerShm};if($pic.Image){$pic.Image.Dispose()}})


function Update-GarageLanguage {
    $form.Text=Get-GarageUiText 'The Run Koop – Garage'
    $txtSearch.PlaceholderText=Get-GarageUiText 'Auto suchen'
    $btnClearFilters.Text=Get-GarageUiText 'Filter löschen'
    $lblHidden.Text=Get-GarageUiText 'Dieses Auto ist ausgeblendet. Wähle ein Auto aus der Liste oder lösche die Filter.'
    $txtSearch.AccessibleName=$txtSearch.PlaceholderText
    $tips.SetToolTip($txtSearch,(Get-GarageUiText 'Suche nach einem oder mehreren Wörtern. Eingabe wählt den ersten Treffer. Esc löscht beide Filter.'))
    $presetName.AccessibleName=Get-GarageUiText 'Name für das Fahrzeugset'
    $tips.SetToolTip($presetName,(Get-GarageUiText 'Gib einen neuen Namen ein oder wähle ein gespeichertes Set.'))
    $lblPack.Text=Get-GarageUiText 'Paket';$lblVar.Text=Get-GarageUiText 'Variante / Lack'
    $btnApply.Text=Get-GarageUiText 'Fürs nächste Rennen übernehmen';$btnStory.Text=Get-GarageUiText 'Story-Auto'
    $btnImage.Text=Get-GarageUiText 'Vorschaubild...'
    $btnFavorite.Text=Get-GarageUiText 'Favorit';$onlyFavorites.Text=Get-GarageUiText 'Nur Favoriten'
    $lblPresets.Text=Get-GarageUiText 'Fahrzeugsets'
    foreach($b in @($btnPresetSave,$btnPresetLoad,$btnPresetDelete)){$t=Get-GarageUiText $b.Tag.GarageText;if(!$script:GarageIconFont){$b.Text=$t};$b.AccessibleName=$t;$tips.SetToolTip($b,$t)}
    $lblHint.Text=(Get-CoopDashText keepOpen)+'   '+(Get-CoopDashText story)
    $lblWho.Text=Get-GarageUiText $script:GarageWhoRaw
    $lblStatus.Text=Get-GarageUiText $script:GarageStatusRaw
    Update-GarageComparison
    foreach($header in $script:GarageGroups.Values){$header.Label=Get-GarageUiText $header.Raw}
    Fill-List
    if($state.Car){Select-Car $state.Car $state.Pack.Pack $state.Variant.N}
}
$languageBox.Add_SelectedIndexChanged({
    if($languageBox.SelectedIndex -lt 0){return}
    $script:CoopLanguage=Get-CoopUiLanguageCode $languageBox.SelectedIndex
    Update-GarageLanguage
    try{Save-CoopLanguage $script:CoopLanguage}catch{Set-Status $_.Exception.Message $C.Bad}
})
Update-GarageLanguage
Update-GarageProfilesUi
Fill-List
$last=Read-GarageLastSelection
$startCar=if($last){@($catalog.Cars|Where-Object Id -eq $last.CarId)[0]}else{$null}
if($startCar.ItalianLocked){
    if($last.CarId -is [string] -and $last.CarId -ceq $startCar.Id -and
       $last.Pack -is [string] -and $last.Pack -ceq 'stock' -and
       ($last.N -is [long] -or $last.N -is [int]) -and $last.N -eq 1){$script:GarageItalianLast=$startCar}
    $startCar=$null;$last=$null
}
if(!$startCar){$startCar=$catalog.Cars[0]}
Select-Car $startCar ($(if($last){[string]$last.Pack}else{'stock'})) ($(if($last){[int]$last.N}else{1}))
$lst.SelectedItem=$startCar

if($SelfTest){
    $total=($catalog.Cars|ForEach-Object{$_.Packs}|ForEach-Object{$_.Variants}).Count
    $painted=@($catalog.Cars|ForEach-Object{$_.Packs}|ForEach-Object{$_.Variants}|Where-Object{Get-GaragePaintColor $_}).Count
    if(!$JsonSelfTest){"SELFTEST ok cars=$($catalog.Cars.Count) variants=$total packs=$($packs.Controls.Count) variantButtons=$($vars.Controls.Count) selected=$($state.Variant.DatabaseEntry) painted=$painted"}
    if($JsonSelfTest){
        # 05.12.2026 (G2): Farbfelder je Sprache, dazu ein Paket mit bekannten und unbekannten Farben (Zahl als Rueckfall).
        function Get-GarageVariantButtons{@(foreach($b in $vars.Controls){[ordered]@{N=[int]$b.Tag.N;Entry=[string]$b.Tag.DatabaseEntry;Swatch=[bool](Get-GaragePaintColor $b.Tag)
            Text=$b.Text;Back=('{0:X6}' -f ($b.BackColor.ToArgb() -band 0xFFFFFF));Border=$b.FlatAppearance.BorderSize;Tip=$tips.GetToolTip($b);Name=$b.AccessibleName}})}
        function Get-GaragePaintProbe{
            $keepCar=$state.Car;$keepPack=$state.Pack.Pack;$keepN=$state.Variant.N
            $probe=[ordered]@{Caption=$lblVar.Text;Buttons=Get-GarageVariantButtons}
            $mixed=@(foreach($car in $catalog.Cars){foreach($p in $car.Packs){
                if(@($p.Variants|Where-Object{!(Get-GaragePaintColor $_)}).Count -and @($p.Variants|Where-Object{Get-GaragePaintColor $_}).Count){[pscustomobject]@{Car=$car;Pack=$p}}}})[0]
            if($mixed){
                $unknown=@($mixed.Pack.Variants|Where-Object{!(Get-GaragePaintColor $_)})[0];Select-Car $mixed.Car $mixed.Pack.Pack $unknown.N
                $probe.Mixed=[ordered]@{Car=[string]$mixed.Car.Name;Pack=[string]$mixed.Pack.Pack;Caption=$lblVar.Text;Buttons=Get-GarageVariantButtons}
            }
            Select-Car $keepCar $keepPack $keepN
            return $probe
        }
        $states=[ordered]@{};$originalLanguage=$script:CoopLanguage
        foreach($code in 'de','en','ru','es','pt'){
            $script:CoopLanguage=$code;Update-GarageLanguage
            $states[$code]=[ordered]@{Title=$form.Text;Apply=$btnApply.Text;Story=$btnStory.Text;Search=$txtSearch.PlaceholderText;Hint=$lblHint.Text;Pack=$packs.Controls[0].Text;Selected=$state.Variant.DatabaseEntry
                Headers=@($lst.Items|Where-Object{Test-GarageHeader $_}|ForEach-Object{[string]$_.Label});Presets=$lblPresets.Text;TierChip=$tierChip.Text
                PresetTips=@(foreach($b in @($btnPresetSave,$btnPresetLoad,$btnPresetDelete)){$tips.GetToolTip($b)});Paint=Get-GaragePaintProbe}
        }
        $paintRejects=@(foreach($raw in @('zz1234','12345','1234567','#A9B0B4','',$null)){$null -eq (Get-GaragePaintColor ([pscustomobject]@{PaintRgb=$raw}))})
        $paintRejects+=$null -eq (Get-GaragePaintColor ([pscustomobject]@{N=1}))
        $script:CoopLanguage=$originalLanguage;Update-GarageLanguage
        # 03.12.2026 (G1): Gruppenzeilen der Autoliste (nur Fenster, kein Speichern): Klick und Tasten lassen nie eine Gruppenzeile ausgewaehlt.
        $keepCar=$state.Car;$keepPack=$state.Pack.Pack;$keepN=$state.Variant.N;$list=[ordered]@{}
        $list.Rows=$lst.Items.Count;$list.CarRows=@($lst.Items|Where-Object{!(Test-GarageHeader $_)}).Count;$list.Shape=Test-GarageListShape
        $list.CarNamesOnly=-not @($lst.Items|Where-Object{!(Test-GarageHeader $_) -and $_.Label -cne $_.Name}).Count
        $lst.SelectedIndex=0;$list.HeaderClickKeepsCar=($state.Car -eq $keepCar) -and ($lst.SelectedItem -eq $keepCar)
        Move-GarageListSelection 'Home';$list.HomeIndex=$lst.SelectedIndex
        $second=$lst.Items.IndexOf(@($lst.Items|Where-Object{Test-GarageHeader $_})[1])+1
        $lst.SelectedIndex=$second;Move-GarageListSelection 'Up';$list.UpSkipsHeader=$lst.SelectedIndex -eq $second-2
        Move-GarageListSelection 'Down';$list.DownSkipsHeader=$lst.SelectedIndex -eq $second
        $seen=@();for($i=0;$i -lt 12;$i++){Move-GarageListSelection 'PageDown';$seen+=$lst.SelectedIndex};for($i=0;$i -lt 12;$i++){Move-GarageListSelection 'PageUp';$seen+=$lst.SelectedIndex}
        $list.PagingSkipsHeaders=-not @($seen|Where-Object{$_ -lt 0 -or (Test-GarageHeader $lst.Items[$_])}).Count
        Move-GarageListSelection 'End';$list.EndIsLastCar=($lst.SelectedIndex -eq $lst.Items.Count-1) -and !(Test-GarageHeader $lst.SelectedItem)
        $txtSearch.Text='Porsche';$list.SearchShape=Test-GarageListShape;$list.SearchHeaders=@($lst.Items|Where-Object{Test-GarageHeader $_}|ForEach-Object Key)
        $txtSearch.Text='kein-auto-xyz';$list.NoMatchRows=$lst.Items.Count
        $txtSearch.Text='';$onlyFavorites.Checked=$true;$list.FavoritesShape=Test-GarageListShape;$onlyFavorites.Checked=$false
        Select-Car $keepCar $keepPack $keepN;$lst.SelectedItem=$keepCar;$list.Restored=$state.Variant.DatabaseEntry
        [ordered]@{Language=$script:CoopLanguage;Cars=$catalog.Cars.Count;Variants=$total;Painted=$painted;PaintRejects=$paintRejects;Languages=$states;List=$list
            IconButtons=[bool]$script:GarageIconFont;StartsGame=$false;TouchesGame=$false}|ConvertTo-Json -Depth 8
    }
    # 03.12.2026 (G1): Bild ueber Save-CoopFormSnapshot (unsichtbar ausserhalb des Bildschirms, ohne Aktivieren, PrintWindow mit
    # Titelleiste und selbst gezeichneten Feldern). Nur wenn das scheitert, der alte Weg ueber DrawToBitmap.
    $snapshotDone=$false
    if($Screenshot){try{[void](Save-CoopFormSnapshot $form $Screenshot);$snapshotDone=$true}catch{$snapshotDone=$false}}
    if($Screenshot -and !$snapshotDone){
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
    param($sourceTimer)
    $beforeChoice=Get-GarageChoicePhase
    $beforeMessage=$script:GarageStatusRaw
    try{
        Update-Identity
        if($state.ServerShm){Step-GarageServerShm $state.ServerShm ([int]$state.LocalServer) $state.Slot}
        if($RelayOnly){Resume-GarageGuest;return}
        if(!$state.LocalServer -or $null -eq $state.Slot){return}
        if($state.Listener){
            $processed=Receive-GarageRelayRequests $state.Listener ([int]$state.Slot) {
                param($slot,$key,$request,$address)
                try{
                    Set-ServerSlot $slot $key $request $address
                    if($key){Set-Status ('Gast (Spieler '+$slot+') hat ein Auto gewählt.') $C.Ok}
                    else{Set-Status ('Gast (Spieler '+$slot+') nutzt wieder das Story-Auto.') $C.Ok}
                    'OK'
                }catch{$_.Exception.Message}
            }
            if($processed){Update-Identity} # A relay read can span an identity change.
        }
        if(!$state.Desired.Count -and !$state.Parked.Count){return}
        if(Test-GarageServerWpm $state.ServerShm){
            $fix=@(Sync-GarageServerDesired (Get-GarageServerSession $state.LocalServer) $state.Desired $catalog $state.Owners)
            if($fix.Count){Set-Status ('Auto für Spieler '+($fix -join ', ')+' erneut gesetzt (Retry/Checkpoint).') $C.Ok}
        }else{
            foreach($slot in @($state.Owners.Keys)){
                $held=$state.Owners[$slot]
                if($null -eq $held.PageSeq){
                    # A late attach after fallback needs one publication, with the current binding.
                    $held.PageSeq=Set-GarageOwnedWish $state.ServerShm $state.LocalServer $slot $state.Desired[$slot] $catalog $null 0
                }else{
                    $page=$state.ServerShm.Page
                    $at=$script:GarageSrvSlot+0x20*$slot
                    if(!(Test-GarageOwnedWish $page $held.Server $slot $held.PageSeq $state.Desired[$slot]) -or
                       $page.View.ReadUInt32(8) -ne $state.LocalServer -or $page.View.ReadUInt32($at) -ne 1 -or
                       $page.View.ReadUInt32($at+4) -ne 1){Remove-GarageChoice $slot}
                }
            }
        }
    }catch{Set-Status $_.Exception.Message $C.Bad}
    finally{
        $afterChoice=Get-GarageChoicePhase
        if($afterChoice -ceq 'pending'){Set-GarageWho 'Fahrzeugwahl pausiert'}
        if($beforeChoice -and $afterChoice -cne $beforeChoice){
            if(!$afterChoice){Set-GarageWho 'Fahrzeugwahl nicht bestätigt'}
            if($beforeMessage -ceq $script:GarageStatusRaw){
                if(!$afterChoice){Set-Status 'Bitte das gewünschte Auto im Rennen erneut übernehmen.' $C.Bad}
                elseif($afterChoice -ceq 'pending'){Set-Status 'Warte auf Bestätigung. Lass die Garage offen.' $C.Accent}
                else{Set-Status 'Fahrzeugwahl wieder bestätigt.' $C.Ok}
            }
        }
        Update-GarageComparison
        if($sourceTimer){
            $nextInterval=if(!$RelayOnly -and $state.Parked.Count){200}else{1000}
            if($sourceTimer.Interval -ne $nextInterval){$sourceTimer.Interval=$nextInterval}
        }
    }
})
$form.Add_Shown({Update-Identity;$timer.Start()})
$form.Add_FormClosing({$timer.Stop()})
[void]$form.ShowDialog()
