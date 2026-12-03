#requires -Version 7.0
# Gemeinsame Optik fuer Launcher und Garage (03.12.2026, ROADMAP-LAUNCHER-GARAGE-2026-12-03.md, L1/G1).
# Nur Darstellung: dunkle Titelleiste, dunkle Auswahlfelder, Gruppen-Layout, Statuschips, Tooltips und ein
# Bildschirmfoto ohne Fokuswechsel. Kein Zugriff auf Spiel, Server, Spielstand, INI oder EXE.

if (-not ('CoopUi.Native' -as [type])) {
Add-Type -Namespace CoopUi -Name Native -MemberDefinition @'
[DllImport("dwmapi.dll")] public static extern int DwmSetWindowAttribute(IntPtr hwnd, int attribute, ref int value, int size);
[DllImport("user32.dll", SetLastError=true)] public static extern bool SetWindowPos(IntPtr hwnd, IntPtr after, int x, int y, int cx, int cy, uint flags);
[DllImport("user32.dll", SetLastError=true)] public static extern bool PrintWindow(IntPtr hwnd, IntPtr hdc, uint flags);
'@
}

$script:CoopUiColors = @{
    Text   = [Drawing.Color]::FromArgb(240, 240, 240)
    Muted  = [Drawing.Color]::FromArgb(170, 170, 176)
    Accent = [Drawing.Color]::FromArgb(235, 125, 30)
    Field  = [Drawing.Color]::FromArgb(32, 32, 36)
    Edge   = [Drawing.Color]::FromArgb(80, 80, 86)
    Select = [Drawing.Color]::FromArgb(70, 52, 34)
    Ok     = [Drawing.Color]::FromArgb(70, 150, 90)
    Warn   = [Drawing.Color]::FromArgb(190, 140, 40)
    Bad    = [Drawing.Color]::FromArgb(190, 70, 60)
    Info   = [Drawing.Color]::FromArgb(58, 58, 66)
}

# Eigene Texte der Optik-Schicht (DE/EN), damit die verankerten Sprachdateien unveraendert bleiben.
$script:CoopUiTexts = @{
    de = @{
        GroupTest = 'TEST-FIXES'; GroupGame = 'IM SPIEL'; GroupMaintenance = 'WARTUNG'; GroupUpdates = 'UPDATES'
        ChipGameOk = 'Spielordner ok'; ChipGameMissing = 'Spielordner fehlt'; ChipGameUnset = 'Spielordner wählen'
        TipNickname = 'Dein Name im Spiel: 1–16 Zeichen, nur Buchstaben, Ziffern, - und _.'
        TipHostIp = 'IPv4-Adresse des Hosts, zum Beispiel aus Radmin VPN. Wird gemerkt.'
        TipFindHost = 'Sucht im LAN/VPN nach einem Host mit demselben Mod-Paket.'
        TipGameDirectory = 'Ordner mit „Need For Speed The Run.exe“.'
        TipMaxPlayers = 'Wie viele Spieler der Host erwartet (1–4). Bisher nur 2 PCs getestet.'
        TipShowServer = 'Zeigt das Konsolenfenster des Servers. Nur zur Fehlersuche nötig.'
        TipDifficulty = 'Schwierigkeit der Story, legt der Host fest.'
        TipDiagnostics = 'Speichert Protokolle nur auf diesem PC, für Fehlerberichte.'
        TipMusicMix = 'Film-Experience-Musik; die Lautstärke regelst du im Spiel.'
        TipHud = 'Hintergrund des Tachos im Spiel. Das kleine Bild zeigt die Stufe.'
        TipSession = 'Zeigt Version, Teilnehmer und Protokolle der letzten Sitzung.'
        TipRepair = 'Prüft die Moddateien im Spielordner und stellt fehlende wieder her. Spielstände bleiben unberührt.'
        TipEscape = 'Esc schließt den Launcher, Enter startet.'
        # L2: Kopfleiste, Seitenleiste, Seiten und Statusleiste
        HeaderBrand = 'NFS The Run  ·  Koop'
        NavPlay = 'Spielen'; NavGarage = 'Garage'; NavSettings = 'Einstellungen'; NavFixes = 'Fixes (Test)'; NavHelp = 'Hilfe und Reparatur'
        GroupGeneral = 'ALLGEMEIN'
        BackgroundLabel = 'Kopfbild der Seite „Spielen“ (nur dieser PC)'
        CopyIp = 'Kopieren'; TipCopyIp = 'Kopiert die Host-IP in die Zwischenablage.'
        GarageOpen = 'Garage öffnen'
        GaragePageHint = 'Hier lässt es sich auch von Hand öffnen. Das gewählte Auto kommt beim nächsten Fahrzeug-Spawn, Etappenstart oder Retry, nicht mitten im Rennen.'
        GarageMissing = 'Das Garage-Fenster fehlt in diesem Paket.'
        TipExport = 'Packt Protokolle dieses PCs in eine ZIP-Datei für einen Fehlerbericht. Absturzabbilder nur nach Rückfrage.'
        StatusUpdates = 'Updates:'; StatusUpdatesAuto = 'automatisch'; StatusUpdatesManual = 'manuell'
        StatusFixes = 'Test-Fixes aus:'; StatusFixesNone = 'keine'
        FixesExplain = 'So liest du die Zeilen: Die erste zeigt, welche Fixes an und welche aus sind. Die zweite zeigt dasselbe, getrennt nach Spiel und Server, so wie es beim Start übergeben wird. In der Vorauswahl sind nur Fixes aus, die noch nicht fertig oder nicht live geprüft sind. Im Zweifel die Vorauswahl lassen.'
    }
    en = @{
        GroupTest = 'TEST FIXES'; GroupGame = 'IN GAME'; GroupMaintenance = 'MAINTENANCE'; GroupUpdates = 'UPDATES'
        ChipGameOk = 'Game folder ok'; ChipGameMissing = 'Game folder missing'; ChipGameUnset = 'Choose game folder'
        TipNickname = 'Your in-game name: 1–16 characters, letters, digits, - and _ only.'
        TipHostIp = 'IPv4 address of the host, for example from Radmin VPN. It is remembered.'
        TipFindHost = 'Searches LAN/VPN for a host with the same mod package.'
        TipGameDirectory = 'Folder that contains "Need For Speed The Run.exe".'
        TipMaxPlayers = 'How many players the host expects (1–4). Only 2 PCs have been tested so far.'
        TipShowServer = 'Shows the server console window. Only needed for troubleshooting.'
        TipDifficulty = 'Story difficulty, chosen by the host.'
        TipDiagnostics = 'Saves logs on this PC only, for bug reports.'
        TipMusicMix = 'Film Experience music; set the volume in the game.'
        TipHud = 'Background of the in-game speedometer. The small image shows the level.'
        TipSession = 'Shows version, participants and logs of the last session.'
        TipRepair = 'Checks the mod files in the game folder and restores missing ones. Saves are not touched.'
        TipEscape = 'Esc closes the launcher, Enter starts.'
        # L2: header, sidebar, pages and status bar
        HeaderBrand = 'NFS The Run  ·  Co-op'
        NavPlay = 'Play'; NavGarage = 'Garage'; NavSettings = 'Settings'; NavFixes = 'Fixes (test)'; NavHelp = 'Help and repair'
        GroupGeneral = 'GENERAL'
        BackgroundLabel = 'Header image of the Play page (this PC only)'
        CopyIp = 'Copy'; TipCopyIp = 'Copies the host IP to the clipboard.'
        GarageOpen = 'Open garage'
        GaragePageHint = 'You can also open it here by hand. The chosen car arrives at the next vehicle spawn, stage start or retry, not in the middle of a race.'
        GarageMissing = 'The garage window is not part of this package.'
        TipExport = 'Packs the logs of this PC into a ZIP file for a bug report. Crash dumps only after asking.'
        StatusUpdates = 'Updates:'; StatusUpdatesAuto = 'automatic'; StatusUpdatesManual = 'manual'
        StatusFixes = 'Test fixes off:'; StatusFixesNone = 'none'
        FixesExplain = 'How to read it: the first line shows which fixes are on and which are off. The second line shows the same, split into game and server, as handed over at the start. The preselection only switches off fixes that are not finished or not live-tested yet. If in doubt, keep the preselection.'
    }
}

function Get-CoopUiText([string]$Key, [string]$Language = $script:CoopLanguage) {
    $table = if ($Language -eq 'en') { $script:CoopUiTexts.en } else { $script:CoopUiTexts.de }
    if ($table.ContainsKey($Key)) { return $table[$Key] }
    return $Key
}

function Set-CoopDarkTitleBar([Windows.Forms.Form]$Form) {
    # Windows 10 20H1+/11: Attribut 20, aeltere Windows-10-Builds: 19. Fehler bleiben folgenlos (helle Titelleiste).
    # Gilt bei jedem (Neu-)Anlegen des Fensterhandles, z. B. nach ShowInTaskbar. Rueckgabe: Zustand mit .Applied.
    $result = @{ Applied = $false }
    $apply = {
        param($f)
        $on = 1
        $ok = [CoopUi.Native]::DwmSetWindowAttribute($f.Handle, 20, [ref]$on, 4) -eq 0
        if (-not $ok) { $ok = [CoopUi.Native]::DwmSetWindowAttribute($f.Handle, 19, [ref]$on, 4) -eq 0 }
        $result.Applied = $ok
    }.GetNewClosure()
    try {
        $Form.Add_HandleCreated({ param($s, $e) try { & $apply $s } catch {} }.GetNewClosure())
        if ($Form.IsHandleCreated) { & $apply $Form }
    } catch {}
    return $result
}

function Enable-CoopDarkComboBox([Windows.Forms.ComboBox]$Box, $Back = $script:CoopUiColors.Field, $Fore = $script:CoopUiColors.Text) {
    # Eintraege selbst zeichnen: dunkler Grund, helle Schrift, Auswahl in gedecktem Orange statt Windows-Blau.
    $Box.FlatStyle = 'Flat'; $Box.BackColor = $Back; $Box.ForeColor = $Fore
    $Box.DrawMode = 'OwnerDrawFixed'
    $Box.ItemHeight = [Math]::Max($Box.ItemHeight, [int][Math]::Ceiling($Box.Font.GetHeight() + 6))
    $select = $script:CoopUiColors.Select
    $Box.Add_DrawItem({
        param($s, $e)
        $selected = ($e.State -band [Windows.Forms.DrawItemState]::Selected) -and -not ($e.State -band [Windows.Forms.DrawItemState]::ComboBoxEdit)
        $fill = if ($selected) { $select } else { $s.BackColor }
        $brush = [Drawing.SolidBrush]::new($fill)
        try { $e.Graphics.FillRectangle($brush, $e.Bounds) } finally { $brush.Dispose() }
        if ($e.Index -ge 0) {
            $text = $s.GetItemText($s.Items[$e.Index])
            $flags = [Windows.Forms.TextFormatFlags]::VerticalCenter -bor [Windows.Forms.TextFormatFlags]::Left -bor [Windows.Forms.TextFormatFlags]::EndEllipsis
            $r = [Drawing.Rectangle]::new($e.Bounds.X + 4, $e.Bounds.Y, $e.Bounds.Width - 6, $e.Bounds.Height)
            [Windows.Forms.TextRenderer]::DrawText($e.Graphics, $text, $s.Font, $r, $s.ForeColor, $flags)
        }
    }.GetNewClosure())
}

function New-CoopGroupHeader([Windows.Forms.Control]$Parent, [string]$Key) {
    $l = [Windows.Forms.Label]::new()
    $l.AutoSize = $false; $l.Height = 18; $l.ForeColor = $script:CoopUiColors.Accent; $l.BackColor = [Drawing.Color]::Transparent
    $l.Font = [Drawing.Font]::new('Segoe UI', 8.5, [Drawing.FontStyle]::Bold)
    $l.Tag = @{ CoopUiText = $Key }; $l.Text = Get-CoopUiText $Key
    $Parent.Controls.Add($l)
    return $l
}

function New-CoopChip([Windows.Forms.Control]$Parent) {
    $c = [Windows.Forms.Label]::new()
    $c.AutoSize = $true; $c.Padding = [Windows.Forms.Padding]::new(8, 3, 8, 3); $c.Margin = [Windows.Forms.Padding]::new(0)
    $c.Font = [Drawing.Font]::new('Segoe UI', 8.5, [Drawing.FontStyle]::Bold)
    $c.ForeColor = $script:CoopUiColors.Text; $c.BackColor = $script:CoopUiColors.Info
    $Parent.Controls.Add($c)
    return $c
}

function Set-CoopChip([Windows.Forms.Label]$Chip, [string]$Text, [ValidateSet('ok', 'warn', 'bad', 'info')][string]$State = 'info') {
    $Chip.Text = $Text
    $Chip.BackColor = switch ($State) { 'ok' { $script:CoopUiColors.Ok } 'warn' { $script:CoopUiColors.Warn } 'bad' { $script:CoopUiColors.Bad } default { $script:CoopUiColors.Info } }
    $Chip.Tag = @{ ChipState = $State }
}

function Invoke-CoopColumnLayout {
    # Stapelt Gruppen (Kopfzeile + Zeilen) von unten nach oben buendig an $Bottom. Eine Zeile ist eine Liste von Elementen
    # @{Control; X; Y; W; H}; Elemente ohne Control fallen weg, leere Zeilen und Gruppen ebenso. Rueckgabe: belegte Hoehe.
    param([Parameter(Mandatory)][object[]]$Groups, [int]$Left = 20, [int]$Width = 340, [int]$Bottom = 0, [int]$Gap = 6, [int]$GroupGap = 12, [int]$HeaderHeight = 18, [int]$HeaderGap = 4, [switch]$Measure)
    $plan = @()
    foreach ($g in $Groups) {
        $rows = @(foreach ($row in $g.Rows) {
            $items = @($row.Items | Where-Object { $null -ne $_ -and $null -ne $_.Control })
            if ($items.Count) { [pscustomobject]@{ Height = [int]$row.Height; Items = $items } }
        })
        if ($rows.Count) { $plan += [pscustomobject]@{ Header = $g.Header; Rows = $rows } }
    }
    $total = 0
    foreach ($g in $plan) {
        $total += $HeaderHeight + $HeaderGap
        $total += ($g.Rows | Measure-Object -Property Height -Sum).Sum + $Gap * ($g.Rows.Count - 1)
    }
    if ($plan.Count -gt 1) { $total += $GroupGap * ($plan.Count - 1) }
    if ($Measure) { return $total }
    $y = $Bottom - $total
    foreach ($g in $plan) {
        if ($g.Header) { $g.Header.SetBounds($Left, $y, $Width, $HeaderHeight); $g.Header.Visible = $true; $g.Header.Tag['Shown'] = $true }
        $y += $HeaderHeight + $HeaderGap
        foreach ($row in $g.Rows) {
            foreach ($it in $row.Items) {
                $w = if ($it.W) { [int]$it.W } else { $Width }
                $h = if ($it.H) { [int]$it.H } else { $row.Height }
                $it.Control.SetBounds($Left + [int]$it.X, $y + [int]$it.Y, $w, $h)
            }
            $y += $row.Height + $Gap
        }
        $y += $GroupGap - $Gap
    }
    foreach ($g in $Groups) { if ($g.Header -and -not ($plan | Where-Object { $_.Header -eq $g.Header })) { $g.Header.Visible = $false; $g.Header.Tag['Shown'] = $false } }
    return $total
}

function Update-CoopUiTexts([Windows.Forms.Control]$Root, [Windows.Forms.ToolTip]$ToolTip, [hashtable]$Tips) {
    # Kopfzeilen (Tag.CoopUiText) und Tooltips in der aktuellen Sprache.
    $stack = [Collections.Generic.Stack[Windows.Forms.Control]]::new(); $stack.Push($Root)
    while ($stack.Count) {
        $c = $stack.Pop()
        if ($c.Tag -is [hashtable] -and $c.Tag.ContainsKey('CoopUiText')) { $c.Text = Get-CoopUiText $c.Tag.CoopUiText }
        foreach ($child in $c.Controls) { $stack.Push($child) }
    }
    if ($ToolTip -and $Tips) { foreach ($entry in $Tips.GetEnumerator()) { if ($entry.Key) { $ToolTip.SetToolTip($entry.Key, (Get-CoopUiText $entry.Value)) } } }
}

function Get-CoopControlOverlaps([Windows.Forms.Control[]]$Controls) {
    # Fuer Pruefungen: Paare sichtbar gemeinter Steuerelemente, deren Rechtecke sich schneiden.
    $list = @($Controls | Where-Object { $_ })
    $hits = @()
    for ($i = 0; $i -lt $list.Count; $i++) {
        for ($j = $i + 1; $j -lt $list.Count; $j++) {
            if ($list[$i].Bounds.IntersectsWith($list[$j].Bounds)) { $hits += ('{0} x {1}' -f $list[$i].Name, $list[$j].Name) }
        }
    }
    return $hits
}

function Save-CoopFormSnapshot([Windows.Forms.Form]$Form, [string]$Path) {
    # Zeigt das Fenster weit ausserhalb des Bildschirms OHNE es zu aktivieren (kein Fokusraub), laesst es zeichnen und
    # holt das Bild mit PrintWindow (inklusive Titelleiste und selbst gezeichneter Felder). Rueckfall: DrawToBitmap.
    $Form.ShowInTaskbar = $false; $Form.StartPosition = 'Manual'; $Form.Location = [Drawing.Point]::new(-20000, -20000)
    $h = $Form.Handle
    # Handles aller Kinder anlegen, ohne das Fenster ueber WinForms (Show = Aktivieren) sichtbar zu machen.
    $create = [Windows.Forms.Control].GetMethod('CreateControl', [Reflection.BindingFlags]'NonPublic,Instance', $null, [type[]]@([bool]), $null)
    if ($create) { [void]$create.Invoke($Form, @($true)) }
    $SWP_NOSIZE = 0x1; $SWP_NOZORDER = 0x4; $SWP_NOACTIVATE = 0x10; $SWP_SHOWWINDOW = 0x40; $SWP_HIDEWINDOW = 0x80
    $bmp = [Drawing.Bitmap]::new($Form.Width, $Form.Height)
    try {
        [void][CoopUi.Native]::SetWindowPos($h, [IntPtr]::Zero, -20000, -20000, 0, 0, $SWP_NOSIZE -bor $SWP_NOZORDER -bor $SWP_NOACTIVATE -bor $SWP_SHOWWINDOW)
        $Form.PerformLayout()
        for ($i = 0; $i -lt 5; $i++) { [Windows.Forms.Application]::DoEvents(); Start-Sleep -Milliseconds 40 }
        $g = [Drawing.Graphics]::FromImage($bmp)
        $ok = $false
        try { $hdc = $g.GetHdc(); try { $ok = [CoopUi.Native]::PrintWindow($h, $hdc, 2) } finally { $g.ReleaseHdc($hdc) } } finally { $g.Dispose() }
        if (-not $ok) { $Form.DrawToBitmap($bmp, [Drawing.Rectangle]::new(0, 0, $Form.Width, $Form.Height)) }
        $bmp.Save([IO.Path]::GetFullPath($Path), [Drawing.Imaging.ImageFormat]::Png)
        return $ok
    } finally {
        [void][CoopUi.Native]::SetWindowPos($h, [IntPtr]::Zero, 0, 0, 0, 0, $SWP_NOSIZE -bor $SWP_NOZORDER -bor $SWP_NOACTIVATE -bor $SWP_HIDEWINDOW -bor 0x2)
        $bmp.Dispose()
    }
}
