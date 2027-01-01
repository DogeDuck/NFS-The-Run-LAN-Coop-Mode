param([switch]$CheckOnly,[switch]$ValidateForm,[switch]$CarChoiceOnly,[string]$Screenshot,[ValidateSet('auto','de','en','ru','es','pt')][string]$Language='auto',[string]$StateDirectory)
# 12.12.2026 (v0.7.21, package_tidy_edits): forwarder. The program lies in app\; this file stays in the package root
# because the launcher of every published version starts it here after an update. Same parameters, output and exit code as
# app\Connect-Coop.ps1; no logic of its own. A normal end is exit code 0, like `pwsh -File <script>`.
$global:LASTEXITCODE=0
& (Join-Path $PSScriptRoot 'app\Connect-Coop.ps1') @PSBoundParameters
if($?){exit 0}
if($LASTEXITCODE){exit $LASTEXITCODE}
exit 1   # the app script did not run at all (missing, parse error, #requires): never report success
