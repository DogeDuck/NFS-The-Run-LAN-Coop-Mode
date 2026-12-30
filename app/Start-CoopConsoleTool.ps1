# v0.7.21 (docs/superpowers/specs/2026-12-12-paket-aufraeumen-design.md): console-tool starter of the co-op package.
# Replaces the batch starters of the versions up to 0.7.20 for "stop co-op", "undo last installation", the five
# diagnostics actions and their common Windows PowerShell starter. The launcher starts it in a visible
# Windows PowerShell 5.1 console (Coop-LauncherExtras.ps1, Start-CoopConsoleTool):
#   powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File <package>\app\Start-CoopConsoleTool.ps1 -Tool <name> -Language <de|en>
# -Tool picks one row of the fixed table below; there is no free script path and no free argument. The tool runs in this
# console, an error is shown as plain text, then the window waits for Enter (as "pause" did) and ends with the tool's
# exit code. -NoWait: no waiting (tests). -List: the table as JSON, nothing runs.
# Windows PowerShell 5.1 and PowerShell 7; needs neither PowerShell 7 nor Python.
param(
 [ValidateSet('Stop','Restore','DiagnoseRecord','DiagnoseMark','DiagnoseExport','CrashCapture','CrashExport')][string]$Tool,
 [ValidateSet('de','en','ru','es','pt')][string]$Language='de',
 [switch]$NoWait,
 [switch]$List
)
$tools=[ordered]@{
 Stop=@{Script='Stop-Coop.ps1';Arguments=@{}}
 Restore=@{Script='Restore-Installation.ps1';Arguments=@{}}
 DiagnoseRecord=@{Script='Start-Diagnostics.ps1';Arguments=@{Action='Record'}}
 DiagnoseMark=@{Script='Start-Diagnostics.ps1';Arguments=@{Action='Mark'}}
 DiagnoseExport=@{Script='Start-Diagnostics.ps1';Arguments=@{Action='Export'}}
 CrashCapture=@{Script='Start-CrashDiagnostics.ps1';Arguments=@{Action='Capture'}}
 CrashExport=@{Script='Start-CrashDiagnostics.ps1';Arguments=@{Action='Export'}}
}
if($List){
 ConvertTo-Json -Depth 3 -InputObject @(foreach($name in $tools.Keys){[ordered]@{Tool=$name;Script=$tools[$name].Script;Arguments=$tools[$name].Arguments}})
 exit 0
}
$texts=@{
    ru=@{
        Usage='Синтаксис: Start-CoopConsoleTool.ps1 -Tool <{0}> [-Language de|en|ru|es|pt]'
        Missing='В пакете нет инструмента {0}. Повторите установку.'
        Failed='Ошибка:'
        Enter='Нажмите Enter, чтобы закрыть'
    }
    es=@{
        Usage='Uso: Start-CoopConsoleTool.ps1 -Tool <{0}> [-Language de|en|ru|es|pt]'
        Missing='Falta la herramienta {0} en el paquete. Ejecuta el instalador de nuevo.'
        Failed='Error:'
        Enter='Pulsa Intro para cerrar'
    }
    pt=@{
        Usage='Uso: Start-CoopConsoleTool.ps1 -Tool <{0}> [-Language de|en|ru|es|pt]'
        Missing='A ferramenta {0} não está no pacote. Execute o instalador novamente.'
        Failed='Erro:'
        Enter='Pressione Enter para fechar'
    }
 de=@{Usage='Aufruf: Start-CoopConsoleTool.ps1 -Tool <{0}> [-Language de|en|ru|es|pt]';Missing='Das Werkzeug {0} fehlt in diesem Paket. Bitte das Setup erneut ausführen.';Failed='Fehler:';Enter='Zum Schließen Enter drücken'}
 en=@{Usage='Usage: Start-CoopConsoleTool.ps1 -Tool <{0}> [-Language de|en|ru|es|pt]';Missing='The tool {0} is missing in this package. Please run the setup again.';Failed='Error:';Enter='Press Enter to close'}
}[$Language]
if(!$Tool){Write-Host ($texts.Usage -f ($tools.Keys -join '|'));exit 2}
try{$Host.UI.RawUI.WindowTitle='The Run Co-op - '+$Tool}catch{}
$entry=$tools[$Tool];$arguments=$entry.Arguments
$script=Join-Path $PSScriptRoot $entry.Script
$code=0
try{
 if(!(Test-Path -LiteralPath $script -PathType Leaf)){throw ($texts.Missing -f $entry.Script)}
 $global:LASTEXITCODE=0
 & $script @arguments
 $code=[int]$global:LASTEXITCODE
}catch{
 $code=1
 Write-Host ''
 Write-Host ($texts.Failed+' '+$_.Exception.Message)
}
if(!$NoWait){
 Write-Host ''
 Write-Host $texts.Enter
 try{[void](Read-Host)}catch{}
}
exit $code
