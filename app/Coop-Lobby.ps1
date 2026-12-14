#requires -Version 7.0
# Launcher contacts are not proof of native game connection or mission loading.
function Get-CoopLobbyStatus {
 param($Status,[ValidateRange(1,4)][int]$Expected,[datetime]$Now=[datetime]::UtcNow)
 $players=@();$fresh=$false;$compatible=$false
 try {
  $age=($Now.ToUniversalTime()-([datetime]$Status.UpdatedAt).ToUniversalTime()).TotalSeconds
  $fresh=$Status.Active -eq $true -and $age -ge 0 -and $age -le 12
  $compatible=$Status.PeerStatus -eq 'compatible'
  if($fresh -and $compatible){$players=@($Status.Players|Where-Object {if($_.SeenAt){$peerAge=($Now.ToUniversalTime()-([datetime]$_.SeenAt).ToUniversalTime()).TotalSeconds;$peerAge -ge 0 -and $peerAge -le 12}else{$true}})}
 }catch{}
 $names=@($players|ForEach-Object {[string]$_.Nickname})
 $unique=@($names|Sort-Object -Unique).Count -eq $names.Count
 $valid=$unique -and @($names|Where-Object {$_ -notmatch '^[A-Za-z0-9_-]{1,16}$'}).Count -eq 0
 return [ordered]@{Players=$players;Count=$players.Count;Expected=$Expected;Fresh=$fresh;CanStart=($fresh -and $compatible -and $valid -and $players.Count -eq $Expected);Source='launcher-contacts-not-native-game'}
}
function Show-CoopLobby {
 param([string]$SessionFile,[ValidateSet('Host','Guest')][string]$Role,[ValidateSet('de','en')][string]$Language='en',[ValidateRange(1,4)][int]$Expected=2,[string]$HostDisplayAddress,[switch]$ValidateOnly,[string]$Screenshot)
 Add-Type -AssemblyName System.Windows.Forms,System.Drawing
 $de=$Language -eq 'de'
 $form=[Windows.Forms.Form]::new();$form.Text='The Run Co-op – Lobby';$form.ClientSize=[Drawing.Size]::new(620,420);$form.StartPosition='CenterScreen';$form.BackColor=[Drawing.Color]::FromArgb(20,20,24);$form.ForeColor=[Drawing.Color]::White;$form.Font=[Drawing.Font]::new('Segoe UI',10)
 $heading=[Windows.Forms.Label]::new();$heading.SetBounds(20,20,580,30);$heading.Text=$(if($de){'Gemeinsam starten'}else{'Start together'});$heading.Font=[Drawing.Font]::new('Segoe UI',16);$form.Controls.Add($heading)
 $hint=[Windows.Forms.Label]::new();$hint.SetBounds(20,60,580,50);$hint.Text=$(if($de){'Hier erscheinen Launcher-Kontakte mit gleichem Modpaket. Die Spielverbindung und das Laden der Mission folgen erst nach dem Start.'}else{'This list shows launcher contacts with the same mod package. Native game connection and mission loading happen after starting.'});$form.Controls.Add($hint)
 $address=[Windows.Forms.Label]::new();$address.SetBounds(20,120,440,25);$address.Text='Host-IP: '+$HostDisplayAddress;$form.Controls.Add($address)
 $copy=[Windows.Forms.Button]::new();$copy.SetBounds(470,115,130,30);$copy.Text=$(if($de){'IP kopieren'}else{'Copy IP'});$copy.Enabled=![string]::IsNullOrWhiteSpace($HostDisplayAddress);$copy.Add_Click({[Windows.Forms.Clipboard]::SetText($HostDisplayAddress)});$form.Controls.Add($copy)
 $list=[Windows.Forms.ListBox]::new();$list.SetBounds(20,160,580,140);$list.BackColor=[Drawing.Color]::FromArgb(32,32,36);$list.ForeColor=[Drawing.Color]::White;$form.Controls.Add($list)
 $summary=[Windows.Forms.Label]::new();$summary.SetBounds(20,310,580,40);$form.Controls.Add($summary)
 $start=[Windows.Forms.Button]::new();$start.SetBounds(330,365,130,35);$start.Text=$(if($de){'Starten'}else{'Start'});$start.BackColor=[Drawing.Color]::FromArgb(235,125,30);$start.Enabled=$false;$start.Visible=$Role -eq 'Host';$form.Controls.Add($start)
 $cancel=[Windows.Forms.Button]::new();$cancel.SetBounds(470,365,130,35);$cancel.Text=$(if($de){'Abbrechen'}else{'Cancel'});$cancel.DialogResult=[Windows.Forms.DialogResult]::Cancel;$form.Controls.Add($cancel);$form.CancelButton=$cancel
 $statusPath=Join-Path ([IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($SessionFile))) 'session-status.json'
 $start.Add_Click({try{$fresh=Get-CoopLobbyStatus (Read-CoopJsonObject $statusPath) $Expected;if($fresh.CanStart){$form.DialogResult=[Windows.Forms.DialogResult]::OK;$form.Close()}else{$start.Enabled=$false}}catch{$start.Enabled=$false}})
 $timer=[Windows.Forms.Timer]::new();$timer.Interval=1000
 $timer.Add_Tick({
  try {
   $session=Read-CoopJsonObject $SessionFile
   if(!(Test-CoopSessionProcess $session.Client)){$form.Close();return}
   $status=Read-CoopJsonObject $statusPath
   $wanted=$Expected;if($Role -eq 'Guest' -and $status.ExpectedPlayers -ge 1 -and $status.ExpectedPlayers -le 4){$wanted=[int]$status.ExpectedPlayers}
   $view=Get-CoopLobbyStatus $status $wanted
   $list.Items.Clear();foreach($player in $view.Players){$roleText=[string]$player.Role;if($de -and $roleText -eq 'Guest'){$roleText='Gast'};[void]$list.Items.Add(([string]$player.Nickname+' — '+$roleText+' — '+[string]$player.Version))}
   $summary.Text=$(if($de){'Launcher-Kontakte: {0}/{1}. Erwartete Teilnehmer müssen übereinstimmen.'}else{'Launcher contacts: {0}/{1}. Expected participants must match.'}) -f $view.Count,$wanted
   $start.Enabled=$view.CanStart
   if($Role -eq 'Guest' -and $view.Fresh -and $status.Phase -eq 'running'){$form.DialogResult=[Windows.Forms.DialogResult]::OK;$form.Close()}
  }catch{$start.Enabled=$false;$summary.Text=$(if($de){'Warte auf Sitzungsstatus …'}else{'Waiting for session status …'})}
 })
 try {
  if($ValidateOnly){
   if($Screenshot){$null=$form.Handle;foreach($control in $form.Controls){$null=$control.Handle};$bitmap=[Drawing.Bitmap]::new($form.Width,$form.Height);try{$form.DrawToBitmap($bitmap,[Drawing.Rectangle]::new(0,0,$form.Width,$form.Height));$bitmap.Save([IO.Path]::GetFullPath($Screenshot),[Drawing.Imaging.ImageFormat]::Png)}finally{$bitmap.Dispose()}}
   return [ordered]@{Controls=$form.Controls.Count;Role=$Role;Language=$Language;StartsGame=$false}
  }
  $timer.Start();$result=$form.ShowDialog()
  if($result -ne [Windows.Forms.DialogResult]::OK){throw $(if($de){'Sitzung abgebrochen.'}else{'Session cancelled.'})}
 }finally{$timer.Stop();$timer.Dispose();$form.Dispose()}
}
