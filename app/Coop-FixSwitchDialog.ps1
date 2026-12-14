#requires -Version 7.0
# Launcher-Abschnitt "Experimentelle Fixes" und Knopf "Diagnose exportieren" (Claude 25.11.2026).
# Wird von Connect-Coop.ps1 nach Coop-FixSwitch.ps1 eingebunden (fix_switch_launcher_edits.py) und nutzt dessen
# $C, $font, Get-CoopText und $script:Mode. Der Fix-Abschnitt ist nur in Paketen mit Version '*-EXPERIMENT' sichtbar.
# Haken = Fix aktiv; die abgeschalteten Buchstaben gehen beim Start als -FixOff an Start-Coop.ps1. Gaeste koennen die
# Server-Buchstaben nicht aendern (der Server laeuft nur beim Host). Gespeichert wird mit den anderen persoenlichen
# Einstellungen in launcher.json (FixOff, FixKnown).
$script:CoopFixSwitchTexts=@{
    en=@{
        FixSwitches='Experimental fixes …';FixSwitchesTitle='Experimental fixes (this PC)'
        FixSwitchesHint='Ticked = fix active. Applies from the next start. Both players should pick the same game fixes. Server fixes only work through the host.'
        FixSwitchesStatus='On: {0}  ·  Off: {1}';FixSwitchesNone='none';FixSwitchesEmpty='(empty, all on)'
        FixSwitchesHostEnv='THERUN_FIX_OFF – game: {0}  ·  server: {1}';FixSwitchesGuestEnv='THERUN_FIX_OFF – game: {0}  ·  server fixes: set by the host'
        FixSwitchesSolo='Solo: the co-op fixes are not loaded in this mode.';FixSwitchesEnvFound='Note: THERUN_FIX_OFF={0} is set on this PC. For the letters listed here the launcher choice applies.'
        FixSwitchesAllOff='All new fixes off';FixSwitchesRecommended='Recommendation for a first test';FixSwitchesCancel='Cancel'
        FixSwitchOn='active';FixSwitchOff='off';FixSwitchHostOnly='host only'
        FixSwitchNeedsI='off (needs I)';FixSwitchesCoupling='W only works together with the host server fix I: if the host switches I off, the start switches W off here, too.'
        FixSwitchNeedsG='off (needs G)';FixSwitchesCouplingG5Host='G off: the start switches server fix 5 off, too (in 1.51, 5 puts the host on the hero slot #7, that needs G). Players 3 and 4 then start as without 5.'
        FixSwitchesCouplingG5Guest='G off: if the host has 5 on, your car stands in front of the host hero''s garage exit in 1.51 (rear-end risk). Keep G on, or the host switches G and 5 off.'
        DiagnosticsExport='Export diagnostics for the test …';DiagnosticsExportTitle='Diagnostics export'
        DiagnosticsExportDumps="{0} crash dump(s) found ({1} MB). Add them to the test bundle?`n`nDumps contain game memory (for example player names and IP addresses). Nothing is uploaded; you decide who gets the ZIP."
        DiagnosticsExportDone="Local test bundle created:`n{0}`n`nOpen the folder?";DiagnosticsExportFailed='Diagnostics export failed: {0}';DiagnosticsExportMissing='Coop-FixSwitchExport.ps1 is missing from this package.'
    }
    de=@{
        FixSwitches='Experimentelle Fixes …';FixSwitchesTitle='Experimentelle Fixes (dieser PC)'
        FixSwitchesHint='Haken = Fix aktiv. Gilt ab dem nächsten Start. Beide Spieler sollten dieselben Spiel-Fixes wählen. Server-Fixes wirken nur über den Host.'
        FixSwitchesStatus='Aktiv: {0}  ·  Aus: {1}';FixSwitchesNone='keine';FixSwitchesEmpty='(leer, alles an)'
        FixSwitchesHostEnv='THERUN_FIX_OFF – Spiel: {0}  ·  Server: {1}';FixSwitchesGuestEnv='THERUN_FIX_OFF – Spiel: {0}  ·  Server-Fixes legt der Host fest'
        FixSwitchesSolo='Solo: Die Koop-Fixes sind in diesem Modus nicht geladen.';FixSwitchesEnvFound='Hinweis: THERUN_FIX_OFF={0} ist auf diesem PC gesetzt. Für die Buchstaben hier gilt die Auswahl im Launcher.'
        FixSwitchesAllOff='Alle neuen Fixes aus';FixSwitchesRecommended='Empfehlung für den ersten Test';FixSwitchesCancel='Abbrechen'
        FixSwitchOn='aktiv';FixSwitchOff='aus';FixSwitchHostOnly='nur Host'
        FixSwitchNeedsI='aus (braucht I)';FixSwitchesCoupling='W wirkt nur zusammen mit dem Host-Server-Fix I: Schaltet der Host I ab, schaltet der Start W hier ebenfalls ab.'
        FixSwitchNeedsG='aus (braucht G)';FixSwitchesCouplingG5Host='G aus: Der Start schaltet den Server-Fix 5 mit ab (5 setzt den Host in 1.51 auf den Heldenplatz #7, das braucht G). Spieler 3 und 4 starten dann wie ohne 5.'
        FixSwitchesCouplingG5Guest='G aus: Hat der Host 5 an, steht dein Auto in 1.51 vor der Garagen-Ausfahrt des Host-Helden (Auffahrgefahr). G anlassen oder der Host schaltet G und 5 ab.'
        DiagnosticsExport='Diagnose für den Test exportieren …';DiagnosticsExportTitle='Diagnose-Export'
        DiagnosticsExportDumps="{0} Absturz-Dump(s) gefunden ({1} MB). Mit ins Testpaket legen?`n`nDumps enthalten Speicherinhalte des Spiels (z. B. Spielernamen, IP-Adressen). Nichts wird hochgeladen; du entscheidest, wem du das ZIP gibst."
        DiagnosticsExportDone="Lokales Testpaket erstellt:`n{0}`n`nOrdner öffnen?";DiagnosticsExportFailed='Diagnose-Export fehlgeschlagen: {0}';DiagnosticsExportMissing='Coop-FixSwitchExport.ps1 fehlt im Paket.'
    }
}
foreach($fixLanguage in 'en','de'){foreach($fixKey in $script:CoopFixSwitchTexts[$fixLanguage].Keys){$script:CoopStrings[$fixLanguage][$fixKey]=$script:CoopFixSwitchTexts[$fixLanguage][$fixKey]}}

function Get-CoopFixSwitchDescription($Entry){if($script:CoopLanguage -eq 'de'){return [string]$Entry.De};return [string]$Entry.En}
function Get-CoopFixSwitchListText([string]$Letters){if($Letters){return $Letters};return (Get-CoopText FixSwitchesNone)}
# 06.12.2026 (FIX-TOOLTIPS-2026-12-06.md): Tooltip je Zeile. Oben die Erklaerung fuer Spieler (HelpDe/HelpEn im Katalog von
# Coop-FixSwitch.ps1, Texte aus fix_switch_help.py), darunter die volle Zeile als "Details:" (lange Zeilen wie C schneidet der
# Dialog ab). Ein Katalog ohne Help-Felder (aelteres Paket) zeigt nur die Zeile. Umbruch nach Woertern, sonst waere der Tooltip
# so breit wie der Bildschirm. Haken, die die Rolle nicht aendern darf (Gast: Server-Fixes), sind deaktiviert; Windows schickt
# ihnen keine Mausereignisse, dort zeigt der Rollbereich den Tooltip (Update-CoopFixSwitchDisabledTip).
$script:CoopFixSwitchTipWidth=72
function Get-CoopFixSwitchHelp($Entry){
    $key=if($script:CoopLanguage -eq 'de'){'HelpDe'}else{'HelpEn'}
    if($Entry -is [Collections.IDictionary] -and $Entry.Contains($key)){return [string]$Entry[$key]}
    return ''
}
function Format-CoopFixSwitchWrap([AllowEmptyString()][AllowNull()][string]$Text,[int]$Width=$script:CoopFixSwitchTipWidth){
    $lines=New-Object Collections.Generic.List[string];$line=''
    foreach($word in @(([string]$Text) -split '\s+'|Where-Object{$_})){
        if($line -and ($line.Length+1+$word.Length) -gt $Width){$lines.Add($line);$line=$word}
        elseif($line){$line+=' '+$word}else{$line=$word}
    }
    if($line){$lines.Add($line)}
    return ($lines -join "`n")
}
function Get-CoopFixSwitchTooltip($Entry){
    $row=Get-CoopFixSwitchDescription $Entry;$help=Get-CoopFixSwitchHelp $Entry
    if(!$help -or $help -ceq $row){return (Format-CoopFixSwitchWrap ($Entry.Letter+'  –  '+$row))}
    return (Format-CoopFixSwitchWrap $help)+"`n`n"+(Format-CoopFixSwitchWrap ('Details: '+$row))
}
# Deaktivierter Haken unter dem Punkt (Koordinaten des Rollbereichs, wie MouseMove sie liefert) -> Buchstabe und Tooltip, sonst $null.
function Get-CoopFixSwitchDisabledTip($Dialog,[Drawing.Point]$Point){
    foreach($letter in $Dialog.Boxes.Keys){
        $box=$Dialog.Boxes[$letter]
        if(!$box.Enabled -and $box.Bounds.Contains($Point)){return [ordered]@{Letter=$letter;Text=$Dialog.Tip.GetToolTip($box)}}
    }
    return $null
}
function Update-CoopFixSwitchDisabledTip($Dialog,[AllowNull()]$Point){
    $hit=if($null -ne $Point){Get-CoopFixSwitchDisabledTip $Dialog $Point}else{$null}
    if($hit -and $hit.Letter -cne $Dialog.TipLetter){$Dialog.TipLetter=$hit.Letter;$Dialog.Tip.Show($hit.Text,$Dialog.RowsPanel,($Point.X+14),($Point.Y+20),$Dialog.Tip.AutoPopDelay)}
    elseif(!$hit -and $Dialog.TipLetter){$Dialog.TipLetter=$null;$Dialog.Tip.Hide($Dialog.RowsPanel)}
}
# Zwei Zeilen fuer den Hauptdialog (Rolle Host/Guest/Solo).
function Get-CoopFixSwitchSummaryText([AllowEmptyString()][string]$Off,[string]$Role,[AllowEmptyString()][AllowNull()][string]$Inherited){
    if($Role -eq 'Solo'){return (Get-CoopText FixSwitchesSolo)}
    $starterRole=if($Role -eq 'Guest'){'Guest'}else{'Host'}
    $environment=Get-CoopFixSwitchEnvironment -Role $starterRole -FixOff (ConvertTo-CoopFixOffArgument $Off) -Inherited $Inherited -Experiment $true
    $lists=Get-CoopFixSwitchLists $Off $(if($starterRole -eq 'Guest'){'Client'}else{'All'})
    $game=if($environment.Client){$environment.Client}else{Get-CoopText FixSwitchesEmpty}
    $line=Get-CoopText FixSwitchesStatus -Values @((Get-CoopFixSwitchListText $lists.Active),(Get-CoopFixSwitchListText $lists.Off))
    if($starterRole -eq 'Guest'){return $line+"`n"+(Get-CoopText FixSwitchesGuestEnv -Values @($game))}
    $server=if($environment.Server){$environment.Server}else{Get-CoopText FixSwitchesEmpty}
    return $line+"`n"+(Get-CoopText FixSwitchesHostEnv -Values @($game,$server))
}

# Hauptfenster: Knopf + Statuszeilen (nur Experiment) und Diagnose-Knopf, links oben ueber dem Partner-Knopf.
function Initialize-CoopFixSwitchControls{
    param([Parameter(Mandatory)]$Form,[Parameter(Mandatory)][string]$PackageDirectory,[Parameter(Mandatory)][string]$LauncherFile,[Parameter(Mandatory)][string]$StateRoot)
    $script:CoopFixSwitchesEnabled=Test-CoopFixSwitchPackage $PackageDirectory
    $setting=Read-CoopFixSwitchSetting $LauncherFile
    $script:CoopFixOff=[string]$setting.Off;$script:CoopFixSource=[string]$setting.Source
    $script:CoopFixInherited=[string][Environment]::GetEnvironmentVariable($script:CoopFixSwitchVariable,'Process')
    $script:CoopFixOwner=$Form;$script:CoopFixPackage=$PackageDirectory;$script:CoopFixStateRoot=$StateRoot
    $button=[Windows.Forms.Button]::new();$button.Location='20,20';$button.Size='340,31';$button.FlatStyle='Flat';$button.FlatAppearance.BorderColor=$C.Edge;$button.BackColor=$C.Field;$button.ForeColor=$C.Text
    $status=New-Object Windows.Forms.Label;$status.Location=New-Object Drawing.Point(20,54);$status.Size=New-Object Drawing.Size(340,42);$status.ForeColor=$C.Text;$status.BackColor=[Drawing.Color]::Transparent
    $status.Font=New-Object Drawing.Font('Segoe UI',8.5)
    $export=[Windows.Forms.Button]::new();$export.Location='20,100';$export.Size='340,31';$export.FlatStyle='Flat';$export.FlatAppearance.BorderColor=$C.Edge;$export.BackColor=$C.Field;$export.ForeColor=$C.Text
    $button.Visible=$script:CoopFixSwitchesEnabled;$status.Visible=$script:CoopFixSwitchesEnabled
    $Form.Controls.Add($button);$Form.Controls.Add($status);$Form.Controls.Add($export)
    $script:CoopFixButton=$button;$script:CoopFixStatus=$status;$script:CoopFixExportButton=$export
    $button.Add_Click({
        $built=New-CoopFixSwitchDialog -Off $script:CoopFixOff -Role $script:Mode
        try{if($built.Form.ShowDialog($script:CoopFixOwner) -eq 'OK'){$script:CoopFixOff=Get-CoopFixSwitchDialogOff $built;Update-CoopFixSwitchSummary}}finally{$built.Form.Dispose()}
    })
    $export.Add_Click({Invoke-CoopFixSwitchLauncherExport})
    Update-CoopFixSwitchSummary
}
function Update-CoopFixSwitchSummary{
    if($null -eq $script:CoopFixButton){return}
    $role=if($script:Mode -in @('Host','Guest','Solo')){$script:Mode}else{'Host'}
    $script:CoopFixButton.Text=Get-CoopText FixSwitches;$script:CoopFixExportButton.Text=Get-CoopText DiagnosticsExport
    $script:CoopFixButton.Enabled=($role -ne 'Solo')
    $script:CoopFixStatus.Text=Get-CoopFixSwitchSummaryText $script:CoopFixOff $role $script:CoopFixInherited
}

# 29.11.2026 (31 Codes): Die Zeilen liegen in einem Rollbereich. Er ist hoechstens so hoch, dass das ganze Fenster in den
# Arbeitsbereich des Bildschirms passt (1080p mit Taskleiste: etwa 1032 px), mindestens 8 Zeilen; nur dann erscheint eine
# Bildlaufleiste (das Fenster wird dafuer etwas breiter). Rein: Pixelwerte des Fensterinhalts, ohne Fenster.
$script:CoopFixSwitchDialogChrome=48   # Titelleiste + Rahmen eines FixedDialog (grosszuegig, auch bei 125 % Skalierung)
function Get-CoopFixSwitchDialogLayout([int]$Rows,[int]$WorkingHeight,[int]$ScrollBarWidth=17){
    $top=66;$step=30;$footer=120;$width=660
    $full=$Rows*$step
    $room=[Math]::Max(8*$step,$WorkingHeight-$script:CoopFixSwitchDialogChrome-$top-$footer-16)
    $view=[Math]::Min($full,$room-($room%$step))   # ganze Zeilen
    $scroll=$view -lt $full
    return [ordered]@{Top=$top;Step=$step;Rows=$Rows;RowsHeight=$full;ViewHeight=$view;Scroll=$scroll
                      Width=$(if($scroll){$width+$ScrollBarWidth+4}else{$width});ClientHeight=($top+$view+$footer);WorkingHeight=$WorkingHeight}
}
function Get-CoopFixSwitchWorkingHeight($Owner){
    try{
        $screen=if($Owner){[Windows.Forms.Screen]::FromControl($Owner)}else{[Windows.Forms.Screen]::PrimaryScreen}
        return [int]$screen.WorkingArea.Height
    }catch{return 1032}
}

# Dialog bauen (ohne ihn zu zeigen). Rueckgabe (Hashtable, liegt auch im Tag jedes Hakens): Fenster, Haken und
# Zustandszeilen je Buchstabe.
function New-CoopFixSwitchDialog{
    param([AllowEmptyString()][string]$Off='',[string]$Role='Host',[int]$WorkingHeight=0)
    $states=ConvertTo-CoopFixSwitchStates $Off
    if($WorkingHeight -le 0){$WorkingHeight=Get-CoopFixSwitchWorkingHeight $script:CoopFixOwner}
    $layout=Get-CoopFixSwitchDialogLayout @($script:CoopFixSwitchCatalog).Count $WorkingHeight ([Windows.Forms.SystemInformation]::VerticalScrollBarWidth)
    $top=$layout.Top;$step=$layout.Step;$bottom=$top+$layout.ViewHeight
    $dialog=New-Object Windows.Forms.Form;$dialog.Text=Get-CoopText FixSwitchesTitle;$dialog.ClientSize=New-Object Drawing.Size($layout.Width,$layout.ClientHeight)
    $dialog.FormBorderStyle='FixedDialog';$dialog.MaximizeBox=$false;$dialog.MinimizeBox=$false;$dialog.StartPosition='CenterParent'
    $dialog.BackColor=[Drawing.Color]::FromArgb(18,18,22);$dialog.ForeColor=$C.Text;$dialog.Font=$font
    $hint=New-Object Windows.Forms.Label;$hint.Text=Get-CoopText FixSwitchesHint;$hint.Location=New-Object Drawing.Point(16,10);$hint.Size=New-Object Drawing.Size(628,50);$hint.ForeColor=$C.Muted
    $dialog.Controls.Add($hint)
    # 29.11.: Rollbereich fuer die Zeilen (AutoScroll nur, wenn nicht alle hineinpassen)
    $rowsPanel=New-Object Windows.Forms.Panel;$rowsPanel.Location=New-Object Drawing.Point(0,$top);$rowsPanel.Size=New-Object Drawing.Size($layout.Width,$layout.ViewHeight)
    $rowsPanel.AutoScroll=[bool]$layout.Scroll;$rowsPanel.BackColor=[Drawing.Color]::Transparent
    $dialog.Controls.Add($rowsPanel)
    $boxes=[ordered]@{};$labels=[ordered]@{};$y=0;$tip=New-Object Windows.Forms.ToolTip;$tip.AutoPopDelay=20000   # Review 26.11. Befund 4: full text of long rows (C)
    foreach($entry in $script:CoopFixSwitchCatalog){
        $box=New-Object Windows.Forms.CheckBox;$box.Text=$entry.Letter+'  –  '+(Get-CoopFixSwitchDescription $entry);$box.Location=New-Object Drawing.Point(16,$y);$box.Size=New-Object Drawing.Size(480,26)
        $box.ForeColor=$C.Text;$box.BackColor=[Drawing.Color]::Transparent;$box.Checked=[bool]$states[$entry.Letter];$tip.SetToolTip($box,(Get-CoopFixSwitchTooltip $entry))
        $box.Enabled=($Role -eq 'Host') -or ($Role -eq 'Guest' -and $entry.Side -eq 'Client')
        $state=New-Object Windows.Forms.Label;$state.Location=New-Object Drawing.Point(500,($y+4));$state.Size=New-Object Drawing.Size(144,22);$state.BackColor=[Drawing.Color]::Transparent;$tip.SetToolTip($state,$tip.GetToolTip($box))
        $rowsPanel.Controls.Add($box);$rowsPanel.Controls.Add($state);$boxes[$entry.Letter]=$box;$labels[$entry.Letter]=$state;$y+=$step
    }
    $environment=New-Object Windows.Forms.Label;$environment.Location=New-Object Drawing.Point(16,($bottom+6));$environment.Size=New-Object Drawing.Size(628,22);$environment.ForeColor=$C.Accent
    $note=New-Object Windows.Forms.Label;$note.Location=New-Object Drawing.Point(16,($bottom+30));$note.Size=New-Object Drawing.Size(628,36);$note.ForeColor=$C.Muted;$note.Font=New-Object Drawing.Font('Segoe UI',8.5)
    $inherited=[string][Environment]::GetEnvironmentVariable($script:CoopFixSwitchVariable,'Process')
    if($inherited){$note.Text=Get-CoopText FixSwitchesEnvFound -Values @($inherited)}
    elseif($Role -eq 'Guest' -and (Get-CoopFixSwitchEntry 'W') -and (Get-CoopFixSwitchEntry 'I')){$note.Text=Get-CoopText FixSwitchesCoupling}   # Review 25.11. Befund 4
    $allOff=New-Object Windows.Forms.Button;$allOff.Text=Get-CoopText FixSwitchesAllOff;$allOff.Location=New-Object Drawing.Point(16,($bottom+74));$allOff.Size=New-Object Drawing.Size(190,32);$allOff.FlatStyle='Flat';$allOff.BackColor=$C.Field
    $recommended=New-Object Windows.Forms.Button;$recommended.Text=Get-CoopText FixSwitchesRecommended;$recommended.Location=New-Object Drawing.Point(212,($bottom+74));$recommended.Size=New-Object Drawing.Size(236,32);$recommended.FlatStyle='Flat';$recommended.BackColor=$C.Field
    $ok=New-Object Windows.Forms.Button;$ok.Text='OK';$ok.DialogResult='OK';$ok.Location=New-Object Drawing.Point(454,($bottom+74));$ok.Size=New-Object Drawing.Size(90,32);$ok.FlatStyle='Flat';$ok.BackColor=$C.Accent;$ok.ForeColor=[Drawing.Color]::Black
    $cancel=New-Object Windows.Forms.Button;$cancel.Text=Get-CoopText FixSwitchesCancel;$cancel.DialogResult='Cancel';$cancel.Location=New-Object Drawing.Point(550,($bottom+74));$cancel.Size=New-Object Drawing.Size(94,32);$cancel.FlatStyle='Flat';$cancel.BackColor=$C.Field
    $dialog.Controls.AddRange(@($environment,$note,$allOff,$recommended,$ok,$cancel));$dialog.AcceptButton=$ok;$dialog.CancelButton=$cancel
    $built=@{Form=$dialog;Role=$Role;Boxes=$boxes;States=$labels;Environment=$environment;Note=$note;AllOff=$allOff;Recommended=$recommended;Ok=$ok;Cancel=$cancel
             RowsPanel=$rowsPanel;Layout=$layout;Tip=$tip;TipLetter=$null}
    foreach($box in $boxes.Values){$box.Tag=$built;$box.Add_CheckedChanged({param($sender,$e)Update-CoopFixSwitchDialog $sender.Tag})}
    $rowsPanel.Tag=$built;$rowsPanel.Add_MouseMove({param($sender,$e)Update-CoopFixSwitchDisabledTip $sender.Tag $e.Location});$rowsPanel.Add_MouseLeave({param($sender,$e)Update-CoopFixSwitchDisabledTip $sender.Tag $null})   # 06.12.: Tooltip auch ueber deaktivierten Haken
    $allOff.Tag=$built;$allOff.Add_Click({param($sender,$e)Set-CoopFixSwitchDialogAll $sender.Tag $false})
    $recommended.Tag=$built;$recommended.Add_Click({param($sender,$e)Set-CoopFixSwitchDialogRecommended $sender.Tag})
    Update-CoopFixSwitchDialog $built
    return $built
}
function Get-CoopFixSwitchDialogOff($Dialog){
    $states=[ordered]@{};foreach($letter in $Dialog.Boxes.Keys){$states[$letter]=[bool]$Dialog.Boxes[$letter].Checked}
    return ConvertFrom-CoopFixSwitchStates $states
}
function Update-CoopFixSwitchDialog($Dialog){
    foreach($letter in $Dialog.Boxes.Keys){
        $box=$Dialog.Boxes[$letter];$label=$Dialog.States[$letter]
        $text=Get-CoopText $(if($box.Checked){'FixSwitchOn'}else{'FixSwitchOff'})
        if(!$box.Enabled -and (Get-CoopFixSwitchEntry $letter).Side -eq 'Server'){$text+=' · '+(Get-CoopText FixSwitchHostOnly)}
        # Review 25.11. (Befund 4): W gehoert zu I; ist I beim Host aus, schaltet der Start W ab (Add-CoopFixSwitchCoupling)
        $needsI=$letter -eq 'W' -and $box.Checked -and $Dialog.Role -eq 'Host' -and $Dialog.Boxes.Contains('I') -and !$Dialog.Boxes['I'].Checked
        if($needsI){$text=Get-CoopText FixSwitchNeedsI}
        # 03.12. (KOPPLUNG-G5-2026-12-03.md): 5 gehoert zu G; ist G beim Host aus, schaltet der Start 5 ab (Add-CoopFixSwitchServerCoupling)
        $needsG=$letter -eq '5' -and $box.Checked -and $Dialog.Role -eq 'Host' -and $Dialog.Boxes.Contains('G') -and !$Dialog.Boxes['G'].Checked
        if($needsG){$text=Get-CoopText FixSwitchNeedsG}
        $label.Text=$text;$label.ForeColor=$(if($box.Checked -and !$needsI -and !$needsG){$C.Accent}else{$C.Muted})
    }
    if($null -eq $Dialog.NoteBase){$Dialog.NoteBase=[string]$Dialog.Note.Text}   # 03.12.: Hinweis vom Bau des Fensters
    $Dialog.Note.Text=Get-CoopFixSwitchDialogNote $Dialog
    $off=Get-CoopFixSwitchDialogOff $Dialog
    if($Dialog.Role -eq 'Solo'){$Dialog.Environment.Text=Get-CoopText FixSwitchesSolo}
    else{$Dialog.Environment.Text=(Get-CoopFixSwitchSummaryText $off $Dialog.Role ([Environment]::GetEnvironmentVariable($script:CoopFixSwitchVariable,'Process'))).Split("`n")[1]}
}
# 03.12.2026 (KOPPLUNG-G5-2026-12-03.md): G abgewaehlt -> Hinweis zur G/5-Kopplung. Host mit 5 an: der Start schaltet 5 ab.
# Gast: die Server-Auswahl kennt erst der Start (Host-Antwort), deshalb immer der Hinweis auf 5 beim Host. Sonst der Hinweis vom
# Bau des Fensters (geerbte THERUN_FIX_OFF bzw. beim Gast die W/I-Kopplung).
function Get-CoopFixSwitchDialogNote($Dialog){
    $boxes=$Dialog.Boxes
    if($boxes.Contains('G') -and $boxes.Contains('5') -and !$boxes['G'].Checked){
        if($Dialog.Role -eq 'Guest'){return (Get-CoopText FixSwitchesCouplingG5Guest)}
        if($Dialog.Role -eq 'Host' -and $boxes['5'].Checked){return (Get-CoopText FixSwitchesCouplingG5Host)}
    }
    return [string]$Dialog.NoteBase
}
# "Alle neuen Fixes aus" (bzw. alle an): nur Haken, die diese Rolle aendern darf.
function Set-CoopFixSwitchDialogAll($Dialog,[bool]$Active){foreach($box in $Dialog.Boxes.Values){if($box.Enabled){$box.Checked=$Active}};Update-CoopFixSwitchDialog $Dialog}
function Set-CoopFixSwitchDialogRecommended($Dialog){
    $recommended=ConvertTo-CoopFixSwitchStates $script:CoopFixSwitchDefaultOff
    foreach($letter in $Dialog.Boxes.Keys){if($Dialog.Boxes[$letter].Enabled){$Dialog.Boxes[$letter].Checked=[bool]$recommended[$letter]}}
    Update-CoopFixSwitchDialog $Dialog
}

# Was die Rueckfrage abdeckt: Absturz-Dumps und das letzte Absturzdiagnose-ZIP aus dem Probelauf (-DryRun).
function Get-CoopFixSwitchConsentSummary($Plan){
    $items=@(@($Plan.Report.CrashDumps.Found)+@($Plan.Report.CrashDumps.CrashDiagnostics)|Where-Object {$null -ne $_})
    $bytes=0L;foreach($item in $items){$bytes+=[long]$item.Bytes}
    return [ordered]@{Items=$items.Count;Megabytes=[int][Math]::Ceiling($bytes/1MB)}
}
# Diagnose-Export aus dem Launcher: Dumps nur nach Rueckfrage, sonst wie Diagnose-Exportieren.cmd.
function Invoke-CoopFixSwitchLauncherExport{
    $title=Get-CoopText DiagnosticsExportTitle
    try{
        $tool=Join-Path (Join-Path $script:CoopFixPackage 'app') 'Coop-FixSwitchExport.ps1'
        if(!(Test-Path -LiteralPath $tool -PathType Leaf)){throw (Get-CoopText DiagnosticsExportMissing)}
        $game=if($null -ne $directory){$directory.Text.Trim().Trim('"')}else{''}
        $common=@{PackageDirectory=$script:CoopFixPackage;StateDirectory=$script:CoopFixStateRoot;Quiet=$true}
        if($game){$common.GameDirectory=$game}
        $consent=Get-CoopFixSwitchConsentSummary (& $tool @common -DryRun -CrashDumps Skip)
        $mode='Skip'
        if($consent.Items){
            $answer=[Windows.Forms.MessageBox]::Show((Get-CoopText DiagnosticsExportDumps -Values @($consent.Items,$consent.Megabytes)),$title,'YesNoCancel','Question')
            if($answer -eq 'Cancel'){return}
            if($answer -eq 'Yes'){$mode='Include'}
        }
        $script:CoopFixOwner.UseWaitCursor=$true
        try{$result=& $tool @common -CrashDumps $mode}finally{$script:CoopFixOwner.UseWaitCursor=$false}
        if([Windows.Forms.MessageBox]::Show((Get-CoopText DiagnosticsExportDone -Values @($result.Path)),$title,'YesNo','Information') -eq 'Yes'){
            [void][Diagnostics.Process]::Start((Join-Path $env:SystemRoot 'explorer.exe'),('/select,"'+$result.Path+'"'))
        }
    }catch{[void][Windows.Forms.MessageBox]::Show((Get-CoopText DiagnosticsExportFailed -Values @($_.Exception.Message)),$title)}
}

# -ValidateForm: Zustand ohne Fenster (Tests). Haken als Buchstabenfolgen, damit die JSON-Tiefe klein bleibt.
function Get-CoopFixSwitchFormState{
    $dialogs=[ordered]@{}
    foreach($role in 'Host','Guest'){
        $probe=New-CoopFixSwitchDialog -Off $script:CoopFixOff -Role $role
        try{
            $checked='';$enabled='';foreach($letter in $probe.Boxes.Keys){if($probe.Boxes[$letter].Checked){$checked+=$letter};if($probe.Boxes[$letter].Enabled){$enabled+=$letter}}
            $state=[ordered]@{Title=$probe.Form.Text;Checked=$checked;Enabled=$enabled;Off=(Get-CoopFixSwitchDialogOff $probe);Environment=$probe.Environment.Text
                              Rows=@($probe.Boxes.Values|ForEach-Object{$_.Text});Tips=@($probe.Boxes.Values|ForEach-Object{$probe.Tip.GetToolTip($_)});States=@($probe.States.Values|ForEach-Object{$_.Text});AllOffText=$probe.AllOff.Text;RecommendedText=$probe.Recommended.Text;Note=$probe.Note.Text
                              # 29.11.: Geometrie (Fenster passt in den Arbeitsbereich, Rollbereich nur bei Bedarf)
                              FormHeight=$probe.Form.Height;ClientHeight=$probe.Form.ClientSize.Height;WorkingHeight=$probe.Layout.WorkingHeight
                              ViewHeight=$probe.RowsPanel.Height;RowsHeight=$probe.Layout.RowsHeight;Scroll=$probe.RowsPanel.AutoScroll
                              LastRowBottom=(@($probe.Boxes.Values|ForEach-Object{$_.Bottom})|Measure-Object -Maximum).Maximum;OkBottom=$probe.Ok.Bottom}
            Set-CoopFixSwitchDialogAll $probe $false;$state.AllOff=Get-CoopFixSwitchDialogOff $probe;$state.AllOffEnvironment=$probe.Environment.Text
            Set-CoopFixSwitchDialogRecommended $probe;$state.Recommended=Get-CoopFixSwitchDialogOff $probe
            $dialogs[$role]=$state
        }finally{$probe.Form.Dispose()}
    }
    $summaries=[ordered]@{};foreach($role in 'Host','Guest','Solo'){$summaries[$role]=Get-CoopFixSwitchSummaryText $script:CoopFixOff $role $script:CoopFixInherited}
    return [ordered]@{Enabled=[bool]$script:CoopFixSwitchesEnabled;Off=$script:CoopFixOff;Source=$script:CoopFixSource;Letters=(Get-CoopFixSwitchLetters);
                      Button=$script:CoopFixButton.Text;ButtonEnabled=$script:CoopFixButton.Enabled;Status=$script:CoopFixStatus.Text;Export=$script:CoopFixExportButton.Text;
                      Argument=(ConvertTo-CoopFixOffArgument $script:CoopFixOff);Summaries=$summaries;Dialogs=$dialogs}
}
