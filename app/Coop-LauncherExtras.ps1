#requires -Version 7.0
# v0.7.19 (08.12.2026, docs/superpowers/specs/2026-12-08-paketordner-launcher-design.md 7.4 und 7.6): Logo aus der
# eigenen Spiel-EXE des Spielers und drei Werkzeuge auf der Hilfe-Seite. launcher_extras_edits.py bindet die Datei in
# Connect-Coop.ps1 ein (nach Coop-UiTheme.ps1).
# Logo: nur im Speicher. Es wird nie in eine Datei geschrieben, weder ins Paket noch nach AppData.
# Werkzeuge: Starten nur sichtbar. Die Firewall-Freigabe braucht Adminrechte und fragt dafuer ueber die Windows-Abfrage;
# Koop beenden und "Letzte Installation rueckgaengig" (10.12.2026, vorher "Mod entfernen") laufen sichtbar in einer Konsole ueber Start-CoopConsoleTool.ps1 (v0.7.21, vorher ueber Batchdateien), jeweils erst nach einer Rueckfrage; die Diagnose-Werkzeuge ebenso, ohne Rueckfrage.

if (-not ('CoopUi.IconNative' -as [type])) {
Add-Type -Namespace CoopUi -Name IconNative -MemberDefinition @'
[DllImport("user32.dll", CharSet=CharSet.Unicode, SetLastError=true)] public static extern uint PrivateExtractIcons(string file, int index, int cx, int cy, IntPtr[] icons, uint[] ids, uint count, uint flags);
[DllImport("user32.dll", SetLastError=true)] public static extern bool DestroyIcon(IntPtr icon);
'@
}
if (-not ('CoopUi.WindowAppId' -as [type])) {
# 08.12. (Task 9 Sichtpruefung): eigene AppUserModelID fuers Launcher-Fenster. Beim pwsh aus dem Microsoft Store (gepackte
# App) zeigt die Taskleiste sonst das Symbol des App-Pakets statt des Fenstersymbols; mit eigener ID zeigt sie das Logo.
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
namespace CoopUi {
public static class WindowAppId {
    [ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    public interface IPropertyStore {
        // PreserveSig: the methods return raw HRESULTs (no hidden retval pointer, which would unbalance a 32-bit stack).
        [PreserveSig] int GetCount(out uint count); [PreserveSig] int GetAt(uint index, out PropertyKey key);
        [PreserveSig] int GetValue(ref PropertyKey key, [Out] PropVariant value); [PreserveSig] int SetValue(ref PropertyKey key, [In] PropVariant value);
        [PreserveSig] int Commit();
    }
    [StructLayout(LayoutKind.Sequential, Pack = 4)] public struct PropertyKey { public Guid FormatId; public uint Id; }
    [StructLayout(LayoutKind.Sequential)] public class PropVariant { public ushort Type; ushort r1, r2, r3; public IntPtr Value; IntPtr v2; }
    [DllImport("shell32.dll")] static extern int SHGetPropertyStoreForWindow(IntPtr window, ref Guid iid, [MarshalAs(UnmanagedType.Interface)] out IPropertyStore store);
    // System.AppUserModel: 5 = ID, 3 = RelaunchIconResource.
    static PropertyKey Key(uint id) { PropertyKey k = new PropertyKey(); k.FormatId = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"); k.Id = id; return k; }
    static IPropertyStore Store(IntPtr window) {
        Guid iid = typeof(IPropertyStore).GUID; IPropertyStore store;
        Marshal.ThrowExceptionForHR(SHGetPropertyStoreForWindow(window, ref iid, out store)); return store;
    }
    public static void Set(IntPtr window, uint id, string text) {
        IPropertyStore store = Store(window); PropVariant v = new PropVariant(); v.Type = 31; v.Value = Marshal.StringToCoTaskMemUni(text);
        try { PropertyKey k = Key(id); Marshal.ThrowExceptionForHR(store.SetValue(ref k, v)); Marshal.ThrowExceptionForHR(store.Commit()); }
        finally { Marshal.FreeCoTaskMem(v.Value); Marshal.ReleaseComObject(store); }
    }
    public static string Get(IntPtr window, uint id) {
        IPropertyStore store = Store(window); PropVariant v = new PropVariant();
        try {
            PropertyKey k = Key(id); Marshal.ThrowExceptionForHR(store.GetValue(ref k, v));
            if (v.Type != 31 || v.Value == IntPtr.Zero) { return null; }
            try { return Marshal.PtrToStringUni(v.Value); } finally { Marshal.FreeCoTaskMem(v.Value); }
        } finally { Marshal.ReleaseComObject(store); }
    }
}
}
'@
}

$script:CoopLauncherExtraTexts = @{
    ru=@{
        ToolFirewall='Доступ через брандмауэр'
        ToolStop='Завершить сеанс'
        ToolRemove='Откат последней установки'
        TipToolFirewall='Для хоста. Разрешает в брандмауэре Windows доступ к игре, гаражу и сеансу только с VPN-адреса напарника. Windows запросит права администратора.'
        TipToolStop='Аварийно закрывает игру и сервер текущего сеанса кооператива.'
        TipToolRemove='Возвращает файлы, которые были в папке игры до последней установки или обновления. После обновления вернётся предыдущая версия мода, а не исходная игра. Сохранения останутся.'
        ConfirmStop='Завершить текущий сеанс кооператива? Игра и сервер закроются.'
        ConfirmRemove='Отменить последнюю установку?

В папку игры вернутся файлы, которые были там до последней установки или обновления (EXE игры, сервер и файлы LAN). После обновления вернётся предыдущая версия мода, а не исходная игра. Сохранения останутся. Сначала закройте игру. После завершения лаунчер закроется.'
        AskPartnerIp='IPv4 напарника в VPN (например, в Radmin VPN)'
        BadPartnerIp='Введите только один IPv4-адрес напарника, например 26.12.34.56.'
        AskOk='ОК'
        AskCancel='Отмена'
        ToolDiagnose='Диагностика'
        TipToolDiagnose='Запись, отметка и экспорт данных диагностики, а также запись сбоя. Для записи нужен Python 3.10 или новее.'
        DiagnoseRecord='Записать диагностику'
        DiagnoseMark='Добавить метку'
        DiagnoseExport='Экспорт диагностики'
        DiagnoseCrash='Записать сбой'
        DiagnoseCrashExport='Экспорт записи сбоя'
        ToolMissing='В пакете нет инструмента «{0}». Снова запустите установщик.'
    }
    es=@{
        ToolFirewall='Dar acceso en el firewall'
        ToolStop='Finalizar cooperativo'
        ToolRemove='Deshacer última instalación'
        TipToolFirewall='Para el anfitrión. Permite el acceso al juego, al garaje y a la sesión en el firewall de Windows solo desde la IP de la VPN del compañero. Windows pedirá permisos de administrador.'
        TipToolStop='En caso de emergencia, cierra el juego y el servidor de la sesión cooperativa en curso.'
        TipToolRemove='Recupera los archivos que había en la carpeta del juego antes de la última instalación o actualización. Tras actualizar se recupera la versión anterior del mod, no el juego original. Se conservan las partidas.'
        ConfirmStop='¿Finalizar la sesión cooperativa actual? Se cerrarán el juego y el servidor.'
        ConfirmRemove='¿Deshacer la última instalación?

Se recuperarán los archivos de la carpeta del juego anteriores a la última instalación o actualización (EXE del juego, servidor y archivos LAN). Tras actualizar se recupera la versión anterior del mod, no el juego original. Se conservan las partidas. El juego debe estar cerrado. El lanzador se cerrará al terminar.'
        AskPartnerIp='IPv4 del compañero en la VPN (p. ej., Radmin VPN)'
        BadPartnerIp='Introduce una sola dirección IPv4 de tu compañero, por ejemplo, 26.12.34.56.'
        AskOk='Aceptar'
        AskCancel='Cancelar'
        ToolDiagnose='Diagnóstico'
        TipToolDiagnose='Graba, marca y exporta datos de diagnóstico o registra un fallo. Para grabar necesitas Python 3.10 o posterior.'
        DiagnoseRecord='Grabar diagnóstico'
        DiagnoseMark='Añadir marca'
        DiagnoseExport='Exportar diagnóstico'
        DiagnoseCrash='Registrar fallo'
        DiagnoseCrashExport='Exportar registro del fallo'
        ToolMissing='Falta la herramienta «{0}» en el paquete. Vuelve a ejecutar el instalador.'
    }
    pt=@{
        ToolFirewall='Liberar parceiro no firewall'
        ToolStop='Encerrar modo cooperativo'
        ToolRemove='Desfazer última instalação'
        TipToolFirewall='Para o anfitrião. Libera o jogo, a garagem e a sessão no Firewall do Windows só para o IP da VPN do parceiro. O Windows vai pedir permissão de administrador.'
        TipToolStop='Em caso de emergência, fecha o jogo e o servidor da sessão cooperativa atual.'
        TipToolRemove='Restaura os arquivos da pasta do jogo anteriores à última instalação ou atualização. Após uma atualização, volta a versão anterior do mod, não o jogo original. Os jogos salvos são mantidos.'
        ConfirmStop='Encerrar a sessão cooperativa atual? O jogo e o servidor serão fechados.'
        ConfirmRemove='Desfazer a última instalação?

Os arquivos da pasta do jogo anteriores à última instalação ou atualização serão restaurados (EXE do jogo, servidor e arquivos da LAN). Após uma atualização, volta a versão anterior do mod, não o jogo original. Os jogos salvos são mantidos. O jogo deve estar fechado. O inicializador será fechado ao final.'
        AskPartnerIp='IPv4 do parceiro na VPN (como a do Radmin VPN)'
        BadPartnerIp='Digite apenas um endereço IPv4 do parceiro, por exemplo, 26.12.34.56.'
        AskOk='OK'
        AskCancel='Cancelar'
        ToolDiagnose='Diagnóstico'
        TipToolDiagnose='Grave, marque e exporte dados de diagnóstico ou registre uma falha. Para gravar, use Python 3.10 ou superior.'
        DiagnoseRecord='Gravar diagnóstico'
        DiagnoseMark='Adicionar marcador'
        DiagnoseExport='Exportar diagnóstico'
        DiagnoseCrash='Registrar falha'
        DiagnoseCrashExport='Exportar registro da falha'
        ToolMissing='A ferramenta “{0}” não está no pacote. Execute o instalador de novo.'
    }
    de = @{
        ToolFirewall = 'Firewall für Partner freigeben'; ToolStop = 'Koop beenden'; ToolRemove = 'Letzte Installation rückgängig'
        TipToolFirewall = 'Für den Host: gibt Spiel, Garage und Sitzung in der Windows-Firewall nur für die VPN-IP des Partners frei. Windows fragt nach Adminrechten.'
        TipToolStop = 'Notfall: beendet Spiel und Server der laufenden Koop-Sitzung.'
        TipToolRemove = 'Holt die Dateien zurück, die vor der letzten Installation oder dem letzten Update im Spielordner lagen. Nach einem Update ist das die vorige Mod-Version, nicht das Originalspiel. Spielstände bleiben.'
        ConfirmStop = 'Die laufende Koop-Sitzung jetzt beenden? Spiel und Server werden geschlossen.'
        ConfirmRemove = "Letzte Installation rückgängig machen?`n`nDie Dateien, die vor der letzten Installation oder dem letzten Update im Spielordner lagen (Spiel-EXE, Server, LAN-Dateien), kommen zurück. Nach einem Update ist das die vorige Mod-Version, nicht das Originalspiel. Spielstände bleiben. Das Spiel muss geschlossen sein. Der Launcher schließt sich danach."
        AskPartnerIp = 'VPN-IPv4-Adresse des Partners (z. B. aus Radmin VPN):'
        BadPartnerIp = 'Bitte genau eine IPv4-Adresse des Partners eingeben, z. B. 26.12.34.56.'
        AskOk = 'OK'; AskCancel = 'Abbrechen'
        ToolDiagnose = 'Diagnose-Werkzeuge'; TipToolDiagnose = 'Diagnose aufnehmen, markieren, exportieren; Absturz aufnehmen. Aufnahmen brauchen Python 3.10+.'
        DiagnoseRecord = 'Diagnose aufnehmen'; DiagnoseMark = 'Markierung setzen'; DiagnoseExport = 'Diagnose exportieren'; DiagnoseCrash = 'Absturz aufnehmen'; DiagnoseCrashExport = 'Absturzaufnahme exportieren'
        ToolMissing = 'Dieses Werkzeug fehlt im Paket: {0}. Bitte das Setup erneut ausführen.'
    }
    en = @{
        ToolFirewall = 'Allow partner through firewall'; ToolStop = 'Stop co-op'; ToolRemove = 'Undo last installation'
        TipToolFirewall = 'For the host: allows game, garage and session in Windows Firewall only for the partner''s VPN IP. Windows asks for admin rights.'
        TipToolStop = 'Emergency: closes game and server of the running co-op session.'
        TipToolRemove = 'Brings back the files that were in the game folder before the last installation or update. After an update that is the previous mod version, not the original game. Saves stay.'
        ConfirmStop = 'Stop the running co-op session now? Game and server will be closed.'
        ConfirmRemove = "Undo the last installation?`n`nThe files that were in the game folder before the last installation or update (game EXE, server, LAN files) come back. After an update that is the previous mod version, not the original game. Saves stay. The game must be closed. The launcher closes afterwards."
        AskPartnerIp = 'Partner''s VPN IPv4 address (e.g. from Radmin VPN):'
        BadPartnerIp = 'Please enter exactly one IPv4 address of your partner, e.g. 26.12.34.56.'
        AskOk = 'OK'; AskCancel = 'Cancel'
        ToolDiagnose = 'Diagnostics tools'; TipToolDiagnose = 'Record, mark and export diagnostics; capture a crash. Recording needs Python 3.10+.'
        DiagnoseRecord = 'Record diagnostics'; DiagnoseMark = 'Add marker'; DiagnoseExport = 'Export diagnostics'; DiagnoseCrash = 'Capture crash'; DiagnoseCrashExport = 'Export crash capture'
        ToolMissing = 'This tool is missing in the package: {0}. Please run the setup again.'
    }
}

function Add-CoopLauncherExtraTexts {
    # Ergaenzt die Texte der Optik-Schicht (Coop-UiTheme.ps1), damit Update-CoopUiTexts sie mit der Sprache wechselt.
    foreach ($language in 'de','en','ru','es','pt') {
        foreach ($pair in $script:CoopLauncherExtraTexts[$language].GetEnumerator()) { $script:CoopUiTexts[$language][$pair.Key] = $pair.Value }
    }
}

# --- Logo -------------------------------------------------------------------------------------------------------

function Get-CoopExeIcon([string]$Path, [int]$Size = 256) {
    # Erstes Symbol der Datei in Size, sonst 48, sonst 32 Pixel. Fehler ergeben $null, nie eine Ausnahme.
    try {
        if (-not $Path -or -not (Test-Path -LiteralPath $Path -PathType Leaf)) { return $null }
        foreach ($s in @(@($Size, 48, 32) | Select-Object -Unique)) {
            $handles = [IntPtr[]]::new(1); $ids = [uint32[]]::new(1)
            $count = [CoopUi.IconNative]::PrivateExtractIcons($Path, 0, $s, $s, $handles, $ids, 1, 0)
            if ($count -eq 0 -or $count -eq [uint32]::MaxValue -or $handles[0] -eq [IntPtr]::Zero) { continue }
            try {
                $shared = [Drawing.Icon]::FromHandle($handles[0])
                try { return $shared.Clone() } finally { $shared.Dispose() }
            } finally { [void][CoopUi.IconNative]::DestroyIcon($handles[0]) }
        }
    } catch {}
    return $null
}

function Get-CoopGameIcon([string]$GameDirectory, [int]$Size = 256) {
    # Symbol aus <Spielordner>\Need For Speed The Run.exe (die eigene Installation des Spielers).
    try {
        $dir = ([string]$GameDirectory).Trim().Trim('"')
        if (-not $dir) { return $null }
        return Get-CoopExeIcon -Path (Join-Path $dir 'Need For Speed The Run.exe') -Size $Size
    } catch { return $null }
}

function ConvertTo-CoopLogoBitmap([Drawing.Icon]$Icon, [int]$Size) {
    $source = $Icon.ToBitmap()
    try {
        $bitmap = [Drawing.Bitmap]::new($Size, $Size)
        $g = [Drawing.Graphics]::FromImage($bitmap)
        try {
            $g.InterpolationMode = [Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
            $g.PixelOffsetMode = [Drawing.Drawing2D.PixelOffsetMode]::HighQuality
            $g.DrawImage($source, 0, 0, $Size, $Size)
        } finally { $g.Dispose() }
        return $bitmap
    } finally { $source.Dispose() }
}

function Get-CoopLogoBox([Windows.Forms.Control]$Parent, [string]$Name) {
    $box = $Parent.Controls[$Name]
    if (-not $box) {
        $box = [Windows.Forms.PictureBox]::new(); $box.Name = $Name; $box.BackColor = [Drawing.Color]::Transparent
        $box.SizeMode = [Windows.Forms.PictureBoxSizeMode]::Zoom; $box.TabStop = $false; $box.Tag = @{ Skip = $true }
        $Parent.Controls.Add($box); $box.BringToFront()
    }
    return $box
}

function Update-CoopLauncherLogoLayout([Windows.Forms.Control]$HeaderTitle, [Windows.Forms.Control]$Banner) {
    # Kopfleiste: Logo 28 px bei (12,8), der Titel beginnt dann bei 48 statt 16 (rechter Rand bleibt).
    # Kopfbild: Logo 100 px rechts oben; Texte im Kopfbild enden 8 px davor.
    $logo = $script:CoopLauncherLogo
    if (-not $logo -or -not $logo.Small) { return }
    $shown = [bool]$script:CoopLauncherIcon
    $right = $HeaderTitle.Right; $left = if ($shown) { 48 } else { 16 }
    $HeaderTitle.SetBounds($left, $HeaderTitle.Top, [Math]::Max(0, $right - $left), $HeaderTitle.Height)
    $logo.Small.SetBounds(12, 8, 28, 28)
    $logo.Large.SetBounds($Banner.Width - 100 - 20, 12, 100, 100)
    if ($shown) {
        $limit = $logo.Large.Left - 8
        foreach ($control in @($Banner.Controls)) {
            if ($control -ne $logo.Large -and $control.Left -lt $limit -and $control.Right -gt $limit) { $control.Width = $limit - $control.Left }
        }
    }
}

$script:CoopLauncherAppId = 'DogeDuck.TheRunCoop.Launcher'
$script:CoopLauncherAppIcons = @{}

function Set-CoopWindowAppId($Form, [string]$IconResource) {
    # Erst die Symbolquelle (RelaunchIconResource), dann die ID: beim Wechsel der ID liest die Taskleiste den Knopf neu.
    try {
        [CoopUi.WindowAppId]::Set($Form.Handle, 3, $IconResource)
        [CoopUi.WindowAppId]::Set($Form.Handle, 5, $script:CoopLauncherAppId)
        return $true
    } catch { return $false }
}

function Register-CoopWindowAppId($Form, [string]$IconResource) {
    # Setzt die ID, sobald das Fenster existiert (auch nach einem neu erzeugten Handle). Erzwingt den Handle nie vorzeitig.
    $known = $script:CoopLauncherAppIcons.ContainsKey($Form)
    $script:CoopLauncherAppIcons[$Form] = $IconResource
    if ($Form.IsHandleCreated) { return Set-CoopWindowAppId -Form $Form -IconResource $IconResource }
    if (-not $known) { $Form.Add_HandleCreated({ param($s, $e) [void](Set-CoopWindowAppId -Form $s -IconResource $script:CoopLauncherAppIcons[$s]) }) }
    return $true
}

function Get-CoopWindowAppId($Form) {
    # Fuer Tests: ID und Symbolquelle des Fensters (erzeugt den Handle). Nicht gesetzt: $null.
    try { return [ordered]@{ Id = [CoopUi.WindowAppId]::Get($Form.Handle, 5); Icon = [CoopUi.WindowAppId]::Get($Form.Handle, 3) } }
    catch { return [ordered]@{ Id = $null; Icon = $null } }
}

function Set-CoopLauncherLogo {
    # Liest das Logo aus der Spiel-EXE und setzt Fenstersymbol, kleines Logo in der Kopfleiste und grosses im Kopfbild.
    # Wiederholbar (z. B. bei geaendertem Spielordner): ersetzt und entsorgt die alten Bilder. Ohne Symbol: nur Text.
    param($Form, [Windows.Forms.Control]$HeaderBar, [Windows.Forms.Control]$HeaderTitle, [Windows.Forms.Control]$Banner, [string]$GameDirectory)
    if (-not $script:CoopLauncherLogo) { $script:CoopLauncherLogo = @{ DefaultIcon = $Form.Icon } }
    $small = Get-CoopLogoBox $HeaderBar 'launcherLogoSmall'; $large = Get-CoopLogoBox $Banner 'launcherLogoLarge'
    $script:CoopLauncherLogo.Small = $small; $script:CoopLauncherLogo.Large = $large
    $icon = Get-CoopGameIcon -GameDirectory $GameDirectory -Size 256
    $oldIcon = $script:CoopLauncherIcon; $script:CoopLauncherIcon = $icon
    $Form.Icon = if ($icon) { $icon } else { $script:CoopLauncherLogo.DefaultIcon }
    if ($icon) { [void](Register-CoopWindowAppId -Form $Form -IconResource ((Join-Path ([string]$GameDirectory).Trim().Trim('"') 'Need For Speed The Run.exe') + ',0')) }
    foreach ($pair in @(@($small, 28), @($large, 100))) {
        $box = $pair[0]; $old = $box.Image
        $box.Image = if ($icon) { ConvertTo-CoopLogoBitmap $icon $pair[1] } else { $null }
        if ($old) { $old.Dispose() }
        $box.Visible = [bool]$icon; $box.Tag = @{ Skip = -not $icon }
    }
    if ($oldIcon) { $oldIcon.Dispose() }
    Update-CoopLauncherLogoLayout -HeaderTitle $HeaderTitle -Banner $Banner
    return [bool]$icon
}

function Get-CoopLauncherExtrasState([Windows.Forms.Control]$HeaderTitle, [object[]]$Tools, [hashtable]$Tips) {
    # Fuer -ValidateForm: Logo da?, Titelposition, Werkzeug-Knoepfe und ihre Tooltips.
    $icon = $script:CoopLauncherIcon
    return [ordered]@{ Logo = [bool]$icon; IconSize = $(if ($icon) { $icon.Width } else { 0 }); TitleLeft = $HeaderTitle.Left
        Tools = @($Tools | ForEach-Object { $_.Name }); ToolTips = @($Tools | ForEach-Object { [string]$Tips[$_] }) }
}

# --- Werkzeuge ----------------------------------------------------------------------------------------------------
# Austauschbar fuer Tests: Start (Datei, Argumente, Verb), Rueckfrage Ja/Nein, Eingabe mit Vorschlag, Meldung.

$script:CoopToolStart = {
    param($File, $Arguments, $Verb)
    $info = [Diagnostics.ProcessStartInfo]::new($File); $info.UseShellExecute = $true
    if ($Arguments) { $info.Arguments = $Arguments }
    if ($Verb) { $info.Verb = $Verb }
    [void][Diagnostics.Process]::Start($info)
    $true
}
$script:CoopToolConfirm = {
    param($Text)
    [Windows.Forms.MessageBox]::Show([string]$Text, 'The Run Co-op', [Windows.Forms.MessageBoxButtons]::YesNo, [Windows.Forms.MessageBoxIcon]::Question) -eq [Windows.Forms.DialogResult]::Yes
}
$script:CoopToolMessage = {
    param($Text)
    [void][Windows.Forms.MessageBox]::Show([string]$Text, 'The Run Co-op', [Windows.Forms.MessageBoxButtons]::OK, [Windows.Forms.MessageBoxIcon]::Warning)
}
$script:CoopToolAsk = { param($Text, $Default) Show-CoopAskDialog $Text $Default }

function Show-CoopAskDialog([string]$Text, [string]$Default) {
    # Kleiner Eingabedialog im Launcher-Stil. Rueckgabe: Text bei OK, $null bei Abbrechen.
    $colors = $script:CoopUiColors
    $dialog = [Windows.Forms.Form]::new()
    try {
        $dialog.Text = 'The Run Co-op'; $dialog.FormBorderStyle = 'FixedDialog'; $dialog.MaximizeBox = $false; $dialog.MinimizeBox = $false
        $dialog.ShowInTaskbar = $false; $dialog.StartPosition = 'CenterParent'; $dialog.ClientSize = [Drawing.Size]::new(440, 132)
        $dialog.Font = New-Object Drawing.Font('Segoe UI', 9)
        if ($colors) { $dialog.BackColor = $colors.Field; $dialog.ForeColor = $colors.Text }
        $label = [Windows.Forms.Label]::new(); $label.Text = $Text; $label.SetBounds(16, 12, 408, 38); $dialog.Controls.Add($label)
        $box = [Windows.Forms.TextBox]::new(); $box.Text = $Default; $box.SetBounds(16, 54, 408, 26); $dialog.Controls.Add($box)
        if ($colors) { $box.BackColor = $colors.Field; $box.ForeColor = $colors.Text; $box.BorderStyle = 'FixedSingle' }
        $ok = [Windows.Forms.Button]::new(); $ok.Text = Get-CoopUiText AskOk; $ok.SetBounds(232, 92, 92, 28); $ok.DialogResult = 'OK'
        $cancel = [Windows.Forms.Button]::new(); $cancel.Text = Get-CoopUiText AskCancel; $cancel.SetBounds(332, 92, 92, 28); $cancel.DialogResult = 'Cancel'
        foreach ($button in $ok, $cancel) { $button.FlatStyle = 'Flat'; if ($colors) { $button.FlatAppearance.BorderColor = $colors.Edge }; $dialog.Controls.Add($button) }
        $dialog.AcceptButton = $ok; $dialog.CancelButton = $cancel
        if (Get-Command Set-CoopDarkTitleBar -ErrorAction SilentlyContinue) { [void](Set-CoopDarkTitleBar $dialog) }
        if ($dialog.ShowDialog([Windows.Forms.Form]::ActiveForm) -eq [Windows.Forms.DialogResult]::OK) { return $box.Text }
        return $null
    } finally { $dialog.Dispose() }
}

function ConvertTo-CoopPartnerIp([string]$Text) {
    # Genau eine IPv4 in Punktschreibweise, nicht 0.0.0.0 und nicht 255.255.255.255 (wie Enable-HostFirewall.ps1).
    $value = ([string]$Text).Trim()
    if ($value -notmatch '^\d{1,3}(\.\d{1,3}){3}$') { return $null }
    $address = $null
    if (-not [Net.IPAddress]::TryParse($value, [ref]$address) -or $address.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork) { return $null }
    $value = $address.ToString()
    if ($value -in '0.0.0.0', '255.255.255.255') { return $null }
    return $value
}

function Get-CoopPartnerIpSuggestion([string]$Text) {
    $address = ConvertTo-CoopPartnerIp $Text
    if ($address) { return $address }
    return ''
}

function Start-CoopTool([string]$File, [string]$Arguments, [string]$Verb) {
    try { return [bool](& $script:CoopToolStart $File $Arguments $Verb) }
    catch {
        # Abgelehnte Windows-Abfrage (UAC, Fehler 1223) ist kein Fehler; alles andere wird gemeldet.
        for ($e = $_.Exception; $e; $e = $e.InnerException) {
            if ($e -is [ComponentModel.Win32Exception] -and $e.NativeErrorCode -eq 1223) { return $false }
        }
        & $script:CoopToolMessage $_.Exception.Message
        return $false
    }
}

function Invoke-CoopFirewallTool([string]$PackageDirectory, [string]$GameDirectory, [string]$SuggestedIp) {
    # Host: Enable-HostFirewall.ps1 sichtbar mit Adminrechten (Windows-Abfrage), Fenster bleibt offen.
    $answer = & $script:CoopToolAsk (Get-CoopUiText AskPartnerIp) ([string]$SuggestedIp)
    if ($null -eq $answer -or -not ([string]$answer).Trim()) { return $false }
    $address = ConvertTo-CoopPartnerIp $answer
    if (-not $address) { & $script:CoopToolMessage (Get-CoopUiText BadPartnerIp); return $false }
    $arguments = '-NoProfile -NoExit -File "' + (Join-Path $PackageDirectory 'Enable-HostFirewall.ps1') + '"'
    $game = ([string]$GameDirectory).Trim().Trim('"')
    if ($game) { $arguments += ' -GameDirectory "' + ($game -replace '(\\+)$', '$1$1') + '"' }   # "C:\x\" wuerde das Anfuehrungszeichen schlucken
    $arguments += ' -FriendVpnAddress ' + $address
    return Start-CoopTool (Join-Path $PSHOME 'pwsh.exe') $arguments 'RunAs'
}

# --- v0.7.21 (package_tidy_edits): Konsolen-Werkzeuge ohne Batchdateien ----------------------------------------------
# Start-CoopConsoleTool.ps1 (neben dieser Datei) fuehrt genau ein Werkzeug seiner festen Tabelle sichtbar in Windows
# PowerShell 5.1 aus und wartet danach auf Enter. $PackageDirectory ist hier der Ordner der Skripte (app\).
$script:CoopConsoleTools = @('Stop', 'Restore', 'DiagnoseRecord', 'DiagnoseMark', 'DiagnoseExport', 'CrashCapture', 'CrashExport')
# Menue des Diagnose-Knopfs: Werkzeug = Textschluessel, in dieser Reihenfolge.
$script:CoopDiagnoseMenu = [ordered]@{ DiagnoseRecord = 'DiagnoseRecord'; DiagnoseMark = 'DiagnoseMark'; DiagnoseExport = 'DiagnoseExport'; CrashCapture = 'DiagnoseCrash'; CrashExport = 'DiagnoseCrashExport' }

function Start-CoopConsoleTool([string]$PackageDirectory, [string]$Tool) {
    # Nur Werkzeuge der Tabelle; Start sichtbar, ohne Adminrechte, Richtlinie RemoteSigned nur fuer diesen Prozess.
    if ($script:CoopConsoleTools -cnotcontains $Tool) { return $false }
    $starter = Join-Path $PackageDirectory 'Start-CoopConsoleTool.ps1'
    if (-not (Test-Path -LiteralPath $starter -PathType Leaf)) { & $script:CoopToolMessage ((Get-CoopUiText ToolMissing) -f 'Start-CoopConsoleTool.ps1'); return $false }
    $language = if ($script:CoopLanguage -cin @('de','en','ru','es','pt')) { $script:CoopLanguage } else { 'en' }
    $arguments = '-NoProfile -ExecutionPolicy RemoteSigned -File "' + $starter + '" -Tool ' + $Tool + ' -Language ' + $language
    return Start-CoopTool (Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe') $arguments ''
}

function Invoke-CoopDiagnoseTool([string]$PackageDirectory, [string]$Tool) {
    # Ein Eintrag des Diagnose-Menues, ohne Rueckfrage (nichts wird beendet oder zurueckgesetzt).
    if (-not $script:CoopDiagnoseMenu.Contains($Tool)) { return $false }
    return Start-CoopConsoleTool $PackageDirectory $Tool
}

function New-CoopDiagnoseMenu([string]$PackageDirectory) {
    # Menue des Knopfs "Diagnose-Werkzeuge": fuenf Eintraege; die Texte folgen beim Oeffnen der Sprache des Launchers.
    $menu = [Windows.Forms.ContextMenuStrip]::new(); $menu.Name = 'toolDiagnoseMenu'; $menu.ShowImageMargin = $false
    foreach ($tool in $script:CoopDiagnoseMenu.Keys) {
        $item = [Windows.Forms.ToolStripMenuItem]::new(); $item.Name = 'diagnose' + $tool
        $item.Tag = @{ Tool = $tool; CoopUiText = $script:CoopDiagnoseMenu[$tool]; PackageDirectory = $PackageDirectory }
        $item.Text = Get-CoopUiText $item.Tag.CoopUiText
        $item.Add_Click({ [void](Invoke-CoopDiagnoseTool $this.Tag.PackageDirectory $this.Tag.Tool) })
        [void]$menu.Items.Add($item)
    }
    $menu.Add_Opening({ foreach ($item in $this.Items) { $item.Text = Get-CoopUiText $item.Tag.CoopUiText } })
    return , $menu
}

function Get-CoopDiagnoseMenuState($Menu) {
    # Fuer -ValidateForm und Tests: Werkzeug und Text jedes Eintrags in der aktuellen Sprache.
    return @($Menu.Items | ForEach-Object { [ordered]@{ Name = $_.Name; Tool = $_.Tag.Tool; Text = (Get-CoopUiText $_.Tag.CoopUiText) } })
}

function Invoke-CoopStopTool([string]$PackageDirectory) {
    # Notfall: Stop-Coop.ps1 (beendet Spiel und Server der laufenden Sitzung), nach Rueckfrage.
    if (-not (& $script:CoopToolConfirm (Get-CoopUiText ConfirmStop))) { return $false }
    return Start-CoopConsoleTool $PackageDirectory 'Stop'
}

function Invoke-CoopRemoveTool([string]$PackageDirectory, $Form) {
    # Restore-Installation.ps1 (Stand vor der LETZTEN Installation, nach einem Update also die vorige Mod-Version), nach deutlicher Rueckfrage; danach schliesst sich der Launcher.
    if (-not (& $script:CoopToolConfirm (Get-CoopUiText ConfirmRemove))) { return $false }
    if (-not (Start-CoopConsoleTool $PackageDirectory 'Restore')) { return $false }
    if ($Form) { $Form.Close() }
    return $true
}
