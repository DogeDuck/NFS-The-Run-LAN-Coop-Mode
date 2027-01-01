# Read-only launcher checks. No network packets, game launch, or settings writes.
function Test-CoopHostPortFree {
 param([int]$Port=25200)
 try{
  if(Get-Command Get-NetUDPEndpoint -ErrorAction SilentlyContinue){return (@(Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue).Count -eq 0)}
 }catch{}
 $socket=New-Object Net.Sockets.Socket ([Net.Sockets.AddressFamily]::InterNetwork),([Net.Sockets.SocketType]::Dgram),([Net.Sockets.ProtocolType]::Udp)
 try{
  $socket.ExclusiveAddressUse=$true
  $socket.Bind((New-Object Net.IPEndPoint ([Net.IPAddress]::Any),$Port))
  return $true
 }catch{return $false}finally{$socket.Dispose()}
}

# Read-only exception for exactly the marked solo base from THIS package.
# Start-Coop restores the EXE before Test-CoopReady. No changes here.
function Test-CoopInterruptedSolo([string]$Client,[string]$Package,[string]$Expected,[string]$Actual){
 try{
  $marker=$Client+'.solo-session.json'
  $file=Get-Item -LiteralPath $marker -Force -ErrorAction Stop
  if($file.PSIsContainer -or $file.Length -gt 8192 -or $file.LinkType -or
      ($file.Attributes -band [IO.FileAttributes]::ReparsePoint)){return $false}
  $record=ConvertFrom-Json -InputObject ([IO.File]::ReadAllText($marker)) -NoEnumerate -Depth 4 -ErrorAction Stop
  $patch=Get-Content -LiteralPath (Join-Path $Package 'patches\client.json') -Raw -Encoding utf8 -ErrorAction Stop|ConvertFrom-Json -Depth 8 -NoEnumerate -ErrorAction Stop
  return ($record -is [pscustomobject] -and $patch -is [pscustomobject] -and
          $patch.FileName -ceq 'Need For Speed The Run.exe' -and
          $patch.OriginalSha256 -is [string] -and $patch.OriginalSha256 -ieq $Actual -and
          $patch.PatchedSha256 -is [string] -and $patch.PatchedSha256 -ieq $Expected -and
          $record.CoopSha256 -is [string] -and $record.CoopSha256 -ieq $Expected -and
          $record.BaseSha256 -is [string] -and $record.BaseSha256 -ieq $Actual -and
          ($record.ProcessId -is [int] -or $record.ProcessId -is [long]) -and $record.ProcessId -gt 0)
 }catch{return $false}
}

function Test-CoopLaunchReadiness {
 param([Parameter(Mandatory)][string]$GameDirectory,[Parameter(Mandatory)][string]$PackageDirectory,[ValidateSet('Host','Guest','Solo')][string]$Role='Host',[string]$HostAddress='127.0.0.1',[string]$Language='en')
 $messages=@{
  game=@('Spielordner oder Spiel-EXE fehlt.','Game folder or game executable is missing.','Не найдена папка игры или её исполняемый файл.','Falta la carpeta o el ejecutable del juego.','A pasta ou o executável do jogo não foi encontrado.')
  running=@('Bitte das laufende Spiel und den Server zuerst schliessen.','Close the running game and server first.','Сначала закройте игру и сервер.','Cierra el juego y el servidor antes de continuar.','Feche o jogo e o servidor antes de continuar.')
  ip=@('Bitte eine gueltige IPv4-Adresse des Hosts eingeben.','Enter a valid host IPv4 address.','Укажите верный IPv4-адрес хоста.','Introduce una dirección IPv4 válida del anfitrión.','Digite um endereço IPv4 válido do anfitrião.')
  package=@('Das Modpaket ist unvollstaendig. Bitte das vollstaendige Paket verwenden.','The mod package is incomplete. Use the complete package.','Установлены не все файлы мода. Используйте полный пакет.','El paquete del mod está incompleto. Usa el paquete completo.','O pacote do mod está incompleto. Use o pacote completo.')
  version=@('Andere Modversion erkannt. Bitte den aktuellen Launcher oder das passende Paket verwenden.','Different mod version detected. Use the current launcher or matching package.','Версии мода не совпадают. Используйте актуальный лаунчер или подходящий пакет.','Se detectó otra versión del mod. Usa el lanzador actual o el paquete correspondiente.','Foi detectada outra versão do mod. Use o inicializador atual ou o pacote correspondente.')
  port=@('UDP-Port 25200 ist bereits belegt oder nicht verfuegbar.','UDP port 25200 is already in use or unavailable.','UDP-порт 25200 уже занят или недоступен.','El puerto UDP 25200 está ocupado o no está disponible.','A porta UDP 25200 está ocupada ou indisponível.')
 }
 $index=if($Language -like 'de*'){0}elseif($Language -in @('ru','es','pt')){(@{ru=2;es=3;pt=4})[$Language]}else{1}
 $resolved=$null;$code='ready';$detail=$null
 try{
  $resolved=[IO.Path]::GetFullPath($GameDirectory.Trim('"')).TrimEnd('\')
  if(Test-Path -LiteralPath $resolved -PathType Leaf){
   if([IO.Path]::GetFileName($resolved) -ine 'Need For Speed The Run.exe'){throw 'game'}
   $resolved=[IO.Path]::GetDirectoryName($resolved)
  }
  if($resolved.Split('\') -contains 'THERUNBACKUP' -or !(Test-Path -LiteralPath (Join-Path $resolved 'Need For Speed The Run.exe') -PathType Leaf)){throw 'game'}
 }catch{$code='game'}
 if($code -eq 'ready' -and @(Get-Process -Name 'Need For Speed The Run','NFSTR_Server' -ErrorAction SilentlyContinue).Count){$code='running'}
 if($code -eq 'ready' -and $Role -eq 'Guest'){
  $parsed=$null
  if(![Net.IPAddress]::TryParse($HostAddress,[ref]$parsed) -or $parsed.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork){$code='ip'}
  elseif($parsed.Equals([Net.IPAddress]::Any) -or $parsed.Equals([Net.IPAddress]::Broadcast) -or $parsed.GetAddressBytes()[0] -ge 224){$code='ip'}
 }
 if($code -eq 'ready' -and $Role -ne 'Solo'){
  try{
   $manifest=Get-Content -LiteralPath (Join-Path $PackageDirectory 'package-manifest.json') -Raw|ConvertFrom-Json
   $expected=@{'Need For Speed The Run.exe'=[string]$manifest.client_sha256;'NFSTR_Server.exe'=[string]$manifest.server_sha256}
   $support=Get-Content -LiteralPath (Join-Path $PackageDirectory 'patches\support-files.json') -Raw|ConvertFrom-Json
   foreach($item in $support){$expected.Add([string]$item.RelativePath,[string]$item.Sha256)}
   foreach($relative in $expected.Keys){
    if($expected[$relative] -notmatch '^[0-9a-fA-F]{64}$'){throw 'package'}
    $path=[IO.Path]::GetFullPath((Join-Path $resolved $relative))
    if(!$path.StartsWith($resolved+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'package'}
    if(!(Test-Path -LiteralPath $path -PathType Leaf)){$code='version';$detail=$relative;break}
    $actual=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
    if($actual -ine $expected[$relative]){
     if($relative -ceq 'Need For Speed The Run.exe' -and (Test-CoopInterruptedSolo $path $PackageDirectory $expected[$relative] $actual)){continue}
     $code='version';$detail=$relative;break
    }
   }
  }catch{$code='package'}
 }
 if($code -eq 'ready' -and $Role -eq 'Host' -and !(Test-CoopHostPortFree)){$code='port'}
 $message=if($code -eq 'ready'){$null}else{$messages[$code][$index]}
 if($detail){$message+=' ('+$detail+')'}
 [pscustomobject]@{Ready=($code -eq 'ready');Code=$code;Message=$message;GameDirectory=$resolved}
}
