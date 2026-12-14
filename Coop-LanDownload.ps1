# 12.12.2026 (v0.7.21, package_tidy_edits): forwarder. The program lies in app\; this file stays in the package root
# because the update of every published version (0.7.15 to 0.7.20) loads it here. Dot-sourced: the functions land with the caller.
. (Join-Path $PSScriptRoot 'app\Coop-LanDownload.ps1')
