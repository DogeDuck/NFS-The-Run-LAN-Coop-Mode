param(
 [ValidateSet('Record','Mark','Export')][string]$Action='Record',
 [string]$PythonPath,[string]$Label,[ValidateRange(1,1800)][int]$Seconds=1800,
 [switch]$CheckOnly,
 [ValidateSet('Ask','Include','Skip')][string]$CrashDumps='Ask'
)
$ErrorActionPreference='Stop'
$state=Join-Path $env:LOCALAPPDATA 'TheRunStoryCoop'
$root=Join-Path $state 'Diagnostics'
$latest=Join-Path $root 'latest-capture.txt'
$tool=Join-Path (Split-Path -Parent $PSScriptRoot) 'diagnostics\coop_diagnostic_capture.py'
if(!(Test-Path -LiteralPath $tool -PathType Leaf)){throw 'Das Diagnosewerkzeug fehlt (diagnostics\coop_diagnostic_capture.py im Paketordner). Bitte das Setup (Setup.exe) erneut ausfuehren; hat ein Virenscanner die Datei entfernt, sie dort wieder freigeben. / The diagnostics file is missing in the package folder. Please run the setup (Setup.exe) again.'}
if(!$PythonPath){
 $command=Get-Command python.exe -CommandType Application -ErrorAction SilentlyContinue|Select-Object -First 1
 if($command -and $command.Source -notlike '*\WindowsApps\*'){$PythonPath=$command.Source}
}
$pythonReady=$PythonPath -and (Test-Path -LiteralPath $PythonPath -PathType Leaf)
if($CheckOnly){
 [ordered]@{Status='configuration-check-only';PythonFound=[bool]$pythonReady;Action=$Action;ToolPresent=$true;SessionFilePresent=(Test-Path -LiteralPath (Join-Path $state 'active-session.json'));StartsGame=$false;OpensProcesses=$false}|ConvertTo-Json
 return
}
# 25.11.2026 (fix_switch_launcher_edits): Export = lokales Testpaket fuer 2-PC-Tests, auch ohne Python
# (Coop-FixSwitchExport.ps1: Version, Hashes, THERUN_FIX_OFF, Launcher-Protokolle, Dumps nur mit Zustimmung).
# Mit Python und vorhandener Aufnahme entsteht vorher wie bisher das Aufnahme-ZIP.
if($Action -eq 'Export'){
 $testBundle=Join-Path $PSScriptRoot 'Coop-FixSwitchExport.ps1'
 if(Test-Path -LiteralPath $testBundle -PathType Leaf){
  $captureNote='no-capture'
  if(!$pythonReady){$captureNote='python-missing'}
  elseif(Test-Path -LiteralPath $latest){
   $capture=[IO.Path]::GetFullPath(([IO.File]::ReadAllText($latest)).Trim())
   $prefix=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
   if($capture.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){
    $archive=Join-Path $root ((Split-Path -Leaf $capture)+'-'+(Get-Date -Format 'HHmmss')+'.zip')
    & $PythonPath $tool export $capture $archive
    if($LASTEXITCODE -eq 0){Write-Host ('Lokales Diagnosepaket: '+$archive);$captureNote='python-export'}else{$captureNote='python-export-failed'}
   }else{$captureNote='invalid-capture-path'}
  }
  $global:LASTEXITCODE=0
  [void](& $testBundle -CrashDumps $CrashDumps -CaptureNote $captureNote)
  return
 }
}
if(!$pythonReady){throw 'Fuer die Aufnahme und die Markierung fehlt Python 3.10 oder neuer auf diesem PC (python.org). Der Diagnose-Export im Launcher funktioniert auch ohne Python. Das Spiel wird nicht veraendert.'}
if($Action -eq 'Record'){
 $session=Join-Path $state 'active-session.json'
 if(!(Test-Path -LiteralPath $session)){throw 'Zuerst eine Koop-Sitzung mit dem Starter beginnen.'}
 $record=Get-Content -LiteralPath $session -Raw|ConvertFrom-Json
 if($record.Status -ne 'running'){throw 'Die letzte Koop-Sitzung ist beendet. Zuerst Host oder Gast starten.'}
 $stamp=(Get-Date -Format 'yyyyMMdd-HHmmss')+'-'+[Guid]::NewGuid().ToString('N').Substring(0,8)
 $capture=Join-Path $root $stamp
 New-Item -Path $root -ItemType Directory -Force|Out-Null
 [IO.File]::WriteAllText($latest,$capture,[Text.Encoding]::UTF8)
 Write-Host 'Diagnose laeuft bis zum Zeitlimit oder Spielende. Dieses Fenster offen lassen.'
 Write-Host ('Aufzeichnung: '+$capture)
 & $PythonPath -u $tool record --session $session --output $capture --seconds $Seconds
 if($LASTEXITCODE -ne 0){throw 'Die Diagnose wurde mit einem Fehler beendet; Meldung oben beachten.'}
 Write-Host 'Diagnose abgeschlossen. Im Launcher erstellt "Hilfe und Reparatur" > "Diagnose-Werkzeuge" > "Diagnose exportieren" das lokale ZIP.'
 return
}
if(!(Test-Path -LiteralPath $latest)){throw 'Noch keine lokale Diagnoseaufzeichnung vorhanden.'}
$capture=[IO.Path]::GetFullPath(([IO.File]::ReadAllText($latest)).Trim())
$prefix=[IO.Path]::GetFullPath($root).TrimEnd('\')+'\'
if(!$capture.StartsWith($prefix,[StringComparison]::OrdinalIgnoreCase)){throw 'Ungueltiger Diagnosepfad.'}
if($Action -eq 'Mark'){
 if(!$Label){$Label=Read-Host 'Kurze Markierung, z.B. HOST Ziel passiert'}
 & $PythonPath $tool mark $capture $Label
}else{
 $archive=Join-Path $root ((Split-Path -Leaf $capture)+'-'+(Get-Date -Format 'HHmmss')+'.zip')
 & $PythonPath $tool export $capture $archive
 if($LASTEXITCODE -eq 0){Write-Host ('Lokales Diagnosepaket: '+$archive)}
}
if($LASTEXITCODE -ne 0){throw 'Diagnoseaktion fehlgeschlagen; Meldung oben beachten.'}
