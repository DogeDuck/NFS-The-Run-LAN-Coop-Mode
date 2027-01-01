#requires -Version 7.0
# Koop-Launcher: Host oder Beitreten, Name, Host-IP (wird gemerkt), Spielordner, Host-Optionen.
# Autoauswahl entfaellt hier: das Garage-Fenster oeffnet sich mit dem Spiel.
# Hintergrundbild (optional, nicht im Paket): %LOCALAPPDATA%\TheRunStoryCoop\launcher-background.jpg|png
param([switch]$CheckOnly,[switch]$ValidateForm,[switch]$CarChoiceOnly,[string]$Screenshot,[ValidateSet('auto','de','en','ru','es','pt')][string]$Language='auto',[string]$StateDirectory)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Coop-Language.ps1')
. (Join-Path $PSScriptRoot 'Coop-MusicMix.ps1')
. (Join-Path $PSScriptRoot 'Coop-HudAlpha.ps1')
. (Join-Path $PSScriptRoot 'Coop-Graphics.ps1')
. (Join-Path $PSScriptRoot 'Coop-ItalianStatus.ps1')
. (Join-Path $PSScriptRoot 'Coop-ItalianImport.ps1')
. (Join-Path $PSScriptRoot 'Coop-ItalianDialog.ps1')
. (Join-Path $PSScriptRoot 'Coop-LauncherSettings.ps1')   # 10.12.2026 (v0.7.20, launcher_settings_edits)
. (Join-Path $PSScriptRoot 'Coop-UserData.ps1')
. (Join-Path $PSScriptRoot 'Coop-LaunchPreflight.ps1')
. (Join-Path $PSScriptRoot 'Coop-RepairDialog.ps1')
. (Join-Path $PSScriptRoot 'Coop-SessionTools.ps1')
$stateRoot=if($StateDirectory){[IO.Path]::GetFullPath($StateDirectory)}else{Get-CoopPersonalStateRoot}
$script:CoopLanguage=Get-CoopLanguage $Language $stateRoot
$starter=Join-Path $PSScriptRoot 'Start-Coop.ps1'
if(!(Test-Path -LiteralPath $starter)){throw (Get-CoopText MissingStarter)}
# 26.11.2026 (Virenschutz): the session starts with -File Start-CoopFromLauncher.ps1 and single arguments instead of
# an encoded command. The start command below is still assembled as text; here it is only parsed, never run: after the
# starter path every element must be a parameter name or a constant. Values go as -Name:value (a nickname may start with -).
function ConvertTo-CoopLaunchArguments([string]$Command,[string]$Starter){
    $tokens=$null;$errors=$null
    $ast=[Management.Automation.Language.Parser]::ParseInput($Command,[ref]$tokens,[ref]$errors)
    $commands=@($ast.FindAll({param($node)$node -is [Management.Automation.Language.CommandAst]},$true))
    if($errors.Count -or $commands.Count -ne 1){throw 'Start command unreadable / Startbefehl unlesbar.'}
    $elements=@($commands[0].CommandElements)
    if($commands[0].InvocationOperator -ne 'Ampersand' -or $elements.Count -lt 1 -or $elements[0] -isnot [Management.Automation.Language.StringConstantExpressionAst] -or $elements[0].Value -ne $Starter){throw 'Start command unreadable / Startbefehl unlesbar.'}
    $result=New-Object 'System.Collections.Generic.List[string]'
    for($i=1;$i -lt $elements.Count;$i++){
        $element=$elements[$i]
        if($element -isnot [Management.Automation.Language.CommandParameterAst] -or $element.Argument){throw 'Start command unreadable / Startbefehl unlesbar.'}
        $next=if($i+1 -lt $elements.Count){$elements[$i+1]}else{$null}
        if($next -and $next -isnot [Management.Automation.Language.CommandParameterAst]){
            if($next -isnot [Management.Automation.Language.ConstantExpressionAst]){throw 'Start command unreadable / Startbefehl unlesbar.'}
            $result.Add('-'+$element.ParameterName+':'+[string]$next.Value);$i++
        }else{$result.Add('-'+$element.ParameterName)}
    }
    return ,$result.ToArray()
}
$launcherFile=Join-Path $stateRoot 'launcher.json'
# 25.11.2026: Experimentelle Fixes (THERUN_FIX_OFF) und Diagnose-Testpaket (fix_switch_launcher_edits)
. (Join-Path $PSScriptRoot 'Coop-FixSwitch.ps1')
. (Join-Path $PSScriptRoot 'Coop-FixSwitchDialog.ps1')
$script:PartnerKeyChoices=@('F1','F2','F3','F4','F5','F6','F7','F8','F9','F10','F11','F12','OFF')   # THERUN_PARTNER_KEY (B1)



function Read-LauncherState{
    # Only the setup's Open launcher button overrides a remembered folder.
    $setupPackage=$env:THERUN_SETUP_PACKAGE
    $env:THERUN_SETUP_PACKAGE=$null
    $j=$null
    $s=[ordered]@{Role='Host';Nickname='CoopHost';HostIp='';GameDirectory='';MaxPlayers=2;Difficulty=1;MemeNames=$false;AutoUpdate=$true;ShowServerWindow=$false;MusicMix=$true;MusicMixApplied='';HudAlpha='Original';HudAlphaApplied='';DiagnosticsEnabled=$false;CatchUp='60';PartnerKey='F6'}
    foreach($key in $script:CoopGraphicsKeys){$s[$key]=$script:CoopGraphicsDefaults[$key]}
    $more=ConvertTo-CoopLauncherSettingsState $null;foreach($key in $more.Keys){$s[$key]=$more[$key]}   # 10.12.2026 (v0.7.20, launcher_settings_edits)
    try{
        if(Test-Path -LiteralPath $launcherFile){
            $j=Get-Content -LiteralPath $launcherFile -Raw -Encoding utf8|ConvertFrom-Json
            if($j.Role -in @('Host','Guest','Solo')){$s.Role=[string]$j.Role}
            if($j.Nickname -match '^[A-Za-z0-9_-]{1,16}$'){$s.Nickname=[string]$j.Nickname}
            if($j.HostIp -is [string]){$s.HostIp=$j.HostIp}
            if($j.GameDirectory -is [string]){$s.GameDirectory=$j.GameDirectory}
            $limit=0
            if([int]::TryParse([string]$j.MaxPlayers,[ref]$limit) -and $limit -ge 1 -and $limit -le 4){$s.MaxPlayers=$limit}
            if($j.ShowServerWindow -is [bool]){$s.ShowServerWindow=$j.ShowServerWindow}
            if($j.PSObject.Properties.Name -contains 'MemeNames' -and $j.MemeNames -is [bool]){$s.MemeNames=$j.MemeNames}
            if($j.PSObject.Properties.Name -contains 'Difficulty'){
                $level=0;if([int]::TryParse([string]$j.Difficulty,[ref]$level) -and $level -ge 0 -and $level -le 3){$s.Difficulty=$level}
            }
            if($j.AutoUpdate -is [bool]){$s.AutoUpdate=$j.AutoUpdate}
            if($j.DiagnosticsEnabled -is [bool]){$s.DiagnosticsEnabled=$j.DiagnosticsEnabled}
            if($j.MusicMix -is [bool]){$s.MusicMix=$j.MusicMix}
            if($j.MusicMixApplied -in @('Target','Original')){$s.MusicMixApplied=[string]$j.MusicMixApplied}
            if($j.HudAlpha -in @('Original','Dim','Clear')){$s.HudAlpha=[string]$j.HudAlpha}
            if($j.HudAlphaApplied -in @('Original','Dim','Clear')){$s.HudAlphaApplied=[string]$j.HudAlphaApplied}
            if($j.CatchUp -is [string] -and $j.CatchUp -cin @('60','90','120','off')){$s.CatchUp=$j.CatchUp}
            if([string]$j.PartnerKey -cin $script:PartnerKeyChoices){$s.PartnerKey=[string]$j.PartnerKey}
            $graphics=ConvertTo-CoopGraphicsSettings $j
            foreach($key in $script:CoopGraphicsKeys){$s[$key]=$graphics[$key]}
            $more=ConvertTo-CoopLauncherSettingsState $j;foreach($key in $more.Keys){$s[$key]=$more[$key]}   # 10.12.2026 (v0.7.20, launcher_settings_edits)
        }
        $package=[IO.Path]::GetDirectoryName($PSScriptRoot)
        if($setupPackage -and $setupPackage -ieq $package){
            $s.GameDirectory=[IO.Path]::GetDirectoryName($package)
        }elseif(!$s.GameDirectory){$old=Join-Path $stateRoot 'settings.json';if(Test-Path -LiteralPath $old){$s.GameDirectory=(Get-Content -LiteralPath $old -Raw|ConvertFrom-Json).GameDirectory}}
        Merge-CoopPersonalIniDefaults $s $j
    }catch{}
    return $s
}
function Save-LauncherState($s){
    $copy=[ordered]@{}
    if($s -is [System.Collections.IDictionary]){foreach($key in $s.Keys){$copy[$key]=$s[$key]}}else{foreach($property in $s.PSObject.Properties){$copy[$property.Name]=$property.Value}}
    $s=$copy
    if($null -ne $difficultyBox){$s['Difficulty']=[int]$difficultyBox.SelectedIndex}
    if($null -ne $memeNames){$s['MemeNames']=[bool]$memeNames.Checked}
    if($null -ne $autoUpdates){$s['AutoUpdate']=[bool]$autoUpdates.Checked}
    if($null -ne $diagnosticsBox){$s['DiagnosticsEnabled']=[bool]$diagnosticsBox.Checked}
    # Persoenlich: Musik-Mix an/aus und der zuletzt vom Launcher gesetzte Audiozustand.
    if($null -ne $musicMix){$s['MusicMix']=[bool]$musicMix.Checked}
    if($null -ne $script:MusicMixApplied){$s['MusicMixApplied']=[string]$script:MusicMixApplied}
    # Persoenlich: HUD-Tacho-Hintergrund (Original/Dim/Clear) und der zuletzt vom Launcher gesetzte UI.sb-Zustand.
    if($script:HudAlpha -in @('Original','Dim','Clear')){$s['HudAlpha']=[string]$script:HudAlpha}
    if($script:HudAlphaApplied -in @('Original','Dim','Clear','')){$s['HudAlphaApplied']=[string]$script:HudAlphaApplied}
    # Persoenlich: Taste "Zum Partner" (B1), geht beim Start als THERUN_PARTNER_KEY an das Spiel.
    if($script:CatchUp -cin @('60','90','120','off')){$s['CatchUp']=$script:CatchUp}
    if($script:PartnerKey -cin $script:PartnerKeyChoices){$s['PartnerKey']=[string]$script:PartnerKey}
    # Persoenlich (25.11.): abgeschaltete experimentelle Fixes und die dabei bekannten Buchstaben (neue bekommen die Empfehlung).
    if($script:CoopFixSwitchesEnabled){$s['FixOff']=[string]$script:CoopFixOff;$s['FixKnown']=Get-CoopFixSwitchLetters;$s['FixPreset']=ConvertTo-CoopFixOffLetters $script:CoopFixSwitchDefaultOff}   # 08.12.: Vorauswahl beim Speichern (FixPreset)
    # Persoenlich: Grafik-Werte fuer die Definitive-Edition-INI.
    if($null -ne $script:Graphics){foreach($key in $script:CoopGraphicsKeys){$s[$key]=[int]$script:Graphics[$key]}}
    foreach($pair in @(@($assistsBox,'DisablePlayerAssists'),@($photoBox,'AlwaysShowPhotoMode'),@($borderlessBox,'Borderless'),@($standingsBox,'HideStandings'))){if($null -ne $pair[0]){$s[$pair[1]]=[bool]$pair[0].Checked}};if($null -ne $script:HostFavorites){$s['HostFavorites']=@($script:HostFavorites)}   # 10.12.2026 (v0.7.20, launcher_settings_edits)
    if(!(Test-Path -LiteralPath $stateRoot)){[void](New-Item -ItemType Directory -Path $stateRoot)}
    Merge-CoopJsonObject $launcherFile $s
}
function Get-LauncherBackground{
    foreach($ext in '.jpg','.jpeg','.png','.bmp'){$p=Join-Path $stateRoot ('launcher-background'+$ext);if(Test-Path -LiteralPath $p){return $p}}
    return $null
}

$state=Read-LauncherState
# Maschinenlesbare Pruefausgaben (Tools/Tests) immer UTF-8, unabhaengig von der Konsolen-Codepage (z.B. cp850).
function Set-LauncherCheckOutputEncoding{if([Console]::IsOutputRedirected){try{[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)}catch{}}}
if($CheckOnly){Set-LauncherCheckOutputEncoding}
if($CheckOnly){[ordered]@{Status='configuration-check-only';Language=$script:CoopLanguage;Fields=@('Host','Guest','Solo','HostIp','Nickname','GameDirectory','MaxPlayers','Difficulty','Traffic','AutoUpdate','ShowServerWindow','MusicMix','Graphics','Language','HudAlpha','DiagnosticsEnabled','SessionOverview','Repair');Preferences=$state;Port=25200;CarChoiceOnly=[bool]$CarChoiceOnly;DifficultyControlAvailable=$true;StartsGame=$false}|ConvertTo-Json -Depth 5;return}
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
[Windows.Forms.Application]::EnableVisualStyles()
$script:Labels=@{}
$C=@{Text=[Drawing.Color]::FromArgb(240,240,240);Muted=[Drawing.Color]::FromArgb(185,185,190);Accent=[Drawing.Color]::FromArgb(235,125,30)
     Panel=[Drawing.Color]::FromArgb(235,14,14,17);Field=[Drawing.Color]::FromArgb(32,32,36);Edge=[Drawing.Color]::FromArgb(80,80,86)}
$font=New-Object Drawing.Font('Segoe UI',10)

$form=New-Object Windows.Forms.Form
$form.Text=Get-CoopText Title;$form.ClientSize=New-Object Drawing.Size(800,590)
$form.FormBorderStyle='FixedSingle';$form.MaximizeBox=$false;$form.StartPosition='CenterScreen';$form.Font=$font
$form.BackColor=[Drawing.Color]::FromArgb(18,18,22);$form.BackgroundImageLayout='Zoom'
$bgPath=Get-LauncherBackground
function Set-Background([string]$Path){
    $bytes=[IO.File]::ReadAllBytes($Path);$stream=[IO.MemoryStream]::new($bytes,$false)
    try{$source=[Drawing.Image]::FromStream($stream);try{$replacement=[Drawing.Bitmap]::new($source)}finally{$source.Dispose()}}finally{$stream.Dispose()}
    $old=$form.BackgroundImage;$form.BackgroundImage=$replacement;if($old){$old.Dispose()}
    $form.Invalidate()
}
if($bgPath){try{Set-Background $bgPath}catch{}}
$form.Add_Paint({param($s,$e)
    if(!$form.BackgroundImage){
        $r=$form.ClientRectangle
        $b=New-Object Drawing.Drawing2D.LinearGradientBrush($r,[Drawing.Color]::FromArgb(40,32,26),[Drawing.Color]::FromArgb(12,12,16),35)
        $e.Graphics.FillRectangle($b,$r);$b.Dispose()
    }
})

# Halbtransparente Karte rechts: alle Eingaben gut lesbar auf dunklem Grund.
$card=New-Object Windows.Forms.Panel;$card.Location=New-Object Drawing.Point(380,15);$card.Size=New-Object Drawing.Size(405,560);$card.BackColor=$C.Panel
$form.Controls.Add($card)
$sessionButton=[Windows.Forms.Button]::new();$sessionButton.Location='20,235';$sessionButton.Size='210,31';$sessionButton.FlatStyle='Flat';$sessionButton.BackColor=$C.Field;$sessionButton.ForeColor=$C.Text;$form.Controls.Add($sessionButton)
$repairButton=[Windows.Forms.Button]::new();$repairButton.Location='20,272';$repairButton.Size='210,31';$repairButton.FlatStyle='Flat';$repairButton.BackColor=$C.Field;$repairButton.ForeColor=$C.Text;$form.Controls.Add($repairButton)
$diagnosticsBox=[Windows.Forms.CheckBox]::new();$diagnosticsBox.Location='20,307';$diagnosticsBox.Size='215,30';$diagnosticsBox.ForeColor=$C.Text;$diagnosticsBox.BackColor=[Drawing.Color]::Transparent;$diagnosticsBox.Checked=[bool]$state.DiagnosticsEnabled;$form.Controls.Add($diagnosticsBox)
function New-Label([string]$Text,[int]$X,[int]$Y,[int]$W=340,$Color=$C.Muted,[float]$Size=9.5,[switch]$Bold){
    $l=New-Object Windows.Forms.Label;$l.Text=$Text;if($Text -and $script:CoopStrings.en.ContainsKey($Text)){$script:Labels[$Text]=$l;$l.Text=Get-CoopText $Text};$l.Location=New-Object Drawing.Point($X,$Y);$l.Size=New-Object Drawing.Size($W,22)
    $l.ForeColor=$Color;$l.BackColor=[Drawing.Color]::Transparent
    $l.Font=New-Object Drawing.Font('Segoe UI',$Size,$(if($Bold){[Drawing.FontStyle]::Bold}else{[Drawing.FontStyle]::Regular}))
    $card.Controls.Add($l);return $l
}
function New-Box([int]$X,[int]$Y,[int]$W){
    $b=New-Object Windows.Forms.TextBox;$b.Location=New-Object Drawing.Point($X,$Y);$b.Size=New-Object Drawing.Size($W,26)
    $b.BackColor=$C.Field;$b.ForeColor=$C.Text;$b.BorderStyle='FixedSingle';$card.Controls.Add($b);return $b
}
function New-FlatButton([string]$Text,[int]$X,[int]$Y,[int]$W,[int]$H=30){
    $b=New-Object Windows.Forms.Button;$b.Text=$Text;$b.Location=New-Object Drawing.Point($X,$Y);$b.Size=New-Object Drawing.Size($W,$H)
    $b.FlatStyle='Flat';$b.FlatAppearance.BorderColor=$C.Edge;$b.BackColor=$C.Field;$b.ForeColor=$C.Text;$card.Controls.Add($b);return $b
}
function Set-On($b,[bool]$on){$b.BackColor=if($on){$C.Accent}else{$C.Field};$b.ForeColor=if($on){[Drawing.Color]::Black}else{$C.Text}}

[void](New-Label 'Story' 20 16 340 $C.Accent 9 -Bold)
[void](New-Label 'Need for Speed: The Run' 20 36 340 $C.Text 15 -Bold)
[void](New-Label 'Language' 20 72 190)
$languageBox=New-Object Windows.Forms.ComboBox;$languageBox.DropDownStyle='DropDownList';$languageBox.Location=New-Object Drawing.Point(230,69);$languageBox.Size=New-Object Drawing.Size(155,28)
$languageBox.BackColor=$C.Field;$languageBox.ForeColor=$C.Text;$languageBox.FlatStyle='Flat'
[void]$languageBox.Items.AddRange([object[]](Get-CoopUiLanguageNames));$card.Controls.Add($languageBox)
$languageBox.SelectedIndex=Get-CoopUiLanguageIndex $script:CoopLanguage
$btnHost=New-FlatButton '' 20 111 115 35
$btnJoin=New-FlatButton '' 145 111 115 35
$btnSolo=New-FlatButton '' 270 111 115 35
[void](New-Label 'Nickname' 20 157)
$nickname=New-Box 20 181 365
$lblIp=New-Label 'HostIp' 20 218
$ip=New-Box 20 242 263
$findHost=New-FlatButton '' 290 241 95 28
[void](New-Label 'GameDirectory' 20 279)
$directory=New-Box 20 303 263
$browse=New-FlatButton '' 290 302 95 28
$lblOptions=New-Label 'HostOptions' 20 343 340 $C.Accent 8.5 -Bold
$lblMax=New-Label 'MaxPlayers' 20 370 110
$maxPlayers=New-Object Windows.Forms.NumericUpDown;$maxPlayers.Location=New-Object Drawing.Point(130,368);$maxPlayers.Size=New-Object Drawing.Size(56,26)
$maxPlayers.Minimum=1;$maxPlayers.Maximum=4;$maxPlayers.BackColor=$C.Field;$maxPlayers.ForeColor=$C.Text;$card.Controls.Add($maxPlayers)
$showServer=New-Object Windows.Forms.CheckBox;$showServer.Text='Serverfenster anzeigen';$showServer.Location=New-Object Drawing.Point(200,369);$showServer.Size=New-Object Drawing.Size(190,26)
$showServer.ForeColor=$C.Text;$showServer.BackColor=[Drawing.Color]::Transparent;$card.Controls.Add($showServer)
$memeNames=New-Object Windows.Forms.CheckBox;$memeNames.Location=New-Object Drawing.Point(20,433);$memeNames.Size=New-Object Drawing.Size(365,24)
$memeNames.ForeColor=$C.Text;$memeNames.BackColor=[Drawing.Color]::Transparent;$card.Controls.Add($memeNames)
$hint=New-Label '' 20 458 365 $C.Muted 8.5;$hint.Size=New-Object Drawing.Size(365,48)
$start=New-FlatButton '' 20 510 270 35;$start.BackColor=$C.Accent;$start.ForeColor=[Drawing.Color]::Black;$start.Font=New-Object Drawing.Font('Segoe UI',10.5,[Drawing.FontStyle]::Bold)
$bgButton=New-FlatButton '' 300 510 85 35
$form.AcceptButton=$start
$difficulty=New-Label 'Difficulty' 20 407 110 $C.Muted 9
$difficultyBox=New-Object Windows.Forms.ComboBox
$difficultyBox.DropDownStyle='DropDownList';$difficultyBox.Location=New-Object Drawing.Point(130,404);$difficultyBox.Size=New-Object Drawing.Size(255,28)
$difficultyBox.BackColor=$C.Field;$difficultyBox.ForeColor=$C.Text;$difficultyBox.FlatStyle='Flat';$card.Controls.Add($difficultyBox)
[void]$difficultyBox.Items.AddRange(@('Easy','Normal','Hard','Extreme'));$difficultyBox.SelectedIndex=[int]$state.Difficulty
$trafficLabel=New-Label '' 24 369 304 $C.Muted 9
$trafficLabel.Name='trafficLabel'
$trafficBox=[Windows.Forms.ComboBox]::new()
$trafficBox.Name='trafficBox';$trafficBox.DropDownStyle='DropDownList'
$trafficBox.BackColor=$C.Field;$trafficBox.ForeColor=$C.Text;$trafficBox.FlatStyle='Flat'
$card.Controls.Add($trafficBox)
$memeNames.Checked=[bool]$state.MemeNames

$nickname.Text=$state.Nickname;$ip.Text=[string]$state.HostIp;$directory.Text=[string]$state.GameDirectory
$maxPlayers.Value=[Math]::Min(4,[Math]::Max(1,[int]$state.MaxPlayers));$showServer.Checked=[bool]$state.ShowServerWindow
$script:Mode=if($state.Role -in @('Host','Guest','Solo')){$state.Role}else{'Host'}
$script:IsHost=($script:Mode -eq 'Host')
$script:AutomaticNickname=($state.Nickname -in @('CoopHost','CoopGuest',''))
# Musik-Mix: persoenlicher Schalter fuer alle Modi (Standard an), links ueber dem Update-Bereich.
$script:MusicMixApplied=[string]$state.MusicMixApplied
$musicMix=New-Object Windows.Forms.CheckBox;$musicMix.Location=New-Object Drawing.Point(20,412);$musicMix.Size=New-Object Drawing.Size(340,30)
$musicMix.ForeColor=$C.Text;$musicMix.BackColor=[Drawing.Color]::Transparent;$musicMix.Checked=[bool]$state.MusicMix;$form.Controls.Add($musicMix)
# Grafik: persoenliche DE-Werte (Standard = ausgeliefertes Profil), Fenster ueber dem Musik-Mix-Schalter.
$script:Graphics=ConvertTo-CoopGraphicsSettings $state
# HUD: persoenlicher Asset-Schalter (Standard Original), links ueber dem Grafik-Knopf.
$script:HudAlpha=[string]$state.HudAlpha;$script:HudAlphaApplied=[string]$state.HudAlphaApplied
$hudLabel=New-Object Windows.Forms.Label;$hudLabel.Location=New-Object Drawing.Point(20,341);$hudLabel.Size=New-Object Drawing.Size(150,24);$hudLabel.ForeColor=$C.Text;$hudLabel.BackColor=[Drawing.Color]::Transparent;$form.Controls.Add($hudLabel)
$hudBox=New-Object Windows.Forms.ComboBox;$hudBox.DropDownStyle='DropDownList';$hudBox.Location=New-Object Drawing.Point(170,338);$hudBox.Size=New-Object Drawing.Size(190,28)
$hudBox.BackColor=$C.Field;$hudBox.ForeColor=$C.Text;$hudBox.FlatStyle='Flat';$form.Controls.Add($hudBox)
# Kleines Beispielbild der gewaehlten Stufe (hud-previews\<Stufe>.png im Paket; fehlt es, bleibt das Feld leer).
$hudPreview=New-Object Windows.Forms.PictureBox;$hudPreview.Location=New-Object Drawing.Point(240,240);$hudPreview.Size=New-Object Drawing.Size(120,93);$hudPreview.SizeMode='Zoom';$hudPreview.BackColor=[Drawing.Color]::Transparent;$form.Controls.Add($hudPreview)
function Update-HudPreview{$file=Join-Path (Join-Path $PSScriptRoot 'hud-previews') ($(if($script:HudAlpha -in @('Dim','Clear')){$script:HudAlpha}else{'Original'})+'.png');$old=$hudPreview.Image;$hudPreview.Image=$null;if($old){$old.Dispose()};if(Test-Path -LiteralPath $file){try{$bytes=[IO.File]::ReadAllBytes($file);$hudPreview.Image=[Drawing.Image]::FromStream([IO.MemoryStream]::new($bytes))}catch{}}}
function Update-HudChoices{$index=[Math]::Max(0,[Array]::IndexOf([string[]]@('Original','Dim','Clear'),[string]$script:HudAlpha));$hudBox.Items.Clear();foreach($choice in 'HudOriginal','HudDim','HudClear'){[void]$hudBox.Items.Add((Get-CoopText $choice))};$hudBox.SelectedIndex=$index;$hudLabel.Text=Get-CoopText HudAlpha}
Update-HudChoices
$hudBox.Add_SelectedIndexChanged({if($hudBox.SelectedIndex -ge 0){$script:HudAlpha=@('Original','Dim','Clear')[$hudBox.SelectedIndex];Update-HudPreview}})
Update-HudPreview
# Persoenlich (17.11.2026): Taste "Zum Partner" (B1) und Knopf fuer die Partner-Anzeige (B2), links ueber der Sitzungsuebersicht.
$script:PartnerKey=[string]$state.PartnerKey
$partnerWindowButton=[Windows.Forms.Button]::new();$partnerWindowButton.Location='20,160';$partnerWindowButton.Size='340,31';$partnerWindowButton.FlatStyle='Flat';$partnerWindowButton.FlatAppearance.BorderColor=$C.Edge;$partnerWindowButton.BackColor=$C.Field;$partnerWindowButton.ForeColor=$C.Text;$form.Controls.Add($partnerWindowButton)
$partnerKeyLabel=New-Object Windows.Forms.Label;$partnerKeyLabel.Location=New-Object Drawing.Point(20,201);$partnerKeyLabel.Size=New-Object Drawing.Size(150,24);$partnerKeyLabel.ForeColor=$C.Text;$partnerKeyLabel.BackColor=[Drawing.Color]::Transparent;$form.Controls.Add($partnerKeyLabel)
$partnerKeyBox=New-Object Windows.Forms.ComboBox;$partnerKeyBox.DropDownStyle='DropDownList';$partnerKeyBox.Location=New-Object Drawing.Point(170,198);$partnerKeyBox.Size=New-Object Drawing.Size(190,28)
$partnerKeyBox.BackColor=$C.Field;$partnerKeyBox.ForeColor=$C.Text;$partnerKeyBox.FlatStyle='Flat';$form.Controls.Add($partnerKeyBox)
function Update-PartnerKeyChoices{$index=[Math]::Max(0,[Array]::IndexOf([string[]]$script:PartnerKeyChoices,[string]$script:PartnerKey));$partnerKeyBox.Items.Clear();foreach($choice in $script:PartnerKeyChoices){[void]$partnerKeyBox.Items.Add($(if($choice -eq 'OFF'){Get-CoopText PartnerKeyOff}else{$choice}))};$partnerKeyBox.SelectedIndex=$index;$partnerKeyLabel.Text=Get-CoopText PartnerKey;$partnerWindowButton.Text=Get-CoopText PartnerWindow}
Update-PartnerKeyChoices
$partnerKeyBox.Add_SelectedIndexChanged({if($partnerKeyBox.SelectedIndex -ge 0){$script:PartnerKey=$script:PartnerKeyChoices[$partnerKeyBox.SelectedIndex]}})
$partnerWindowButton.Add_Click({
    # Read-only partner display (Partner-Fenster.ps1); never touches the game's memory for writing.
    try{
        $partnerScript=Join-Path $PSScriptRoot 'Partner-Fenster.ps1'
        if(!(Test-Path -LiteralPath $partnerScript)){throw (Get-CoopText PartnerWindowMissing)}
        $partnerInfo=[Diagnostics.ProcessStartInfo]::new((Join-Path $PSHOME 'pwsh.exe'));$partnerInfo.UseShellExecute=$false;$partnerInfo.CreateNoWindow=$true
        foreach($arg in @('-NoProfile','-STA','-File',$partnerScript,'-Language',$script:CoopLanguage)){$partnerInfo.ArgumentList.Add($arg)}   # policy of the start is inherited (TheRunCoop-Starter.exe starts with RemoteSigned)
        [void][Diagnostics.Process]::Start($partnerInfo)
    }catch{[void][Windows.Forms.MessageBox]::Show($_.Exception.Message,(Get-CoopText Title))}
})
Initialize-CoopFixSwitchControls -Form $form -PackageDirectory (Split-Path -Parent $PSScriptRoot) -LauncherFile $launcherFile -StateRoot $stateRoot   # 25.11.: Experimentelle Fixes + Diagnose-Knopf, links oben
$graphicsButton=New-Object Windows.Forms.Button;$graphicsButton.Location=New-Object Drawing.Point(20,374);$graphicsButton.Size=New-Object Drawing.Size(340,32)
$graphicsButton.FlatStyle='Flat';$graphicsButton.FlatAppearance.BorderColor=$C.Edge;$graphicsButton.BackColor=$C.Field;$graphicsButton.ForeColor=$C.Text;$form.Controls.Add($graphicsButton)
function Get-GraphicsChoiceText([string]$Key,[int]$Value){
    switch($Key){
        'FPSLimit'{if($Value -lt 0){return Get-CoopText GraphicsUncapped};return [string]$Value}
        'ShadowmapResolution'{if($Value -lt 0){return Get-CoopText GraphicsGame};return [string]$Value}
        'ShadowmapViewDistance'{if($Value -eq 200){return '200 ('+(Get-CoopText GraphicsGame)+')'};return [string]$Value}
        'AnisotropicFiltering'{return [string]$Value+'x'}
        'ForceFov'{if($Value -le 0){return (Get-CoopText GraphicsGame)+' (48°)'};return [string]$Value+'°'}
    }
}
function Update-GraphicsButton{$graphicsButton.Text=Get-CoopText GraphicsButton -Values @((Get-GraphicsChoiceText 'FPSLimit' $script:Graphics.FPSLimit))}
# Baut das Grafik-Fenster (ohne es zu zeigen); Rueckgabe Fenster und Auswahlfelder.
function New-GraphicsDialog([int]$RefreshRate=0){
    $dialog=New-Object Windows.Forms.Form;$dialog.Text=Get-CoopText GraphicsTitle;$dialog.ClientSize=New-Object Drawing.Size(420,404)
    $dialog.FormBorderStyle='FixedDialog';$dialog.MaximizeBox=$false;$dialog.MinimizeBox=$false;$dialog.StartPosition='CenterParent'
    $dialog.BackColor=[Drawing.Color]::FromArgb(18,18,22);$dialog.ForeColor=$C.Text;$dialog.Font=$font
    $boxes=[ordered]@{};$y=16
    foreach($key in $script:CoopGraphicsKeys){
        $label=New-Object Windows.Forms.Label;$label.Text=Get-CoopText ('Graphics'+$key);$label.Location=New-Object Drawing.Point(16,($y+3));$label.Size=New-Object Drawing.Size(190,24);$label.ForeColor=$C.Muted
        $box=New-Object Windows.Forms.ComboBox;$box.DropDownStyle='DropDownList';$box.Location=New-Object Drawing.Point(210,$y);$box.Size=New-Object Drawing.Size(194,28)
        $box.BackColor=$C.Field;$box.ForeColor=$C.Text;$box.FlatStyle='Flat'
        foreach($choice in $script:CoopGraphicsChoices[$key]){[void]$box.Items.Add((Get-GraphicsChoiceText $key $choice))}
        $box.SelectedIndex=[Array]::IndexOf([int[]]$script:CoopGraphicsChoices[$key],[int]$script:Graphics[$key])
        $dialog.Controls.Add($label);$dialog.Controls.Add($box);$boxes[$key]=$box;$y+=38
    }
    $monitor=if($RefreshRate -gt 1){Get-CoopText GraphicsMonitor -Values @($RefreshRate)}else{''}
    $hintLabel=New-Object Windows.Forms.Label;$hintLabel.Text=Get-CoopText GraphicsHint -Values @($monitor);$hintLabel.Location=New-Object Drawing.Point(16,($y+2));$hintLabel.Size=New-Object Drawing.Size(390,58);$hintLabel.ForeColor=$C.Muted
    $dialog.Controls.Add($hintLabel)
    # Spiel-eigene Grafikoptionen (VSync, Aufloesung, Qualitaet) liegen im Spielstand: nur Hinweis, keine Aenderung.
    $vsyncLabel=New-Object Windows.Forms.Label;$vsyncLabel.Text=Get-CoopText GraphicsVsyncHint;$vsyncLabel.Location=New-Object Drawing.Point(16,($y+62));$vsyncLabel.Size=New-Object Drawing.Size(390,78);$vsyncLabel.ForeColor=$C.Accent
    $dialog.Controls.Add($vsyncLabel)
    $defaults=New-Object Windows.Forms.Button;$defaults.Text=Get-CoopText GraphicsDefaults;$defaults.Location=New-Object Drawing.Point(16,360);$defaults.Size=New-Object Drawing.Size(120,32);$defaults.FlatStyle='Flat';$defaults.BackColor=$C.Field
    $defaults.Add_Click({foreach($key in $script:CoopGraphicsKeys){$boxes[$key].SelectedIndex=[Array]::IndexOf([int[]]$script:CoopGraphicsChoices[$key],[int]$script:CoopGraphicsDefaults[$key])}}.GetNewClosure())
    $ok=New-Object Windows.Forms.Button;$ok.Text='OK';$ok.DialogResult='OK';$ok.Location=New-Object Drawing.Point(198,360);$ok.Size=New-Object Drawing.Size(100,32);$ok.FlatStyle='Flat';$ok.BackColor=$C.Accent;$ok.ForeColor=[Drawing.Color]::Black
    $cancel=New-Object Windows.Forms.Button;$cancel.Text=Get-CoopText GraphicsCancel;$cancel.DialogResult='Cancel';$cancel.Location=New-Object Drawing.Point(304,360);$cancel.Size=New-Object Drawing.Size(100,32);$cancel.FlatStyle='Flat';$cancel.BackColor=$C.Field
    $dialog.Controls.AddRange(@($defaults,$ok,$cancel));$dialog.AcceptButton=$ok;$dialog.CancelButton=$cancel
    return [pscustomobject]@{Form=$dialog;Boxes=$boxes;Hint=$hintLabel;VsyncHint=$vsyncLabel}
}
$graphicsButton.Add_Click({
    $built=New-GraphicsDialog (Get-CoopMonitorRefreshRate)
    try{
        if($built.Form.ShowDialog($form) -eq 'OK'){
            $chosen=[ordered]@{};foreach($key in $script:CoopGraphicsKeys){$chosen[$key]=$script:CoopGraphicsChoices[$key][$built.Boxes[$key].SelectedIndex]}
            $script:Graphics=ConvertTo-CoopGraphicsSettings $chosen;Update-GraphicsButton
        }
    }finally{$built.Form.Dispose()}
})
$script:UpdatingNickname=$false
$nickname.Add_TextChanged({if(!$script:UpdatingNickname){$script:AutomaticNickname=$false}})

function Update-Role{
    $script:IsHost=($script:Mode -eq 'Host');$solo=($script:Mode -eq 'Solo')
    Set-On $btnHost ($script:Mode -eq 'Host');Set-On $btnJoin ($script:Mode -eq 'Guest');Set-On $btnSolo $solo
    $ip.Enabled=($script:Mode -eq 'Guest');$lblIp.Enabled=$ip.Enabled;$findHost.Enabled=$ip.Enabled -and !$script:JoinCurrent
    foreach($c in $lblOptions,$lblMax,$maxPlayers,$showServer,$difficulty,$difficultyBox,$trafficLabel,$trafficBox,$memeNames){$c.Visible=$script:IsHost}
    $nickname.Enabled=!$solo
    if(!$solo -and $script:AutomaticNickname){
        $script:UpdatingNickname=$true
        try{$nickname.Text=if($script:IsHost){'CoopHost'}else{'CoopGuest'}}finally{$script:UpdatingNickname=$false}
    }
    $start.Text=Get-CoopText $(if($solo){'StartSolo'}elseif($script:IsHost){'StartHost'}else{'StartGuest'})
    $hint.Text=Get-CoopText $(if($solo){'SoloHint'}elseif($script:IsHost){'HostHint'}else{'GuestHint'})
    $difficulty.Text=Get-CoopText Difficulty
    $trafficIndex=[Math]::Max(0,$trafficBox.SelectedIndex)
    $trafficBox.Items.Clear()
    if($script:CoopLanguage -eq 'de'){
        $trafficLabel.Text='Verkehr (Test)'
        $trafficBox.Items.AddRange(@('Unverändert','Aus','Wenig','Viel','Rushhour'))
    }else{
        $trafficLabel.Text=(@{en='Traffic (test)';ru='Трафик (тест)';es='Tráfico (prueba)';pt='Tráfego (teste)'}[$script:CoopLanguage])
        $trafficBox.Items.AddRange(@((@{en='Unchanged';ru='Без изменений';es='Sin cambios';pt='Sem alterações'}[$script:CoopLanguage]),(@{en='Off';ru='Выкл.';es='Desactivado';pt='Desativado'}[$script:CoopLanguage]),(@{en='Light';ru='Слабый';es='Ligero';pt='Leve'}[$script:CoopLanguage]),(@{en='Heavy';ru='Плотный';es='Intenso';pt='Intenso'}[$script:CoopLanguage]),(@{en='Rush hour';ru='Час пик';es='Hora punta';pt='Hora do rush'}[$script:CoopLanguage])))
    }
    $trafficBox.SelectedIndex=$trafficIndex
    $memeNames.Text=Get-CoopText MemeNames
    Update-CoopFixSwitchSummary
}
function Update-Language {
    $form.Text=Get-CoopText Title
    $sessionButton.Text=Get-CoopText SessionOverview;$repairButton.Text=Get-CoopText RepairFiles;$diagnosticsBox.Text=Get-CoopText DiagnosticsEnabled
    foreach($key in $script:Labels.Keys){$script:Labels[$key].Text=Get-CoopText $key}
    $btnHost.Text=Get-CoopText Host;$btnJoin.Text=Get-CoopText Guest;$btnSolo.Text=Get-CoopText Solo
    $browse.Text=Get-CoopText Browse;$findHost.Text=Get-CoopText FindHost;$showServer.Text=Get-CoopText ShowServer;$bgButton.Text=Get-CoopText Background;$musicMix.Text=Get-CoopText MusicMix;Update-HudChoices;Update-PartnerKeyChoices;Update-GraphicsButton
    $selectedDifficulty=$difficultyBox.SelectedIndex
    $difficultyBox.Items.Clear()
    [void]$difficultyBox.Items.AddRange(@((Get-CoopText DifficultyEasy),(Get-CoopText DifficultyNormal),(Get-CoopText DifficultyHard),(Get-CoopText DifficultyExtreme)))
    $difficultyBox.SelectedIndex=$selectedDifficulty
    if($null -ne $autoUpdates){$autoUpdates.Text=Get-CoopText AutoUpdates;$updateButton.Text=Get-CoopText CheckUpdates}
    Update-Role
}
$languageBox.Add_SelectedIndexChanged({
    if($languageBox.SelectedIndex -lt 0){return}
    $script:CoopLanguage=Get-CoopUiLanguageCode $languageBox.SelectedIndex
    Update-Language
    try{Save-CoopLanguage $script:CoopLanguage $stateRoot}catch{[void][Windows.Forms.MessageBox]::Show($_.Exception.Message,(Get-CoopText Title))}
})
$btnHost.Add_Click({$script:Mode='Host';Update-Role})
$btnJoin.Add_Click({$script:Mode='Guest';Update-Role})
$btnSolo.Add_Click({$script:Mode='Solo';Update-Role})
$browse.Add_Click({
    $dialog=New-Object Windows.Forms.OpenFileDialog
    try{$dialog.Title=Get-CoopText ChooseExe;$dialog.Filter=Get-CoopText ExeFilter;if($dialog.ShowDialog() -eq 'OK'){$directory.Text=[IO.Path]::GetDirectoryName($dialog.FileName)}}finally{$dialog.Dispose()}
})
$bgButton.Add_Click({
    $dialog=New-Object Windows.Forms.OpenFileDialog
    try{
        $dialog.Title=Get-CoopText ChooseBackground;$dialog.Filter=Get-CoopText ImageFilter
        if($dialog.ShowDialog() -eq 'OK'){
            # Decode before replacing previous local files; release all file handles.
            Set-Background $dialog.FileName
            if(!(Test-Path -LiteralPath $stateRoot)){[void](New-Item -ItemType Directory -Path $stateRoot)}
            $target=Join-Path $stateRoot ('launcher-background'+[IO.Path]::GetExtension($dialog.FileName).ToLowerInvariant())
            if([IO.Path]::GetFullPath($dialog.FileName) -ne [IO.Path]::GetFullPath($target)){Copy-Item -LiteralPath $dialog.FileName -Destination $target -Force}
            foreach($old in Get-ChildItem -LiteralPath $stateRoot -Filter 'launcher-background.*' -File){if($old.FullName -ne $target){Remove-Item -LiteralPath $old.FullName}}
        }
    }catch{[Windows.Forms.MessageBox]::Show($_.Exception.Message,(Get-CoopText BackgroundTitle))|Out-Null}finally{$dialog.Dispose()}
})
Update-Language

# Updates run in a hidden worker; slow/offline GitHub never blocks the form.
$updatePanel=New-Object Windows.Forms.Panel
$updatePanel.Location=New-Object Drawing.Point(15,446);$updatePanel.Size=New-Object Drawing.Size(345,138)
$updatePanel.BackColor=[Drawing.Color]::Transparent;$form.Controls.Add($updatePanel)
$autoUpdates=New-Object Windows.Forms.CheckBox
$autoUpdates.Location=New-Object Drawing.Point(5,70);$autoUpdates.Size=New-Object Drawing.Size(335,32)
$autoUpdates.ForeColor=$C.Text;$autoUpdates.BackColor=[Drawing.Color]::Transparent;$autoUpdates.Checked=[bool]$state.AutoUpdate
$autoUpdates.Text=Get-CoopText AutoUpdates;$updatePanel.Controls.Add($autoUpdates)
$updateButton=New-Object Windows.Forms.Button
$updateButton.Location=New-Object Drawing.Point(5,106);$updateButton.Size=New-Object Drawing.Size(335,31)
$updateButton.FlatStyle='Flat';$updateButton.BackColor=$C.Field;$updateButton.ForeColor=$C.Text;$updateButton.Text=Get-CoopText CheckUpdates
$updatePanel.Controls.Add($updateButton)
$updateStatus=New-Object Windows.Forms.Label
$updateStatus.Location=New-Object Drawing.Point(5,0);$updateStatus.Size=New-Object Drawing.Size(335,62)
$updateStatus.ForeColor=$C.Muted;$updateStatus.BackColor=[Drawing.Color]::Transparent;$updatePanel.Controls.Add($updateStatus)
try{$packageVersion=[string](Get-Content -LiteralPath (Join-Path (Split-Path -Parent $PSScriptRoot) 'package-manifest.json') -Raw -Encoding utf8|ConvertFrom-Json).version}catch{$packageVersion='Development'}
$updateStatus.Text='v'+$packageVersion
$script:UpdateProcess=$null;$script:UpdateResult=$null;$script:UpdateInstalling=$false
function Get-CoopUpdateRecoveryMessage([string]$Status,[string]$Language){
    $column=switch($Language){'de'{0} 'ru'{2} 'es'{3} 'pt'{4} default{1}}
    $messages=@{
        intact=@('Update fehlgeschlagen. Fünf Mod-Dateien unverändert.','Update failed. Five mod files unchanged.',
            'Сбой обновления. Файлы мода не изменены.','Error al actualizar. Archivos del mod sin cambios.',
            'Falha ao atualizar. Arquivos do mod inalterados.')
        recovered=@('Update fehlgeschlagen. Rücknahme geprüft.','Update failed. Mod rollback verified.',
            'Сбой обновления. Файлы мода восстановлены.','Error al actualizar. Archivos del mod restaurados.',
            'Falha ao atualizar. Arquivos do mod restaurados.')
        review=@('Update fehlgeschlagen. Vor dem Start Setup prüfen.','Update failed. Check setup before playing.',
            'Сбой обновления. Проверьте установку перед игрой.','Error. Revisa la instalación antes de jugar.',
            'Erro. Verifique a instalação antes de jogar.')
    }
    return $messages[$Status][$column]
}

function Set-CoopUpdateControls([bool]$Installing){
    if($Installing -eq $script:UpdateInstalling){return}
    if($Installing){
        $script:BeforeUpdateControls=@(foreach($control in $directory,$browse,$repairButton,$start,$toolRemoveButton,$toolItalian){
            if($null -ne $control){[pscustomobject]@{Control=$control;Enabled=$control.Enabled}}
        })
        foreach($row in $script:BeforeUpdateControls){$row.Control.Enabled=$false}
    }else{
        foreach($row in $script:BeforeUpdateControls){$row.Control.Enabled=$row.Enabled}
        $script:BeforeUpdateControls=$null
    }
    $script:UpdateInstalling=$Installing
}
function Start-LauncherUpdate([switch]$Install){
    if($script:UpdateProcess -or $script:UpdateInstalling){return}
    $worker=Join-Path $PSScriptRoot 'Update-Coop.ps1'
    if(!(Test-Path -LiteralPath $worker)){$updateStatus.Text=Get-CoopText UpdateOffline;return}
    if($Install){
        if(@(Get-Process -Name 'Need For Speed The Run','NFSTR_Server' -ErrorAction SilentlyContinue).Count){$updateStatus.Text=Get-CoopText UpdateGameRunning;return}
        if(!$directory.Text.Trim()){$updateStatus.Text=Get-CoopText UpdateChooseGame;return}
    }
    $script:UpdateResult=Join-Path $stateRoot ('Updates\result-'+[Guid]::NewGuid().ToString('N')+'.json')
    $info=[Diagnostics.ProcessStartInfo]::new((Join-Path $PSHOME 'pwsh.exe'))
    $info.UseShellExecute=$false;$info.CreateNoWindow=$true
    $mode=if($Install){'-Install'}else{'-CheckOnly'}
    foreach($arg in @('-NoProfile','-File',$worker,$mode,'-CurrentPackageDirectory',(Split-Path -Parent $PSScriptRoot),'-ResultPath',$script:UpdateResult)){$info.ArgumentList.Add($arg)}
    if($Install){
        try{$script:UpdateGame=[IO.Path]::GetFullPath($directory.Text.Trim().Trim('"')).TrimEnd('\')}
        catch{$updateStatus.Text=Get-CoopText UpdateChooseGame;return}
        $info.ArgumentList.Add('-GameDirectory');$info.ArgumentList.Add($script:UpdateGame)
    }
    Set-CoopUpdateControls ([bool]$Install)
    $updateStatus.Text=Get-CoopText $(if($Install){'UpdateInstalling'}else{'UpdateChecking'})
    $updateButton.Enabled=$false;if($Install){$start.Enabled=$false}
    try{$script:UpdateProcess=[Diagnostics.Process]::Start($info)}
    catch{Set-CoopUpdateControls $false;$updateButton.Enabled=$true;$updateStatus.Text=Get-CoopText UpdateOffline}
}
$updateTimer=New-Object Windows.Forms.Timer;$updateTimer.Interval=400
$updateTimer.Add_Tick({
    if(!$script:UpdateProcess){return}
    if(!(Test-Path -LiteralPath $script:UpdateResult)){
        if($script:UpdateProcess.HasExited){$updateStatus.Text=Get-CoopText UpdateOffline;$updateButton.Enabled=$true;Set-CoopUpdateControls $false;$script:UpdateProcess=$null}
        return
    }
    try{
        $result=Get-Content -LiteralPath $script:UpdateResult -Raw -Encoding utf8|ConvertFrom-Json
        $script:UpdateProcess=$null;$updateButton.Enabled=$true;Set-CoopUpdateControls $false
        switch($result.Status){
            'current' {$updateStatus.Text=Get-CoopText UpdateCurrent}
            'available' {
                $updateStatus.Text=Get-CoopText UpdateAvailable -Values @($result.Version)
                if($autoUpdates.Checked){Start-LauncherUpdate -Install}
            }
            'game-running' {$updateStatus.Text=Get-CoopText UpdateGameRunning}
            'missing-game' {$updateStatus.Text=Get-CoopText UpdateChooseGame}
            'installed' {
                $newPackage=[IO.Path]::GetFullPath([string]$result.PackageDirectory)
                if(!$script:UpdateGame -or $result.Version -cnotmatch '^\d+\.\d+(?:\.\d+)?-TEST\z' -or
                   $newPackage -ine (Join-Path $script:UpdateGame ('TheRun-Coop-v'+$result.Version))){
                    throw 'Updated package differs from the selected target.'
                }
                $directory.Text=$script:UpdateGame
                Save-CoopLanguage $script:CoopLanguage $stateRoot
                Save-LauncherState ([ordered]@{Role=$script:Mode;Nickname=$nickname.Text;HostIp=$ip.Text;GameDirectory=$directory.Text;MaxPlayers=[int]$maxPlayers.Value;ShowServerWindow=$showServer.Checked})
                $info=[Diagnostics.ProcessStartInfo]::new((Join-Path $PSHOME 'pwsh.exe'));$info.UseShellExecute=$false;$info.CreateNoWindow=$true
                foreach($arg in @('-NoProfile','-File',(Join-Path $newPackage 'Connect-Coop.ps1'),'-Language',$script:CoopLanguage)){$info.ArgumentList.Add($arg)}
                [void][Diagnostics.Process]::Start($info);$form.Close()
            }
            'failed' {
                if($result.Recovery -is [string] -and $result.Recovery -cin 'intact','recovered','review'){
                    $updateStatus.Text=Get-CoopUpdateRecoveryMessage $result.Recovery $script:CoopLanguage
                    $script:LauncherTheme.ToolTip.SetToolTip($updateStatus,$updateStatus.Text+[Environment]::NewLine+[string]$result.Error)
                }else{$updateStatus.Text=Get-CoopText UpdateFailed -Values @([string]$result.Error)}
            }
            default {$updateStatus.Text=Get-CoopText UpdateOffline}
        }
    }catch{$updateStatus.Text=Get-CoopText UpdateFailed -Values @($_.Exception.Message);$updateButton.Enabled=$true;Set-CoopUpdateControls $false;$script:UpdateProcess=$null}
})
$updateButton.Add_Click({Start-LauncherUpdate -Install})
$form.Add_Shown({if(!$CarChoiceOnly -and !$ValidateForm){$updateTimer.Start();Start-LauncherUpdate}})
$form.Add_FormClosed({$updateTimer.Stop();$updateTimer.Dispose()})

function Quote-CoopLiteral([string]$Value){return "'"+$Value.Replace("'","''")+"'"}
# Vor jedem Start (Spiel ist geschlossen): Musik-Mix passend setzen. Fehler blockieren den Start nicht.
function Invoke-LauncherMusicMix([string]$Game){
    $form.UseWaitCursor=$true
    try{$script:MusicMixApplied=(Invoke-CoopMusicMix $Game ([bool]$musicMix.Checked) ([string]$script:MusicMixApplied)).State}
    catch{[void][Windows.Forms.MessageBox]::Show((Get-CoopText MusicMixFailed -Values @($_.Exception.Message)),(Get-CoopText Title))}
    finally{$form.UseWaitCursor=$false}
}
# Vor jedem Start (Spiel geschlossen): HUD-Hintergrund in UI.sb passend setzen. Fehler blockieren den Start nicht.
function Invoke-LauncherHudAlpha([string]$Game){
    $form.UseWaitCursor=$true
    try{$script:HudAlphaApplied=(Invoke-CoopHudAlpha $Game ([string]$script:HudAlpha) ([string]$script:HudAlphaApplied)).State}
    catch{[void][Windows.Forms.MessageBox]::Show((Get-CoopText HudAlphaFailed -Values @($_.Exception.Message)),(Get-CoopText Title))}
    finally{$form.UseWaitCursor=$false}
}
# Vor jedem Start: persoenliche Grafikwerte in die DE-INI. Fehler blockieren den Start nicht.
function Invoke-LauncherGraphics([string]$Game){
    try{[void](Set-CoopGraphicsIni $Game $script:Graphics)}
    catch{[void][Windows.Forms.MessageBox]::Show((Get-CoopText GraphicsFailed -Values @($_.Exception.Message)),(Get-CoopText Title))}
}
# 10.12.2026 (v0.7.20, launcher_settings_edits): nach der Grafik die persoenlichen DE-Werte (Fahrhilfen, Fotomodus).
$script:LauncherSettingsGraphicsBase=${function:Invoke-LauncherGraphics}
function Invoke-LauncherGraphics([string]$Game){& $script:LauncherSettingsGraphicsBase $Game;Invoke-LauncherPersonalDe $Game}
function Invoke-LauncherPersonalDe([string]$Game){
    if(!(Test-Path -LiteralPath (Get-CoopDeIniPath $Game) -PathType Leaf)){return}
    $r=Set-CoopDeIniValues $Game (Get-CoopPersonalDeValues ([ordered]@{DisablePlayerAssists=[bool]$assistsBox.Checked;AlwaysShowPhotoMode=[bool]$photoBox.Checked}))
    if(!$r.Ok -or $r.Skipped.Count){[void][Windows.Forms.MessageBox]::Show((Get-CoopText GraphicsFailed -Values @($(if($r.Error){$r.Error}else{'duplicate keys / doppelte Eintraege: '+($r.Skipped -join ', ')}))),(Get-CoopText Title))}
}
$form.Add_FormClosing({
    Reset-LauncherJoin
    if($ValidateForm -or $CarChoiceOnly){return}
    try{
        Save-CoopLanguage $script:CoopLanguage $stateRoot
        Save-LauncherState ([ordered]@{Role=$script:Mode;Nickname=$nickname.Text;HostIp=$ip.Text.Trim();GameDirectory=$directory.Text.Trim().Trim('"');MaxPlayers=[int]$maxPlayers.Value;ShowServerWindow=$showServer.Checked})
    }catch{[void][Windows.Forms.MessageBox]::Show($_.Exception.Message,(Get-CoopText Title))}
})
$start.Add_Click({
 if($script:UpdateInstalling){return}
    Reset-LauncherJoin
    try{
        if($CarChoiceOnly){[Windows.Forms.MessageBox]::Show((Get-CoopText GarageHint),(Get-CoopText GarageTitle))|Out-Null;$form.Close();return}
        if(!$directory.Text.Trim()){throw (Get-CoopText MissingGame)}
        $readiness=Test-CoopLaunchReadiness -GameDirectory $directory.Text.Trim() -PackageDirectory (Split-Path -Parent $PSScriptRoot) -Role $script:Mode -HostAddress $ip.Text.Trim() -Language $script:CoopLanguage
        if(!$readiness.Ready){throw $readiness.Message}
        $game=$readiness.GameDirectory;$directory.Text=$game
if(Test-Path -LiteralPath (Join-Path $game '.Italian-import.lock')){
    if($script:CoopLanguage -eq 'de'){throw 'Italian Pack wird installiert oder wurde unterbrochen. Sicherung behalten. Vor dem Spielstart Installation pruefen.'}
    throw 'Italian Pack import is in progress or was interrupted. Keep the backup and check the installation before playing.'
}
        $italianBuild=try{
            Get-CoopCompatibility (Split-Path -Parent $PSScriptRoot) -GameDirectory $game -Language $script:CoopLanguage
        }catch{
            if($script:Mode -ne 'Solo'){throw}
            @{ItalianStatus='incomplete'}
        }
        if($script:Mode -eq 'Solo'){
            # Einzelspieler mit allen Mods (DE, Musik, Debug-Menue); nur LAN-Tweaks fuer die Sitzung aus.
            if(@(Get-Process -Name 'Need For Speed The Run','NFSTR_Server' -ErrorAction SilentlyContinue).Count){throw (Get-CoopText Running)}
            if($italianBuild.ItalianStatus -ceq 'base'){Invoke-LauncherMusicMix $game}
            Invoke-LauncherHudAlpha $game
            Invoke-LauncherGraphics $game
            Save-CoopLanguage $script:CoopLanguage $stateRoot
            Save-LauncherState ([ordered]@{Role='Solo';Nickname=$nickname.Text;HostIp=$ip.Text.Trim();GameDirectory=$game;MaxPlayers=[int]$maxPlayers.Value;ShowServerWindow=$showServer.Checked})
            $solo=Join-Path $PSScriptRoot 'Start-Solo.ps1'
            $info=New-Object Diagnostics.ProcessStartInfo
            $info.FileName=Join-Path $PSHOME 'pwsh.exe';$info.UseShellExecute=$false;$info.CreateNoWindow=$true
            foreach($argument in @('-NoProfile','-File',$solo,'-GameDirectory',$game,'-Language',$script:CoopLanguage,'-ShowErrorDialog')){[void]$info.ArgumentList.Add($argument)}   # policy of the start is inherited (TheRunCoop-Starter.exe starts with RemoteSigned)
            if($diagnosticsBox.Checked){$info.ArgumentList.Add('-DiagnosticsEnabled')}
            if($borderlessBox.Checked){$info.ArgumentList.Add('-Borderless')}   # 10.12.2026 (v0.7.20, launcher_settings_edits)
            if($nickname.Text -match '^[A-Za-z0-9_-]{1,16}$'){$info.ArgumentList.Add('-Nickname');$info.ArgumentList.Add($nickname.Text)}
            [void][Diagnostics.Process]::Start($info)
            $form.Close();return
        }
        if($nickname.Text -notmatch '^[A-Za-z0-9_-]{1,16}$'){throw (Get-CoopText BadNickname)}
        Assert-CoopLanName $nickname.Text $script:CoopLanguage
        if(@(Get-Process -Name 'Need For Speed The Run','NFSTR_Server' -ErrorAction SilentlyContinue).Count){throw (Get-CoopText Running)}
        $role=if($script:IsHost){'Host'}else{'Guest'}
        $address=if($script:IsHost){'127.0.0.1'}else{$ip.Text.Trim()}
        $parsed=$null
        if(![Net.IPAddress]::TryParse($address,[ref]$parsed) -or $parsed.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork){throw (Get-CoopText BadIp)}
        # Reject the wrong room before applying any personal changes. Start-Coop
        # repeats this immediately before launch to catch a changed lobby.
        if($role -ceq 'Guest'){
            $null=Test-CoopPeerVersion -CheckedStatus $italianBuild.ItalianStatus -PackageDirectory (Split-Path -Parent $PSScriptRoot) -HostAddress $address -Nickname $nickname.Text -GuestStart -Language $script:CoopLanguage
        }
        if($italianBuild.ItalianStatus -ceq 'base'){Invoke-LauncherMusicMix $game}
        Invoke-LauncherHudAlpha $game
        Invoke-LauncherGraphics $game
        Save-CoopLanguage $script:CoopLanguage $stateRoot
        Save-LauncherState ([ordered]@{Role=$role;Nickname=$nickname.Text;HostIp=$ip.Text.Trim();GameDirectory=$game;MaxPlayers=[int]$maxPlayers.Value;ShowServerWindow=$showServer.Checked})
        $command='& {0} -Role {1} -GameDirectory {2} -HostAddress {3} -Nickname {4} -MaxPlayers {5} -Language {6}' -f (Quote-CoopLiteral $starter),(Quote-CoopLiteral $role),(Quote-CoopLiteral $game),(Quote-CoopLiteral $address),(Quote-CoopLiteral $nickname.Text),[int]$maxPlayers.Value,(Quote-CoopLiteral $script:CoopLanguage)
        if($script:IsHost){$command+=' -Difficulty '+[int]$difficultyBox.SelectedIndex
            if($trafficBox.SelectedIndex -gt 0){$command+=' -Traffic '+[int]$trafficBox.SelectedIndex}
        }
        if($script:IsHost -and $memeNames.Checked){$command+=' -MemeNames'}
        if($script:IsHost -and $showServer.Checked){$command+=' -ShowServerWindow'}
        if($diagnosticsBox.Checked){$command+=' -DiagnosticsEnabled'}
        if($standingsBox.Checked){$command+=' -HideStandings'}
        if($borderlessBox.Checked){$command+=' -Borderless'}   # 10.12.2026 (v0.7.20, launcher_settings_edits)
        if($script:CoopFixSwitchesEnabled){$command+=' -FixOff '+(Quote-CoopLiteral (ConvertTo-CoopFixOffArgument $script:CoopFixOff))}   # 25.11.: THERUN_FIX_OFF
        $command+=' -CatchUp '+(Quote-CoopLiteral $script:CatchUp)
        if($script:PartnerKey -cin $script:PartnerKeyChoices){$command+=' -PartnerKey '+$script:PartnerKey}
        # 26.11.2026: -File plus single arguments (ConvertTo-CoopLaunchArguments); Start-CoopFromLauncher.ps1 runs Start-Coop.ps1
        # and shows a failure as a message box, as the try/catch around the old encoded command did. The lobby is a window.
        $launchInfo=[Diagnostics.ProcessStartInfo]::new((Join-Path $PSHOME 'pwsh.exe'));$launchInfo.UseShellExecute=$false;$launchInfo.CreateNoWindow=$true
        foreach($arg in @('-NoProfile','-STA','-File',(Join-Path $PSScriptRoot 'Start-CoopFromLauncher.ps1'))+(ConvertTo-CoopLaunchArguments $command $starter)){$launchInfo.ArgumentList.Add($arg)}
        [void][Diagnostics.Process]::Start($launchInfo)
        $form.Close()
    }catch{[Windows.Forms.MessageBox]::Show((ConvertTo-CoopUserError $_.Exception.Message),(Get-CoopText ConnectionTitle))|Out-Null}
})
$sessionButton.Add_Click({
 $info=[Diagnostics.ProcessStartInfo]::new((Join-Path $PSHOME 'pwsh.exe'));$info.UseShellExecute=$false;$info.CreateNoWindow=$true
 foreach($arg in @('-NoProfile','-STA','-File',(Join-Path $PSScriptRoot 'Session-Overview.ps1'),'-Language',$script:CoopLanguage,'-StateDirectory',$stateRoot)){$info.ArgumentList.Add($arg)}
 [void][Diagnostics.Process]::Start($info)
})
$repairButton.Add_Click({
 if($script:UpdateInstalling){return}
 try{
  $repairGame=$directory.Text.Trim().Trim('"')
  if(!$repairGame){
   [void][Windows.Forms.MessageBox]::Show((Get-CoopText MissingGame),(Get-CoopText RepairFiles))
   return
  }
  $tool=Join-Path $PSScriptRoot 'Repair-Coop.ps1'
  if(!(Test-Path -LiteralPath $tool -PathType Leaf)){throw 'missing'}
  $form.UseWaitCursor=$true
  $result=& $tool -GameDirectory $repairGame -PackageDirectory (Split-Path -Parent $PSScriptRoot) -Apply -Language $script:CoopLanguage
  $form.UseWaitCursor=$false
  Show-CoopRepairResultDialog -Result $result -Owner $form
 }catch{
  $message=if($script:CoopLanguage -eq 'de'){
   'Die Reparatur konnte nicht bestätigt werden. Prüfe den Spielordner und das vollständige Modpaket.'
  }else{(@{en='The repair could not be confirmed. Check the game folder and the complete mod package.';ru='Не удалось подтвердить восстановление. Проверьте папку игры и комплектность мода.';es='No se pudo confirmar la reparación. Comprueba la carpeta del juego y que el paquete del mod esté completo.';pt='Não foi possível confirmar o reparo. Confira a pasta do jogo e se o pacote do mod está completo.'}[$script:CoopLanguage])}
  [void][Windows.Forms.MessageBox]::Show($message,(Get-CoopText RepairFiles))
 }finally{$form.UseWaitCursor=$false}
})
# 03.12.2026 (L1, ROADMAP-LAUNCHER-GARAGE-2026-12-03.md): Optik als eigener Schritt am Ende. Die Zeilen oben bleiben unveraendert,
# weil die Bau-Skripte (Partner-Taste, KI-Namen, Test-Fixes) dort Textanker haben; ihre Zusatzknoepfe werden hier mit einsortiert.
# L2 (03.12.2026): Kopfleiste (Name, Version, Spielordner-Chip), Seitenleiste mit Seiten (Spielen, Garage, Einstellungen,
# Fixes (Test) nur mit Fix-Schaltern, Hilfe und Reparatur) und Statusleiste mit dem Startknopf an fester Stelle. Die Steuerelemente
# behalten ihre Variablen und werden nur in neue Container umgehaengt. Das Hintergrundbild ist das Kopfbild der Seite Spielen.
# Nur Darstellung: dunkle Titelleiste und Auswahlfelder, Esc schliesst, Tooltips. Die Lobby (L3) fehlt hier bewusst.
. (Join-Path $PSScriptRoot 'Coop-UiTheme.ps1')
# 08.12.2026 (v0.7.19, launcher_extras_edits): Logo aus der eigenen Spiel-EXE, Werkzeuge auf der Hilfe-Seite.
. (Join-Path $PSScriptRoot 'Coop-LauncherExtras.ps1');Add-CoopLauncherExtraTexts
Add-CoopLauncherSettingTexts   # 10.12.2026 (v0.7.20, launcher_settings_edits)
function Get-LauncherOptionalControl([string]$Name){$value=Get-Variable -Name $Name -Scope Script -ValueOnly -ErrorAction SilentlyContinue;if($value -is [Windows.Forms.Control]){return $value};return $null}
$script:LauncherTheme=@{Dark=(Set-CoopDarkTitleBar $form);ToolTip=[Windows.Forms.ToolTip]::new();Headers=[ordered]@{};Pages=[ordered]@{};Active='play';BannerImage=$null;IconFont=$null
    Size=@{Width=900;Side=160;Header=44;Status=60;MinHeight=560};HintHostTop=366}
$UiTone=@{Header=[Drawing.Color]::FromArgb(11,11,14);Side=[Drawing.Color]::FromArgb(15,15,19);Page=[Drawing.Color]::FromArgb(21,21,26)
          Line=[Drawing.Color]::FromArgb(40,40,46);Hover=[Drawing.Color]::FromArgb(30,30,36)}
$installedFonts=[Drawing.Text.InstalledFontCollection]::new()
try{if(@($installedFonts.Families|Where-Object Name -eq 'Segoe MDL2 Assets').Count){$script:LauncherTheme.IconFont=New-Object Drawing.Font('Segoe MDL2 Assets',12)}}finally{$installedFonts.Dispose()}
foreach($box in @($languageBox,$hudBox,$difficultyBox,$trafficBox,(Get-LauncherOptionalControl 'partnerKeyBox'))){if($box){Enable-CoopDarkComboBox $box}}
function New-LauncherPanel([Windows.Forms.Control]$Parent,[string]$Name,$Back){
    $p=[Windows.Forms.Panel]::new();$p.Name=$Name;$p.BackColor=$Back;$Parent.Controls.Add($p)
    try{[Windows.Forms.Control].GetProperty('DoubleBuffered',[Reflection.BindingFlags]'NonPublic,Instance').SetValue($p,$true)}catch{}
    return $p
}
function New-LauncherText([Windows.Forms.Control]$Parent,[string]$Name,[string]$Key,$Color=$C.Muted,[float]$Size=9){
    $l=[Windows.Forms.Label]::new();$l.Name=$Name;$l.ForeColor=$Color;$l.BackColor=[Drawing.Color]::Transparent;$l.Font=New-Object Drawing.Font('Segoe UI',$Size)
    if($Key){$l.Tag=@{CoopUiText=$Key};$l.Text=Get-CoopUiText $Key}else{$l.Tag=@{}}
    $Parent.Controls.Add($l);return $l
}
# Container: Kopfleiste, Seitenleiste, Seiten (die bisherige Karte ist die Seite Spielen), Statusleiste.
$headerBar=New-LauncherPanel $form 'headerBar' $UiTone.Header
$sideBar=New-LauncherPanel $form 'sideBar' $UiTone.Side
$statusBar=New-LauncherPanel $form 'statusBar' $UiTone.Header
$card.Name='playPage';$card.BackColor=$UiTone.Page
function New-LauncherPages{
    $glyphs=@{play=0xE768;garage=0xE804;settings=0xE713;fixes=0xEBE8;help=0xE90F}
    $texts=@{play='NavPlay';garage='NavGarage';settings='NavSettings';fixes='NavFixes';help='NavHelp'}
    foreach($key in 'play','garage','settings','fixes','help'){
        $panel=if($key -eq 'play'){$card}else{New-LauncherPanel $form ($key+'Page') $UiTone.Page}
        $nav=[Windows.Forms.Button]::new();$nav.Name='nav_'+$key;$nav.FlatStyle='Flat';$nav.FlatAppearance.BorderSize=0;$nav.BackColor=$UiTone.Side;$nav.ForeColor=$C.Text
        $nav.Font=New-Object Drawing.Font('Segoe UI',10);$nav.Tag=@{CoopUiText=$texts[$key];Page=$key;Glyph=$glyphs[$key];Active=$false;Hover=$false};$nav.Text=Get-CoopUiText $texts[$key]
        $nav.Add_Paint({param($s,$e)Invoke-LauncherNavPaint $s $e})
        $nav.Add_Click({param($s,$e)Show-LauncherPage $s.Tag.Page -Focus})
        $nav.Add_MouseEnter({param($s,$e)$s.Tag.Hover=$true;$s.Invalidate()});$nav.Add_MouseLeave({param($s,$e)$s.Tag.Hover=$false;$s.Invalidate()})
        $sideBar.Controls.Add($nav)
        $title=$null
        if($key -ne 'play'){$title=New-LauncherText $panel ('title_'+$key) $texts[$key] $C.Text 14;$title.Font=New-Object Drawing.Font('Segoe UI',14,[Drawing.FontStyle]::Bold)}
        $script:LauncherTheme.Pages[$key]=@{Key=$key;Panel=$panel;Nav=$nav;Title=$title;Available=$true}
    }
}
New-LauncherPages
$pages=$script:LauncherTheme.Pages
$settingsPage=$pages.settings.Panel;$garagePage=$pages.garage.Panel;$fixesPage=$pages.fixes.Panel;$helpPage=$pages.help.Panel
$sideBar.TabIndex=0;$card.TabIndex=1;foreach($page in $pages.Values){$page.Panel.TabIndex=1};$statusBar.TabIndex=2;$headerBar.TabIndex=3
foreach($pair in @(@($settingsPage,'GroupGeneral'),@($settingsPage,'GroupGame'),@($helpPage,'GroupMaintenance'),@($helpPage,'GroupUpdates'))){$script:LauncherTheme.Headers[$pair[1]]=New-CoopGroupHeader $pair[0] $pair[1]}
foreach($bar in @($headerBar,$statusBar,$sideBar)){
    $bar.Add_Paint({param($s,$e)$pen=[Drawing.Pen]::new($UiTone.Line);try{if($s.Name -eq 'headerBar'){$e.Graphics.DrawLine($pen,0,$s.Height-1,$s.Width,$s.Height-1)}elseif($s.Name -eq 'statusBar'){$e.Graphics.DrawLine($pen,0,0,$s.Width,0)}else{$e.Graphics.DrawLine($pen,$s.Width-1,0,$s.Width-1,$s.Height)}}finally{$pen.Dispose()}})
}
# Kopfleiste: Name und Version links, Spielordner-Chip rechts (ok gruen, fehlt rot, nicht gewaehlt gelb).
$headerTitle=New-LauncherText $headerBar 'headerTitle' '' $C.Text 10;$headerTitle.Font=New-Object Drawing.Font('Segoe UI',10,[Drawing.FontStyle]::Bold);$headerTitle.TextAlign='MiddleLeft'
$chipBar=[Windows.Forms.FlowLayoutPanel]::new();$chipBar.Name='chipBar';$chipBar.BackColor=[Drawing.Color]::Transparent;$chipBar.WrapContents=$false;$chipBar.FlowDirection='RightToLeft';$headerBar.Controls.Add($chipBar)
$script:LauncherTheme.GameChip=New-CoopChip $chipBar
function Update-LauncherGameChip{
    $dir=$directory.Text.Trim().Trim('"');$chip=$script:LauncherTheme.GameChip
    if(!$dir){Set-CoopChip $chip (Get-CoopUiText ChipGameUnset) 'warn';return}
    $found=$false;try{$found=Test-Path -LiteralPath (Join-Path $dir 'Need For Speed The Run.exe') -PathType Leaf}catch{}
    if($found){Set-CoopChip $chip (Get-CoopUiText ChipGameOk) 'ok'}else{Set-CoopChip $chip (Get-CoopUiText ChipGameMissing) 'bad'}
}
$directory.Add_TextChanged({Update-LauncherGameChip})
# Statusleiste: kurzer Stand links (nur vorhandene Angaben), Startknopf rechts an fester Stelle.
$statusText=New-LauncherText $statusBar 'statusText' '' $C.Muted 9;$statusText.TextAlign='MiddleLeft'
$statusBar.Controls.Add($start);$start.FlatAppearance.BorderColor=$C.Accent
$form.AcceptButton=$start   # Umhaengen loescht AcceptButton in WinForms; Enter startet weiter
# Seite Spielen: Kopfbild (Hintergrundbild oder Verlauf) mit Ueberschrift, Modus, Name, IP, Host-Einstellungen, Hinweis.
$banner=New-LauncherPanel $card 'banner' $UiTone.Page
$banner.Add_Paint({param($s,$e)Invoke-LauncherBannerPaint $s $e})
# 08.12.2026 (v0.7.19): Logo aus dem eingetragenen Spielordner (nur im Speicher), neu bei geaendertem Ordner.
[void](Set-CoopLauncherLogo -Form $form -HeaderBar $headerBar -HeaderTitle $headerTitle -Banner $banner -GameDirectory $directory.Text)
$directory.Add_TextChanged({[void](Set-CoopLauncherLogo -Form $form -HeaderBar $headerBar -HeaderTitle $headerTitle -Banner $banner -GameDirectory $directory.Text)})
$storyLabel=$script:Labels.Story;$titleLabel=@($card.Controls|Where-Object{$_ -is [Windows.Forms.Label] -and $_.Text -eq 'Need for Speed: The Run'})|Select-Object -First 1
foreach($label in @($storyLabel,$titleLabel)){if($label){$banner.Controls.Add($label)}}
$copyIp=New-FlatButton '' 0 0 84 28;$copyIp.Tag=@{CoopUiText='CopyIp'};$copyIp.Text=Get-CoopUiText CopyIp
$copyIp.Add_Click({$value=$ip.Text.Trim();if($value){try{[Windows.Forms.Clipboard]::SetText($value)}catch{try{Set-Clipboard -Value $value}catch{}}}})
$ip.Add_TextChanged({$copyIp.Enabled=$ip.Enabled -and [bool]$ip.Text.Trim()})
function Invoke-LauncherBannerPaint($Panel,$Event){
    $g=$Event.Graphics;$r=$Panel.ClientRectangle;if($r.Width -lt 2 -or $r.Height -lt 2){return}
    if($script:LauncherTheme.BannerImage){$g.DrawImageUnscaled($script:LauncherTheme.BannerImage,0,0)}
    else{$fill=New-Object Drawing.Drawing2D.LinearGradientBrush($r,[Drawing.Color]::FromArgb(48,36,26),[Drawing.Color]::FromArgb(16,16,20),35);try{$g.FillRectangle($fill,$r)}finally{$fill.Dispose()}}
    $stripe=[Drawing.SolidBrush]::new($C.Accent);try{$g.FillRectangle($stripe,24,$r.Height-3,64,3)}finally{$stripe.Dispose()}
}
function Update-LauncherBannerImage{
    # Das Bild (Set-Background, "Bild…") wird einmal auf die Groesse des Kopfbilds zugeschnitten und abgedunkelt.
    $old=$script:LauncherTheme.BannerImage;$script:LauncherTheme.BannerImage=$null;if($old){$old.Dispose()}
    $source=$form.BackgroundImage;$w=$banner.Width;$h=$banner.Height
    if($source -and $w -gt 1 -and $h -gt 1 -and $source.Width -gt 0 -and $source.Height -gt 0){
        $bitmap=[Drawing.Bitmap]::new($w,$h);$g=[Drawing.Graphics]::FromImage($bitmap)
        try{
            $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
            $scale=[Math]::Max($w/$source.Width,$h/$source.Height);$sw=$w/$scale;$sh=$h/$scale
            $g.DrawImage($source,[Drawing.RectangleF]::new(0,0,$w,$h),[Drawing.RectangleF]::new(($source.Width-$sw)/2,($source.Height-$sh)*0.4,$sw,$sh),[Drawing.GraphicsUnit]::Pixel)
            $shade=New-Object Drawing.Drawing2D.LinearGradientBrush([Drawing.Rectangle]::new(0,0,$w,$h),[Drawing.Color]::FromArgb(225,14,14,18),[Drawing.Color]::FromArgb(60,14,14,18),0)
            try{$g.FillRectangle($shade,0,0,$w,$h)}finally{$shade.Dispose()}
        }finally{$g.Dispose()}
        $script:LauncherTheme.BannerImage=$bitmap
    }
    $banner.Invalidate($true)
}
$form.Add_BackgroundImageChanged({Update-LauncherBannerImage})
$form.Add_FormClosed({if($script:LauncherTheme.BannerImage){$script:LauncherTheme.BannerImage.Dispose();$script:LauncherTheme.BannerImage=$null}})
# Seite Einstellungen: Sprache, Spielordner, Kopfbild, Updates; im Spiel: Partner, Tacho, Grafik, Musik-Mix.
$languageLabel=$script:Labels.Language;$directoryLabel=$script:Labels.GameDirectory
$backgroundLabel=New-LauncherText $settingsPage 'backgroundLabel' 'BackgroundLabel' $C.Muted 9.5
foreach($control in @($languageLabel,$languageBox,$directoryLabel,$directory,$browse,$bgButton,$autoUpdates,$hudLabel,$hudBox,$hudPreview,$graphicsButton,$musicMix,
                      (Get-LauncherOptionalControl 'partnerWindowButton'),(Get-LauncherOptionalControl 'partnerKeyLabel'),(Get-LauncherOptionalControl 'partnerKeyBox'))){if($control){$settingsPage.Controls.Add($control)}}
# Seite Hilfe und Reparatur: Wartung mit kurzer Erklaerung je Knopf, Updates (Knopf und Stand).
foreach($control in @($sessionButton,$repairButton,(Get-LauncherOptionalControl 'CoopFixExportButton'),$diagnosticsBox,$updateButton,$updateStatus)){if($control){$helpPage.Controls.Add($control)}}
$form.Controls.Remove($updatePanel)
$sessionInfo=New-LauncherText $helpPage 'sessionInfo' 'TipSession';$repairInfo=New-LauncherText $helpPage 'repairInfo' 'TipRepair';$diagnosticsInfo=New-LauncherText $helpPage 'diagnosticsInfo' 'TipDiagnostics'
$exportInfo=if(Get-LauncherOptionalControl 'CoopFixExportButton'){New-LauncherText $helpPage 'exportInfo' 'TipExport'}else{$null}
# 08.12.2026 (v0.7.19): Werkzeuge statt ausgeblendeter Dateien: Firewall fuer Partner (Host), Koop beenden, Mod entfernen.
$toolItalian=New-FlatButton 'Italian Pack 1.2.0 ...' 0 0 280 32
$toolItalian.Name='toolItalian';$toolItalian.FlatAppearance.BorderColor=$C.Edge;$helpPage.Controls.Add($toolItalian)
$toolItalian.Add_Click({
    if($script:UpdateInstalling){return}
    # A modal form pumps WinForms timer ticks. Defer applying an already
    # pending update result until after the pack dialog has closed.
    $resumeUpdates=$updateTimer.Enabled
    $updateTimer.Stop()
    try{Show-CoopItalianDialog -Owner $form -GameDirectory $directory.Text.Trim() -Language $script:CoopLanguage}
    catch{[void][Windows.Forms.MessageBox]::Show($form,$_.Exception.Message,'Italian Pack')}
    finally{
        if($resumeUpdates){$updateTimer.Start()}
        Reset-LauncherJoin
    }
})
$toolFirewallButton=New-FlatButton '' 0 0 220 32;$toolStopButton=New-FlatButton '' 0 0 220 32;$toolRemoveButton=New-FlatButton '' 0 0 220 32
foreach($tool in @(@($toolFirewallButton,'toolFirewallButton','ToolFirewall'),@($toolStopButton,'toolStopButton','ToolStop'),@($toolRemoveButton,'toolRemoveButton','ToolRemove'))){$tool[0].Name=$tool[1];$tool[0].Tag=@{CoopUiText=$tool[2]};$tool[0].Text=Get-CoopUiText $tool[2];$tool[0].FlatAppearance.BorderColor=$C.Edge;$helpPage.Controls.Add($tool[0])}
$toolFirewallButton.Add_Click({[void](Invoke-CoopFirewallTool -PackageDirectory $PSScriptRoot -GameDirectory $directory.Text -SuggestedIp (Get-CoopPartnerIpSuggestion $ip.Text))})
$toolStopButton.Add_Click({[void](Invoke-CoopStopTool -PackageDirectory $PSScriptRoot)})
$toolRemoveButton.Add_Click({[void](Invoke-CoopRemoveTool -PackageDirectory $PSScriptRoot -Form $form)})
# v0.7.21 (package_tidy_edits): Diagnose-Werkzeuge statt der fuenf Diagnose-Batchdateien: ein Knopf mit Menue (aufnehmen, markieren, exportieren, Absturz aufnehmen und exportieren).
$toolDiagnoseButton=New-FlatButton '' 0 0 280 32;$toolDiagnoseButton.Name='toolDiagnoseButton';$toolDiagnoseButton.Tag=@{CoopUiText='ToolDiagnose'};$toolDiagnoseButton.Text=Get-CoopUiText ToolDiagnose;$toolDiagnoseButton.FlatAppearance.BorderColor=$C.Edge;$helpPage.Controls.Add($toolDiagnoseButton)
$toolDiagnoseMenu=New-CoopDiagnoseMenu -PackageDirectory $PSScriptRoot
$toolDiagnoseButton.Add_Click({$toolDiagnoseMenu.Show($toolDiagnoseButton,[Drawing.Point]::new(0,$toolDiagnoseButton.Height))})
$toolDiagnoseInfo=New-LauncherText $helpPage 'toolDiagnoseInfo' 'TipToolDiagnose';$toolDiagnoseInfo.TextAlign='MiddleLeft'
foreach($label in @($sessionInfo,$repairInfo,$diagnosticsInfo,$exportInfo,$updateStatus)){if($label){$label.TextAlign='MiddleLeft'}}
# 10.12.2026 (v0.7.20, launcher_settings_edits): persoenliche Kaestchen auf der Einstellungsseite.
$assistsBox=New-Object Windows.Forms.CheckBox;$photoBox=New-Object Windows.Forms.CheckBox;$borderlessBox=New-Object Windows.Forms.CheckBox
$standingsBox=New-Object Windows.Forms.CheckBox
foreach($box in @(@($assistsBox,'assistsBox','SetAssists','DisablePlayerAssists'),@($photoBox,'photoBox','SetPhoto','AlwaysShowPhotoMode'),@($borderlessBox,'borderlessBox','SetBorderless','Borderless'),@($standingsBox,'standingsBox','SetStandings','HideStandings'))){$box[0].Name=$box[1];$box[0].Tag=@{CoopUiText=$box[2]};$box[0].Text=Get-CoopUiText $box[2];$box[0].ForeColor=$C.Text;$box[0].BackColor=[Drawing.Color]::Transparent;$box[0].Checked=[bool]$state[$box[3]];$settingsPage.Controls.Add($box[0])}
# 10.12.2026 (v0.7.20, launcher_settings_edits): Host-Favoriten und Verbindungstest (nur beim Beitreten sichtbar).
$favoriteBox=New-Object Windows.Forms.ComboBox;$favoriteBox.Name='favoriteBox';$favoriteBox.DropDownStyle='DropDownList';$favoriteBox.FlatStyle='Flat';$favoriteBox.BackColor=$C.Field;$favoriteBox.ForeColor=$C.Text
$favoriteSave=New-FlatButton '' 0 0 90 28;$favoriteRemove=New-FlatButton '' 0 0 94 28;$connectionTest=New-FlatButton '' 0 0 160 28
foreach($pair in @(@($favoriteSave,'favoriteSave','FavSave'),@($favoriteRemove,'favoriteRemove','FavRemove'),@($connectionTest,'connectionTest','ConnTest'))){$pair[0].Name=$pair[1];$pair[0].Tag=@{CoopUiText=$pair[2]};$pair[0].Text=Get-CoopUiText $pair[2];$pair[0].FlatAppearance.BorderColor=$C.Edge}
$connectionResult=New-Object Windows.Forms.Label;$connectionResult.Name='connectionResult';$connectionResult.BackColor=[Drawing.Color]::Transparent;$connectionResult.ForeColor=$C.Muted;$connectionResult.TextAlign='MiddleLeft';$connectionResult.AutoEllipsis=$true
$script:LauncherGuestTools=@($favoriteBox,$favoriteSave,$favoriteRemove,$connectionTest,$connectionResult)
foreach($control in $script:LauncherGuestTools){$card.Controls.Add($control)}
$script:HostFavorites=@(ConvertTo-CoopHostFavorites $state.HostFavorites);$script:LastFoundHostName=''
function Update-LauncherFavoriteList([string]$Select=''){
    $favoriteBox.Items.Clear();foreach($f in $script:HostFavorites){[void]$favoriteBox.Items.Add($f.Name+' ('+$f.Ip+')')}
    for($i=0;$i -lt $script:HostFavorites.Count;$i++){if($script:HostFavorites[$i].Ip -eq $Select){$favoriteBox.SelectedIndex=$i}}
}
Update-LauncherFavoriteList
$favoriteBox.Add_SelectedIndexChanged({Reset-LauncherJoin;if($favoriteBox.SelectedIndex -ge 0){$ip.Text=$script:HostFavorites[$favoriteBox.SelectedIndex].Ip
    if(!$script:UpdatingFavorites){Start-LauncherJoin Test}
}})
$favoriteSave.Add_Click({
    $address=$ip.Text.Trim()
    if(!(Test-CoopFavoriteIp $address)){[void][Windows.Forms.MessageBox]::Show((Get-CoopUiText ConnBadIp),(Get-CoopUiText FavSave));return}
    Add-Type -AssemblyName Microsoft.VisualBasic
    $suggest=if($script:LastFoundHostName){$script:LastFoundHostName}else{$address}
    $name=[Microsoft.VisualBasic.Interaction]::InputBox((Get-CoopUiText FavNamePrompt),(Get-CoopUiText FavSave),$suggest)
    if(!$name -or !$name.Trim()){return}
    $script:HostFavorites=@(Add-CoopHostFavorite $script:HostFavorites $name $address)
    $script:UpdatingFavorites=$true
    try{Update-LauncherFavoriteList $address}finally{$script:UpdatingFavorites=$false}
})
$favoriteRemove.Add_Click({if($favoriteBox.SelectedIndex -ge 0){$script:HostFavorites=@(Remove-CoopHostFavorite $script:HostFavorites $script:HostFavorites[$favoriteBox.SelectedIndex].Ip);Update-LauncherFavoriteList}})
# Embedded in Connect-Coop.ps1 after its guest controls have been created.
# Workers receive data only. The form thread owns the timer, picker and all controls.
$script:JoinApp=$PSScriptRoot
$script:JoinWorker={
    param($Directory,$Action,$Address,$Player,$GameDirectory)
    $ErrorActionPreference='Stop'
    . (Join-Path $Directory 'Coop-SessionTools.ps1')
    . (Join-Path $Directory 'Coop-LauncherSettings.ps1')
    $package=Split-Path -Parent $Directory
    if($Action -eq 'Find'){Find-CoopHosts -PackageDirectory $package -GameDirectory $GameDirectory}
    else{Test-CoopHostConnection $package $Address $Player -GameDirectory $GameDirectory}
}
$script:JoinRequests=[Collections.ArrayList]::new()
$script:JoinCurrent=$null
$script:JoinClosed=$false
$joinTimer=[Windows.Forms.Timer]::new()
$joinTimer.Interval=100

function Set-LauncherJoinResult([string]$Text,$Color=$script:C.Muted,[string]$Tip=''){
    $connectionResult.ForeColor=$Color
    $connectionResult.Text=$Text
    $script:LauncherTheme.ToolTip.SetToolTip($connectionResult,$Tip)
}

function Reset-LauncherJoin {
    if($script:JoinClosed){return}
    $old=$script:JoinCurrent
    $script:JoinCurrent=$null
    # Invalidate even A -> B -> A. Never wait for blocked I/O here.
    if($old -and !$old.Task.IsCompleted){
        try{$old.Stop=$old.Worker.StopAsync($null,$null)}catch{}
    }
    $script:LastFoundHostName=''
    Set-LauncherJoinResult ''
    $findHost.Enabled=$connectionTest.Enabled=($script:Mode -eq 'Guest')
}

function Test-LauncherJoinCurrent($Request){
    return !$script:JoinClosed -and !$form.IsDisposed -and $form.Enabled -and
        $script:JoinCurrent -eq $Request -and $script:Mode -eq 'Guest' -and
        $script:LauncherTheme.Active -eq 'play' -and $script:CoopLanguage -ceq $Request.Language -and
        $directory.Text -ceq $Request.GameDirectory -and $ip.Text -ceq $Request.Address -and $nickname.Text -ceq $Request.Player -and
        $favoriteBox.SelectedIndex -eq $Request.Favorite
}

function Show-LauncherHostChoice($Choices){
    $de=$script:CoopLanguage -eq 'de'
    $dialog=[Windows.Forms.Form]::new()
    try{
        $dialog.Text=if($de){'Host auswählen'}else{(@{en='Choose a host';ru='Выберите хост';es='Elige un anfitrión';pt='Escolha o anfitrião'}[$script:CoopLanguage])}
        $dialog.StartPosition='CenterParent'
        $dialog.FormBorderStyle='FixedDialog'
        $dialog.MinimizeBox=$dialog.MaximizeBox=$false
        $dialog.ShowInTaskbar=$false
        $dialog.Font=$form.Font
        $dialog.BackColor=$form.BackColor
        $dialog.ForeColor=$script:C.Text
        $dialog.ClientSize=[Drawing.Size]::new(480,240)
        [void](Set-CoopDarkTitleBar $dialog)
        $rows=[Windows.Forms.ListBox]::new()
        $rows.SetBounds(16,16,448,164)
        $rows.BackColor=$script:C.Field
        $rows.ForeColor=$script:C.Text
        $rows.HorizontalScrollbar=$true
        $dialog.Controls.Add($rows)
        foreach($choice in $Choices){
            [void]$rows.Items.Add(('{0}   ·   {1}   ·   {2}/{3}' -f $choice.Nickname,$choice.Address,$choice.Players,$choice.MaxPlayers))
        }
        $accept=[Windows.Forms.Button]::new()
        $accept.SetBounds(204,192,126,32)
        $accept.Text=if($de){'IP übernehmen'}else{(@{en='Use address';ru='Выбрать IP';es='Usar IP';pt='Usar IP'}[$script:CoopLanguage])}
        $accept.Enabled=$false
        $accept.DialogResult='OK'
        $cancel=[Windows.Forms.Button]::new()
        $cancel.SetBounds(338,192,126,32)
        $cancel.Text=if($de){'Abbrechen'}else{(@{en='Cancel';ru='Отмена';es='Cancelar';pt='Cancelar'}[$script:CoopLanguage])}
        $cancel.DialogResult='Cancel'
        foreach($button in $accept,$cancel){
            $button.FlatStyle='Flat'
            $button.BackColor=$script:C.Field
            $dialog.Controls.Add($button)
        }
        $dialog.AcceptButton=$accept
        $dialog.CancelButton=$cancel
        $rows.Add_SelectedIndexChanged({$accept.Enabled=$rows.SelectedIndex -ge 0})
        if($dialog.ShowDialog($form) -eq 'OK' -and $rows.SelectedIndex -ge 0){
            return $Choices[$rows.SelectedIndex]
        }
    }finally{$dialog.Dispose()}
}

function Show-LauncherJoinReply($Request,$Replies){
    $de=$Request.Language -eq 'de'
    $warn=[Drawing.Color]::FromArgb(240,200,80)
    $bad=[Drawing.Color]::FromArgb(240,110,100)
    $good=[Drawing.Color]::FromArgb(120,220,120)
    $different=if($de){'Anderes Modpaket'}else{(@{en='Different mod package';ru='Другая сборка';es='Paquete distinto';pt='Pacote diferente'}[$Request.Language])}
    $explain=if($de){'Installiert beide dasselbe Paket. Die Versionsnummer allein reicht nicht.'}else{(@{en='Install the same package on both PCs. Matching version numbers alone are not enough.';ru='Установите один и тот же пакет на оба ПК. Совпадения номеров версий недостаточно.';es='Instala el mismo paquete en ambos PC. No basta con que coincidan las versiones.';pt='Instale o mesmo pacote nos dois PCs. Só ter o mesmo número de versão não basta.'}[$Request.Language])}
    if($Request.Action -eq 'Find'){
        $valid=@($Replies|Where-Object {
            (Test-CoopFavoriteIp $_.Address) -and (Test-CoopLobbyName $_.Nickname) -and
            $_.MaxPlayers -in 2,3,4 -and $_.Players -ge 1 -and $_.Players -le $_.MaxPlayers
        })
        $choices=@($valid|Where-Object {$_.Compatible -is [bool] -and $_.Compatible}|Sort-Object Nickname,Address)
        if(!$choices.Count){
            if($valid.Count){Set-LauncherJoinResult $different $warn $explain}
            else{Set-LauncherJoinResult $(if($de){'Kein Host gefunden'}else{(@{en='No host found';ru='Хост не найден';es='Sin anfitrión';pt='Nenhum anfitrião'}[$Request.Language])}) $warn (Get-CoopText FindHostNone)}
            return
        }
        Set-LauncherJoinResult ''
        $chosen=Show-LauncherHostChoice $choices
        if($chosen -and (Test-LauncherJoinCurrent $Request)){
            # TextChanged clears the previous host name synchronously.
            $ip.Text=$chosen.Address
            $script:LastFoundHostName=$chosen.Nickname
            if($script:JoinCurrent){Reset-LauncherJoin}
            $script:LastFoundHostName=$chosen.Nickname
            Set-LauncherJoinResult $chosen.Nickname $good
            Start-LauncherJoin Test
        }
        return
    }
    if($Replies.Count -ne 1){throw 'Missing connection result'}
    $reply=$Replies[0]
    switch($reply.State){
        'installation' {Set-LauncherJoinResult (Get-CoopItalianWarning $Request.Language -Incomplete) $warn}
        'ok' {
            $script:LastFoundHostName=$reply.HostName
            $rtt=Format-CoopLauncherRtt $reply.LauncherRttMs $Request.Language
            $count=(Get-CoopUiText ConnOk) -f $reply.Players,$reply.MaxPlayers
            $tip=$reply.HostName+'   '+$reply.RemoteTag+[Environment]::NewLine+(Get-CoopDashText ping $Request.Language)+'   '+$rtt
            Set-LauncherJoinResult ($count+'    ·    RTT '+$rtt) $good $tip
        }
        'version' {
            $here=if($de){'Dieser PC'}else{(@{en='This PC';ru='Этот ПК';es='Este PC';pt='Este PC'}[$Request.Language])}
            $details=$here+'   '+$reply.LocalTag+[Environment]::NewLine+'Host   '+$reply.RemoteTag
            Set-LauncherJoinResult $different $warn ($details+[Environment]::NewLine+$explain)
        }
        'badname' {
            try { Assert-CoopLanName $Request.Player $Request.Language }
            catch {
                Set-LauncherJoinResult $(if($de){'DICE- entfernen'}else{(@{en='Remove DICE-';ru='Уберите DICE-';es='Quita DICE-';pt='Remova DICE-'}[$Request.Language])}) $bad $_.Exception.Message
                return
            }
            Set-LauncherJoinResult $(if($de){'Name ungültig'}else{(@{en='Invalid name';ru='Неверное имя';es='Nombre no válido';pt='Nome inválido'}[$Request.Language])}) $bad (Get-CoopText BadNickname $Request.Language)
        }
        'invalid' {
            if($de){Set-LauncherJoinResult 'Antwort ungültig' $warn 'Vergleiche die IP mit der Anzeige beim Host und versuche es erneut.'}
            else{Set-LauncherJoinResult (@{en='Invalid reply';ru='Ошибка ответа';es='Respuesta no válida';pt='Resposta inválida'}[$Request.Language]) $warn (@{en='Check the IP against the address shown on the host PC and try again.';ru='Сверьте IP-адрес с тем, который виден у хоста, и повторите попытку.';es='Compara la IP con la que aparece en el PC del anfitrión y vuelve a intentarlo.';pt='Compare o IP com o endereço exibido no PC do anfitrião e tente novamente.'}[$Request.Language])}
        }
        'badip' {Set-LauncherJoinResult (Get-CoopUiText ConnBadIp) $bad}
        default {Set-LauncherJoinResult (Get-CoopUiText ConnUnreachable) $bad (Get-CoopUiText ConnHelp)}
    }
}

function Show-LauncherJoinFailure {
    Set-LauncherJoinResult $(if($script:CoopLanguage -eq 'de'){'Anfrage fehlgeschlagen'}else{(@{en='Request failed';ru='Сбой запроса';es='Falló la solicitud';pt='Falha na solicitação'}[$script:CoopLanguage])}) $script:C.Accent
}

function Start-LauncherJoin([ValidateSet('Find','Test')]$Action){
    if($script:JoinClosed -or $script:JoinCurrent -or $script:Mode -ne 'Guest' -or $ValidateForm -or $CarChoiceOnly){return}
    $de=$script:CoopLanguage -eq 'de'
    if($Action -eq 'Test' -and !(Test-CoopFavoriteIp $ip.Text.Trim())){
        Set-LauncherJoinResult (Get-CoopUiText ConnBadIp) $script:C.Accent
        return
    }
    $request=@{Action=$Action;GameDirectory=$directory.Text;Address=$ip.Text;Player=$nickname.Text;Language=$script:CoopLanguage;Favorite=$favoriteBox.SelectedIndex}
    try{
        $request.Worker=[PowerShell]::Create()
        # Open the worker-owned local runspace before InvokeAsync can race with form closure.
        if($request.Worker.Runspace.RunspaceStateInfo.State -ne 'Opened'){throw 'Join worker unavailable'}
        [void]$request.Worker.AddScript($script:JoinWorker.ToString()).AddArgument($script:JoinApp).AddArgument($Action).AddArgument($request.Address.Trim()).AddArgument($request.Player).AddArgument($request.GameDirectory.Trim())
        $request.Task=$request.Worker.InvokeAsync()
        [void]$script:JoinRequests.Add($request)
        $script:JoinCurrent=$request
        $findHost.Enabled=$connectionTest.Enabled=$false
        if($Action -eq 'Find'){Set-LauncherJoinResult $(if($de){'Suche im LAN/VPN …'}else{(@{en='Searching LAN/VPN …';ru='Поиск в LAN/VPN…';es='Buscando en LAN/VPN…';pt='Buscando na LAN/VPN…'}[$script:CoopLanguage])})}
        else{Set-LauncherJoinResult $(if($de){'Prüfe Verbindung …'}else{(@{en='Testing connection …';ru='Проверка связи…';es='Probando conexión…';pt='Testando conexão…'}[$script:CoopLanguage])})}
        $joinTimer.Start()
    }catch{
        $script:JoinRequests.Remove($request)
        if($request.Worker){$request.Worker.Dispose()}
        $script:JoinCurrent=$null
        $findHost.Enabled=$connectionTest.Enabled=$true
        Show-LauncherJoinFailure
    }
}

function Update-LauncherJoin {
    if($script:JoinClosed){return}
    foreach($request in $script:JoinRequests.ToArray()){
        if(!$request.Task.IsCompleted -or ($request.Stop -and !$request.Stop.IsCompleted)){continue}
        $script:JoinRequests.Remove($request)
        if(!$script:JoinRequests.Count){$joinTimer.Stop()}
        # Rethrowing a stopped pipeline via GetResult also stops the UI callback.
        $failed=$request.Task.IsCanceled -or $request.Task.IsFaulted -or $request.Worker.HadErrors
        $null=$request.Task.Exception
        if(!$failed){$replies=@($request.Task.Result)}
        $request.Worker.Dispose()
        if($script:JoinCurrent -ne $request){continue}
        if(!(Test-LauncherJoinCurrent $request)){Reset-LauncherJoin;continue}
        try{
            if($failed){Show-LauncherJoinFailure}
            else{Show-LauncherJoinReply $request $replies}
        }catch{Show-LauncherJoinFailure}
        finally{
            if($script:JoinCurrent -eq $request){
                $script:JoinCurrent=$null
                $findHost.Enabled=$connectionTest.Enabled=($script:Mode -eq 'Guest')
            }
        }
    }
}

function Close-LauncherJoin {
    if($script:JoinClosed){return}
    $script:JoinClosed=$true
    $script:JoinCurrent=$null
    $joinTimer.Stop()
    $joinTimer.Dispose()
    foreach($request in $script:JoinRequests){
        $request.Worker.Dispose()
    }
    $script:JoinRequests.Clear()
}

$joinTimer.Add_Tick({Update-LauncherJoin})
$findHost.Add_Click({Start-LauncherJoin Find})
$connectionTest.Add_Click({Start-LauncherJoin Test})
$ip.Add_TextChanged({
    Reset-LauncherJoin
    if($favoriteBox.SelectedIndex -ge 0 -and $script:HostFavorites[$favoriteBox.SelectedIndex].Ip -ne $ip.Text.Trim()){
        $favoriteBox.SelectedIndex=-1
    }
})
$nickname.Add_TextChanged({Reset-LauncherJoin})
$directory.Add_TextChanged({Reset-LauncherJoin})
$form.Add_FormClosed({Close-LauncherJoin})
# The controls themselves are the source of truth. Hidden host fields are never
# presented as a guest's negotiated settings. No host values are written by this card.
function Update-CoopGameplayCard {
    if(!$gameplayCard){return}
    if($catchBox){$catchBox.Enabled=$script:Mode -in 'Guest','Host'}
    $gameplayTitle.Text=Get-CoopDashText setup
    $team=switch($script:Mode){
        'Host' {
            $lblMax.Text.TrimEnd(':')+'  '+[string]$maxPlayers.Value+'   ·   '+$difficultyBox.Text
            $trafficLabel.Text+'  '+$trafficBox.Text
        }
        'Guest' {Get-CoopDashText fromHost}
        'Solo' {Get-CoopDashText solo}
    }
    $personal='HUD  '+$hudBox.Text
    if($script:Mode -ne 'Solo'){$personal+='    ·    '+$partnerKeyLabel.Text.TrimEnd(':')+'  '+$partnerKeyBox.Text}
    $gameplayTeam.Text=@($team) -join [Environment]::NewLine
    $gameplayPersonal.Text=(Get-CoopDashText local)+[Environment]::NewLine+$personal
    foreach($part in $gameplayTeam,$gameplayPersonal){$script:LauncherTheme.ToolTip.SetToolTip($part,$part.Text)}
}

$gameplayCard=New-LauncherPanel $settingsPage 'gameplayCard' $C.Field
$gameplayTitle=New-LauncherText $gameplayCard 'gameplayTitle' '' $C.Accent 10
$gameplayTeam=New-LauncherText $gameplayCard 'gameplayTeam' '' $C.Text
$gameplayPersonal=New-LauncherText $gameplayCard 'gameplayPersonal' '' $C.Muted
$gameplayCard.SetBounds(24,350,340,116)
$gameplayTitle.SetBounds(12,4,316,22)
$gameplayTeam.SetBounds(12,26,316,40)
$gameplayPersonal.SetBounds(12,66,316,46)
foreach($part in $gameplayTeam,$gameplayPersonal){$part.AutoEllipsis=$true;$part.UseMnemonic=$false}
foreach($box in $difficultyBox,$trafficBox,$partnerKeyBox,$hudBox){
    $box.Add_SelectedIndexChanged({Update-CoopGameplayCard})
}
$maxPlayers.Add_ValueChanged({Update-CoopGameplayCard})
$favoriteBox.DropDownWidth=376
Enable-CoopDarkComboBox $favoriteBox
$playersCaption=New-LauncherText $card 'playersCaption' '' $C.Muted
$script:LauncherGuestTools+=$playersCaption

# The threshold applies to this client only, after moving scenes.
$script:CatchUpOptions=[string[]]@('60','90','120','off')
$script:CatchUp=$state.CatchUp
$catchLabel=New-LauncherText $settingsPage 'catchLabel' '' $C.Text
$catchLabel.SetBounds(24,310,184,30)
$catchLabel.TextAlign='MiddleLeft'
$catchBox=[Windows.Forms.ComboBox]::new()
$catchBox.Name='catchBox'
$catchBox.SetBounds(210,311,154,28)
$catchBox.DropDownStyle='DropDownList'
$catchBox.FlatStyle='Flat'
$catchBox.BackColor=$C.Field
$catchBox.ForeColor=$C.Text
$settingsPage.Controls.Add($catchBox)
Enable-CoopDarkComboBox $catchBox
function Update-CoopCatchUpChoices {
    $selected=[Math]::Max(0,[Array]::IndexOf($script:CatchUpOptions,$script:CatchUp))
    $catchLabel.Text=Get-CoopDashText catchup
    $catchBox.AccessibleName=$catchLabel.Text
    $catchBox.Items.Clear()
    $catchBox.Items.AddRange(@(((Get-CoopDashText normal)+' · 60 m'),'90 m','120 m',(Get-CoopDashText disabled)))
    $catchBox.SelectedIndex=$selected
    foreach($part in $catchBox,$catchLabel){$script:LauncherTheme.ToolTip.SetToolTip($part,(Get-CoopDashText catchTip))}
}
$catchBox.Add_SelectedIndexChanged({
    if($catchBox.SelectedIndex -ge 0){$script:CatchUp=$script:CatchUpOptions[$catchBox.SelectedIndex]}
})
Update-CoopCatchUpChoices


# 10.12.2026 (v0.7.20, launcher_settings_edits): Sitzungsstatistik auf der Hilfe-Seite.
$statsButton=New-FlatButton '' 0 0 280 32;$statsButton.Name='statsButton';$statsButton.Tag=@{CoopUiText='StatsButton'};$statsButton.Text=Get-CoopUiText 'StatsButton';$statsButton.FlatAppearance.BorderColor=$C.Edge;$helpPage.Controls.Add($statsButton)
$statsInfo=New-LauncherText $helpPage 'statsInfo' 'StatsInfo' $C.Muted 9;$statsInfo.TextAlign='MiddleLeft'
$statsButton.Add_Click({try{Show-CoopSessionStats $form (Get-CoopSessionStats $stateRoot)}catch{[void][Windows.Forms.MessageBox]::Show($_.Exception.Message,(Get-CoopUiText 'StatsTitle'))}})
$updateStatus.Font=New-Object Drawing.Font('Segoe UI',9);$updateStatus.ForeColor=$C.Muted;$updateStatus.Text=''
$updateButton.FlatAppearance.BorderColor=$C.Edge
foreach($button in @($sessionButton,$repairButton,$graphicsButton,$bgButton,$browse,$findHost,$copyIp)){$button.FlatAppearance.BorderColor=$C.Edge}
# Seite Fixes (Test): nur wenn das Paket Fix-Schalter freigibt. Der Dialog selbst bleibt ein eigenes Fenster.
$fixHint=New-LauncherText $fixesPage 'fixHint' '' $C.Text 11
$fixExplain=New-LauncherText $fixesPage 'fixExplain' '' $C.Muted 9.5   # 03.12. nachts: Nutzer fragte, wie die Seite zu lesen ist
foreach($control in @((Get-LauncherOptionalControl 'CoopFixButton'),(Get-LauncherOptionalControl 'CoopFixStatus'))){if($control){$fixesPage.Controls.Add($control)}}
$pages.fixes.Available=[bool]($script:CoopFixSwitchesEnabled -and (Get-LauncherOptionalControl 'CoopFixButton'))

# A view preference for this window only. FixOff, FixKnown and FixPreset stay independent.
$script:CoopFixProfiles=@{
    de=@{
        Standard='Empfohlene Fixes aktiv';Custom='Eigene Auswahl aktiv'
        Description='Der Launcher verwendet die empfohlenen Koop-Fixes automatisch. Eine eigene Auswahl bleibt erhalten. Änderungen gelten beim nächsten Spielstart.'
        Reset='Empfehlung übernehmen';Dev='Entwicklermodus'
        Warning='Nur für Tests. Einzelne Änderungen können das Spiel instabil machen. Stimmt die Spiel-Fixes auf allen PCs ab. Nur der Host legt die Server-Fixes fest.'
        Confirm='Die eigene Auswahl für diese Rolle durch die empfohlenen Fixes ersetzen?'
    }
    en=@{
        Standard='Recommended fixes active';Custom='Custom fixes active'
        Description='The launcher applies the recommended co-op fixes automatically and keeps your custom choices. Changes take effect the next time you start the game.'
        Reset='Use recommended fixes';Dev='Developer mode'
        Warning='For testing only. Individual changes may cause instability. Use the same game fixes on all PCs. Only the host controls server fixes.'
        Confirm='Replace your choices for this role with the recommended fixes?'
    }
    ru=@{
        Standard='Рекомендованные исправления';Custom='Собственные настройки'
        Description='Лаунчер автоматически применяет рекомендованные исправления для совместной игры и сохраняет ваш выбор. Изменения вступят в силу при следующем запуске игры.'
        Reset='Вернуть рекомендации';Dev='Режим разработчика'
        Warning='Только для тестов. Изменения могут нарушить работу игры. Выберите одинаковые исправления игры на всех ПК. Настройки сервера меняет только хост.'
        Confirm='Заменить ваш выбор для этой роли рекомендованными исправлениями?'
    }
    es=@{
        Standard='Ajustes recomendados activos';Custom='Ajustes personalizados activos'
        Description='El lanzador aplica las correcciones recomendadas para el modo cooperativo y conserva tus ajustes. Los cambios se aplican al volver a iniciar el juego.'
        Reset='Usar ajustes recomendados';Dev='Modo de desarrollador'
        Warning='Solo para pruebas. Los cambios pueden causar fallos. Usad las mismas correcciones de juego en todos los PC. Solo el anfitrión configura el servidor.'
        Confirm='¿Quieres sustituir tus ajustes para este rol por los recomendados?'
    }
    pt=@{
        Standard='Ajustes recomendados ativos';Custom='Ajustes personalizados ativos'
        Description='O inicializador aplica as correções recomendadas para o modo cooperativo e preserva suas escolhas. As mudanças valem na próxima vez que você iniciar o jogo.'
        Reset='Usar ajustes recomendados';Dev='Modo de desenvolvedor'
        Warning='Só para testes. Alterações podem causar falhas. Usem as mesmas correções do jogo em todos os PCs. Só o anfitrião configura o servidor.'
        Confirm='Substituir suas escolhas para esta função pelos ajustes recomendados?'
    }
}
function Get-CoopFixProfileText {
    if($script:CoopFixProfiles.ContainsKey($script:CoopLanguage)){return $script:CoopFixProfiles[$script:CoopLanguage]}
    return $script:CoopFixProfiles.en
}
function Get-CoopRoleRecommendation {
    # Mirror Set-CoopFixSwitchDialogRecommended. Guests must keep their saved server choices.
    $default=ConvertTo-CoopFixOffLetters $script:CoopFixSwitchDefaultOff
    if($script:Mode -eq 'Host'){return $default}
    if($script:Mode -ne 'Guest'){return $script:CoopFixOff}
    $client=ConvertTo-CoopFixOffLetters $default (Get-CoopFixSwitchLetters Client)
    $server=ConvertTo-CoopFixOffLetters $script:CoopFixOff (Get-CoopFixSwitchLetters Server)
    return ConvertTo-CoopFixOffLetters ($client+$server)
}
function Update-CoopFixProfile {
    $msg=Get-CoopFixProfileText
    $active=$script:CoopFixSwitchesEnabled -and $script:Mode -in 'Host','Guest'
    $custom=$script:CoopFixOff -cne (Get-CoopRoleRecommendation)
    if(!$active -and $script:CoopFixDev.Checked){$script:CoopFixDev.Checked=$false}
    $detail=$active -and $script:CoopFixDev.Checked
    $script:CoopFixDev.Enabled=$active
    $script:CoopFixDev.Text=$msg.Dev
    $fixReset.Text=$msg.Reset
    $fixReset.Enabled=$active -and $custom
    $fixHint.Text=if(!$active){Get-CoopText FixSwitchesSolo}elseif($custom){$msg.Custom}else{$msg.Standard}
    $fixHint.ForeColor=if($active -and $custom){$script:C.Accent}else{$script:C.Text}
    $fixExplain.Text=if($active){$msg.Description}else{''}
    $fixDevHint.Text=$msg.Warning
    foreach($part in $script:CoopFixButton,$script:CoopFixStatus){
        $part.Visible=$detail
        $part.TabStop=$detail -and $part -is [Windows.Forms.Button]
        $part.Tag=@{Skip=!$detail}
    }
    if($script:LauncherTheme.Tips){Update-LauncherStatusText}
}
function Confirm-CoopRecommendation {
    $msg=Get-CoopFixProfileText
    return [Windows.Forms.MessageBox]::Show($form,$msg.Confirm,$msg.Reset,'YesNo','Question','Button2') -eq 'Yes'
}
function Set-CoopRecommendedProfile {
    if(!$script:CoopFixSwitchesEnabled -or $script:Mode -notin 'Host','Guest'){return}
    $next=Get-CoopRoleRecommendation
    if($next -ceq $script:CoopFixOff -or !(Confirm-CoopRecommendation)){return}
    $script:CoopFixOff=$next
    Update-CoopFixSwitchSummary
}
$fixReset=New-FlatButton '' 0 0 280 34
$fixReset.Name='fixReset'
$fixReset.Add_Click({Set-CoopRecommendedProfile})
$script:CoopFixDev=[Windows.Forms.CheckBox]::new()
$script:CoopFixDev.Name='fixDeveloperMode'
$script:CoopFixDev.ForeColor=$C.Text
$script:CoopFixDev.Checked=$false
$script:CoopFixDev.Add_CheckedChanged({Update-CoopFixProfile})
$fixesPage.Controls.Add($fixReset)
$fixesPage.Controls.Add($script:CoopFixDev)
$fixDevHint=New-LauncherText $fixesPage 'fixDevHint' '' $C.Muted 9.5

# Seite Garage: Erklaerung und Knopf. Er startet das Garage-Fenster direkt (pwsh -File, eigenes Fenster);
# die Richtlinie des Launcher-Starts wird geerbt. Nur aktiv, wenn Garage-Fenster.ps1 neben dem Launcher liegt (v0.7.21: ohne Batchdatei).
$garageHint=New-LauncherText $garagePage 'garageHint' '' $C.Text 10
$garageInfo=New-LauncherText $garagePage 'garageInfo' 'GaragePageHint' $C.Muted 9.5
$garageButton=[Windows.Forms.Button]::new();$garageButton.Name='garageButton';$garageButton.FlatStyle='Flat';$garageButton.FlatAppearance.BorderColor=$C.Accent;$garageButton.BackColor=$C.Field;$garageButton.ForeColor=$C.Text
$garageButton.Tag=@{CoopUiText='GarageOpen'};$garageButton.Text=Get-CoopUiText GarageOpen;$garagePage.Controls.Add($garageButton)
$garageMissing=New-LauncherText $garagePage 'garageMissing' 'GarageMissing' $C.Accent 9.5
$garageReady=Test-Path -LiteralPath (Join-Path $PSScriptRoot 'Garage-Fenster.ps1') -PathType Leaf
$garageButton.Enabled=$garageReady;$garageMissing.Visible=!$garageReady;$garageMissing.Tag.Skip=$garageReady
$garageButton.Add_Click({
    try{
        $garageScript=Join-Path $PSScriptRoot 'Garage-Fenster.ps1'
        if(!(Test-Path -LiteralPath $garageScript -PathType Leaf)){throw (Get-CoopUiText GarageMissing)}
        $garageStart=[Diagnostics.ProcessStartInfo]::new((Join-Path $PSHOME 'pwsh.exe'));$garageStart.UseShellExecute=$false;$garageStart.CreateNoWindow=$true;$garageStart.WorkingDirectory=$PSScriptRoot
        foreach($arg in @('-NoProfile','-STA','-File',$garageScript,'-Language',$script:CoopLanguage)){$garageStart.ArgumentList.Add($arg)}
        [void][Diagnostics.Process]::Start($garageStart)
    }catch{[void][Windows.Forms.MessageBox]::Show((Get-CoopText GarageFailed -Values @($_.Exception.Message)),(Get-CoopText Title))}
})
$sessionButton.Name='sessionButton';$repairButton.Name='repairButton';$diagnosticsBox.Name='diagnosticsBox';$hudLabel.Name='hudLabel';$hudBox.Name='hudBox'
$hudPreview.Name='hudPreview';$graphicsButton.Name='graphicsButton';$musicMix.Name='musicMix';$updatePanel.Name='updatePanel'
foreach($pair in @(@($btnHost,'btnHost'),@($btnJoin,'btnJoin'),@($btnSolo,'btnSolo'),@($nickname,'nickname'),@($ip,'ip'),@($findHost,'findHost'),@($copyIp,'copyIp'),@($lblIp,'lblIp'),
                   @($script:Labels.Nickname,'nicknameLabel'),@($lblOptions,'lblOptions'),@($lblMax,'lblMax'),@($maxPlayers,'maxPlayers'),@($showServer,'showServer'),@($difficulty,'difficulty'),
                   @($difficultyBox,'difficultyBox'),@($hint,'hint'),@($storyLabel,'storyLabel'),@($titleLabel,'titleLabel'),@($languageLabel,'languageLabel'),@($languageBox,'languageBox'),
                   @($directoryLabel,'directoryLabel'),@($directory,'directory'),@($browse,'browse'),@($bgButton,'bgButton'),@($autoUpdates,'autoUpdates'),@($updateButton,'updateButton'),
                   @($updateStatus,'updateStatus'),@($start,'start'),(@((Get-LauncherOptionalControl 'memeNames'),'memeNames')),@((Get-LauncherOptionalControl 'CoopFixButton'),'fixButton'),
                   @((Get-LauncherOptionalControl 'CoopFixStatus'),'fixStatus'),@((Get-LauncherOptionalControl 'CoopFixExportButton'),'exportButton'),
                   @((Get-LauncherOptionalControl 'partnerWindowButton'),'partnerWindowButton'),@((Get-LauncherOptionalControl 'partnerKeyLabel'),'partnerKeyLabel'),
                   @((Get-LauncherOptionalControl 'partnerKeyBox'),'partnerKeyBox'))){if($pair[0]){$pair[0].Name=$pair[1]}}
foreach($pair in $script:LauncherTheme.Headers.GetEnumerator()){$pair.Value.Name=$pair.Key}
$script:LauncherHostOnly=@(@($lblOptions,$lblMax,$maxPlayers,$showServer,$difficulty,$difficultyBox,$trafficLabel,$trafficBox,(Get-LauncherOptionalControl 'memeNames'))|Where-Object{$_})
# Modus: Segmentknoepfe mit passendem Rand, Kopieren nur mit Host-IP, Hinweis direkt unter den sichtbaren Feldern.
$script:LauncherUpdateRoleBase=${function:Update-Role}
function Update-Role{
    & $script:LauncherUpdateRoleBase
    foreach($pair in @(@($btnHost,'Host'),@($btnJoin,'Guest'),@($btnSolo,'Solo'))){$pair[0].FlatAppearance.BorderColor=if($script:Mode -eq $pair[1]){$C.Accent}else{$C.Edge}}
    $copyIp.Enabled=$ip.Enabled -and [bool]$ip.Text.Trim()
    $hint.Top=if($script:IsHost){$script:LauncherTheme.HintHostTop}else{$lblOptions.Top}
}
# 10.12.2026 (v0.7.20, launcher_settings_edits): Favoriten und Verbindungstest nur beim Beitreten, Hinweis darunter.
function Set-LauncherGuestToolBounds{
    if(!$script:LauncherGuestTools){return}
    $favoriteBox.SetBounds(352,256,168,28);$favoriteSave.SetBounds(526,256,90,28);$favoriteRemove.SetBounds(622,256,94,28)
    $playersCaption.SetBounds(24,256,304,28)
    $playersCaption.Text=Get-CoopDashText players
    $playersCaption.TextAlign='MiddleLeft'
    $connectionTest.SetBounds(24,292,188,28);$connectionResult.SetBounds(223,292,493,28)
    $guest=($script:Mode -eq 'Guest')
    foreach($control in $script:LauncherGuestTools){if($control.Tag -isnot [hashtable]){$control.Tag=@{}};$control.Tag.Shown=$guest;$control.Visible=$guest}   # Shown: -ValidateForm
    if($guest){$hint.Top=330}
    Update-CoopGameplayCard
}
$script:LauncherSettingsRoleBase=${function:Update-Role}
function Update-Role{if($script:Mode -ne 'Guest'){Reset-LauncherJoin};& $script:LauncherSettingsRoleBase;$connectionTest.Enabled=$findHost.Enabled;Set-LauncherGuestToolBounds;$standingsBox.Enabled=($script:Mode -ne 'Solo')}
function Invoke-LauncherNavPaint($Button,$Event){
    # Seitenleiste: aktiver Punkt dunkelorange mit orangem Text und Akzentbalken, Symbol aus Segoe MDL2 Assets (sonst nur Text).
    $t=$Button.Tag;$g=$Event.Graphics;$w=$Button.Width;$h=$Button.Height
    $back=if($t.Active){$script:CoopUiColors.Select}elseif($t.Hover){$UiTone.Hover}else{$UiTone.Side}
    $fore=if($t.Active){$C.Accent}elseif($t.Hover){$C.Text}else{$C.Muted}
    $brush=[Drawing.SolidBrush]::new($back);try{$g.FillRectangle($brush,0,0,$w,$h)}finally{$brush.Dispose()}
    if($t.Active){$bar=[Drawing.SolidBrush]::new($C.Accent);try{$g.FillRectangle($bar,0,8,3,$h-16)}finally{$bar.Dispose()}}
    $left=16
    if($script:LauncherTheme.IconFont){
        [Windows.Forms.TextRenderer]::DrawText($g,[string][char]$t.Glyph,$script:LauncherTheme.IconFont,[Drawing.Rectangle]::new(14,0,22,$h),$fore,[Windows.Forms.TextFormatFlags]'HorizontalCenter,VerticalCenter,SingleLine,NoPadding');$left=46
    }
    [Windows.Forms.TextRenderer]::DrawText($g,$Button.Text,$Button.Font,[Drawing.Rectangle]::new($left,0,$w-$left-8,$h),$fore,[Windows.Forms.TextFormatFlags]'Left,VerticalCenter,WordBreak,NoPrefix')
    if($Button.Focused -and !$t.Active){[Windows.Forms.ControlPaint]::DrawFocusRectangle($g,[Drawing.Rectangle]::new(2,2,$w-4,$h-4),$fore,$back)}
}
function Show-LauncherPage([string]$Key,[switch]$Focus){
    $pages=$script:LauncherTheme.Pages
    if(!$pages.Contains($Key) -or !$pages[$Key].Available){$Key='play'}
    if($Key -ne 'play' -and $script:JoinCurrent){Reset-LauncherJoin}
    $script:LauncherTheme.Active=$Key
    foreach($page in $pages.Values){$on=($page.Key -eq $Key);$page.Panel.Visible=$on;$page.Nav.Tag.Active=$on;$page.Nav.Invalidate()}
    # Fokus weg vom Navigationsknopf, damit Enter weiter startet (Knopf mit Fokus wuerde sonst selbst ausgeloest).
    if($Focus){$target=if($Key -eq 'settings'){$languageBox}elseif($Key -eq 'play' -and $nickname.Enabled){$nickname}else{$start};[void]$target.Focus()}
}
function Invoke-LauncherStack([object[]]$Groups,[int]$Left,[int]$Width,[int]$Top){
    # Gruppen von oben nach unten (Invoke-CoopColumnLayout stapelt unten buendig; daher erst messen). Rueckgabe: unterer Rand.
    $layout=@{Left=$Left;Width=$Width;Gap=8;GroupGap=20;HeaderHeight=18;HeaderGap=8}
    $need=Invoke-CoopColumnLayout -Groups $Groups -Measure @layout
    [void](Invoke-CoopColumnLayout -Groups $Groups -Bottom ($Top+$need) @layout)
    return $Top+$need
}
function Update-LauncherLayout{
    $L=$script:LauncherTheme.Size;$pageWidth=$L.Width-$L.Side;$inner=$pageWidth-48;$h=$script:LauncherTheme.Headers;$pages=$script:LauncherTheme.Pages
    foreach($page in $pages.Values){if($page.Title){$page.Title.SetBounds(24,18,$inner,32)}}
    # Spielen (feste Raster: links 24..328, rechts 352..716)
    $banner.SetBounds(0,0,$pageWidth,124)
    if($storyLabel){$storyLabel.SetBounds(24,32,$inner,20)};if($titleLabel){$titleLabel.SetBounds(24,54,$inner,36)}
    $x=24;foreach($button in @($btnHost,$btnJoin,$btnSolo)){$button.SetBounds($x,142,124,36);$x+=124}
    $script:Labels.Nickname.SetBounds(24,196,304,22);$lblIp.SetBounds(352,196,364,22)
    $nickname.SetBounds(24,220,304,26);$ip.SetBounds(352,220,168,26);$findHost.SetBounds(526,219,100,28);$copyIp.SetBounds(632,219,84,28)
    $lblOptions.SetBounds(24,266,$inner,20)
    $lblMax.SetBounds(24,296,140,22);$maxPlayers.SetBounds(168,293,64,26);$difficulty.SetBounds(352,296,120,22);$difficultyBox.SetBounds(476,292,240,28)
    $showServer.SetBounds(24,330,304,26);$meme=Get-LauncherOptionalControl 'memeNames';if($meme){$meme.SetBounds(352,330,364,26)}
    $trafficLabel.SetBounds(24,369,304,22);$trafficBox.SetBounds(352,365,364,28)
    $script:LauncherTheme.HintHostTop=403;$hint.SetBounds(24,$(if($script:IsHost){403}else{266}),$inner,52)
    Set-LauncherGuestToolBounds   # 10.12.2026 (v0.7.20, launcher_settings_edits)
    $need=$hint.Top+52
    # Einstellungen: zwei Spalten
    $partnerButton=Get-LauncherOptionalControl 'partnerWindowButton';$partnerLabel=Get-LauncherOptionalControl 'partnerKeyLabel';$partnerBox=Get-LauncherOptionalControl 'partnerKeyBox'
    $need=[Math]::Max($need,(Invoke-LauncherStack @(@{Header=$h.GroupGeneral;Rows=@(
        @{Height=52;Items=@(@{Control=$languageLabel;H=22},@{Control=$languageBox;Y=24;H=28})},
        @{Height=52;Items=@(@{Control=$directoryLabel;H=22},@{Control=$directory;Y=25;W=234;H=26},@{Control=$browse;X=240;Y=24;W=100;H=28})},
        @{Height=54;Items=@(@{Control=$backgroundLabel;H=22},@{Control=$bgButton;Y=24;W=130;H=30})},
        @{Height=26;Items=@(@{Control=$autoUpdates})})}) 24 340 66))
    $need=[Math]::Max($need,(Invoke-LauncherStack @(@{Header=$h.GroupGame;Rows=@(
        @{Height=32;Items=@(@{Control=$partnerButton})},
        @{Height=30;Items=@(@{Control=$partnerLabel;Y=4;W=140;H=24},@{Control=$partnerBox;X=140;W=188;H=28})},
        @{Height=62;Items=@(@{Control=$hudLabel;W=205;H=22},@{Control=$hudBox;Y=28;W=205;H=28},@{Control=$hudPreview;X=213;W=115;H=62})},
        @{Height=32;Items=@(@{Control=$graphicsButton})},
        @{Height=26;Items=@(@{Control=$musicMix})},
        @{Height=26;Items=@(@{Control=$standingsBox})},
        @{Height=26;Items=@(@{Control=$assistsBox})},
        @{Height=26;Items=@(@{Control=$photoBox})},
        @{Height=26;Items=@(@{Control=$borderlessBox})})}) 388 328 66))
    # Hilfe und Reparatur: Knopf links, Erklaerung rechts
    $export=Get-LauncherOptionalControl 'CoopFixExportButton'
    $rows=[Collections.Generic.List[object]]::new()
    $rows.Add(@{Height=36;Items=@(@{Control=$sessionButton;Y=2;W=280;H=32},@{Control=$sessionInfo;X=296;W=$inner-296})})
    $rows.Add(@{Height=36;Items=@(@{Control=$statsButton;Y=2;W=280;H=32},@{Control=$statsInfo;X=296;W=$inner-296})})   # 10.12.2026 (v0.7.20, launcher_settings_edits)
    $rows.Add(@{Height=36;Items=@(@{Control=$repairButton;Y=2;W=280;H=32},@{Control=$repairInfo;X=296;W=$inner-296})})
    if($export){$rows.Add(@{Height=36;Items=@(@{Control=$export;Y=2;W=280;H=32},@{Control=$exportInfo;X=296;W=$inner-296})})}
    $rows.Add(@{Height=36;Items=@(@{Control=$diagnosticsBox;Y=5;W=280;H=26},@{Control=$diagnosticsInfo;X=296;W=$inner-296})})
    $rows.Add(@{Height=36;Items=@(@{Control=$toolItalian;Y=2;W=280;H=32})})
    $rows.Add(@{Height=36;Items=@(@{Control=$toolDiagnoseButton;Y=2;W=280;H=32},@{Control=$toolDiagnoseInfo;X=296;W=$inner-296})})   # v0.7.21 (package_tidy_edits)
    $rows.Add(@{Height=36;Items=@(@{Control=$toolFirewallButton;Y=2;W=220;H=32},@{Control=$toolStopButton;X=236;Y=2;W=220;H=32},@{Control=$toolRemoveButton;X=472;Y=2;W=220;H=32})})   # 08.12.2026 (v0.7.19)
    $need=[Math]::Max($need,(Invoke-LauncherStack @(@{Header=$h.GroupMaintenance;Rows=$rows.ToArray()},
        @{Header=$h.GroupUpdates;Rows=@(@{Height=36;Items=@(@{Control=$updateButton;Y=2;W=280;H=32},@{Control=$updateStatus;X=296;W=$inner-296})})}) 24 $inner 66))
    # Fixes (Test) und Garage
    $fixHint.SetBounds(24,66,$inner,42)
    $fixExplain.SetBounds(24,112,$inner,54)
    $fixReset.SetBounds(24,172,280,34)
    $script:CoopFixDev.SetBounds(24,234,$inner,26)
    $fixDevHint.SetBounds(24,265,$inner,54)
    $script:CoopFixButton.SetBounds(24,326,280,34)
    $script:CoopFixStatus.SetBounds(24,374,$inner,68)
    $garageHint.SetBounds(24,66,$inner,24);$garageInfo.SetBounds(24,94,$inner,40);$garageButton.SetBounds(24,144,280,34);$garageMissing.SetBounds(24,188,$inner,22)
    # Fenster: Kopfleiste, Seitenleiste + Seiten, Statusleiste. Hoehe nach der laengsten Seite, mindestens MinHeight.
    $pageHeight=[Math]::Max($L.MinHeight-$L.Header-$L.Status,$need+24)
    $form.ClientSize=New-Object Drawing.Size($L.Width,($L.Header+$pageHeight+$L.Status))
    $headerBar.SetBounds(0,0,$L.Width,$L.Header);$headerTitle.SetBounds(16,0,520,$L.Header);$chipBar.SetBounds($L.Width-16-340,10,340,24)
    $sideBar.SetBounds(0,$L.Header,$L.Side,$pageHeight)
    foreach($page in $pages.Values){$page.Panel.SetBounds($L.Side,$L.Header,$pageWidth,$pageHeight)}
    $y=14;foreach($page in $pages.Values){$nav=$page.Nav;$nav.Visible=$page.Available;$nav.Tag.Skip=!$page.Available;if($page.Available){$nav.SetBounds(0,$y,$L.Side-1,44);$y+=46}}
    $statusBar.SetBounds(0,$L.Header+$pageHeight,$L.Width,$L.Status)
    $start.SetBounds($L.Width-16-240,10,240,40);$statusText.SetBounds(16,6,$start.Left-32,$L.Status-12)
    if($form.BackgroundImage -and (!$script:LauncherTheme.BannerImage -or $script:LauncherTheme.BannerImage.Width -ne $banner.Width)){Update-LauncherBannerImage}
    Show-LauncherPage $script:LauncherTheme.Active
}
# 08.12.2026 (v0.7.19): nach dem Layout Logo-Platz in Kopfleiste und Kopfbild (Update-LauncherLayout wird erweitert).
$script:LauncherExtrasLayoutBase=${function:Update-LauncherLayout}
function Update-LauncherLayout{& $script:LauncherExtrasLayoutBase;Update-CoopLauncherLogoLayout -HeaderTitle $headerTitle -Banner $banner}
function Update-LauncherStatusText{
    # Nur echte Angaben: Stand der Updatepruefung (sonst ob Updates automatisch kommen) und, mit Fix-Schaltern, die abgeschalteten Fixes.
    $updates=([string]$updateStatus.Text).Trim()
    if(!$updates){$updates=Get-CoopUiText $(if($autoUpdates.Checked){'StatusUpdatesAuto'}else{'StatusUpdatesManual'})}
    $parts=@((Get-CoopUiText StatusUpdates)+' '+$updates)
    if($script:LauncherTheme.Pages.fixes.Available -and $script:CoopFixDev.Checked){$off=[string]$script:CoopFixOff;$parts+=(Get-CoopUiText StatusFixes)+' '+$(if($off){$off}else{Get-CoopUiText StatusFixesNone})}
    $statusText.Text=$parts -join '   ·   '
}
$updateStatus.Add_TextChanged({Update-LauncherStatusText});$autoUpdates.Add_CheckedChanged({Update-LauncherStatusText})
if(Get-LauncherOptionalControl 'CoopFixStatus'){$script:CoopFixStatus.Add_TextChanged({Update-LauncherStatusText})}
$script:LauncherTheme.Tips=@{}
foreach($pair in @(@($nickname,'TipNickname'),@($ip,'TipHostIp'),@($findHost,'TipFindHost'),@($copyIp,'TipCopyIp'),@($directory,'TipGameDirectory'),@($browse,'TipGameDirectory'),@($maxPlayers,'TipMaxPlayers'),
                   @($showServer,'TipShowServer'),@($difficultyBox,'TipDifficulty'),@($diagnosticsBox,'TipDiagnostics'),@($musicMix,'TipMusicMix'),@($hudBox,'TipHud'),
                   @($sessionButton,'TipSession'),@($repairButton,'TipRepair'),@($start,'TipEscape'))){$script:LauncherTheme.Tips[$pair[0]]=$pair[1]}
foreach($pair in @(@($toolFirewallButton,'TipToolFirewall'),@($toolStopButton,'TipToolStop'),@($toolRemoveButton,'TipToolRemove'),@($toolDiagnoseButton,'TipToolDiagnose'))){$script:LauncherTheme.Tips[$pair[0]]=$pair[1]}
foreach($pair in @(@($assistsBox,'TipAssists'),@($photoBox,'TipPhoto'),@($borderlessBox,'TipBorderless'),@($standingsBox,'TipStandings'),@($favoriteBox,'TipFavorites'),@($favoriteSave,'TipFavSave'),@($favoriteRemove,'TipFavRemove'),@($connectionTest,'TipConnTest'),@($statsButton,'TipStats'))){$script:LauncherTheme.Tips[$pair[0]]=$pair[1]}   # 10.12.2026 (v0.7.20, launcher_settings_edits)
function Update-LauncherTheme{
    Update-CoopUiTexts $form $script:LauncherTheme.ToolTip $script:LauncherTheme.Tips
    $headerTitle.Text=(Get-CoopUiText HeaderBrand)+'  ·  v'+$packageVersion
    $garageHint.Text=Get-CoopText GarageHint
    Update-CoopFixProfile
    Update-CoopCatchUpChoices
    Update-LauncherGameChip
    Update-LauncherStatusText
    Update-LauncherLayout
}
# Sprachwechsel (Knopf und ValidateForm) zieht die Optik-Texte mit: Update-Language wird erweitert, nicht veraendert.
$script:LauncherUpdateLanguageBase=${function:Update-Language}
function Update-Language{Reset-LauncherJoin;& $script:LauncherUpdateLanguageBase;Update-LauncherTheme}
$form.KeyPreview=$true
$form.Add_KeyDown({param($s,$e)if($e.KeyCode -eq [Windows.Forms.Keys]::Escape){$e.Handled=$true;$e.SuppressKeyPress=$true;$form.Close()}})
$form.Add_Shown({if($nickname.Enabled){[void]$nickname.Focus()}else{[void]$start.Focus()}})
# Pruefhilfen fuer -ValidateForm: gemeint sichtbare Steuerelemente je Bereich, Ueberlappungen, Rand und abgeschnittene Texte.
function Get-LauncherIntended($Control){
    if(!$Control){return $false}
    if($Control.Tag -is [hashtable] -and ($Control.Tag.Skip -or $Control.Tag.Shown -eq $false)){return $false}
    if(!$script:IsHost -and $script:LauncherHostOnly -contains $Control){return $false}
    return $true
}
function Test-LauncherTextClipped($Control){
    $text=[string]$Control.Text;if(!$text -or $Control.AutoSize){return $false}
    $font=$Control.Font;$wrap=[Windows.Forms.TextFormatFlags]::WordBreak
    if($Control -is [Windows.Forms.CheckBox]){return ([Windows.Forms.TextRenderer]::MeasureText($text,$font).Width+22) -gt $Control.Width}
    if($Control -is [Windows.Forms.Button]){
        if($Control.Tag -is [hashtable] -and $Control.Tag.Page){
            $room=$Control.Width-$(if($script:LauncherTheme.IconFont){46}else{16})-8
            $size=[Windows.Forms.TextRenderer]::MeasureText($text,$font,[Drawing.Size]::new($room,10000),$wrap);return $size.Width -gt $room -or $size.Height -gt $Control.Height-4
        }
        $size=[Windows.Forms.TextRenderer]::MeasureText($text,$font);return ($size.Width+12) -gt $Control.Width -or ($size.Height+4) -gt $Control.Height
    }
    if($Control -is [Windows.Forms.Label]){
        $size=[Windows.Forms.TextRenderer]::MeasureText($text,$font,[Drawing.Size]::new($Control.Width,10000),$wrap);return $size.Width -gt $Control.Width -or $size.Height -gt $Control.Height
    }
    return $false
}
function Get-LauncherLayoutIssues([string]$Prefix){
    $found=@{Overlaps=@();Outside=@();Clipped=@()}
    $areas=[ordered]@{header=$headerBar;side=$sideBar;status=$statusBar;banner=$banner}
    foreach($page in $script:LauncherTheme.Pages.Values){if($page.Available){$areas[$page.Key]=$page.Panel}}
    foreach($area in $areas.GetEnumerator()){
        $list=@($area.Value.Controls|Where-Object{Get-LauncherIntended $_})
        foreach($hit in @(Get-CoopControlOverlaps $list)){$found.Overlaps+=($Prefix+' '+$area.Key+': '+$hit)}
        foreach($control in $list){
            if($control.Left -lt 0 -or $control.Top -lt 0 -or $control.Right -gt $area.Value.Width -or $control.Bottom -gt $area.Value.Height){$found.Outside+=($Prefix+' '+$area.Key+': '+$control.Name)}
            if(Test-LauncherTextClipped $control){$found.Clipped+=($Prefix+' '+$area.Key+': '+$control.Name)}
        }
    }
    return $found
}
function Get-LauncherThemeState{
    # Prueft alle Sprachen in allen drei Modi (auch Steuerelemente auf nicht sichtbaren Seiten) und stellt danach alles zurueck.
    $issues=@{Overlaps=@();Outside=@();Clipped=@()};$language=$script:CoopLanguage;$mode=$script:Mode;$active=$script:LauncherTheme.Active
    try{
        foreach($code in 'de','en','ru','es','pt'){
            $script:CoopLanguage=$code;Update-Language
            foreach($role in 'Host','Guest','Solo'){
                $script:Mode=$role;Update-Role
                $found=Get-LauncherLayoutIssues ($code+'/'+$role)
                foreach($k in 'Overlaps','Outside','Clipped'){$issues[$k]+=@($found[$k])}
            }
        }
    }finally{$script:CoopLanguage=$language;$script:Mode=$mode;Update-Language;Show-LauncherPage $active}
    $pages=$script:LauncherTheme.Pages;$available=@($pages.Values|Where-Object{$_.Available})
    $navTexts=[ordered]@{};foreach($code in 'de','en','ru','es','pt'){$navTexts[$code]=@($available|ForEach-Object{Get-CoopUiText $_.Nav.Tag.CoopUiText $code})}
    $placed=[ordered]@{};foreach($page in $available){$placed[$page.Key]=@($page.Panel.Controls|Where-Object{$_.Name}|ForEach-Object{$_.Name})}
    $containers=@($headerBar,$sideBar,$statusBar)+@($pages.Values|ForEach-Object{$_.Panel})
    $inside=@($pages.Values|Where-Object{$_.Panel.Top -lt $headerBar.Bottom -or $_.Panel.Bottom -gt $statusBar.Top -or $_.Panel.Left -lt $sideBar.Right -or $_.Panel.Right -gt $form.ClientSize.Width}).Count -eq 0 -and $statusBar.Bottom -le $form.ClientSize.Height
    return [ordered]@{DarkTitleBarHooked=$true;ClientWidth=$form.ClientSize.Width;ClientHeight=$form.ClientSize.Height;Pages=@($available|ForEach-Object{$_.Key});ActivePage=$script:LauncherTheme.Active
        NavTexts=$navTexts;PageControls=$placed;HeaderTitle=$headerTitle.Text;Chips=@($chipBar.Controls|ForEach-Object{$_.Text});GameChip=$script:LauncherTheme.GameChip.Tag.ChipState
        StatusText=$statusText.Text;StartInStatusBar=($start.Parent -eq $statusBar -and $start.Left -ge 0 -and $start.Right -le $statusBar.Width -and $start.Bottom -le $statusBar.Height);AcceptIsStart=($form.AcceptButton -eq $start)
        StrayControls=@($form.Controls|Where-Object{$_ -notin $containers}|ForEach-Object{[string]$_.Name+'/'+$_.GetType().Name});PagesInsideForm=$inside
        Overlaps=@($issues.Overlaps);Outside=@($issues.Outside);Clipped=@($issues.Clipped);GarageButtonEnabled=$garageButton.Enabled;IconFont=[bool]$script:LauncherTheme.IconFont;BannerImage=[bool]$script:LauncherTheme.BannerImage
        ToolTips=$script:LauncherTheme.Tips.Count;EscapeCloses=$form.KeyPreview;DarkComboBoxes=@($languageBox,$hudBox,$difficultyBox|Where-Object{$_.DrawMode -eq 'OwnerDrawFixed'}).Count}
}
Update-LauncherTheme
try{
    if($ValidateForm){
        Set-LauncherCheckOutputEncoding
        $languageStates=[ordered]@{};$originalLanguage=$script:CoopLanguage
        foreach($languageCode in 'de','en','ru','es','pt'){
            $script:CoopLanguage=$languageCode;Update-Language
            $languageStates[$languageCode]=[ordered]@{Title=$form.Text;Host=$btnHost.Text;Guest=$btnJoin.Text;Solo=$btnSolo.Text;Nickname=$script:Labels.Nickname.Text;GameDirectory=$script:Labels.GameDirectory.Text;ShowServer=$showServer.Text;MusicMix=$musicMix.Text;Graphics=$graphicsButton.Text;GraphicsTitle=(Get-CoopText GraphicsTitle);Session=$sessionButton.Text;Repair=$repairButton.Text;Diagnostics=$diagnosticsBox.Text}
        }
        $script:CoopLanguage=$originalLanguage;Update-Language
        $roleStates=[ordered]@{};$originalMode=$script:Mode
        foreach($role in 'Host','Guest','Solo'){
            $script:Mode=$role;Update-Role
            $roleStates[$role]=[ordered]@{StartText=$start.Text;IpEnabled=$ip.Enabled;NicknameEnabled=$nickname.Enabled;HostOptionsAvailable=$script:IsHost;TrafficOptions=@($trafficBox.Items);TrafficIndex=$trafficBox.SelectedIndex;Hint=$hint.Text;Difficulty=$difficulty.Text}
        }
        $script:Mode=$originalMode;Update-Role
        [ordered]@{Status='form-constructed';Language=$script:CoopLanguage;SelectedLanguage=$languageBox.Text;LanguageStates=$languageStates;Controls=$card.Controls.Count;HostSelected=$script:IsHost;Background=[bool]$form.BackgroundImage;Roles=$roleStates;DifficultyIndex=$difficultyBox.SelectedIndex;DifficultyOptions=@($difficultyBox.Items);AutoUpdate=$autoUpdates.Checked;MusicMix=$musicMix.Checked;PartnerKey=$script:PartnerKey;PartnerKeyOptions=@($partnerKeyBox.Items);PartnerKeyLabel=$partnerKeyLabel.Text;PartnerWindow=$partnerWindowButton.Text;FixSwitches=(Get-CoopFixSwitchFormState);Graphics=$script:Graphics;GraphicsDialog=$(try{$probe=New-GraphicsDialog 144;[ordered]@{Boxes=$probe.Boxes.Count;Selected=[ordered]@{FPSLimit=$probe.Boxes.FPSLimit.Text;ForceFov=$probe.Boxes.ForceFov.Text};Hint=$probe.Hint.Text;VsyncHint=$probe.VsyncHint.Text}}finally{if($probe){$probe.Form.Dispose()}});UpdateWorkerStarted=($null -ne $script:UpdateProcess);LauncherExtras=(Get-CoopLauncherExtrasState $headerTitle @($toolFirewallButton,$toolStopButton,$toolRemoveButton,$toolDiagnoseButton) $script:LauncherTheme.Tips);DiagnoseMenu=@(Get-CoopDiagnoseMenuState $toolDiagnoseMenu);LauncherSettings=(Get-CoopLauncherSettingsUiState @($assistsBox,$photoBox,$borderlessBox) $script:LauncherTheme.Tips $favoriteBox);LauncherTheme=(Get-LauncherThemeState);StartsGame=$false}|ConvertTo-Json -Depth 5
        if($Screenshot){
            # 03.12.2026: off-screen and without activating the window (no focus theft), PrintWindow incl. title bar.
            # ValidateForm suppresses all workers.
            [void](Save-CoopFormSnapshot $form $Screenshot)
        }
    }else{$form.ShowDialog()|Out-Null}
}finally{Close-LauncherJoin;if($form.BackgroundImage){$form.BackgroundImage.Dispose()};$form.Dispose()}
