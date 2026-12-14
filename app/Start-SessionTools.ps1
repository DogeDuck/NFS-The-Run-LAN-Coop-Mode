#requires -Version 7.0
param([Parameter(Mandatory)][string]$SessionFile,[Parameter(Mandatory)][string]$PackageDirectory,[switch]$DiagnosticsEnabled,[ValidateRange(10,86400)][int]$MaxSeconds=43200)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Coop-SessionTools.ps1')
if(Test-Path -LiteralPath (Join-Path $PSScriptRoot 'Coop-FixSwitch.ps1') -PathType Leaf){. (Join-Path $PSScriptRoot 'Coop-FixSwitch.ps1')}   # 29.11. (Code 8): QTE-Spiegel ueber die Seite des Spiels
$record=Read-CoopJsonObject $SessionFile
if($record.Role -notin @('Host','Guest','Solo') -or $record.Nickname -notmatch '^[A-Za-z0-9_-]{1,16}$' -or !(Test-CoopSessionProcess $record.Client)){throw 'Session identity no longer matches / Sitzungsidentitaet stimmt nicht mehr.'}
# Retain this verified process handle. This avoids a process-list query on every
# broker tick and cannot silently follow a later process that reuses the PID.
$observed=Get-Process -Id ([int]$record.Client.Id) -ErrorAction Stop
# 29.11.2026 (Review B2): own handle for the liveness check, SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION (0x00101000),
# instead of the .NET Handle property (it opens PROCESS_ALL_ACCESS). Opened before the identity check and held until
# the end, so the PID cannot move to a later process. Exited = WaitForSingleObject(h,0) is not WAIT_TIMEOUT (0x102);
# the exit code comes from GetExitCodeProcess. The handle is closed on every regular way out.
Add-Type -Namespace CoopSession -Name ObservedProcess -MemberDefinition @'
[DllImport("kernel32.dll", SetLastError=true)] public static extern System.IntPtr OpenProcess(uint access, bool inherit, int pid);
[DllImport("kernel32.dll")] public static extern uint WaitForSingleObject(System.IntPtr h, uint ms);
[DllImport("kernel32.dll")] public static extern bool GetExitCodeProcess(System.IntPtr h, out int code);
[DllImport("kernel32.dll")] public static extern bool CloseHandle(System.IntPtr h);
'@
$observedHandle=[CoopSession.ObservedProcess]::OpenProcess(0x00101000,$false,$observed.Id)
if($observedHandle -eq [IntPtr]::Zero){$observed.Dispose();throw 'Game process could not be opened / Spielprozess konnte nicht geoeffnet werden.'}
function Test-CoopObservedExited{return [CoopSession.ObservedProcess]::WaitForSingleObject($observedHandle,0) -ne 0x102}
function Get-CoopObservedExitCode{$code=0;if([CoopSession.ObservedProcess]::GetExitCodeProcess($observedHandle,[ref]$code)){return $code};return $null}
if($observed.ProcessName -ne 'Need For Speed The Run' -or $observed.StartTime.ToUniversalTime().Ticks -ne [long]$record.Client.StartTicks){$observed.Dispose();[void][CoopSession.ObservedProcess]::CloseHandle($observedHandle);throw 'Session process changed / Sitzungsprozess hat gewechselt.'}
$directory=[IO.Path]::GetDirectoryName([IO.Path]::GetFullPath($SessionFile));$statusFile=Join-Path $directory 'session-status.json'
# 08.12.2026 (LAUFZEIT-PRUEFUNG-2026-12-08.md Nr. 1): session-status.json is read every 1-2 s by the lobby, the session
# overview and the QTE mirror. While a reader or a virus scanner holds it (or the temp file) open, the atomic replace
# fails. Three tries 75 ms apart, then this round is given up: the helper (peer listener, LAN search, QTE mirror)
# keeps running and the next 5 s sample writes again. Failures are only counted in the status itself.
function Write-CoopSessionStatus{
 for($try=1;$try -le 3;$try++){
  try{Write-CoopJsonObjectAtomic $statusFile $status;return $true}
  catch{$status.StatusWriteErrors=1+[int]$status.StatusWriteErrors;$status.StatusWriteLastError=$_.Exception.GetBaseException().GetType().Name;if($try -lt 3){Start-Sleep -Milliseconds 75}}
 }
 return $false
}
$compat=Get-CoopCompatibility $PackageDirectory
$peerState=New-CoopPeerState $compat $record.Nickname ([int]$record.MaxPlayers) ([int]$record.Difficulty)
if($record.Role -eq 'Host' -and $record.FixSwitches){$peerState['FixServer']=[string]$record.FixSwitches.Server}   # 25.11.: Gaeste schalten W ab, wenn hier I aus ist
$listener=$null;$lastSample=[datetime]::MinValue;$end=[datetime]::UtcNow.AddSeconds($MaxSeconds)
$diag=Join-Path ([IO.Path]::GetFullPath($record.GameDirectory)) ('TheRun-Coop-Logs\'+[IO.Path]::GetFileName($directory)+'-'+$record.Role+'-'+$record.Nickname)
$status=[ordered]@{Schema=1;Role=$record.Role;Nickname=$record.Nickname;Version=$compat.Version;Active=$true;Players=@();DiagnosticsEnabled=[bool]$DiagnosticsEnabled;DiagnosticDirectory=$(if($DiagnosticsEnabled){$diag}else{$null});PeerStatus='waiting';SessionDirectory=$directory}
try{
 $qteWorker=$null
 if($record.Role -in @('Host','Guest')){
  $manifest=Read-CoopJsonObject (Join-Path $PackageDirectory 'package-manifest.json') 4MB
  if($manifest.qte_mirror_data){
   $info=[Diagnostics.ProcessStartInfo]::new((Join-Path $PSHOME 'pwsh.exe'));$info.UseShellExecute=$false;$info.CreateNoWindow=$true
   foreach($arg in @('-NoProfile','-File',(Join-Path (Join-Path $PackageDirectory 'app') 'qte_mirror_net.ps1'),'-Mode',$record.Role,'-ProcessId',[string]$record.Client.Id,'-DataAddress',('0x{0:X}' -f [long]$manifest.qte_mirror_data),'-SessionFile',$SessionFile,'-PackageDirectory',$PackageDirectory)){$info.ArgumentList.Add($arg)}
   if($record.Role -eq 'Guest'){$info.ArgumentList.Add('-HostAddress');$info.ArgumentList.Add([string]$record.HostAddress)}
   $qteShm=if(Get-Command Get-CoopQteShmSession -ErrorAction SilentlyContinue){Get-CoopQteShmSession $record (Join-Path $PackageDirectory 'app')}else{''}   # 29.11. (Code 8): '' = 8 aus, wie bisher
   if($qteShm){$qteNet=$info;$qteWorker=Start-CoopQteShmMirror $info $qteShm (Join-Path $PackageDirectory 'app') $directory ([string]$record.Client.Id)}   # $qteNet = Rueckfall qte_mirror_net.ps1
   else{$qteWorker=[Diagnostics.Process]::Start($info)}
  }
 }
 if($record.Role -eq 'Host'){try{$listener=[Net.Sockets.TcpListener]::new([Net.IPAddress]::Any,$script:CoopPeerPort);$listener.Start(8)}catch{$status.PeerStatus='port-unavailable'}}
 $discovery=$null
 if($record.Role -eq 'Host'){try{$discovery=[Net.Sockets.UdpClient]::new($script:CoopDiscoveryPort)}catch{$status.DiscoveryStatus='port-unavailable'}}
 while([datetime]::UtcNow -lt $end -and !(Test-CoopObservedExited)){
  if($qteNet -and $qteWorker -and $qteWorker.HasExited -and !(Test-CoopObservedExited)){$qteWorker=Step-CoopQteMirrorFallback $qteWorker $qteNet $directory ([string]$record.Client.Id);$qteNet=$null}   # 29.11. (Code 8): Seite kam nicht -> einmal qte_mirror_net.ps1
  if($listener){Receive-CoopPeerRequests $listener $peerState}
  if($discovery){Receive-CoopDiscovery $discovery $peerState}
  if(([datetime]::UtcNow-$lastSample).TotalSeconds -ge 5){
   $lastSample=[datetime]::UtcNow;$status.UpdatedAt=$lastSample.ToString('o')
   if($record.Role -eq 'Host'){try{$latest=Read-CoopJsonObject $SessionFile;if($latest.Status -eq 'running'){$peerState.Phase='running'}}catch{}}
   if($record.Role -eq 'Guest'){
    try{$reply=Invoke-CoopPeerQuery ([string]$record.HostAddress) @{Protocol=1;Kind='hello';Nickname=$record.Nickname;Version=$compat.Version;Compatibility=$compat.Compatibility};$status.Players=@($reply.Players);$status.PeerStatus=$reply.Status;$status.HostDifficulty=$reply.Difficulty;$status.HostNickname=$reply.HostNickname;$status.Phase=$reply.Phase;$status.ExpectedPlayers=$reply.MaxPlayers}
    catch{$status.PeerStatus='unavailable'}
   }elseif($record.Role -eq 'Host'){
    $reply=Invoke-CoopPeerRequest $peerState @{Protocol=1;Kind='probe';Nickname=$record.Nickname;Compatibility=$compat.Compatibility} '127.0.0.1'
    $status.Players=@($reply.Players);if($listener){$status.PeerStatus='compatible'}
   }else{
    $status.Players=@([ordered]@{Nickname=$record.Nickname;Role='Solo';Version=$compat.Version});$status.PeerStatus='solo'
   }
   [void](Write-CoopSessionStatus)
   if($DiagnosticsEnabled){
    try{$observed.Refresh();Write-CoopDiagnosticEvent $diag @{At=$status.UpdatedAt;Type='sample';Role=$record.Role;Nickname=$record.Nickname;Version=$compat.Version;WorkingSetBytes=$observed.WorkingSet64;CpuSeconds=$observed.TotalProcessorTime.TotalSeconds;PeerStatus=$status.PeerStatus}}
    catch{$status.DiagnosticError=$_.Exception.Message}
   }
  }
  Start-Sleep -Milliseconds 200
 }
}finally{
 if($qteWorker){if(!$qteWorker.HasExited){[void]$qteWorker.WaitForExit(1500)};$qteWorker.Dispose()}
 if($discovery){$discovery.Dispose()}
 if($listener){$listener.Stop()};$status.Active=$false;$status.UpdatedAt=[datetime]::UtcNow.ToString('o')
 $status.EndReason='helper-stopped';$status.ExitCode=$null
 try{if((Test-CoopObservedExited)){$status.EndReason='game-exited';$status.ExitCode=(Get-CoopObservedExitCode)}}catch{}
 [void](Write-CoopSessionStatus)
 if($DiagnosticsEnabled){try{Write-CoopDiagnosticEvent $diag @{At=$status.UpdatedAt;Type='session-ended';Role=$record.Role;Nickname=$record.Nickname;Version=$compat.Version;EndReason=$status.EndReason;ExitCode=$status.ExitCode}}catch{}}
 $observed.Dispose();[void][CoopSession.ObservedProcess]::CloseHandle($observedHandle)
}
