#requires -Version 7.0
param([ValidateSet('Host','Guest')][string]$Role='Host',[string]$GameDirectory,[string]$HostAddress,[string]$Nickname,[string]$StartCarId,[ValidateRange(1,4)][int]$MaxPlayers=2,[ValidateRange(0,3)][int]$Difficulty=1,[switch]$MemeNames,[switch]$ShowServerWindow,[switch]$DiagnosticsEnabled,[switch]$CheckOnly,[switch]$Borderless,[switch]$HideStandings,[ValidateSet('auto','de','en','ru','es','pt')][string]$Language='auto',[ValidateSet('','F1','F2','F3','F4','F5','F6','F7','F8','F9','F10','F11','F12','OFF')][string]$PartnerKey='',[ValidatePattern('^(-|[A-Za-z0-9]{1,63})?$')][string]$FixOff='',[ValidateSet('0','1','2','3','4')][string]$Traffic='0',[ValidateSet('60','90','120','off')][string]$CatchUp='60')
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Coop-Language.ps1')
$script:CoopLanguage=Get-CoopLanguage $Language
trap { throw (ConvertTo-CoopUserError $_.Exception.Message) }
. (Join-Path $PSScriptRoot 'Coop-Core.ps1')
if(!$GameDirectory -and !(Test-Path -LiteralPath (Join-Path $script:CoopStateRoot 'settings.json'))){
    if($CheckOnly){throw (Get-CoopText MissingGame)}
    $GameDirectory=Read-Host (Get-CoopText FolderPrompt)
}
. (Join-Path $PSScriptRoot 'Car-Choice.ps1')
. (Join-Path $PSScriptRoot 'Car-Preferences.ps1')
. (Join-Path $PSScriptRoot 'Coop-SessionTools.ps1')
. (Join-Path $PSScriptRoot 'Coop-SessionConfig.ps1')
. (Join-Path $PSScriptRoot 'Coop-FixSwitch.ps1')   # 25.11.: THERUN_FIX_OFF aus dem Launcher (nur -EXPERIMENT)
$game=Get-CoopGameDirectory $GameDirectory
$italianBuild=Get-CoopCompatibility (Split-Path -Parent $PSScriptRoot) -GameDirectory $game -Language $script:CoopLanguage
# Abgebrochene Solo-Sitzung (EXE ohne Koop-Code + Marker): Koop-EXE vor der Pruefung zuruecksetzen.
. (Join-Path $PSScriptRoot 'Coop-SoloExe.ps1')
if(!$Nickname){$Nickname=(Get-CoopLastCarProfile -Role $Role).Nickname}
Assert-CoopLanName $Nickname $script:CoopLanguage
if(!$CheckOnly){[void](Restore-SoloCoopExe $game (Join-Path (Split-Path -Parent $PSScriptRoot) 'patches\client.json'))}
Test-CoopReady $game
if($Nickname -notmatch '^[A-Za-z0-9_-]{1,16}$'){throw (Get-CoopText BadNickname)}
if(!$StartCarId){$StartCarId=Get-CoopSavedStartCar $Role $Nickname}
$startCar=Get-CoopStartCar $StartCarId
$fixEnv=Get-CoopFixSwitchEnvironment -Role $Role -FixOff $FixOff -Inherited ([Environment]::GetEnvironmentVariable('THERUN_FIX_OFF','Process')) -Experiment (Test-CoopFixSwitchPackage (Split-Path -Parent $PSScriptRoot)) -Setting (Read-CoopFixSwitchSetting (Join-Path $script:CoopStateRoot 'launcher.json'))
if($Role -eq 'Host'){$HostAddress='127.0.0.1'}elseif(!$HostAddress){if($CheckOnly){throw (Get-CoopText BadIp)};$HostAddress=Read-Host (Get-CoopText VpnPrompt)}
$address=$null
if(![Net.IPAddress]::TryParse($HostAddress,[ref]$address) -or $address.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork){throw (Get-CoopText BadIp)}
$clientExe=Join-Path $game 'Need For Speed The Run.exe'
$serverExe=Join-Path $game 'NFSTR_Server.exe'
$clientArgs="-Client.ServerIp ${HostAddress}:25200 -Client.QuitGameOnServerDisconnect False -Client.UseGlobalGamePadInput False"
$serverArgs='-Server.ServerName StoryCoop -GamePort 25200 -Game.DefaultLayerInclusion StartupMode=Game;GameMode=StoryMode -NfsOnline.Backend Backend_Lan -NfsGame.CarSelectTimer 0.0'
# GameSettings.MaxPlayerCount (Server-Reflection); Wirkung auf die Spielerzahl ist noch nicht live geprueft.
if($MaxPlayers -ne 2){$serverArgs+=" -Game.MaxPlayerCount $MaxPlayers"}
if($Role -ne 'Host'){$Traffic='0'}
if(!$CheckOnly){
    Assert-CoopClosed
    $hostSession=$null
    if($Role -eq 'Guest'){
        $hostSession=Test-CoopPeerVersion -CheckedStatus $italianBuild.ItalianStatus -PackageDirectory (Split-Path -Parent $PSScriptRoot) -HostAddress $HostAddress -Nickname $Nickname -GuestStart -Language $script:CoopLanguage
        if(($hostSession.MaxPlayers -isnot [int] -and $hostSession.MaxPlayers -isnot [long]) -or
           $hostSession.MaxPlayers -notin 2,3,4){throw (Get-CoopJoinError 'invalid' $script:CoopLanguage)}
        $MaxPlayers=$hostSession.MaxPlayers
    }
}
if($MaxPlayers -in 3,4){$clientArgs+=" -Game.MaxPlayerCount $MaxPlayers"}
if($CheckOnly){[ordered]@{Traffic=[int]$Traffic;Status='verified';Language=$script:CoopLanguage;ShowServerWindow=[bool]$ShowServerWindow;MaxPlayers=$MaxPlayers;DifficultyControlAvailable=$true;HostDifficulty=$(if($Role -eq 'Host'){$Difficulty}else{$null});StartCar=$startCar.Name;StartCarHash=$startCar.HelperHash;Role=$Role;GameDirectory=$game;Nickname=$Nickname;ClientArguments=$clientArgs;ServerArguments=$(if($Role -eq 'Host'){$serverArgs}else{$null});PartnerKey=$(if($PartnerKey){$PartnerKey.ToUpperInvariant()}else{$null});FixSwitches=(Get-CoopFixSwitchRecord $fixEnv)}|ConvertTo-Json;return}
if($Role -eq 'Guest'){$fixEnv=Add-CoopFixSwitchPeerCoupling $fixEnv $hostSession}   # 25.11. Review: W nur mit I des Host-Servers
else{Assert-CoopPeerPortAvailable}
$stamp=(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,8)
$session=Join-Path $script:CoopStateRoot "Sessions\$stamp"
New-Item -Path $session -ItemType Directory -Force|Out-Null
$profile=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'NFSTR'
if(Test-Path -LiteralPath $profile){
    $snapshot=Join-Path $session 'SaveBeforeStart'
    Copy-Item -LiteralPath $profile -Destination $snapshot -Recurse
    $files=@(Get-ChildItem -LiteralPath $profile -File -Recurse|ForEach-Object {
        $relative=$_.FullName.Substring($profile.Length+1)
        $hash=Get-CoopFileHash $_.FullName
        if((Get-CoopFileHash (Join-Path $snapshot $relative)) -ne $hash){throw (Get-CoopText BackupFailed)}
        [ordered]@{RelativePath=$relative;Sha256=$hash}
    })
    [ordered]@{ProfileDirectory=$profile;Snapshot=$snapshot;Files=$files}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath (Join-Path $session 'save-manifest.json') -Encoding utf8
}
# Claude 17.11. (Review L3): restore the INI a hard-killed launcher left behind - only while it is still that launch INI.
$configPath=Join-Path $game 'Scripts\NFSTR_LANOnlineHelper.ini'
foreach($oldSession in @(Get-ChildItem -LiteralPath (Join-Path $script:CoopStateRoot 'Sessions') -Directory -ErrorAction SilentlyContinue)){
 $marker=Join-Path $oldSession.FullName 'LANOnlineHelper-launch.sha256';$beforeIni=Join-Path $oldSession.FullName 'LANOnlineHelper-before.ini'
 if($oldSession.FullName -ne $session -and (Test-Path -LiteralPath $marker) -and (Test-Path -LiteralPath $beforeIni) -and (Test-Path -LiteralPath $configPath)){
  if((Get-CoopFileHash $configPath) -eq ([IO.File]::ReadAllText($marker).Trim())){[IO.File]::WriteAllBytes($configPath,[IO.File]::ReadAllBytes($beforeIni))}
  Remove-Item -LiteralPath $marker -ErrorAction SilentlyContinue
 }
}
$configPath=Join-Path $game 'Scripts\NFSTR_LANOnlineHelper.ini'
$originalConfig=[IO.File]::ReadAllBytes($configPath)
[IO.File]::WriteAllBytes((Join-Path $session 'LANOnlineHelper-before.ini'),$originalConfig)
$config=New-CoopSessionConfig -Traffic $Traffic -Original ([IO.File]::ReadAllText($configPath)) -Nickname $Nickname -CarHash $startCar.HelperHash -CustomCar ($StartCarId -ne 'story')
Save-CoopCarPreference $Role $Nickname $StartCarId
[IO.File]::WriteAllText($configPath,$config,[Text.UTF8Encoding]::new($false))
$launchConfigHash=Get-CoopFileHash $configPath
[IO.File]::WriteAllText((Join-Path $session 'LANOnlineHelper-launch.sha256'),[string]$launchConfigHash)
$record=[ordered]@{Version=([string](Get-Content -LiteralPath (Join-Path (Split-Path -Parent $PSScriptRoot) 'package-manifest.json') -Raw|ConvertFrom-Json).version);Role=$Role;Nickname=$Nickname;HostAddress=$HostAddress;MaxPlayers=$MaxPlayers;Difficulty=$Difficulty;Traffic=[int]$Traffic;DiagnosticsEnabled=[bool]$DiagnosticsEnabled;GameDirectory=$game;SessionDirectory=$session;Status='starting';Client=$null;Server=$null;StartCarId=$StartCarId;StartCarHash=$startCar.HelperHash}
$record.Version=$italianBuild.Version
$record['ItalianStatus']=$italianBuild.ItalianStatus
$record['FixSwitches']=Get-CoopFixSwitchRecord $fixEnv
Write-CoopFixSwitchLog $session (Format-CoopFixSwitchLogLine $fixEnv $Role $record.Version)
$sessionRecord=Join-Path $session 'session.json'
$active=Join-Path $script:CoopStateRoot 'active-session.json'
Save-CoopSettings $game
Write-Host (Get-CoopText GarageHint)
$client=$null;$server=$null
$garageJob=$null;$garageWatch=$null;$garageShm='';$qteShm=''
$serverGarageShm=Get-CoopServerGarageShmPlan $fixEnv (Split-Path -Parent $PSScriptRoot);if($serverGarageShm){$record['GarageServerShm']=$serverGarageShm}   # 29.11. spaet (Code F): Seite fuer Host-Server und Host-Garage-Fenster, nur mit F an
try {
    $info=New-Object Diagnostics.ProcessStartInfo
    $info.FileName=$clientExe;$info.WorkingDirectory=$game;$info.UseShellExecute=$false
    $info.EnvironmentVariables['__COMPAT_LAYER']='RunAsInvoker';$info.Arguments=$clientArgs
    $info.EnvironmentVariables['THERUN_COOP_ROLE']=$Role.ToUpperInvariant()
    $info.EnvironmentVariables['THERUN_HIDE_STANDINGS']=([int][bool]$HideStandings).ToString()
    if($PartnerKey){$info.EnvironmentVariables['THERUN_PARTNER_KEY']=$PartnerKey.ToUpperInvariant()}   # B1: key chosen in the launcher
    Set-CoopFixSwitchStartInfo $info $fixEnv   # 25.11.: Client-Buchstaben aus dem Launcher (sonst geerbt wie bisher)
    $garageShm=Set-CoopGarageShmStartInfo $info   # 27.11. spaet (Code 6): eigene Statusseite je Spielprozess
    $qteShm=Set-CoopQteShmStartInfo $info (Split-Path -Parent $PSScriptRoot);if($qteShm){$record['QteShm']=$qteShm}   # 29.11. (Code 8): eigene QTE-Seite je Spielprozess, nur mit 8 an (sonst keine Variable)
    $record['TeamShm']='Local\TheRunCoopTeam-'+[guid]::NewGuid().ToString('N')
    $info.EnvironmentVariables['THERUN_COOP_TEAM_SHM']=$record.TeamShm
    $info.EnvironmentVariables['THERUN_COOP_CATCHUP']=$CatchUp.ToLowerInvariant()
    $info.EnvironmentVariables['THERUN_STORY_HOST_NAME']=$(if($Role -eq 'Host'){$Nickname}else{[string]$hostSession.HostNickname})
    $client=[Diagnostics.Process]::Start($info)
    if($Borderless){try{. (Join-Path $PSScriptRoot 'Coop-Borderless.ps1');[void](Start-CoopBorderlessWatch $client.Id)}catch{}}   # 10.12.2026 (v0.7.20, launcher_settings_edits): randloses Fenster, blockiert nie den Start
    Write-CoopFixSwitchLog $session ('client-started pid='+$client.Id+' THERUN_FIX_OFF='+(Format-CoopFixSwitchValue $(if($info.EnvironmentVariables.ContainsKey('THERUN_FIX_OFF')){$info.EnvironmentVariables['THERUN_FIX_OFF']}else{''})))
    try{
        $previousCoopServerGarage=Enter-CoopServerGarageWindowEnvironment $serverGarageShm $session   # 29.11. spaet (Code F): Seitenname + Sitzungsordner nur fuer dieses Fenster
        & (Join-Path $PSScriptRoot 'Start-GarageWindow.ps1') -GamePid $client.Id -RelayOnly:($Role -eq 'Guest') -Language $script:CoopLanguage
    }catch{Write-Host (Get-CoopText GarageFailed -Values @((ConvertTo-CoopUserError $_.Exception.Message)))}
    Exit-CoopServerGarageWindowEnvironment $previousCoopServerGarage   # 29.11. spaet (Code F)
    # 27.11. abends (Code 6): Garage-Freischaltung im Spiel; Unlock-Coop-Garage.ps1 nur noch als Rueckfall mit 6 aus
    $garageValue=Get-CoopFixSwitchStartValue $info
    Write-CoopFixSwitchLog $session (Format-CoopFixSwitchGarageLine (Split-Path -Parent $PSScriptRoot) $garageValue ([string]$client.Id))
    if(Test-CoopFixSwitchGarageScript (Split-Path -Parent $PSScriptRoot) $garageValue){$garageJob=Start-Job -ScriptBlock {
        param($worker,$gamePid,$directory,$log)
        & $worker -GameProcessId $gamePid -GameDirectory $directory -LogPath $log
    } -ArgumentList (Join-Path $PSScriptRoot 'Unlock-Coop-Garage.ps1'),$client.Id,$game,$(if($DiagnosticsEnabled){Join-Path $session 'garage-unlock.log'}else{$null})}
    else{$garageWatch=Start-CoopGarageWatch $PSScriptRoot @{GameProcessId=$client.Id;ShmName=$garageShm;Worker=(Join-Path $PSScriptRoot 'Unlock-Coop-Garage.ps1');GameDirectory=$game;WorkerLog=$(if($DiagnosticsEnabled){Join-Path $session 'garage-unlock.log'}else{''});SessionDirectory=$session}}   # 27.11. spaet (6 an): Statusseite lesen, sonst Rueckfall
    Write-CoopFixSwitchLog $session (Format-CoopQteMirrorLine (Split-Path -Parent $PSScriptRoot) $garageValue ([string]$client.Id) $qteShm)   # 29.11. (Code 8)
    $record.Client=Get-CoopProcessRecord $client $clientExe
    if($Role -eq 'Guest'){
        $record.ExpectedSession=$hostSession.Session
        $record.ExpectedPlayers=$hostSession.MaxPlayers
        $record.ExpectedHost=$hostSession.HostNickname
    }
    $record.Status='client-started'
    $record|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $active -Encoding utf8
    Write-CoopJsonObjectAtomic $sessionRecord $record
    $helperInfo=[Diagnostics.ProcessStartInfo]::new((Join-Path $PSHOME 'pwsh.exe'));$helperInfo.UseShellExecute=$false;$helperInfo.CreateNoWindow=$true
    foreach($arg in @('-NoProfile','-File',(Join-Path $PSScriptRoot 'Start-SessionTools.ps1'),'-SessionFile',$sessionRecord,'-PackageDirectory',(Split-Path -Parent $PSScriptRoot))){$helperInfo.ArgumentList.Add($arg)}
    if($DiagnosticsEnabled){$helperInfo.ArgumentList.Add('-DiagnosticsEnabled')}
    [void][Diagnostics.Process]::Start($helperInfo)
    if($Role -eq 'Host'){
        $vpn=@(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue|Where-Object InterfaceAlias -eq 'Radmin VPN'|Select-Object -ExpandProperty IPAddress)
        if($vpn.Count){Write-Host (Get-CoopText YourIp -Values @(($vpn -join ', ')))}
        Write-Host (Get-CoopText Invite)
        $record['LobbyApproved']=Show-CoopLobby -SessionFile $sessionRecord -Role Host -Expected $MaxPlayers -Language $script:CoopLanguage -HostDisplayAddress ($vpn -join ', ')
        $client.Refresh();if($client.HasExited){throw (Get-CoopText HostClosed)}
        # The native story-player adapter matches the actual host nickname.
        # Keep this environment value scoped to the server start.
        $previousCoopHostName=[Environment]::GetEnvironmentVariable('THERUN_HOST_NAME','Process')
        $previousCoopDifficulty=[Environment]::GetEnvironmentVariable('THERUN_DIFFICULTY','Process')
        $previousCoopMemeNames=[Environment]::GetEnvironmentVariable('THERUN_MEME_NAMES','Process')
        $previousCoopFixOff=[Environment]::GetEnvironmentVariable('THERUN_FIX_OFF','Process')
        $previousCoopServerGarageShm=[Environment]::GetEnvironmentVariable('THERUN_COOP_SERVER_GARAGE_SHM','Process')   # 29.11. spaet (Code F)
        try {
            $env:THERUN_HOST_NAME=$Nickname
            $env:THERUN_DIFFICULTY=$Difficulty.ToString([Globalization.CultureInfo]::InvariantCulture)
            $env:THERUN_MEME_NAMES=$(if($MemeNames){'1'}else{'0'})
            Enter-CoopFixSwitchServerEnvironment $fixEnv   # 25.11.: Server-Buchstaben (H, V) nur fuer den Host-Server
            Enter-CoopServerGarageShmEnvironment $serverGarageShm   # 29.11. spaet (Code F): Seitenname nur mit F an, sonst entfernt
            $server=Start-Process -FilePath $serverExe -WorkingDirectory $game -ArgumentList $serverArgs -WindowStyle $(if($ShowServerWindow){'Normal'}else{'Hidden'}) -PassThru
        } finally {
            [Environment]::SetEnvironmentVariable('THERUN_HOST_NAME',$previousCoopHostName,'Process')
            [Environment]::SetEnvironmentVariable('THERUN_DIFFICULTY',$previousCoopDifficulty,'Process')
            [Environment]::SetEnvironmentVariable('THERUN_MEME_NAMES',$previousCoopMemeNames,'Process')
            Exit-CoopFixSwitchServerEnvironment $previousCoopFixOff
            Exit-CoopServerGarageShmEnvironment $previousCoopServerGarageShm
        }
        $record.Server=Get-CoopProcessRecord $server $serverExe
        Write-CoopFixSwitchLog $session ('server-started pid='+$server.Id+' THERUN_FIX_OFF='+(Format-CoopFixSwitchValue $(if($fixEnv.Managed){$fixEnv.Server}else{$fixEnv.Inherited})))
        Write-CoopFixSwitchLog $session (Format-CoopServerGarageLine (Split-Path -Parent $PSScriptRoot) $fixEnv ([string]$server.Id) $serverGarageShm)   # 29.11. spaet (Code F)
        Write-Host (Get-CoopText ServerStarted)
    }else{Show-CoopLobby -SessionFile $sessionRecord -Role Guest -Expected $MaxPlayers -Language $script:CoopLanguage -HostDisplayAddress $HostAddress}
    $record.Status='running'
    Write-CoopJsonObjectAtomic $sessionRecord $record
    $record|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $active -Encoding utf8
    Write-Host (Get-CoopText Saved -Values @($session))
    Write-Host (Get-CoopText LeaveOpen)
    $client.WaitForExit()
} finally {
    if($record.Server){Stop-CoopOwnedProcess $record.Server}
    if($record.Client){Stop-CoopOwnedProcess $record.Client -Graceful}
    if($garageJob){Stop-Job -Job $garageJob -ErrorAction SilentlyContinue;Remove-Job -Job $garageJob -Force -ErrorAction SilentlyContinue}
    if($garageWatch){Stop-CoopGarageWatch $garageWatch}
    if((Test-Path -LiteralPath $configPath) -and (Get-CoopFileHash $configPath) -eq $launchConfigHash){[IO.File]::WriteAllBytes($configPath,$originalConfig)}
    Remove-Item -LiteralPath (Join-Path $session 'LANOnlineHelper-launch.sha256') -ErrorAction SilentlyContinue
    Write-CoopFixSwitchLog $session 'stopped'
    $record.Status='stopped'
    Write-CoopJsonObjectAtomic $sessionRecord $record
    $record|ConvertTo-Json -Depth 5|Set-Content -LiteralPath $active -Encoding utf8
}

