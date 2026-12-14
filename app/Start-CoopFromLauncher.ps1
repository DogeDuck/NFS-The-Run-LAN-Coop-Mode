#requires -Version 7.0
# Session start from the launcher (Connect-Coop.ps1), 26.11.2026: started with -File and single arguments instead of
# an encoded command (VIRENSCHUTZ-FEHLALARME-2026-11-26.md). Same behaviour as before: Start-Coop.ps1 runs in this
# process with exactly these arguments, and a failure is shown as a message box because this process has no console.
# No param block on purpose: every argument goes to Start-Coop.ps1 unchanged, which validates it.
try{
    & (Join-Path $PSScriptRoot 'Start-Coop.ps1') @args
}catch{
    Add-Type -AssemblyName System.Windows.Forms
    [Windows.Forms.MessageBox]::Show($_.Exception.Message,'The Run Co-op') | Out-Null
    exit 1
}
