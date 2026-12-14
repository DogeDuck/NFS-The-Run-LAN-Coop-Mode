# Diagnose-Testpaket fuer 2-PC-Tests (Claude 25.11.2026, fix_switch_launcher_edits.py). PowerShell 5.1 und 7.
# Liest nur und laeuft ohne Python. Inhalt eines neuen lokalen ZIPs:
#   bericht.json / bericht.txt  Paketversion, Client-/Server-Hash (Paket und installierte EXE), THERUN_FIX_OFF
#                               (gespeicherte Auswahl, Werte je Rolle, zuletzt gestartete Sitzung, Umgebung)
#   launcher/launcher.json      persoenliche Launcher-Einstellungen
#   sessions/<Sitzung>/...      session.json, session-status.json, launcher.log, garage-unlock.log und die
#                               events*.jsonl aus <Spielordner>\TheRun-Coop-Logs (letzte drei Sitzungen)
#   capture/...                 die beendete Diagnoseaufnahme, gleiche Dateiliste wie Diagnose-Exportieren
#   crashdumps/...              NUR mit Zustimmung (-CrashDumps Include oder Rueckfrage): Windows-Dumps von Spiel und
#                               Server aus %LOCALAPPDATA%\CrashDumps und das letzte Absturzdiagnose-ZIP
# Nie: Spielstaende (SaveBeforeStart, save-manifest.json, Dokumente\NFSTR), INI-Sicherungen, Upload. In allen
# Textdateien werden IPv4-Adressen und Benutzerpfade ersetzt (Protect-CoopFixSwitchText). Vorhandene Dateien bleiben.
# Review 25.11. (Befund 10): auch bericht.json/bericht.txt werden geschwaerzt; Spielernamen (eigene und Partner aus
# launcher.json, session.json, session-status.json), Rechnername, IPv6- und MAC-Adressen werden ersetzt; UTF-16-Dateien
# (BOM oder NUL-Muster, z. B. PowerShell 5.1 Out-File) werden richtig gelesen. Der ZIP-Name enthaelt nur die Rolle,
# den Spielernamen nur mit -IncludeNickname.
param(
 [string]$PackageDirectory=(Split-Path -Parent $PSScriptRoot),
 [string]$StateDirectory,
 [string]$GameDirectory,
 [string]$CrashDumpDirectory,
 [string]$OutputDirectory,
 [ValidateSet('Ask','Include','Skip')][string]$CrashDumps='Ask',
 [ValidateRange(1,20)][int]$Sessions=3,
 [string]$CaptureNote,
 [switch]$DryRun,
 [switch]$Quiet,
 [switch]$IncludeNickname
)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'Coop-FixSwitch.ps1')
if(!$StateDirectory){$StateDirectory=Join-Path $env:LOCALAPPDATA 'TheRunStoryCoop'}
if(!$CrashDumpDirectory){$CrashDumpDirectory=Join-Path $env:LOCALAPPDATA 'CrashDumps'}
$StateDirectory=[IO.Path]::GetFullPath($StateDirectory);$PackageDirectory=[IO.Path]::GetFullPath($PackageDirectory)
if(!$OutputDirectory){$OutputDirectory=Join-Path (Join-Path $StateDirectory 'Diagnostics') 'Testpakete'}
$MaxText=8MB;$MaxCapture=32MB;$MaxDump=512MB;$MaxDumpTotal=1GB;$MaxDumps=4;$DumpDays=14;$MaxCrashZip=64MB
$SessionFiles=@('session.json','session-status.json','launcher.log','garage-unlock.log')
$EventFiles=@('events.jsonl','events.1.jsonl','events.2.jsonl')
$CaptureFiles=@('manifest.json','recent.jsonl','changes.jsonl','markers.jsonl','report.json')
$DumpPattern='^(Need For Speed The Run|NFSTR_Server)\.exe\.([0-9]+)\.dmp$'
$ClientExe='Need For Speed The Run.exe';$ServerExe='NFSTR_Server.exe'

function Get-ExportItem([string]$Path){try{return Get-Item -LiteralPath $Path -Force -ErrorAction Stop}catch{return $null}}
function Test-ExportFile($Item){return ($null -ne $Item) -and !$Item.PSIsContainer -and !($Item.Attributes -band [IO.FileAttributes]::ReparsePoint)}
function Read-ExportJson([string]$Path){try{if(Test-Path -LiteralPath $Path -PathType Leaf){return (Get-Content -LiteralPath $Path -Raw -Encoding UTF8|ConvertFrom-Json)}}catch{};return $null}
function Get-ExportHash([string]$Path){
    $stream=[IO.File]::Open($Path,'Open','Read','ReadWrite');$sha=[Security.Cryptography.SHA256]::Create()
    try{return ([BitConverter]::ToString($sha.ComputeHash($stream))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose();$stream.Dispose()}
}
$entries=New-Object Collections.ArrayList;$skipped=New-Object Collections.ArrayList
# Spielernamen fuer das Schwaerzen (eigene und Partner), dazu der Windows-Benutzername
$script:ExportNames=New-Object Collections.ArrayList
function Add-ExportName($Value){$n=[string]$Value;if($n -match '^[A-Za-z0-9_-]{3,32}$' -and !(@($script:ExportNames)|Where-Object {$_ -ieq $n})){[void]$script:ExportNames.Add($n)}}
function Protect-ExportText([AllowEmptyString()][AllowNull()][string]$Text){return Protect-CoopFixSwitchText $Text -Names @($script:ExportNames)}
# Text lesen: UTF-8 (mit/ohne BOM) oder UTF-16 LE/BE (BOM oder NUL-Muster ohne BOM); restliche NUL-Zeichen entfernt
function ConvertFrom-ExportBytes([byte[]]$Raw){
    $utf8=New-Object Text.UTF8Encoding($false);$n=$Raw.Length
    if($n -ge 2 -and $Raw[0] -eq 0xFF -and $Raw[1] -eq 0xFE){$text=[Text.Encoding]::Unicode.GetString($Raw,2,$n-2)}
    elseif($n -ge 2 -and $Raw[0] -eq 0xFE -and $Raw[1] -eq 0xFF){$text=[Text.Encoding]::BigEndianUnicode.GetString($Raw,2,$n-2)}
    elseif($n -ge 3 -and $Raw[0] -eq 0xEF -and $Raw[1] -eq 0xBB -and $Raw[2] -eq 0xBF){$text=$utf8.GetString($Raw,3,$n-3)}
    else{
        $sample=[Math]::Min($n,4096);$odd=0;$even=0
        for($i=0;$i -lt $sample;$i++){if($Raw[$i] -eq 0){if($i % 2){$odd++}else{$even++}}}
        if($sample -ge 4 -and $odd -gt $sample/4 -and $even -le $sample/50){$text=[Text.Encoding]::Unicode.GetString($Raw)}
        elseif($sample -ge 4 -and $even -gt $sample/4 -and $odd -le $sample/50){$text=[Text.Encoding]::BigEndianUnicode.GetString($Raw)}
        else{$text=$utf8.GetString($Raw)}
    }
    return ($text -replace "`0",'')
}
function Add-ExportEntry([string]$Name,[string]$Source,[ValidateSet('text','binary')][string]$Kind,[long]$Limit){
    $item=Get-ExportItem $Source
    if(!(Test-ExportFile $item)){if($null -ne $item){[void]$skipped.Add([ordered]@{Source=(Protect-CoopFixSwitchText $Source);Reason='not-a-plain-file'})};return $false}
    if($item.Length -gt $Limit){[void]$skipped.Add([ordered]@{Source=(Protect-CoopFixSwitchText $Source);Reason='too-large';Bytes=$item.Length});return $false}
    [void]$entries.Add([ordered]@{Name=$Name;Source=$item.FullName;Kind=$Kind;Bytes=$item.Length});return $true
}

# Paket und Einstellungen
$manifest=Read-ExportJson (Join-Path $PackageDirectory 'package-manifest.json')
$package=[ordered]@{Version=$(if($manifest){[string]$manifest.version}else{$null});Experiment=(Test-CoopFixSwitchPackage $PackageDirectory)
                    ClientSha256=$(if($manifest){([string]$manifest.client_sha256).ToLowerInvariant()}else{$null});ServerSha256=$(if($manifest){([string]$manifest.server_sha256).ToLowerInvariant()}else{$null})
                    Directory=(Protect-CoopFixSwitchText $PackageDirectory)}
$launcherFile=Join-Path $StateDirectory 'launcher.json'
[void](Add-ExportEntry 'launcher/launcher.json' $launcherFile 'text' $MaxText)
$launcher=Read-ExportJson $launcherFile
if($launcher){foreach($key in 'Nickname','HostNickname','PartnerName'){if($launcher.PSObject.Properties.Name -contains $key){Add-ExportName $launcher.$key}}}
$setting=Read-CoopFixSwitchSetting $launcherFile

# Sitzungen (neueste zuerst; Ordnernamen beginnen mit yyyyMMdd-HHmmss)
$sessionRoot=Join-Path $StateDirectory 'Sessions';$sessionList=@()
$sessionDirectories=@(Get-ChildItem -LiteralPath $sessionRoot -Directory -ErrorAction SilentlyContinue|Where-Object {!($_.Attributes -band [IO.FileAttributes]::ReparsePoint)}|Sort-Object Name -Descending|Select-Object -First $Sessions)
foreach($directory in $sessionDirectories){
    $id=$directory.Name;$record=Read-ExportJson (Join-Path $directory.FullName 'session.json')
    if($record){Add-ExportName $record.Nickname}
    $statusRecord=Read-ExportJson (Join-Path $directory.FullName 'session-status.json')
    if($statusRecord){Add-ExportName $statusRecord.Nickname;Add-ExportName $statusRecord.HostNickname;foreach($player in @($statusRecord.Players)){if($player){Add-ExportName $player.Nickname}}}
    foreach($name in $SessionFiles){[void](Add-ExportEntry ('sessions/'+$id+'/'+$name) (Join-Path $directory.FullName $name) 'text' $MaxText)}
    $logs=@()
    $recordGame=if($record -and $record.GameDirectory){[string]$record.GameDirectory}else{$GameDirectory}
    if($recordGame){
        foreach($logDirectory in @(Get-ChildItem -LiteralPath (Join-Path $recordGame 'TheRun-Coop-Logs') -Directory -ErrorAction SilentlyContinue|Where-Object {$_.Name.StartsWith($id+'-') -and !($_.Attributes -band [IO.FileAttributes]::ReparsePoint)})){
            foreach($name in $EventFiles){if(Add-ExportEntry ('sessions/'+$id+'/logs/'+$name) (Join-Path $logDirectory.FullName $name) 'text' $MaxText){$logs+=$name}}
        }
    }
    $sessionList+=[ordered]@{Id=$id;Role=$(if($record){[string]$record.Role}else{$null});Nickname=$(if($record){[string]$record.Nickname}else{$null});Status=$(if($record){[string]$record.Status}else{$null})
                             Version=$(if($record){[string]$record.Version}else{$null});ClientPid=$(if($record -and $record.Client){[int]$record.Client.Id}else{$null});ServerPid=$(if($record -and $record.Server){[int]$record.Server.Id}else{$null})
                             FixSwitches=$(if($record -and $record.PSObject.Properties.Name -contains 'FixSwitches'){$record.FixSwitches}else{$null});GameLogs=$logs
                             SaveSnapshotPresent=(Test-Path -LiteralPath (Join-Path $directory.FullName 'SaveBeforeStart'));SaveSnapshotExported=$false}
}

Add-ExportName $env:USERNAME
# Spielordner und installierte EXE-Hashes
$candidates=@($GameDirectory)
if($launcher -and $launcher.GameDirectory){$candidates+=[string]$launcher.GameDirectory}
$settings=Read-ExportJson (Join-Path $StateDirectory 'settings.json');if($settings -and $settings.GameDirectory){$candidates+=[string]$settings.GameDirectory}
foreach($directory in $sessionDirectories){$record=Read-ExportJson (Join-Path $directory.FullName 'session.json');if($record -and $record.GameDirectory){$candidates+=[string]$record.GameDirectory}}
$game=$null;foreach($candidate in $candidates){if($candidate -and (Test-Path -LiteralPath (Join-Path $candidate $ClientExe) -PathType Leaf)){$game=[IO.Path]::GetFullPath($candidate);break}}
$installed=[ordered]@{GameDirectory=$(if($game){Protect-CoopFixSwitchText $game}else{$null});ClientSha256=$null;ServerSha256=$null;ClientMatchesPackage=$null;ServerMatchesPackage=$null;Computed=$false}
if($game -and !$DryRun){
    $installed.ClientSha256=Get-ExportHash (Join-Path $game $ClientExe)
    if(Test-Path -LiteralPath (Join-Path $game $ServerExe) -PathType Leaf){$installed.ServerSha256=Get-ExportHash (Join-Path $game $ServerExe)}
    $installed.ClientMatchesPackage=($installed.ClientSha256 -eq $package.ClientSha256);$installed.ServerMatchesPackage=($installed.ServerSha256 -eq $package.ServerSha256);$installed.Computed=$true
}

# Diagnoseaufnahme (gleiche Auswahl wie coop_diagnostic_capture.py export: nur beendet, nur diese Dateien)
$diagnosticsRoot=Join-Path $StateDirectory 'Diagnostics';$capture=[ordered]@{Directory=$null;Status=$null;Files=@();Note=$CaptureNote}
$latest=Join-Path $diagnosticsRoot 'latest-capture.txt'
if(Test-Path -LiteralPath $latest -PathType Leaf){
    $path=[IO.Path]::GetFullPath(([IO.File]::ReadAllText($latest)).Trim());$prefix=[IO.Path]::GetFullPath($diagnosticsRoot).TrimEnd('\')+'\'
    if(!$path.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){$capture.Status='invalid-path'}
    else{
        $capture.Directory=Split-Path -Leaf $path;$captureManifest=Read-ExportJson (Join-Path $path 'manifest.json')
        $capture.Status=$(if($captureManifest){[string]$captureManifest.status}else{'missing'})
        if($capture.Status -eq 'stopped'){foreach($name in $CaptureFiles){if(Add-ExportEntry ('capture/'+$name) (Join-Path $path $name) 'text' $MaxCapture){$capture.Files+=$name}}}
    }
}else{$capture.Status='none'}

# Absturz-Dumps: nur Spiel und Server, neueste zuerst, hoechstens 4 aus den letzten 14 Tagen
$found=@();$since=(Get-Date).AddDays(-$DumpDays)
$pids=@{};foreach($session in $sessionList){if($session.ClientPid){$pids[[string]$session.ClientPid]=$session.Id+'/client'};if($session.ServerPid){$pids[[string]$session.ServerPid]=$session.Id+'/server'}}
$dumpFiles=@(Get-ChildItem -LiteralPath $CrashDumpDirectory -File -Filter '*.dmp' -ErrorAction SilentlyContinue|Where-Object {$_.Name -match $DumpPattern -and $_.LastWriteTime -ge $since}|Sort-Object LastWriteTime -Descending|Select-Object -First $MaxDumps)
$crashZip=@(Get-ChildItem -LiteralPath (Join-Path $StateDirectory 'CrashDiagnostics') -File -Filter '*.zip' -ErrorAction SilentlyContinue|Sort-Object LastWriteTime -Descending|Select-Object -First 1)
if($CrashDumps -eq 'Ask' -and !$DryRun -and ($dumpFiles.Count -or $crashZip.Count)){
    $interactive=[Environment]::UserInteractive -and !([Console]::IsInputRedirected)
    $CrashDumps='Skip'
    if($interactive){
        Write-Host ('{0} Absturz-Dump(s) gefunden / crash dump(s) found. Dumps enthalten Speicherinhalte des Spiels (z. B. Namen, IP-Adressen) / dumps contain game memory.' -f ($dumpFiles.Count+$crashZip.Count))
        if((Read-Host 'Mit ins Testpaket legen? / Add to the test bundle? (j/y = ja/yes)') -match '^\s*[jJyY]'){$CrashDumps='Include'}
    }
}
$total=0
foreach($dump in $dumpFiles){
    $null=$dump.Name -match $DumpPattern;$include=($CrashDumps -eq 'Include');$reason=$(if($include){'included'}else{'no-consent'})
    if($include -and ($dump.Attributes -band [IO.FileAttributes]::ReparsePoint)){$include=$false;$reason='not-a-plain-file'}
    if($include -and $dump.Length -gt $MaxDump){$include=$false;$reason='too-large'}
    if($include -and $total+$dump.Length -gt $MaxDumpTotal){$include=$false;$reason='total-limit'}
    if($include){$total+=$dump.Length;[void]$entries.Add([ordered]@{Name='crashdumps/'+$dump.Name;Source=$dump.FullName;Kind='binary';Bytes=$dump.Length})}
    $found+=[ordered]@{File=$dump.Name;Process=$Matches[1]+'.exe';Pid=[int]$Matches[2];Bytes=$dump.Length;Modified=$dump.LastWriteTime.ToString('o');Session=$pids[$Matches[2]];Included=$include;Reason=$reason}
}
$crashCapture=$null
foreach($zip in $crashZip){
    $include=($CrashDumps -eq 'Include') -and ($zip.Length -le $MaxCrashZip) -and !($zip.Attributes -band [IO.FileAttributes]::ReparsePoint)
    if($include){[void]$entries.Add([ordered]@{Name='crashdumps/crash-diagnostics/'+$zip.Name;Source=$zip.FullName;Kind='binary';Bytes=$zip.Length})}
    $crashCapture=[ordered]@{File=$zip.Name;Bytes=$zip.Length;Modified=$zip.LastWriteTime.ToString('o');Included=$include}
}

# THERUN_FIX_OFF: gespeicherte Auswahl, Start ueber den Launcher je Rolle, Umgebung, letzte Sitzung
$processValue=[string][Environment]::GetEnvironmentVariable($script:CoopFixSwitchVariable,'Process')
$userValue=$null;try{$userValue=[Environment]::GetEnvironmentVariable($script:CoopFixSwitchVariable,'User')}catch{}
$argument=ConvertTo-CoopFixOffArgument $setting.Off
$hostStart=Get-CoopFixSwitchEnvironment -Role Host -FixOff $argument -Inherited $processValue -Experiment $package.Experiment
$guestStart=Get-CoopFixSwitchEnvironment -Role Guest -FixOff $argument -Inherited $processValue -Experiment $package.Experiment
$lastFix=$null;foreach($session in $sessionList){if($session.FixSwitches){$lastFix=[ordered]@{Session=$session.Id;Role=$session.Role;Value=$session.FixSwitches};break}}
$catalog=@($script:CoopFixSwitchCatalog|ForEach-Object{[ordered]@{Letter=$_.Letter;Side=$_.Side;De=$_.De}})
$lists=Get-CoopFixSwitchLists $setting.Off
$fix=[ordered]@{Variable=$script:CoopFixSwitchVariable;Catalog=$catalog;Saved=[ordered]@{Off=$setting.Off;Source=$setting.Source;Active=$lists.Active;Disabled=$lists.Off}
                LauncherStart=[ordered]@{Host=(Get-CoopFixSwitchRecord $hostStart);Guest=(Get-CoopFixSwitchRecord $guestStart)}
                Environment=[ordered]@{Process=$processValue;User=$userValue};LastSession=$lastFix}

$os=[Environment]::OSVersion.Version
$report=[ordered]@{Schema=1;Kind='TheRunCoopTestBundle';CreatedAt=(Get-Date).ToString('o');Tool='Coop-FixSwitchExport.ps1';Package=$package;Installed=$installed;FixSwitches=$fix
                   Sessions=$sessionList;Capture=$capture;CrashDumps=[ordered]@{Mode=$CrashDumps;Directory=(Protect-CoopFixSwitchText $CrashDumpDirectory);Found=$found;CrashDiagnostics=$crashCapture}
                   Skipped=@($skipped);Environment=[ordered]@{PowerShell=$PSVersionTable.PSVersion.ToString();Windows=('{0}.{1} Build {2}' -f $os.Major,$os.Minor,$os.Build)}
                   Privacy='Keine Spielstaende (SaveBeforeStart, save-manifest.json, Dokumente\NFSTR) und keine INI-Sicherungen; IPv4-/IPv6-/MAC-Adressen, Spielernamen, Rechnername und Benutzerpfade in allen Textdateien und in diesem Bericht ersetzt; Dumps nur mit Zustimmung; kein Upload. / No saves, no INI backups; IPv4/IPv6/MAC addresses, player names, computer name and user paths replaced in every text file and in this report; dumps only with consent; no upload.'}

$names=@($entries|ForEach-Object{$_.Name})
foreach($name in $names){if($name -match '(?i)SaveBeforeStart|save-manifest|NFSTR_LANOnlineHelper|LANOnlineHelper-before'){throw 'Interner Fehler: Spielstand/INI im Export / internal error: save or INI in export.'}}
if($DryRun){
    return [pscustomobject]@{Status='dry-run';OutputDirectory=(Protect-CoopFixSwitchText $OutputDirectory);Entries=$names;Report=$report}
}

# ZIP schreiben: zuerst unter einem Zwischennamen, dann umbenennen (kein halbes Testpaket unter dem Endnamen)
try{Add-Type -AssemblyName System.IO.Compression}catch{};try{Add-Type -AssemblyName System.IO.Compression.FileSystem}catch{}
[void][IO.Directory]::CreateDirectory($OutputDirectory)
$newest=if($sessionList.Count){$sessionList[0]}else{$null}
$label=(@($(if($newest){$newest.Role}),$(if($newest -and $IncludeNickname){$newest.Nickname}))|Where-Object {$_}) -join '-';$label=($label -replace '[^A-Za-z0-9_-]','');if(!$label){$label='PC'}
$base='Testpaket-'+(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+$label;$final=Join-Path $OutputDirectory ($base+'.zip');$n=2
while(Test-Path -LiteralPath $final){$final=Join-Path $OutputDirectory ($base+'-'+$n+'.zip');$n++}
$partial=Join-Path $OutputDirectory ('.partial-'+[Guid]::NewGuid().ToString('N')+'.zip')
$utf8=New-Object Text.UTF8Encoding($false);$files=New-Object Collections.ArrayList
function Write-ZipBytes($Zip,[string]$Name,[byte[]]$Bytes){
    $entry=$Zip.CreateEntry($Name,[IO.Compression.CompressionLevel]::Optimal);$stream=$entry.Open()
    try{$stream.Write($Bytes,0,$Bytes.Length)}finally{$stream.Dispose()}
    $sha=[Security.Cryptography.SHA256]::Create();try{$hash=([BitConverter]::ToString($sha.ComputeHash($Bytes))).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
    return [ordered]@{Name=$Name;Bytes=$Bytes.Length;Sha256=$hash}
}
$fileStream=[IO.File]::Open($partial,'CreateNew','ReadWrite','None')
try{
    $zip=New-Object IO.Compression.ZipArchive($fileStream,[IO.Compression.ZipArchiveMode]::Create,$true)
    try{
        foreach($item in $entries){
            if($item.Kind -eq 'text'){
                $source=[IO.File]::Open($item.Source,'Open','Read','ReadWrite')
                try{$memory=New-Object IO.MemoryStream;$source.CopyTo($memory);$raw=$memory.ToArray()}finally{$source.Dispose()}
                $text=ConvertFrom-ExportBytes $raw;if($text.Length -and $text[0] -eq [char]0xFEFF){$text=$text.Substring(1)}
                $written=Write-ZipBytes $zip $item.Name ($utf8.GetBytes((Protect-ExportText $text)));$written.Redacted=$true;[void]$files.Add($written)
            }else{
                $entry=$zip.CreateEntry($item.Name,[IO.Compression.CompressionLevel]::Fastest);$target=$entry.Open();$source=[IO.File]::Open($item.Source,'Open','Read','ReadWrite')
                $sha=[Security.Cryptography.SHA256]::Create();$buffer=New-Object byte[] 1048576;$count=0L
                try{while(($read=$source.Read($buffer,0,$buffer.Length)) -gt 0){[void]$sha.TransformBlock($buffer,0,$read,$null,0);$target.Write($buffer,0,$read);$count+=$read};[void]$sha.TransformFinalBlock($buffer,0,0)
                    $hash=([BitConverter]::ToString($sha.Hash)).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose();$source.Dispose();$target.Dispose()}
                [void]$files.Add([ordered]@{Name=$item.Name;Bytes=$count;Sha256=$hash;Redacted=$false})
                foreach($dump in $found){if('crashdumps/'+$dump.File -eq $item.Name){$dump.Sha256=$hash}}
            }
        }
        $report.Files=@($files)
        $summary=@(
            'NFS The Run Koop - Testpaket / test bundle  '+$report.CreatedAt,
            ('Paket / package: {0}  experiment={1}' -f $package.Version,$package.Experiment),
            ('Client: Paket/package {0}  installiert/installed {1}  gleich/match={2}' -f $package.ClientSha256,$installed.ClientSha256,$installed.ClientMatchesPackage),
            ('Server: Paket/package {0}  installiert/installed {1}  gleich/match={2}' -f $package.ServerSha256,$installed.ServerSha256,$installed.ServerMatchesPackage),
            ('THERUN_FIX_OFF gespeichert/saved: {0} ({1})  aktiv/on: {2}  aus/off: {3}' -f (Format-CoopFixSwitchValue $setting.Off),$setting.Source,$lists.Active,$lists.Off),
            ('Start als Host / as host: Spiel/game {0}  Server {1}' -f (Format-CoopFixSwitchValue $hostStart.Client),(Format-CoopFixSwitchValue $hostStart.Server)),
            ('Start als Gast / as guest: Spiel/game {0}' -f (Format-CoopFixSwitchValue $guestStart.Client)),
            ('Letzte Sitzung / last session: {0}' -f $(if($lastFix){'{0} {1} Spiel/game {2} Server {3}' -f $lastFix.Session,$lastFix.Role,(Format-CoopFixSwitchValue $lastFix.Value.Client),(Format-CoopFixSwitchValue $lastFix.Value.Server)}else{'-'})),
            ('Sitzungen / sessions: {0}  Dumps gefunden/found: {1}  im Paket/included: {2}' -f $sessionList.Count,$found.Count,@($found|Where-Object {$_.Included}).Count),
            $report.Privacy)
        [void]$files.Add((Write-ZipBytes $zip 'bericht.txt' ($utf8.GetBytes((Protect-ExportText (($summary -join "`r`n")+"`r`n"))))))
        [void](Write-ZipBytes $zip 'bericht.json' ($utf8.GetBytes((Protect-ExportText ($report|ConvertTo-Json -Depth 12)))))   # Review 25.11.: auch der Bericht
    }finally{$zip.Dispose()}
}catch{$fileStream.Dispose();Remove-Item -LiteralPath $partial -ErrorAction SilentlyContinue;throw}
$fileStream.Dispose()
Move-Item -LiteralPath $partial -Destination $final
$archiveHash=Get-ExportHash $final
if(!$Quiet){Write-Host ('Lokales Testpaket / local test bundle: '+$final)}
return [pscustomobject]@{Status='exported';Path=$final;Sha256=$archiveHash;Bytes=(Get-Item -LiteralPath $final).Length;Entries=@($files|ForEach-Object{$_.Name})+@('bericht.json');Report=$report}
