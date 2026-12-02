"""PRIVATE candidate 0.7.11-NIGHT-CANDIDATE-R2-MEME2 (Claude 15.11.2026): funny AI names as HOST launcher option.

= Codex NIGHT-R2 (client unchanged) + server R2 + meme_env_adapter (THERUN_MEME_NAMES=1 -> funny names, else native)
+ launcher: host checkbox 'Lustige KI-Namen' (Connect-Coop.ps1), switch -MemeNames (Start-Coop.ps1) that sets the
variable only around the server start (like THERUN_DIFFICULTY), texts DE/EN (Coop-Language.ps1), saved per PC.
Never installs or publishes.  python build_meme2_package.py [verify]
"""
import json, shutil, sys, zipfile
from pathlib import Path
import build_cutscene_night_candidate as cand
import build_cutscene_night_package as pkg
import verify_cutscene_night_package as ver
import meme_env_adapter as meme

ROOT = cand.ROOT
VERSION = '0.7.11-NIGHT-CANDIDATE-R2-MEME2'
DEST = ROOT / 'outputs/meme2-20261115' / ('TheRun-Coop-v' + VERSION)
_r2_server = cand.build_server

EDITS = {
    'Connect-Coop.ps1': [
        ("Difficulty=1;AutoUpdate=$true;", "Difficulty=1;MemeNames=$true;AutoUpdate=$true;"),
        ("            if($j.PSObject.Properties.Name -contains 'Difficulty'){",
         "            if($j.PSObject.Properties.Name -contains 'MemeNames' -and $j.MemeNames -is [bool]){$s.MemeNames=$j.MemeNames}\n"
         "            if($j.PSObject.Properties.Name -contains 'Difficulty'){"),
        ("    if($null -ne $difficultyBox){$s['Difficulty']=[int]$difficultyBox.SelectedIndex}",
         "    if($null -ne $difficultyBox){$s['Difficulty']=[int]$difficultyBox.SelectedIndex}\n"
         "    if($null -ne $memeNames){$s['MemeNames']=[bool]$memeNames.Checked}"),
        ("$hint=New-Label '' 20 443 365 $C.Muted 8.5;$hint.Size=New-Object Drawing.Size(365,58)",
         "$memeNames=New-Object Windows.Forms.CheckBox;$memeNames.Location=New-Object Drawing.Point(20,433);$memeNames.Size=New-Object Drawing.Size(365,24)\n"
         "$memeNames.ForeColor=$C.Text;$memeNames.BackColor=[Drawing.Color]::Transparent;$card.Controls.Add($memeNames)\n"
         "$hint=New-Label '' 20 458 365 $C.Muted 8.5;$hint.Size=New-Object Drawing.Size(365,48)"),
        ("[void]$difficultyBox.Items.AddRange(@('Easy','Normal','Hard','Extreme'));$difficultyBox.SelectedIndex=[int]$state.Difficulty",
         "[void]$difficultyBox.Items.AddRange(@('Easy','Normal','Hard','Extreme'));$difficultyBox.SelectedIndex=[int]$state.Difficulty\n"
         "$memeNames.Checked=[bool]$state.MemeNames"),
        ("foreach($c in $lblOptions,$lblMax,$maxPlayers,$showServer,$difficulty,$difficultyBox){$c.Visible=$script:IsHost}",
         "foreach($c in $lblOptions,$lblMax,$maxPlayers,$showServer,$difficulty,$difficultyBox,$memeNames){$c.Visible=$script:IsHost}"),
        ("    $difficulty.Text=Get-CoopText Difficulty\n}",
         "    $difficulty.Text=Get-CoopText Difficulty\n    $memeNames.Text=Get-CoopText MemeNames\n}"),
        ("        if($script:IsHost){$command+=' -Difficulty '+[int]$difficultyBox.SelectedIndex}",
         "        if($script:IsHost){$command+=' -Difficulty '+[int]$difficultyBox.SelectedIndex}\n"
         "        if($script:IsHost -and $memeNames.Checked){$command+=' -MemeNames'}"),
    ],
    'Start-Coop.ps1': [
        ("[ValidateRange(0,3)][int]$Difficulty=1,", "[ValidateRange(0,3)][int]$Difficulty=1,[switch]$MemeNames,"),
        ("        $previousCoopDifficulty=[Environment]::GetEnvironmentVariable('THERUN_DIFFICULTY','Process')",
         "        $previousCoopDifficulty=[Environment]::GetEnvironmentVariable('THERUN_DIFFICULTY','Process')\n"
         "        $previousCoopMemeNames=[Environment]::GetEnvironmentVariable('THERUN_MEME_NAMES','Process')"),
        ("            $env:THERUN_DIFFICULTY=$Difficulty.ToString([Globalization.CultureInfo]::InvariantCulture)",
         "            $env:THERUN_DIFFICULTY=$Difficulty.ToString([Globalization.CultureInfo]::InvariantCulture)\n"
         "            $env:THERUN_MEME_NAMES=$(if($MemeNames){'1'}else{'0'})"),
        ("            [Environment]::SetEnvironmentVariable('THERUN_DIFFICULTY',$previousCoopDifficulty,'Process')",
         "            [Environment]::SetEnvironmentVariable('THERUN_DIFFICULTY',$previousCoopDifficulty,'Process')\n"
         "            [Environment]::SetEnvironmentVariable('THERUN_MEME_NAMES',$previousCoopMemeNames,'Process')"),
    ],
    'Install-Coop.ps1': [
        ("'-native-r3-upgrade','-night-upgrade'))", "'-native-r3-upgrade','-night-upgrade','-meme-upgrade'))"),
    ],
    'Coop-Language.ps1': [
        ("Difficulty='Difficulty';", "MemeNames='Funny AI names (host decides)';Difficulty='Difficulty';"),
        ("Difficulty='Schwierigkeit';", "MemeNames='Lustige KI-Namen (Host entscheidet)';Difficulty='Schwierigkeit';"),
    ],
}


def build_server(raw):
    r2, report = _r2_server(raw)
    out, meme_report = meme.build(r2)
    return out, dict(report, sha256=cand.sha(out), r2_server_sha256=cand.sha(r2), meme_names_option=meme_report)


def _wire():
    pkg.VERSION, pkg.DEST, pkg.build_server = VERSION, DEST, build_server
    ver.DEST, ver.build_server = DEST, build_server


def apply_edits():
    for name, pairs in EDITS.items():
        path = DEST / name; text = path.read_text(encoding='utf-8-sig')
        for old, new in pairs:
            if text.count(old) != 1: raise ValueError('%s: anchor not unique: %s' % (name, old[:60]))
            text = text.replace(old, new)
        path.write_text(text, encoding='utf-8-sig')


def refresh_manifest_and_zip():
    from build_release_077_candidate import load, write, verify_manifest
    m = load(DEST / 'package-manifest.json'); files = []
    for path in sorted(DEST.rglob('*')):
        if path.is_file() and path.name != 'package-manifest.json':
            data = path.read_bytes(); files.append(dict(path=path.relative_to(DEST).as_posix(), bytes=len(data), sha256=cand.sha(data)))
    m['files'] = files; write(DEST / 'package-manifest.json', m); verify_manifest(DEST, m)
    archive = Path(str(DEST) + '.zip'); archive.unlink(missing_ok=True)
    with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED) as z:
        for path in sorted(DEST.rglob('*')):
            if path.is_file(): z.write(path, DEST.name + '/' + path.relative_to(DEST).as_posix())
    receipt = json.loads((DEST.parent / 'package-receipt.json').read_text(encoding='utf-8'))
    receipt.update(zip_sha256=cand.sha(archive.read_bytes()), files=len(files))
    (DEST.parent / 'package-receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    return receipt


def add_meme_upgrade():
    """Direct upgrade from the installed R2-MEME server (7738be35) to this server."""
    import build_meme_night_package as r2meme
    from build_test_package import delta, apply, reverse_apply
    from build_release_077_candidate import write
    base = cand.base('server'); old, _ = r2meme.build_server(base); new, _ = build_server(base)
    d = delta('NFSTR_Server.exe', old, new)
    if apply(old, d) != new or reverse_apply(new, d) != old: raise ValueError('meme upgrade delta mismatch')
    write(DEST / 'patches' / 'server-meme-upgrade.json', d)
    return cand.sha(old), cand.sha(new)


def main():
    _wire(); DEST.parent.mkdir(parents=True, exist_ok=True)
    pkg.main()
    apply_edits()
    print('meme upgrade', add_meme_upgrade())
    for name in ('meme_names_adapter.py', 'meme_env_adapter.py', 'meme-names.json', 'build_meme2_package.py'):
        shutil.copy2(ROOT / name, DEST / 'src' / name)
    (DEST / 'MEME-NAMES.md').write_text(
        '# Lustige KI-Namen / Funny AI names\n\nHost-Option im Launcher (Haken „Lustige KI-Namen“). Der Server vergibt die Namen, '
        'alle Spieler sehen dieselben. Aus = normale Spielnamen.\nHost launcher option; the server assigns the names for everyone.\n',
        encoding='utf-8')
    print(json.dumps(refresh_manifest_and_zip(), indent=2))


if __name__ == '__main__':
    _wire()
    if sys.argv[1:] == ['verify']: print(json.dumps(ver.verify(), ensure_ascii=False, indent=2)[:1500])
    else: main()
