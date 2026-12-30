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
function Update-CoopLinkTotals($Sample,[datetime]$When) {
 # Called only by the optional diagnostics path and only on its five-second tick.
 if($Sample.DiagnosticsEnabled -isnot [bool] -or !$Sample.DiagnosticsEnabled -or
    $Sample.Active -isnot [bool] -or !$Sample.Active -or $Sample.Role -cnotin @('Host','Guest')){return}
 $old=$Sample.ContactSummary
 $next=[ordered]@{Samples=1;Full=0;Drops=0;Returns=0;Unavailable=0;Partial=0;Mismatch=0;Mismatched=$false;Last='waiting'}
 if($old){
    foreach($k in @($next.Keys)){ $next[$k]=$old[$k] }
    $next.Samples++
 }
 # The host's own probe can still be compatible after a rejected join.
 $mismatch=$Sample.PeerStatus -ceq 'mismatch' -or
    ($Sample.Role -ceq 'Host' -and $Sample.RecentMismatch -is [bool] -and $Sample.RecentMismatch)
 if($mismatch -and !$next.Mismatched){$next.Mismatch++}
 $next.Mismatched=$mismatch
 $present='waiting'
 if($Sample.PeerStatus -ceq 'compatible' -and $Sample.Phase -ceq 'running' -and
    ($Sample.ExpectedPlayers -is [int] -or $Sample.ExpectedPlayers -is [long]) -and $Sample.ExpectedPlayers -in 2,3,4){
    $view=Get-CoopLobbyStatus $Sample $Sample.ExpectedPlayers $When
    if($view.Stamp){
        if($view.Count -eq $view.Expected){$present='full';$next.Full++}
        else{$present='partial';$next.Partial++}
    }
 }
 if($present -ceq 'waiting' -and ($next.Full -or $next.Partial)){
    $present='unconfirmed'
    $next.Unavailable++
 }
 if($next.Last -ceq 'full' -and $present -cne 'full'){$next.Drops++}
 if($present -ceq 'full' -and $next.Last -cne 'full' -and $next.Drops -gt $next.Returns){$next.Returns++}
 $next.Last=$present
 $Sample.ContactSummary=$next
}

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
$diag=$null
if($DiagnosticsEnabled){
 $nextDiagnostic=[datetime]::MinValue
 try{
  $gameRoot=[string]$record.GameDirectory
  if(![IO.Path]::IsPathFullyQualified($gameRoot)){throw [ArgumentException]::new()}
  $leaf=[IO.Path]::GetFileName($directory)+'-'+$record.Role+'-'+$record.Nickname
  $diag=[IO.Path]::Combine([IO.Path]::GetFullPath($gameRoot),'TheRun-Coop-Logs',$leaf)
 }catch{$diagInitError=$_.Exception.GetBaseException().GetType().Name}
}
$status=[ordered]@{Schema=1;Role=$record.Role;Nickname=$record.Nickname;Version=$compat.Version;Active=$true;Players=@();DiagnosticsEnabled=[bool]$DiagnosticsEnabled;DiagnosticDirectory=$(if($DiagnosticsEnabled){$diag}else{$null});PeerStatus='waiting';SessionDirectory=$directory}
if($record.Role -ceq 'Host'){$status['GarageSession']=$peerState.Session}
try{
 $qteWorker=$null
 if($record.Role -ceq 'Host'){
  try{
   $peerState['GarageEvent']=[Threading.EventWaitHandle]::new($false,[Threading.EventResetMode]::AutoReset,
       ('Local\TheRunGarageRefresh-'+$peerState.Session))
  }catch{} # A missing optional event must never prevent a lobby from opening.
 }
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
   if($record.Role -in @('Host','Guest')){
    Update-CoopPeerSample $status $record $peerState $compat $SessionFile ([bool]$listener) $lastSample
   }else{
    $status.Players=@([ordered]@{Nickname=$record.Nickname;Role='Solo';Version=$compat.Version});$status.PeerStatus='solo'
   }
   if($DiagnosticsEnabled){
    try{Update-CoopLinkTotals $status $lastSample}catch{$status.ContactSummaryError=$true}
   }
   [void](Write-CoopSessionStatus)
   if($DiagnosticsEnabled){
    if(!$diag){$status.DiagnosticError=$diagInitError}
    elseif($lastSample -ge $nextDiagnostic){
     try{
      $observed.Refresh()
      Write-CoopDiagnosticEvent $diag @{At=$status.UpdatedAt;Type='sample';Role=$record.Role;Nickname=$record.Nickname;Version=$compat.Version;WorkingSetBytes=$observed.WorkingSet64;CpuSeconds=$observed.TotalProcessorTime.TotalSeconds;PeerStatus=$status.PeerStatus}
      $status.Remove('DiagnosticError')
     }catch{
      $status.DiagnosticErrors=1+[int]$status.DiagnosticErrors
      $status.DiagnosticError=$_.Exception.GetBaseException().GetType().Name
      $nextDiagnostic=$lastSample.AddSeconds(30)
     }
    }
   }
  }
  Start-Sleep -Milliseconds 200
 }
}finally{
 # An isolated cleanup error must not suppress the final status.
 if($peerState.Contains('GarageEvent')){
  try{$peerState.GarageEvent.Dispose()}catch{}
  $peerState.Remove('GarageEvent')
 }
 if($qteWorker){
  try{if(!$qteWorker.HasExited){[void]$qteWorker.WaitForExit(1500)}}catch{$status.CleanupError=$_.Exception.GetBaseException().GetType().Name}
  try{$qteWorker.Dispose()}catch{$status.CleanupError=$_.Exception.GetBaseException().GetType().Name}
 }
 if($discovery){try{$discovery.Dispose()}catch{$status.CleanupError=$_.Exception.GetBaseException().GetType().Name}}
 if($listener){try{$listener.Stop()}catch{$status.CleanupError=$_.Exception.GetBaseException().GetType().Name}}
 $status.Active=$false;$status.UpdatedAt=[datetime]::UtcNow.ToString('o')
 $status.EndReason='helper-stopped';$status.ExitCode=$null
 try{if((Test-CoopObservedExited)){$status.EndReason='game-exited';$status.ExitCode=(Get-CoopObservedExitCode)}}catch{}
 if($DiagnosticsEnabled){
  if(!$diag){$status.DiagnosticError=$diagInitError}
  else{
   # Always try the last row. Retry only Windows sharing or lock violations.
   for($attempt=1;$attempt -le 3;$attempt++){
    try{
     Write-CoopDiagnosticEvent $diag @{At=$status.UpdatedAt;Type='session-ended';Role=$record.Role;Nickname=$record.Nickname;Version=$compat.Version;EndReason=$status.EndReason;ExitCode=$status.ExitCode;ContactSummary=$status.ContactSummary}
     $status.Remove('DiagnosticError')
     break
    }catch{
     $cause=$_.Exception.GetBaseException()
     if($attempt -lt 3 -and $cause -is [IO.IOException] -and ($cause.HResult -band 65535) -in 32,33){
      Start-Sleep -Milliseconds 75
      continue
     }
     $status.DiagnosticErrors=1+[int]$status.DiagnosticErrors
     $status.DiagnosticError=$cause.GetType().Name
     break
    }
   }
  }
 }
 [void](Write-CoopSessionStatus)
 $observed.Dispose();[void][CoopSession.ObservedProcess]::CloseHandle($observedHandle)
}
