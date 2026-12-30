#requires -Version 7.0
# B2 Partner-Anzeige (Claude 17.11.2026): kleines Fenster, immer im Vordergrund, nimmt dem Spiel nie den Fokus.
# Zeigt Abstand und Richtung zu jedem Mitspieler. Liest nur (Coop-PartnerCore.ps1), schreibt nichts ins Spiel.
# Sichtbar nur, wenn das Spiel im Fenster- oder Rahmenlos-Modus laeuft. -SelfTest baut nur das Fenster.
param([switch]$SelfTest,[string]$Screenshot,[int]$GamePid=0,[ValidateSet('auto','de','en','ru','es','pt')][string]$Language='auto',
      [ValidateRange(100,2000)][int]$IntervalMs=250)
$ErrorActionPreference='Stop'
trap{
    if(!$SelfTest){Add-Type -AssemblyName System.Windows.Forms;[void][Windows.Forms.MessageBox]::Show($_.Exception.Message,'The Run Co-op / Koop – Partner')}
    throw $_
}
. (Join-Path $PSScriptRoot 'Coop-Language.ps1')
. (Join-Path $PSScriptRoot 'Coop-PartnerCore.ps1')
$script:CoopLanguage=Get-CoopLanguage $Language
$script:PartnerTexts=@{
    ru=@{
        Title='Кооператив – Напарник'
        Searching='Поиск игры…'
        Choose='Открыто несколько игр. Выберите одну выше.'
        NoAccess='Нет доступа к игре. Запустите с теми же правами.'
        NoSession='Ожидание сеанса…'
        NoCar='Вашей машины нет в кадре (меню или ролик).'
        NoPartner='Машина напарника не найдена.'
        Sectors=@('впереди','впереди справа','справа','сзади справа','сзади','сзади слева','слева','впереди слева')
        Higher='на {0:N0} м выше'
        Lower='на {0:N0} м ниже'
        Player='Игрок {0}'
        Game='PID {0} · {1}'
        Hint='Только чтение · окно или режим без рамки'
    }
    es=@{
        Title='Cooperativo – Compañero'
        Searching='Buscando el juego…'
        Choose='Hay varias partidas. Elige una arriba.'
        NoAccess='No se puede leer el juego. Usa los mismos permisos.'
        NoSession='Esperando la sesión…'
        NoCar='Sin coche propio (menú o escena).'
        NoPartner='No se encontró el coche de tu compañero.'
        Sectors=@('delante','delante a la derecha','derecha','detrás a la derecha','detrás','detrás a la izquierda','izquierda','delante a la izquierda')
        Higher='{0:N0} m más arriba'
        Lower='{0:N0} m más abajo'
        Player='Jugador {0}'
        Game='PID {0} · {1}'
        Hint='Solo lectura · ventana o sin bordes'
    }
    pt=@{
        Title='Coop – Parceiro'
        Searching='Procurando o jogo…'
        Choose='Várias partidas abertas. Escolha uma acima.'
        NoAccess='Sem acesso ao jogo. Use as mesmas permissões.'
        NoSession='Aguardando a sessão…'
        NoCar='Sem carro próprio (menu ou cena).'
        NoPartner='Carro do parceiro não encontrado.'
        Sectors=@('à frente','à frente à direita','à direita','atrás à direita','atrás','atrás à esquerda','à esquerda','à frente à esquerda')
        Higher='{0:N0} m acima'
        Lower='{0:N0} m abaixo'
        Player='Jogador {0}'
        Game='PID {0} · {1}'
        Hint='Somente leitura · janela ou sem bordas'
    }
    de=@{Title='Koop – Partner';Searching='Spiel wird gesucht …';Choose='Mehrere Spiele offen – oben eins wählen.';NoAccess='Kein Lesezugriff auf das Spiel (gleiche Rechte wie das Spiel nötig).'
        NoSession='Warte auf die Koop-Sitzung …';NoCar='Kein eigenes Auto (Menü oder Zwischensequenz).';NoPartner='Kein Partner-Auto gefunden.'
        Sectors=@('vorne','vorne rechts','rechts','hinten rechts','hinten','hinten links','links','vorne links')
        Higher='{0:N0} m höher';Lower='{0:N0} m tiefer';Player='Spieler {0}';Game='PID {0} · {1}';Hint='Nur lesend · Spiel im Fenster- oder Rahmenlos-Modus'}
    en=@{Title='Co-op – Partner';Searching='Looking for the game …';Choose='Several games open – pick one above.';NoAccess='Cannot read the game (needs the same rights as the game).'
        NoSession='Waiting for the co-op session …';NoCar='No own car (menu or cutscene).';NoPartner='No partner car found.'
        Sectors=@('ahead','ahead right','right','behind right','behind','behind left','left','ahead left')
        Higher='{0:N0} m higher';Lower='{0:N0} m lower';Player='Player {0}';Game='PID {0} · {1}';Hint='Read-only · game in windowed or borderless mode'}
}
$T=$script:PartnerTexts[$script:CoopLanguage]
$culture=[Globalization.CultureInfo]::GetCultureInfo((@{de='de-DE';en='en-US';ru='ru-RU';es='es-ES';pt='pt-BR'}[$script:CoopLanguage]))

function Format-PartnerDistance([double]$Meters){
    if($Meters -lt 1000){return [string]::Format($culture,'{0:N0} m',$Meters)}
    return [string]::Format($culture,'{0:N1} km',$Meters/1000)
}
function Format-PartnerLine($Partner){
    $parts=@($T.Sectors[$Partner.Sector])
    if([Math]::Abs($Partner.Height) -ge 5){$parts+=[string]::Format($culture,$(if($Partner.Height -gt 0){$T.Higher}else{$T.Lower}),[Math]::Abs($Partner.Height))}
    return $parts -join ' · '
}

Add-Type -AssemblyName System.Windows.Forms,System.Drawing
if(-not ('CoopPartner.PartnerForm' -as [type])){
Add-Type -ReferencedAssemblies System.Windows.Forms,System.Windows.Forms.Primitives,System.ComponentModel.Primitives,System.Drawing.Primitives,System.Private.CoreLib,System.Runtime -TypeDefinition @'
namespace CoopPartner {
    // Never takes the focus from the game: shown without activation, WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW.
    public class PartnerForm : System.Windows.Forms.Form {
        protected override bool ShowWithoutActivation { get { return true; } }
        protected override System.Windows.Forms.CreateParams CreateParams {
            get { var p = base.CreateParams; p.ExStyle |= 0x08000000 | 0x80; return p; }
        }
    }
}
'@
}
[Windows.Forms.Application]::EnableVisualStyles()

$C=@{Bg=[Drawing.Color]::FromArgb(24,24,27);Panel=[Drawing.Color]::FromArgb(36,36,40);Text=[Drawing.Color]::FromArgb(235,235,235)
     Muted=[Drawing.Color]::FromArgb(150,150,155);Ring=[Drawing.Color]::FromArgb(70,70,78)
     Partner=@([Drawing.Color]::FromArgb(230,120,30),[Drawing.Color]::FromArgb(60,180,230),[Drawing.Color]::FromArgb(200,100,220))}
$font=New-Object Drawing.Font('Segoe UI',9)
$big=New-Object Drawing.Font('Segoe UI',18,[Drawing.FontStyle]::Bold)
$state=@{Game=$null;Snapshot=$null;Message=$T.Searching;Choice=0;Pids='';Tick=0}

$form=New-Object CoopPartner.PartnerForm
$form.Text=$T.Title;$form.ClientSize='260,330';$form.BackColor=$C.Bg;$form.ForeColor=$C.Text;$form.Font=$font
$form.FormBorderStyle='FixedToolWindow';$form.TopMost=$true;$form.ShowInTaskbar=$false;$form.Opacity=0.9;$form.StartPosition='Manual'
$area=[Windows.Forms.Screen]::PrimaryScreen.WorkingArea
$form.Location=New-Object Drawing.Point(($area.Right-$form.Width-16),($area.Top+16))

$pick=New-Object Windows.Forms.ComboBox;$pick.Dock='Top';$pick.DropDownStyle='DropDownList';$pick.Visible=$false
$pick.BackColor=$C.Panel;$pick.ForeColor=$C.Text;$pick.FlatStyle='Flat'
$status=New-Object Windows.Forms.Label;$status.Dock='Bottom';$status.Height=44;$status.Padding='8,2,8,4';$status.ForeColor=$C.Muted;$status.Text=$T.Searching
$canvas=New-Object Windows.Forms.PictureBox;$canvas.Dock='Fill';$canvas.BackColor=$C.Bg
$form.Controls.Add($canvas);$form.Controls.Add($status);$form.Controls.Add($pick)

$canvas.Add_Paint({param($s,$e)
    $g=$e.Graphics;$g.SmoothingMode='AntiAlias';$g.TextRenderingHint='ClearTypeGridFit'
    $w=$s.ClientSize.Width;$r=[Math]::Min(($w-40)/2,78);$cx=$w/2;$cy=$r+14
    $ring=New-Object Drawing.Pen($C.Ring,2);$g.DrawEllipse($ring,[single]($cx-$r),[single]($cy-$r),[single](2*$r),[single](2*$r));$ring.Dispose()
    $own=New-Object Drawing.SolidBrush($C.Text)                      # own car: triangle pointing up = driving direction
    $g.FillPolygon($own,[Drawing.PointF[]]@((New-Object Drawing.PointF($cx,($cy-11))),(New-Object Drawing.PointF(($cx-7),($cy+8))),(New-Object Drawing.PointF(($cx+7),($cy+8)))));$own.Dispose()
    $partners=if($state.Snapshot){@($state.Snapshot.Partners|Sort-Object Distance)}else{@()}
    $y=$cy+$r+14
    for($i=0;$i -lt [Math]::Min($partners.Count,3);$i++){
        $p=$partners[$i];$color=$C.Partner[$i];$a=$p.Angle*[Math]::PI/180
        $dx=[Math]::Sin($a);$dy=-[Math]::Cos($a)
        $tip=New-Object Drawing.PointF(($cx+$dx*($r-4)),($cy+$dy*($r-4)))
        $base=New-Object Drawing.PointF(($cx+$dx*($r-22)),($cy+$dy*($r-22)))
        $side=New-Object Drawing.PointF((-$dy*9),($dx*9))
        $pen=New-Object Drawing.Pen($color,4);$g.DrawLine($pen,[single]($cx+$dx*18),[single]($cy+$dy*18),$base.X,$base.Y);$pen.Dispose()
        $brush=New-Object Drawing.SolidBrush($color)
        $g.FillPolygon($brush,[Drawing.PointF[]]@($tip,(New-Object Drawing.PointF(($base.X+$side.X),($base.Y+$side.Y))),(New-Object Drawing.PointF(($base.X-$side.X),($base.Y-$side.Y)))))
        $g.FillEllipse($brush,[single]10,[single]($y+9),[single]10,[single]10)
        $g.DrawString((Format-PartnerDistance $p.Distance),$big,$brush,[single]26,[single]$y);$brush.Dispose()
        $text=New-Object Drawing.SolidBrush($C.Muted)
        $label=if($partners.Count -gt 1){([string]::Format($T.Player,$p.Slot+1))+' · '+(Format-PartnerLine $p)}else{Format-PartnerLine $p}
        $g.DrawString($label,$font,$text,[single]28,[single]($y+32));$text.Dispose()
        $y+=54
    }
})

function Set-PartnerHeight{
    # compass 184 px + 54 px per shown partner (1..3) + status line + picker (only with several games)
    $n=if($state.Snapshot){[Math]::Min(@($state.Snapshot.Partners).Count,3)}else{0}
    $h=188+54*[Math]::Max($n,1)+$status.Height+$(if($pick.Visible){$pick.Height}else{0})
    if($form.ClientSize.Height -ne $h){$form.ClientSize=New-Object Drawing.Size(260,$h)}
}

function Update-PartnerPicker{
    $games=@(Get-PartnerGames)
    $pids=($games|ForEach-Object Id) -join ','
    if($pids -ne $state.Pids){
        $state.Pids=$pids;$pick.Items.Clear()
        foreach($p in $games){[void]$pick.Items.Add([string]::Format($T.Game,$p.Id,$(if($p.MainWindowTitle){$p.MainWindowTitle}else{'The Run'})))}
        $pick.Tag=@($games|ForEach-Object Id)
        $selected=[Array]::IndexOf([int[]]$pick.Tag,[int]$(if($state.Game){$state.Game.ProcessId}else{$state.Choice}))
        if($selected -ge 0){$pick.SelectedIndex=$selected}
        $pick.Visible=$games.Count -gt 1 -and !$GamePid
    }
    return $games
}

function Update-Partner{
    try{
        if($state.Game){
            $gone=$true;try{$gone=$state.Game.Process.HasExited}catch{$gone=$false}
            if($gone){Close-PartnerGame $state.Game;$state.Game=$null}
        }
        if(!$state.Game -or $state.Tick % 8 -eq 0){$games=Update-PartnerPicker}
        if(!$state.Game){
            $want=if($GamePid){$GamePid}elseif($state.Choice -and ($games.Id -contains $state.Choice)){$state.Choice}elseif($games.Count -eq 1){$games[0].Id}else{0}
            if(!$want){$state.Snapshot=$null;$state.Message=$(if($games.Count -gt 1){$T.Choose}else{$T.Searching});return}
            $state.Game=Open-PartnerGame $want
            $state.Game|Add-Member -NotePropertyName Process -NotePropertyValue (Get-Process -Id $want)
        }
        $state.Snapshot=Get-PartnerSnapshot $state.Game.Reader
        $state.Message=if($state.Snapshot.Status -eq 'Ok'){$T.Hint}else{$T[$state.Snapshot.Status]}
    }catch{
        $state.Snapshot=$null;$state.Message=if($_.Exception.Message -eq 'NoAccess'){$T.NoAccess}else{$T.Searching}
        if($state.Game){Close-PartnerGame $state.Game;$state.Game=$null}
    }finally{
        $state.Tick++;$status.Text=$state.Message;Set-PartnerHeight;$canvas.Invalidate()
    }
}

$pick.Add_SelectedIndexChanged({
    $chosen=if($pick.SelectedIndex -ge 0){[int]$pick.Tag[$pick.SelectedIndex]}else{0}
    if($chosen -and (!$state.Game -or $state.Game.ProcessId -ne $chosen)){
        $state.Choice=$chosen
        if($state.Game){Close-PartnerGame $state.Game;$state.Game=$null}
    }
})

if($SelfTest){
    # Fake snapshot only: one partner 85 m ahead-right and 12 m higher, one 1.4 km behind (no game is opened).
    $state.Snapshot=[pscustomobject]@{Status='Ok';Partners=@(
        [pscustomobject]@{Distance=85.4;Angle=38.0;Height=12.0;Sector=1;Slot=1},
        [pscustomobject]@{Distance=1432.0;Angle=-170.0;Height=-1.0;Sector=4;Slot=2})}
    $status.Text=$T.Hint;Set-PartnerHeight
    $form.CreateControl();$form.PerformLayout()
    if($Screenshot){
        $form.Location=New-Object Drawing.Point(-4000,-4000);$form.Show();[Windows.Forms.Application]::DoEvents()   # off screen, no activation
        $bmp=New-Object Drawing.Bitmap($form.Width,$form.Height)
        $form.DrawToBitmap($bmp,(New-Object Drawing.Rectangle(0,0,$form.Width,$form.Height)));$bmp.Save($Screenshot);$bmp.Dispose()
    }
    $lines=@($state.Snapshot.Partners|ForEach-Object{(Format-PartnerDistance $_.Distance)+' '+(Format-PartnerLine $_)}) -join ' | '
    "SELFTEST ok language=$($script:CoopLanguage) partners=$($state.Snapshot.Partners.Count) lines=$lines"
    $form.Dispose();return
}

$timer=New-Object Windows.Forms.Timer;$timer.Interval=$IntervalMs
$timer.Add_Tick({Update-Partner})
$form.Add_FormClosed({$timer.Stop();Close-PartnerGame $state.Game})
Update-Partner;$timer.Start()
[Windows.Forms.Application]::Run($form)
