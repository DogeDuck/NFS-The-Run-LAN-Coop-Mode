param([string]$GameDirectory,[string]$LanPackageDirectory,[switch]$CheckOnly,[switch]$NonInteractive,[switch]$FreshBase)
# 12.12.2026 (v0.7.21, package_tidy_edits): forwarder. The program lies in app\; this file stays in the package root
# because the update of every published version (0.7.15 to 0.7.20) calls it here. Same parameters, output and exit code as
# app\Install-Coop.ps1; no logic of its own. A normal end is exit code 0, like `pwsh -File <script>`.
$global:LASTEXITCODE=0
& (Join-Path $PSScriptRoot 'app\Install-Coop.ps1') @PSBoundParameters
if($?){exit 0}
if($LASTEXITCODE){exit $LASTEXITCODE}
exit 1   # the app script did not run at all (missing, parse error, #requires): never report success
