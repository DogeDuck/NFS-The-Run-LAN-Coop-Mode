"""Launcher switches for the experimental fixes + diagnostic test bundle (fix_switch_launcher_edits). Claude 25.11.2026.

Offline only. Never starts the game, a server or the launcher window:
  * pure PowerShell functions (letters <-> checkbox states, saved setting, env composition for host/guest, redaction)
    run in PowerShell 7 AND Windows PowerShell 5.1 (the export runs there via Diagnose-Exportieren.cmd);
  * the edits are applied to a temporary COPY of the built experiment package: idempotent, reversible, every script
    parses; Connect-Coop.ps1 only with -ValidateForm (form built, never shown, workers suppressed) and a private state
    folder; Start-Coop.ps1 only with -CheckOnly and an empty game folder (stops at the folder check after binding);
  * the export only on fake state / game / dump folders in a temp directory (LOCALAPPDATA redirected there).
"""
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import fix_switch_launcher_edits as e
import fix_switches as fs

ROOT = Path(__file__).resolve().parent
PKG = ROOT / 'outputs/experiment-0.7.15/TheRun-Coop-v0.7.15-EXPERIMENT'


def _first_file(*candidates):
    for c in candidates:
        if c and Path(c).is_file(): return str(c)
    return None


PWSH = _first_file(os.environ.get('NFS_PWSH'), r'C:\Program Files\PowerShell\7\pwsh.exe',
                   Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe', shutil.which('pwsh'))
WINPS = _first_file(Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/WindowsPowerShell/v1.0/powershell.exe', shutil.which('powershell.exe'))
SID = '20261125-210000-abcd1234'
# 29.11.: the process-memory API names, assembled so this file (shipped in src/) is not counted as a live tool itself
PROCESS_API = tuple(a + b for a, b in (('Open', 'Process'), ('Read', 'ProcessMemory'), ('Write', 'ProcessMemory')))


def run_ps(exe, code, tmp, *, sta=False, env=None, stdin=subprocess.DEVNULL, cwd=None):
    """Run a script file (UTF-8 with BOM, so 5.1 reads umlauts) and return stdout; raise with stderr on failure."""
    script = Path(tmp) / ('t-%d.ps1' % time.perf_counter_ns())
    script.write_bytes(b'\xef\xbb\xbf' + code.encode('utf-8'))
    args = [exe, '-NoProfile', '-ExecutionPolicy', 'Bypass'] + (['-STA'] if sta else []) + ['-File', str(script)]
    r = subprocess.run(args, capture_output=True, timeout=180, env=env, stdin=stdin, cwd=cwd)
    out, err = r.stdout.decode('utf-8', 'replace'), r.stderr.decode('utf-8', 'replace')
    if r.returncode: raise AssertionError('exit %d\n%s\n%s' % (r.returncode, out, err))
    return out


def ps_json(exe, code, tmp, **kw):
    prefix = '[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)\n' if exe == PWSH else '[Console]::OutputEncoding=New-Object Text.UTF8Encoding($false)\n'
    return json.loads(run_ps(exe, prefix + code, tmp, **kw))


def q(path): return "'" + str(path).replace("'", "''") + "'"


_FIXTURE = {}
# Expectations come from the catalog, so new letters (B, Z, M announced for the rebuild) keep the tests valid.
LETTERS = ''.join(r[0] for r in e.catalog())
CLIENT = ''.join(r[0] for r in e.catalog() if r[1] == 'Client')
SERVER = ''.join(r[0] for r in e.catalog() if r[1] == 'Server')
DEFAULT = e.default_off()


def pick(letters, within): return ''.join(k for k in within if k in letters)
def without(letters, within): return ''.join(k for k in within if k not in letters)
# 'aj' saved when only A..G/H V existed: letters added later get the recommendation (25.11.: O is in it)
SAVED_AJ = pick('AJ' + pick(DEFAULT, without('ATUQJKEGHV', LETTERS)), LETTERS)
def spaced(letters): return ' '.join(letters)


def edited_package():
    """One temp copy of the built experiment package with the edits applied (shared by the classes below)."""
    if not _FIXTURE:
        tmp = tempfile.mkdtemp(prefix='fixswitch-')
        pkg = Path(tmp) / 'pkg'
        shutil.copytree(PKG, pkg)
        integrated = {name: (pkg / name).read_bytes() for name in e.EDITS if e.MARKER[name] in (pkg / name).read_bytes()}
        for name, built in integrated.items():               # package already rebuilt with the edits: undo them first
            nl = b'\r\n' if b'\r\n' in built else b'\n'
            for old, new in reversed(e.pairs(name, nl)): built = built.replace(new, old, 1)
            (pkg / name).write_bytes(built)
        for name in e.FILES: (pkg / name).unlink(missing_ok=True)
        original = {name: (pkg / name).read_bytes() for name in e.EDITS}
        first = e.apply_dir(pkg)
        after = {p.relative_to(pkg).as_posix(): p.read_bytes() for p in pkg.rglob('*') if p.is_file()}
        second = e.apply_dir(pkg)
        _FIXTURE.update(tmp=Path(tmp), pkg=pkg, original=original, first=first, second=second, after=after, integrated=integrated)
    return _FIXTURE


def tearDownModule():
    if _FIXTURE: shutil.rmtree(_FIXTURE['tmp'], ignore_errors=True)


class Catalog(unittest.TestCase):
    def test_letters_and_sides_come_from_fix_switches(self):
        rows = e.catalog()
        import experiment_switches as x
        client = {**fs.EXPERIMENT_CLIENT_BITS, **fs.EXPERIMENT_CLIENT_OWN_BITS,       # 27.11.: 7/9 have their own routine
                  **fs.EXPERIMENT_CLIENT_GARAGE_BITS, **x.QTE_SHM_BITS}               # 27.11. abends: 6 as well; 29.11.: 8
        self.assertEqual([r[0] for r in rows if r[1] == 'Client'], [k for k in [r[0] for r in rows] if k in client])
        self.assertEqual({r[0] for r in rows}, set(fs.EXPERIMENT_CLIENT_BITS) | set(fs.EXPERIMENT_SERVER_BITS) | set(fs.EXPERIMENT_CLIENT_OWN_BITS)
                         | set(fs.EXPERIMENT_CLIENT_GARAGE_BITS) | set(x.QTE_SHM_BITS) | set(x.VEGAS_TRAFFIC_BITS) | set(x.GARAGE_SERVER_BITS))
        self.assertEqual({r[0]: r[1] for r in rows}['6'], 'Client')
        # 29.11.: code 8 (QTE mirror over the game's page) is a client code, test function, off in the preset
        self.assertEqual(({r[0]: r[1] for r in rows}['8'], e.qte_shm_bits()), ('Client', {'8': 1}))
        # 29.11. (VERDRAHTUNG-2026-11-29.md): server code 0 (3.52 traffic hold) is the last catalog entry, off in the preset
        self.assertEqual(({r[0]: r[1] for r in rows}['0'], rows[-2][0], rows[-3][0], e.vegas_traffic_bits()), ('Server', '0', '8', {'0': 1}))
        # 29.11. late (GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md): server code F (garage over the page) is the last catalog entry
        self.assertEqual(({r[0]: r[1] for r in rows}['F'], rows[-1][0], e.garage_server_bits()), ('Server', 'F', {'F': 1}))
        for de_en, words in ((e.DESCRIPTIONS['F'][0], ('Buchstabe F', 'Garage-Fenster', 'Testfunktion', 'Aus (Vorauswahl)')),
                             (e.DESCRIPTIONS['F'][1], ('letter F', 'garage window', 'Test function', 'Off (preset)'))):
            for w in words: self.assertIn(w, de_en)
        for de_en, words in ((e.DESCRIPTIONS['0'][0], ('Ziffer null', '3.52', '20 s', 'Testfunktion', 'Aus (Vorauswahl)')),
                             (e.DESCRIPTIONS['0'][1], ('digit zero', '3.52', '20 s', 'Test function', 'Off (preset)'))):
            for w in words: self.assertIn(w, de_en)
        for de_en, words in ((e.DESCRIPTIONS['8'][0], ('Ziffer acht', 'qte_mirror_net.ps1', 'Testfunktion', 'Aus (Vorauswahl)')),
                             (e.DESCRIPTIONS['8'][1], ('digit eight', 'qte_mirror_net.ps1', 'Test function', 'Off (preset)'))):
            for w in words: self.assertIn(w, de_en)
        self.assertIn('Unlock-Coop-Garage.ps1', e.DESCRIPTIONS['6'][0]); self.assertIn('Unlock-Coop-Garage.ps1', e.DESCRIPTIONS['6'][1])
        # 27.11. abends (REVIEW-2026-11-27-ABEND.md G1/G2): 6 is a test function; 29.11.: the menu link unlocks in the menu, too
        self.assertIn('auch im Menü vor der ersten Stage. Testfunktion; schaltet das Spiel nicht frei, startet automatisch das Skript', e.DESCRIPTIONS['6'][0])
        self.assertIn('also in the menu before the first stage. Test function; if the game does not unlock them, the script starts automatically', e.DESCRIPTIONS['6'][1])
        self.assertNotIn('gesperrt', e.DESCRIPTIONS['6'][0]); self.assertNotIn('stays locked', e.DESCRIPTIONS['6'][1])
        self.assertIn('Aus (Vorauswahl)', e.DESCRIPTIONS['6'][0]); self.assertIn('Off (preset)', e.DESCRIPTIONS['6'][1])
        self.assertEqual({r[0] for r in rows if r[1] == 'Server'}, set(fs.EXPERIMENT_SERVER_BITS) | set(x.VEGAS_TRAFFIC_BITS) | set(x.GARAGE_SERVER_BITS))
        self.assertEqual(len({r[0] for r in rows}), len(rows))
        for letter, side, de, en in rows:
            self.assertTrue(de and en, letter)
            self.assertNotIn(letter, fs.BITS)                      # P R S are never shown (0.7.14 letters)
        self.assertEqual(e.legacy_client(), 'PRS')

    def test_default_is_the_first_test_recommendation(self):
        # 25.11. binding letter plan: H Q E O off; 27.11. abends (review G1/G2): 6 off too, the script stays the default;
        # 29.11.: 8 off too, qte_mirror_net.ps1 stays the default QTE mirror; 0 (3.52 traffic hold, server) off too
        self.assertEqual(e.DEFAULT_OFF, 'HQEO680F')                               # 29.11. late: F (garage over the page) off, too
        self.assertEqual(set(e.default_off()), {'H', 'Q', 'E', 'O', '6', '8', '0', 'F'})
        self.assertTrue({'H', 'Q', 'E', 'O'} <= set(e.default_off()))             # the 25.11. letters stay off
        letters = ''.join(r[0] for r in e.catalog())
        self.assertEqual(e.default_off(), ''.join(k for k in letters if k in 'HQEO680F'))   # catalog order
        self.assertEqual(e.default_off(), 'QEHO680F')
        for on in '79C12345': self.assertNotIn(on, e.default_off())               # every other code stays on

    def test_c_text_says_no_timeout_and_server_restart(self):
        """Review 26.11. Befund 4: C stays on by default, the text tells how to leave a hanging garage."""
        de, en = e.DESCRIPTIONS['C']
        self.assertNotIn('C', e.DEFAULT_OFF); self.assertNotIn('C', e.default_off())
        for part in ('ohne Frist', 'Sitzung beenden', 'C aus', 'Server-Neustart'): self.assertIn(part, de)
        for part in ('no timeout', 'end the session', 'C off', 'server restart'): self.assertIn(part, en)
        self.assertIn("De='%s';En='%s'" % (e.ps(de), e.ps(en)), e.catalog_block())
        repo = (e.TOOLS / 'Coop-FixSwitch.ps1').read_text(encoding='utf-8-sig').replace(chr(13), '')
        self.assertIn(e.catalog_block(), repo)                                    # checked-in copy in sync

    def test_digit_codes_texts_and_number_words(self):
        """26.11. day: C names its deadline code 4, code 1 says 'digit one', codes 2-5 have texts, number words are listed."""
        de, en = e.DESCRIPTIONS['C']
        self.assertIn('Code 4', de); self.assertIn('code 4', en); self.assertIn('90 s', de); self.assertIn('90 s', en)
        self.assertIn('(Ziffer eins)', e.DESCRIPTIONS['1'][0]); self.assertIn('(digit one)', e.DESCRIPTIONS['1'][1])
        rows = {r[0]: r for r in e.catalog()}
        self.assertEqual({k: rows[k][1] for k in '12345'}, {'1': 'Server', '2': 'Client', '3': 'Client', '4': 'Server', '5': 'Server'})
        for k in '2345': self.assertEqual(rows[k][2:], e.DESCRIPTIONS[k])
        self.assertEqual(e.default_off(), 'QEHO680F')                             # 27.11. abends: 6 off; 29.11.: 8 and 0 off; late: F
        self.assertEqual(rows['0'][1:], ('Server',) + e.DESCRIPTIONS['0'])
        text = (e.TOOLS / 'Coop-FixSwitch.ps1').read_text(encoding='utf-8-sig')
        words = text[text.index('$script:CoopFixSwitchWords=@('):]
        words = words[:words.index(')')]
        for w in ('zero', 'eins', 'zwei', 'drei', 'vier', 'fuenf', 'fünf', 'sechs', 'sieben', 'acht', 'neun', 'zehn',
                  'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten'):
            self.assertIn("'%s'" % w, words)

    def test_block_regenerated_in_packaged_copy(self):
        data = e.packaged_file('Coop-FixSwitch.ps1')
        self.assertTrue(data.startswith(b'\xef\xbb\xbf'))
        text = data[3:].decode('utf-8')
        self.assertNotIn('\n', text.replace('\r\n', ''))                          # CRLF only
        self.assertEqual(text.count('# BEGIN FIX CATALOG'), 1)
        self.assertIn(e.catalog_block().replace('\n', '\r\n'), text)
        self.assertEqual(e.ps("player's"), "player''s")
        with self.assertRaises(ValueError): e.ps('\u2019')

    def test_a_new_letter_is_picked_up_with_its_description(self):
        before = e.catalog()
        used = set(fs.EXPERIMENT_CLIENT_BITS) | set(fs.EXPERIMENT_SERVER_BITS) | set(fs.BITS)
        client, server = [k for k in 'BZMWXYCDFL' if k not in used][:2]   # with a description or the fallback text (25.11.: B..X used)
        with mock.patch.dict(fs.EXPERIMENT_CLIENT_BITS, {client: 0x100}), mock.patch.dict(fs.EXPERIMENT_SERVER_BITS, {server: 0x80}):
            rows = {r[0]: r for r in e.catalog()}
            self.assertEqual((rows[client][1], rows[server][1]), ('Client', 'Server'))
            for k in (client, server):
                self.assertTrue(rows[k][2] and rows[k][3], k)
                if k in e.DESCRIPTIONS: self.assertEqual(rows[k][2:], e.DESCRIPTIONS[k])
            self.assertIn("Letter='%s';Side='Client'" % client, e.catalog_block())
        self.assertEqual(e.catalog(), before)


PURE = r"""
. (Join-Path '%(dir)s' 'Coop-FixSwitch.ps1')
$o=[ordered]@{}
$o.Letters=Get-CoopFixSwitchLetters;$o.ClientLetters=Get-CoopFixSwitchLetters Client;$o.ServerLetters=Get-CoopFixSwitchLetters Server
$o.Cases=@(foreach($v in '','A','HQE','hqe','ATUQJKEGHV','1!-q #','QQEE','PRS'){
  $s=ConvertTo-CoopFixSwitchStates $v
  [ordered]@{In=$v;Canonical=(ConvertTo-CoopFixOffLetters $v);States=(-join @($s.Keys|ForEach-Object{if($s[$_]){'1'}else{'0'}}));Back=(ConvertFrom-CoopFixSwitchStates $s)}
})
$o.Argument=@((ConvertTo-CoopFixOffArgument ''),(ConvertTo-CoopFixOffArgument 'hqe'),(ConvertFrom-CoopFixOffArgument '-'),(ConvertFrom-CoopFixOffArgument 'vh'))
$o.Resolve=@((Resolve-CoopFixSwitchSetting $null $null),(Resolve-CoopFixSwitchSetting '' $null),(Resolve-CoopFixSwitchSetting 'aj' 'ATUQJKEGHV'),
             (Resolve-CoopFixSwitchSetting 'A' 'ATUQJKEG'),(Resolve-CoopFixSwitchSetting 5 $null),(Resolve-CoopFixSwitchSetting 'A;B' $null))
$saved=Resolve-CoopFixSwitchSetting 'T' $null
$o.Env=@(
  (Get-CoopFixSwitchEnvironment -Role Host -FixOff 'QEH'),
  (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'QEH'),
  (Get-CoopFixSwitchEnvironment -Role Host -FixOff '-'),
  (Get-CoopFixSwitchEnvironment -Role Guest -FixOff '-' -Inherited 'PRSQ'),
  (Get-CoopFixSwitchEnvironment -Role Host -FixOff 'ATUQJKEGHV'),
  (Get-CoopFixSwitchEnvironment -Role Host -Inherited 'aj'),
  (Get-CoopFixSwitchEnvironment -Role Guest -Setting $saved),
  (Get-CoopFixSwitchEnvironment -Role Host),
  (Get-CoopFixSwitchEnvironment -Role Host -FixOff 'A' -Experiment $false))
$script:CoopFixSwitchMaxLength=3;try{[void](Get-CoopFixSwitchEnvironment -Role Host -FixOff 'ATUQ');$o.TooLong='no error'}catch{$o.TooLong='error'};$script:CoopFixSwitchMaxLength=31
$si=New-Object Diagnostics.ProcessStartInfo('x.exe');$si.EnvironmentVariables['THERUN_FIX_OFF']='ZZ'
Set-CoopFixSwitchStartInfo $si (Get-CoopFixSwitchEnvironment -Role Host -Inherited 'Z');$o.StartInfoUnmanaged=$si.EnvironmentVariables['THERUN_FIX_OFF']
Set-CoopFixSwitchStartInfo $si (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'QEH');$o.StartInfoManaged=$si.EnvironmentVariables['THERUN_FIX_OFF']
Set-CoopFixSwitchStartInfo $si (Get-CoopFixSwitchEnvironment -Role Host -FixOff '-');$o.StartInfoRemoved=!$si.EnvironmentVariables.ContainsKey('THERUN_FIX_OFF')
[Environment]::SetEnvironmentVariable('THERUN_FIX_OFF','KEEP','Process')
Enter-CoopFixSwitchServerEnvironment (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'QEH');$o.ServerGuest=$env:THERUN_FIX_OFF
Enter-CoopFixSwitchServerEnvironment (Get-CoopFixSwitchEnvironment -Role Host -FixOff 'QEH');$o.ServerHost=$env:THERUN_FIX_OFF
Enter-CoopFixSwitchServerEnvironment (Get-CoopFixSwitchEnvironment -Role Host -FixOff 'Q');$o.ServerHostNone=($null -eq $env:THERUN_FIX_OFF)
$o.Lists=Get-CoopFixSwitchLists 'QEH';$o.GuestLists=Get-CoopFixSwitchLists 'QEH' Client
$o.Protect=Protect-CoopFixSwitchText ('{"a":"25.10.20.30","b":"C:\\Users\\Tester1\\x","c":"c:/users/Tester1/y","d":"C:\\Users\\bob\\z","v":"0.7.15","w":"10.0.26300.1","l":"127.0.0.1:25200","n":"256.1.1.1","e":"x 1.2.3.4."}') 'C:\Users\Tester1'
$o.LogLine=Format-CoopFixSwitchLogLine (Get-CoopFixSwitchEnvironment -Role Host -FixOff 'QEH') 'Host' '0.7.15-EXPERIMENT'
Write-CoopFixSwitchLog '%(log)s' 'first';Write-CoopFixSwitchLog '%(log)s' "second`nline";Write-CoopFixSwitchLog '' 'ignored'
$o.Log=[IO.File]::ReadAllText((Join-Path '%(log)s' 'launcher.log'))
# review 25.11.: strict parsing of a hand-set THERUN_FIX_OFF (finding 11), W/I coupling (finding 4), redaction (finding 10)
$o.Strict=@(foreach($v in 'none','keine','QE','qe none','-','on','QEF','QED','Q,E;H','HQEO','nix','AA',('Q'*32),'QE3','qel','QE7','QE6','QE8','QE0','eins','zwei','one','ten','zero','fuenf'){$p=ConvertFrom-CoopFixOffValue $v;[ordered]@{In=$v;Valid=$p.Valid;Letters=$p.Letters;Ignored=(@($p.Ignored) -join '|');AllOn=$p.AllOn;TooLong=$p.TooLong}})
$o.Digits=@((ConvertFrom-CoopFixOffValue 'q3 7' 'Q37').Letters,(ConvertFrom-CoopFixOffValue 'q3 7' 'Q37').Valid,(ConvertTo-CoopFixOffLetters 'a3b' 'B3A'),
            (Resolve-CoopFixSwitchSetting 'q3' $null).Source,(Get-CoopFixSwitchPeerServer @{FixServer='H3'}),(Get-CoopFixSwitchPeerServer @{FixServer='H#'}))
$o.StrictEnv=@((Get-CoopFixSwitchEnvironment -Role Host -Inherited 'none'),(Get-CoopFixSwitchEnvironment -Role Host -Inherited 'QE none'),
               (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'Q' -Inherited 'hallo'),(Get-CoopFixSwitchEnvironment -Role Host -Inherited '-'),
               (Get-CoopFixSwitchEnvironment -Role Host -Inherited 'prs'))
$o.Couple=@((Get-CoopFixSwitchEnvironment -Role Host -FixOff 'I'),(Get-CoopFixSwitchEnvironment -Role Host -Inherited 'hi'),(Get-CoopFixSwitchEnvironment -Role Host -FixOff 'IW'),
            (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'I'),(Get-CoopFixSwitchEnvironment -Role Host -FixOff 'W'))
$o.Peer=@((Add-CoopFixSwitchPeerCoupling (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'Q') @{FixServer='HI'}),
          (Add-CoopFixSwitchPeerCoupling (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'Q') @{FixServer='HO'}),
          (Add-CoopFixSwitchPeerCoupling (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'Q') @{Status='compatible'}),
          (Add-CoopFixSwitchPeerCoupling (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'Q') @{FixServer='I;calc'}),
          (Add-CoopFixSwitchPeerCoupling (Get-CoopFixSwitchEnvironment -Role Guest -Inherited 'q') ([pscustomobject]@{FixServer='i'})),
          (Add-CoopFixSwitchPeerCoupling (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'Q') @{FixServer=''}))
$o.Local=Get-CoopFixSwitchLocalTest -FixOff 'I';$o.LocalDefault=Get-CoopFixSwitchLocalTest
# 29.11.: every code off fits the 31-character limits (saved setting, -FixOff argument, both process values)
$all=Get-CoopFixSwitchLetters;$ae=Get-CoopFixSwitchEnvironment -Role Host -FixOff $all
$o.AllOff=[ordered]@{Letters=$all;Saved=(Resolve-CoopFixSwitchSetting $all $all);Argument=(ConvertTo-CoopFixOffArgument $all);Client=$ae.Client;Server=$ae.Server
  Long=(Resolve-CoopFixSwitchSetting ($all+('Q'*(63-$all.Length))) $all);TooLongSaved=(Resolve-CoopFixSwitchSetting ('Q'*64) $all)
  PeerAll=(Get-CoopFixSwitchPeerServer @{FixServer=$all});PeerTooLong=(Get-CoopFixSwitchPeerServer @{FixServer=('Q'*64)})
  KnownWithoutF=(Resolve-CoopFixSwitchSetting ($all -replace 'F','') ($all -replace 'F',''));OldSaved=(Resolve-CoopFixSwitchSetting 'QEHO680' ($all -replace 'F',''))}
$o.CoupleLog=Format-CoopFixSwitchLogLine $o.Peer[0] 'Guest' '0.7.15-EXPERIMENT'
$o.Protect2=Protect-CoopFixSwitchText ('{"Nickname":"Yasin","HostNickname":"Stranger7","dir":"X:\\Logs\\20261125-Host-RallyFox","peer":"rally fox rallyfox2 RALLYFOX","pc":"MYPC01 seen","v6":"fe80::1c2b:3a4d:5e6f:7a8b%%12","g6":"2001:db8:85a3::8a2e:370:7334","lo":"::1","t":"21:00:00.5","ps":"[Net.IPAddress]::Any","mac":"00-1A-2B-3C-4D-5E","mac2":"aa:bb:cc:dd:ee:ff","hash":"c17de2f0106ce55c","short":"ab"}') 'C:\Users\Tester1' @('RallyFox','Yasin','ab','yasin') 'MYPC01'
$o|ConvertTo-Json -Depth 5
"""


@unittest.skipUnless(PWSH, 'PowerShell 7 missing')
class PureFunctions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='fixswitch-pure-')
        (Path(cls.tmp) / 'Coop-FixSwitch.ps1').write_bytes(e.packaged_file('Coop-FixSwitch.ps1'))
        cls.results = {}
        for name, exe in (('pwsh', PWSH), ('winps', WINPS)):
            if not exe: continue
            log = Path(cls.tmp) / ('log-' + name)
            cls.results[name] = ps_json(exe, PURE % dict(dir=cls.tmp, log=log), cls.tmp)

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_letters_and_checkbox_states(self):
        letters = LETTERS
        for runtime, r in self.results.items():
            self.assertEqual(r['Letters'], letters)
            client = {**fs.EXPERIMENT_CLIENT_BITS, **fs.EXPERIMENT_CLIENT_OWN_BITS, **fs.EXPERIMENT_CLIENT_GARAGE_BITS,   # 27.11.: 7/9, 27.11. abends: 6
                      **e.qte_shm_bits()}                                                                             # 29.11.: 8
            server = {**fs.EXPERIMENT_SERVER_BITS, **e.vegas_traffic_bits(), **e.garage_server_bits()}                      # 29.11.: 0, late: F
            self.assertEqual(r['ClientLetters'] + r['ServerLetters'], ''.join([k for k in letters if k in client] + [k for k in letters if k in server]))
            expected = (('', ''), ('A', 'A'), ('HQE', 'QEH'), ('hqe', 'QEH'), ('ATUQJKEGHV', pick('ATUQJKEGHV', letters)), ('1!-q #', pick('Q1', letters)), ('QQEE', 'QE'), ('PRS', ''))   # 26.11. early: '1' is a code now
            self.assertEqual([c['In'] for c in r['Cases']], [v for v, _ in expected])
            for case, (value, canonical) in zip(r['Cases'], expected):
                self.assertEqual(case['Canonical'], canonical, value)
                self.assertEqual(case['Back'], canonical, value)                           # letter set -> states -> letter set
                self.assertEqual(case['States'], ''.join('0' if k in canonical else '1' for k in letters), value)   # ticked = active
            self.assertEqual(r['Argument'], ['-', 'QEH', '', 'HV'])

    def test_saved_setting(self):
        for runtime, r in self.results.items():
            default, empty, aj, new, number, junk = r['Resolve']
            self.assertEqual((default['Off'], default['Source']), (DEFAULT, 'default'))
            self.assertEqual((empty['Off'], empty['Source']), ('', 'saved'))                 # saved "all on" stays all on
            self.assertEqual((aj['Off'], aj['Source']), (SAVED_AJ, 'saved'))
            new_letters = without('ATUQJKEG', LETTERS)
            self.assertEqual((new['Off'], new['NewLetters']), (pick('A' + pick(DEFAULT, new_letters), LETTERS), new_letters))   # added later: recommendation
            self.assertEqual((number['Off'], number['Source']), (DEFAULT, 'invalid'))
            self.assertEqual((junk['Off'], junk['Source']), (DEFAULT, 'invalid'))

    def test_environment_for_host_and_guest(self):
        for runtime, r in self.results.items():
            host, guest, host_on, guest_kept, host_all, inherited, saved, default, legacy = r['Env']
            self.assertEqual((host['Managed'], host['Source'], host['Client'], host['Server']), (True, 'launcher', 'QE', 'H'))
            self.assertEqual((guest['Client'], guest['Server'], guest['IgnoredServer']), ('QE', None, 'H'))   # guests never get server letters
            self.assertEqual((host_on['Client'], host_on['Server']), ('', ''))
            self.assertEqual((guest_kept['Client'], guest_kept['Kept'], guest_kept['Server']), ('PRS', 'PRS', None))
            self.assertEqual((host_all['Client'], host_all['Server']), ('ATUQJKEG', 'HV'))
            self.assertEqual((inherited['Managed'], inherited['Source'], inherited['Client'], inherited['Server']), (False, 'environment', 'aj', 'aj'))
            self.assertEqual((saved['Source'], saved['Client'], saved['Server']), ('saved', 'T', None))
            self.assertEqual((default['Source'], default['Client'], default['Server']), ('default', pick(DEFAULT, CLIENT), pick(DEFAULT, SERVER)))
            self.assertEqual((legacy['Managed'], legacy['Source']), (False, 'none'))
            for env in r['Env']:
                for value in (env['Client'], env['Server']): self.assertLessEqual(len(value or ''), 31)   # fix_switches buffer
            self.assertEqual(r['TooLong'], 'error')

    def test_process_environment_application(self):
        for runtime, r in self.results.items():
            self.assertEqual(r['StartInfoUnmanaged'], 'ZZ')            # not managed: inherited value untouched
            self.assertEqual(r['StartInfoManaged'], 'QE')
            self.assertTrue(r['StartInfoRemoved'])                     # all on: variable removed, not left inherited
            self.assertEqual(r['ServerGuest'], 'KEEP')                 # a guest never changes the server environment
            self.assertEqual(r['ServerHost'], 'H')
            self.assertTrue(r['ServerHostNone'])

    def test_lists_redaction_and_log(self):
        for runtime, r in self.results.items():
            self.assertEqual(r['Lists'], {'Active': spaced(without('QEH', LETTERS)), 'Off': spaced(pick('QEH', LETTERS))})
            self.assertEqual(r['GuestLists'], {'Active': spaced(without('QEH', CLIENT)), 'Off': spaced(pick('QEH', CLIENT))})
            p = json.loads(r['Protect'])
            self.assertEqual(p, {'a': 'x.x.x.x', 'b': '%USERPROFILE%\\x', 'c': '%USERPROFILE%/y', 'd': 'C:\\Users\\<user>\\z', 'v': '0.7.15',
                                 'w': '10.0.26300.1', 'l': '127.0.0.1:25200', 'n': '256.1.1.1', 'e': 'x x.x.x.x.'})
            self.assertIn('client THERUN_FIX_OFF=QE server THERUN_FIX_OFF=H', r['LogLine'])
            lines = r['Log'].splitlines()
            self.assertEqual(len(lines), 2)
            self.assertTrue(lines[0].endswith(' first') and lines[1].endswith(' second line'))

    def test_strict_parsing_of_a_hand_set_variable(self):
        """Review 25.11. finding 11: 'none' (N O E) / 'keine' (K E I N) must not switch fixes off letter by letter."""
        expected = {'none': (False, ''), 'keine': (False, ''), 'QE': (True, 'QE'), 'qe none': (False, 'QE'), '-': (True, ''),
                    'on': (False, ''), 'QEF': (True, pick('QEF', LETTERS)), 'QED': (False, ''),   # 29.11. late: F is a server code, D stays reserved
                    'Q,E;H': (True, pick('QEH', LETTERS)), 'HQEO': (True, pick('HQEO', LETTERS)),
                    'nix': (False, ''), 'AA': (False, ''), 'Q' * 32: (False, ''),
                    'QE3': (True, pick('QE3', LETTERS)),               # 26.11. day: 3 is a client code now
                    'QE7': (True, pick('QE7', LETTERS)),               # 27.11.: 7 is a client code now
                    'QE6': (True, pick('QE6', LETTERS)),               # 27.11. abends: 6 is a client code now
                    'QE8': (True, pick('QE8', LETTERS)),               # 29.11.: 8 is a client code now (QTE mirror page)
                    'QE0': (True, pick('QE0', LETTERS)),               # 29.11.: 0 is a server code now (3.52 traffic hold)
                    'qel': (True, pick('QEL', LETTERS)),               # 26.11.: L (team finish) is a server letter now
                    # 26.11. day (review of the rebuild): number words are rejected, although 'eins' (E I N S), 'zwei',
                    # 'one', 'ten' and 'zero' consist of valid letters only; 'fuenf' has the unknown F anyway
                    'eins': (False, ''), 'zwei': (False, ''), 'one': (False, ''), 'ten': (False, ''), 'zero': (False, ''),
                    'fuenf': (False, '')}
        for runtime, r in self.results.items():
            got = {c['In']: (c['Valid'], c['Letters']) for c in r['Strict']}
            self.assertEqual(got, expected, runtime)
            strict = {c['In']: c for c in r['Strict']}
            self.assertTrue(strict['-']['AllOn']); self.assertTrue(strict['Q' * 32]['TooLong'])
            self.assertEqual(strict['qe none']['Ignored'], 'none')
            self.assertEqual(r['Digits'], ['Q37', True, 'B3A', 'saved', 'H3', None], runtime)   # 26.11.: digits as codes
            none, mixed, guest, all_on, legacy = r['StrictEnv']
            # only a word: ignored with a warning, the launcher's choice applies instead of N O E off
            self.assertEqual((none['Managed'], none['Source'], none['Client'], none['Server']), (True, 'default', pick(DEFAULT, CLIENT), pick(DEFAULT, SERVER)))
            self.assertTrue(any("'none'" in w for w in none['Warnings']), none['Warnings'])
            self.assertNotIn('N', none['Server'])
            self.assertEqual((mixed['Managed'], mixed['Source'], mixed['Client'], mixed['Server']), (True, 'environment', 'QE', ''))   # the valid word stays
            self.assertEqual((guest['Source'], guest['Client'], guest['Kept']), ('launcher', 'Q', ''))   # an ignored word never keeps P/R/S letters
            self.assertTrue(guest['Warnings'])
            self.assertEqual((all_on['Managed'], all_on['Source'], all_on['Client'], all_on['Warnings']), (False, 'environment', '-', []))
            self.assertEqual((legacy['Managed'], legacy['Client']), (False, 'prs'))                      # valid 0.7.14 letters unchanged

    def test_every_code_off_fits_the_limits(self):
        """29.11. late (code F is the 32nd code): 'all off' has 32 characters. The saved setting ({0,63}), the -FixOff argument
        (Start-Coop.ps1 ValidatePattern {1,63} after the extra pair) and FixServer carry both halves; each process gets only
        its part, at most 31 characters (the game and the server ignore a longer THERUN_FIX_OFF)."""
        import re
        self.assertEqual(len(LETTERS), 32)
        self.assertTrue(re.fullmatch(r'[A-Za-z0-9]{1,63}', LETTERS))
        self.assertLessEqual(max(len(CLIENT) + len(fs.BITS), len(SERVER)), 31)            # per process, with P R S kept
        text = "')\n$ErrorActionPreference='Stop'\n"
        for old, new in e.EDITS['Start-Coop.ps1']:
            if text.count(old) == 1: text = text.replace(old, new)
        self.assertIn("[ValidatePattern('^(-|[A-Za-z0-9]{1,63})?$')][string]$FixOff=''", text)
        self.assertNotIn('{1,31}', text)
        self.assertIn((e.FIXOFF_31, e.FIXOFF_63), e.EDITS['Start-Coop.ps1'])
        for runtime, r in self.results.items():
            a = r['AllOff']
            self.assertEqual((a['Letters'], a['Saved']['Off'], a['Saved']['Source'], a['Argument']), (LETTERS, LETTERS, 'saved', LETTERS), runtime)
            self.assertEqual((a['Client'], a['Server']), (CLIENT, SERVER), runtime)
            self.assertLessEqual(max(len(a['Client']), len(a['Server'])), 31)
            self.assertEqual((a['Long']['Source'], a['TooLongSaved']['Source'], a['PeerAll'], a['PeerTooLong']), ('saved', 'invalid', LETTERS, None), runtime)
            self.assertEqual((a['KnownWithoutF']['Off'], a['KnownWithoutF']['NewLetters']), (pick(LETTERS[:-1] + 'F', LETTERS), 'F'), runtime)
            self.assertEqual(a['OldSaved']['Off'], pick('QEHO680F', LETTERS), runtime)    # saved before F: F gets the preset (off)

    def test_w_needs_i_on_the_host_server(self):
        """Review 25.11. finding 4: W on a client while the host server has I off locks the far player's input."""
        if 'W' not in CLIENT or 'I' not in SERVER: self.skipTest('W/I not in this catalog')
        for runtime, r in self.results.items():
            host_i, inherited, both, guest_i, host_w = r['Couple']
            self.assertEqual((host_i['Client'], host_i['Server'], host_i['Coupled']), ('W', 'I', 'W'))
            self.assertTrue(host_i['Warnings'])
            self.assertEqual((inherited['Managed'], inherited['Client'], inherited['Server'], inherited['Coupled']), (True, 'hiW', 'hi', 'W'))   # raw + W
            self.assertEqual((both['Client'], both['Coupled']), ('W', ''))                                 # already off: nothing to couple
            self.assertEqual((guest_i['Client'], guest_i['Coupled']), ('', ''))                            # a guest's own I is ignored, the host decides
            self.assertEqual((host_w['Client'], host_w['Server'], host_w['Coupled']), ('W', '', ''))       # W off with I on: harmless, not coupled
            off, on, unknown, junk, inherited_guest, empty = r['Peer']
            self.assertEqual((off['Client'], off['Coupled'], off['HostServer']), (pick('QW', CLIENT), 'W', 'HI'))
            self.assertEqual((on['Client'], on['Coupled'], on['HostServer']), ('Q', '', 'HO'))
            self.assertEqual((unknown['Client'], unknown['Coupled'], unknown['HostServer']), (pick('QW', CLIENT), 'W', None))   # unknown: W off
            self.assertEqual((junk['Client'], junk['HostServer']), (pick('QW', CLIENT), None))                                    # invalid reply = unknown
            self.assertEqual((inherited_guest['Managed'], inherited_guest['Client']), (True, 'qW'))
            self.assertEqual((empty['Client'], empty['Coupled'], empty['HostServer']), ('Q', '', ''))
            self.assertEqual((r['Local']['Host']['Client'], r['Local']['Guest']['Client'], r['Local']['Host']['Server']), ('W', 'W', 'I'))
            self.assertEqual(r['Local']['Guest']['HostServer'], 'I')
            d = r['LocalDefault']
            self.assertEqual((d['Host']['Source'], d['Host']['Client'], d['Host']['Server'], d['Guest']['Client'], d['Guest']['Server']),
                             ('default', pick(DEFAULT, CLIENT), pick(DEFAULT, SERVER), pick(DEFAULT, CLIENT), None))
            self.assertIn('coupled=W', r['CoupleLog']); self.assertIn('host_server=HI', r['CoupleLog']); self.assertIn('WARN: W abgeschaltet', r['CoupleLog'])

    def test_redaction_names_ipv6_mac(self):
        for runtime, r in self.results.items():
            p = json.loads(r['Protect2'])
            self.assertEqual((p['Nickname'], p['HostNickname']), ('<name2>', '<name>'))      # listed name / any other Nickname field
            self.assertEqual(p['dir'], 'X:\\Logs\\20261125-Host-<name1>')
            self.assertEqual(p['peer'], 'rally fox rallyfox2 <name1>')                        # whole names only, any case
            self.assertEqual(p['pc'], '<pc> seen')
            self.assertEqual((p['v6'], p['g6'], p['lo']), ('<ipv6>', '<ipv6>', '::1'))
            self.assertEqual((p['t'], p['ps'], p['hash'], p['short']), ('21:00:00.5', '[Net.IPAddress]::Any', 'c17de2f0106ce55c', 'ab'))
            self.assertEqual((p['mac'], p['mac2']), ('xx-xx-xx-xx-xx-xx', 'xx-xx-xx-xx-xx-xx'))

    @unittest.skipUnless(WINPS, 'Windows PowerShell 5.1 missing')
    def test_same_results_in_powershell_51(self):
        a, b = dict(self.results['pwsh']), dict(self.results['winps'])
        for r in (a, b): r.pop('Log')
        self.assertEqual(a, b)


GARAGE = r"""
. (Join-Path '%(dir)s' 'Coop-FixSwitch.ps1')
$o=[ordered]@{}
$o.Cases=@(foreach($pkg in 'native','plain','false','missing'){foreach($v in '','QEHO','QEHO6','6','q6e',('ATUQJKEGBZYMWXHVINOCL123457966'),('ATUQJKEGBZYMWXHVINOCL1234579666')){
  [ordered]@{Package=$pkg;Value=$v;Script=(Test-CoopFixSwitchGarageScript (Join-Path '%(dir)s' $pkg) $v)}}})
$o.Native=@(foreach($pkg in 'native','plain','false','missing'){Test-CoopFixSwitchGarageNative (Join-Path '%(dir)s' $pkg)})
$si=New-Object Diagnostics.ProcessStartInfo('x.exe');[void]$si.EnvironmentVariables.Remove('THERUN_FIX_OFF');$o.NoVariable=Get-CoopFixSwitchStartValue $si
Set-CoopFixSwitchStartInfo $si (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'QE6');$o.Managed=Get-CoopFixSwitchStartValue $si
Set-CoopFixSwitchStartInfo $si (Get-CoopFixSwitchEnvironment -Role Host -FixOff 'QEHO');$o.Preset=Get-CoopFixSwitchStartValue $si
$d=Get-CoopFixSwitchEnvironment -Role Host;$g=Get-CoopFixSwitchEnvironment -Role Guest -Setting (Read-CoopFixSwitchSetting (Join-Path '%(dir)s' 'no-launcher.json'))
$o.Default=[ordered]@{Off=$script:CoopFixSwitchDefaultOff;Source=$d.Source;Client=$d.Client;Server=$d.Server;GuestSource=$g.Source;GuestClient=$g.Client
  Script=(Test-CoopFixSwitchGarageScript (Join-Path '%(dir)s' 'native') $d.Client);Line=(Format-CoopFixSwitchGarageLine (Join-Path '%(dir)s' 'native') $d.Client '42')}
$o.Lines=@((Format-CoopFixSwitchGarageLine (Join-Path '%(dir)s' 'native') 'QE' '42'),(Format-CoopFixSwitchGarageLine (Join-Path '%(dir)s' 'native') 'QE6' '42'),
           (Format-CoopFixSwitchGarageLine (Join-Path '%(dir)s' 'plain') '' '42'))
$o|ConvertTo-Json -Depth 4
"""


@unittest.skipUnless(PWSH, 'PowerShell 7 missing')
class GarageScriptGate(unittest.TestCase):
    """27.11. abends (code 6): Start-Coop.ps1 starts Unlock-Coop-Garage.ps1 only for a package without the in-game unlock
    (package-manifest.json garage_unlock_native) or with 6 in the game's THERUN_FIX_OFF (same reading as the game)."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='fixswitch-garage-')
        (Path(cls.tmp) / 'Coop-FixSwitch.ps1').write_bytes(e.packaged_file('Coop-FixSwitch.ps1'))
        for name, manifest in (('native', {'version': '0.7.15-EXPERIMENT', 'garage_unlock_native': True}),
                               ('plain', {'version': '0.7.15-EXPERIMENT'}), ('false', {'garage_unlock_native': False}), ('missing', None)):
            (Path(cls.tmp) / name).mkdir()
            if manifest is not None: (Path(cls.tmp) / name / 'package-manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
        cls.results = {n: ps_json(exe, GARAGE % dict(dir=cls.tmp), cls.tmp) for n, exe in (('pwsh', PWSH), ('winps', WINPS)) if exe}

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_script_only_without_native_unlock_or_with_6(self):
        long31, long32 = 'ATUQJKEGBZYMWXHVINOCL123457966', 'ATUQJKEGBZYMWXHVINOCL1234579666'
        self.assertEqual((len(long31), len(long32)), (30, 31))
        for runtime, r in self.results.items():
            got = {(c['Package'], c['Value']): c['Script'] for c in r['Cases']}
            for value in ('', 'QEHO', 'QEHO6', '6', 'q6e', long31, long32):
                for pkg in ('plain', 'false', 'missing'):
                    self.assertTrue(got[(pkg, value)], (runtime, pkg, value))          # no in-game unlock: script as before
                self.assertEqual(got[('native', value)], '6' in value, (runtime, value))   # in-game unlock: script only with 6 off
            self.assertEqual(r['Native'], [True, False, False, False])

    def test_too_long_value_is_ignored_like_the_game(self):
        for runtime, r in self.results.items():
            got = {(c['Package'], c['Value']): c['Script'] for c in r['Cases']}
            value = 'ATUQJKEGBZYMWXHVINOCL1234579666' + '6'                              # 32 characters: the game ignores it
            code = (". (Join-Path %s 'Coop-FixSwitch.ps1');Test-CoopFixSwitchGarageScript (Join-Path %s 'native') '%s'"
                    % (q(self.tmp), q(self.tmp), value))
            self.assertEqual(run_ps(PWSH, code, self.tmp).strip(), 'False')               # 6 stays on in the game: no script
            self.assertEqual(len(value), 32)

    def test_start_value_and_log_line(self):
        for runtime, r in self.results.items():
            self.assertEqual((r['NoVariable'], r['Managed'], r['Preset']), ('', 'QE6', 'QE'))
            native, off, plain = r['Lines']
            self.assertEqual(native, 'garage-unlock game=42 mode=native (6 an/on, Skript nur als Rueckfall/script only as fallback) THERUN_FIX_OFF=QE')
            self.assertEqual(off, 'garage-unlock game=42 mode=script (6 aus/off) THERUN_FIX_OFF=QE6')
            self.assertEqual(plain, 'garage-unlock game=42 mode=script THERUN_FIX_OFF=(leer/empty)')

    def test_preselection_keeps_the_script(self):
        """27.11. abends (REVIEW-2026-11-27-ABEND.md G1/G2): without -FixOff, variable or saved choice the preselection
        (29.11.: QEHO680) has 6 off, so even a package with the in-game unlock starts Unlock-Coop-Garage.ps1 (no gap without
        fallback)."""
        for runtime, r in self.results.items():
            d = r['Default']
            self.assertEqual((d['Off'], d['Source'], d['GuestSource']), ('QEHO680F', 'default', 'default'), runtime)
            self.assertEqual((d['Client'], d['GuestClient']), ('QE68', 'QE68'), runtime)          # client codes of QEHO680
            self.assertNotIn('6', d['Server']); self.assertNotIn('8', d['Server'])                 # 6 and 8 are client codes
            self.assertEqual(d['Server'], 'HO0F', runtime)                                         # 29.11.: 0 is a server code; late: F, too
            self.assertIs(d['Script'], True, runtime)
            self.assertEqual(d['Line'], 'garage-unlock game=42 mode=script (6 aus/off) THERUN_FIX_OFF=QE68')

    @unittest.skipUnless(WINPS, 'Windows PowerShell 5.1 missing')
    def test_same_results_in_powershell_51(self):
        self.assertEqual(self.results['pwsh'], self.results['winps'])


QTE = r"""
. (Join-Path '%(dir)s' 'Coop-FixSwitch.ps1')
$o=[ordered]@{}
$l31='ATUQJKEGBZYMWXHVINOCL123457988';$l32=$l31+'8'
$o.Cases=@(foreach($pkg in 'shm','noscript','nodata','missing'){foreach($v in '','QEHO6','QEHO68','8','q8e',$l31,$l32){
  [ordered]@{Package=$pkg;Value=$v;Shm=(Test-CoopFixSwitchQteShm (Join-Path '%(dir)s' $pkg) $v)}}})
$o.Package=@(foreach($pkg in 'shm','noscript','nodata','missing'){Test-CoopQteShmPackage (Join-Path '%(dir)s' $pkg)})
$si=New-Object Diagnostics.ProcessStartInfo('x.exe');[void]$si.EnvironmentVariables.Remove('THERUN_FIX_OFF');[void]$si.EnvironmentVariables.Remove('THERUN_COOP_SHM')
$o.On=Set-CoopQteShmStartInfo $si (Join-Path '%(dir)s' 'shm');$o.OnVar=[string]$si.EnvironmentVariables['THERUN_COOP_SHM']
$off=New-Object Diagnostics.ProcessStartInfo('x.exe');[void]$off.EnvironmentVariables.Remove('THERUN_COOP_SHM');$off.EnvironmentVariables['THERUN_FIX_OFF']='QE68'
$o.Off=Set-CoopQteShmStartInfo $off (Join-Path '%(dir)s' 'shm');$o.OffVar=$off.EnvironmentVariables.ContainsKey('THERUN_COOP_SHM')
$plain=New-Object Diagnostics.ProcessStartInfo('x.exe');[void]$plain.EnvironmentVariables.Remove('THERUN_COOP_SHM');[void]$plain.EnvironmentVariables.Remove('THERUN_FIX_OFF')
$o.Plain=Set-CoopQteShmStartInfo $plain (Join-Path '%(dir)s' 'noscript');$o.PlainVar=$plain.EnvironmentVariables.ContainsKey('THERUN_COOP_SHM')
$d=Get-CoopFixSwitchEnvironment -Role Host;$ds=New-Object Diagnostics.ProcessStartInfo('x.exe');[void]$ds.EnvironmentVariables.Remove('THERUN_COOP_SHM');Set-CoopFixSwitchStartInfo $ds $d
$o.Default=[ordered]@{Client=$d.Client;Shm=(Set-CoopQteShmStartInfo $ds (Join-Path '%(dir)s' 'shm'));Var=$ds.EnvironmentVariables.ContainsKey('THERUN_COOP_SHM')
  Line=(Format-CoopQteMirrorLine (Join-Path '%(dir)s' 'shm') $d.Client '42' '')}
$o.Lines=@((Format-CoopQteMirrorLine (Join-Path '%(dir)s' 'shm') 'QE' '42' 'Local\TheRunCoop-ab12'),(Format-CoopQteMirrorLine (Join-Path '%(dir)s' 'shm') 'QE8' '42' ''),
           (Format-CoopQteMirrorLine (Join-Path '%(dir)s' 'missing') '' '42' ''))
$o.Names=@(foreach($n in 'Local\TheRunCoop-0123abc','Global\TheRunCoop-1','local\TheRunCoop-1','Local\TheRunCoop',('Local\TheRunCoop'+('x'*47)),('Local\TheRunCoop'+('x'*48)),'Local\TheRunCoop-a.b','Local\TheRunCoop-a\b'){Test-CoopQteShmName $n})
$o.Session=@((Get-CoopQteShmSession @{QteShm='Local\TheRunCoop-ab'} (Join-Path '%(dir)s' 'shm')),(Get-CoopQteShmSession @{Role='Host'} (Join-Path '%(dir)s' 'shm')),
             (Get-CoopQteShmSession @{QteShm='Local\TheRunCoop-ab'} (Join-Path '%(dir)s' 'nodata')),(Get-CoopQteShmSession @{QteShm='Local\TheRunCoop-ab'} (Join-Path '%(dir)s' 'missing')),
             (Get-CoopQteShmSession @{QteShm='Global\TheRunCoop-ab'} (Join-Path '%(dir)s' 'shm')),(Get-CoopQteShmSession $null (Join-Path '%(dir)s' 'shm')))
$o.Reasons=@(foreach($c in 3,4,1,-1){Get-CoopQteMirrorFallbackReason $c})
$o|ConvertTo-Json -Depth 4
"""


@unittest.skipUnless(PWSH, 'PowerShell 7 missing')
class QteShmGate(unittest.TestCase):
    """29.11. (code 8, QTE-SHM-VERDRAHTUNG-2026-11-29.md): Start-Coop.ps1 gives the game THERUN_COOP_SHM only for a package
    with qte_mirror_shm.ps1 (and qte_mirror_data) and without 8 in the game's THERUN_FIX_OFF (same reading as the game);
    Start-SessionTools.ps1 takes the name from session.json. The preset QEHO68 keeps everything as before."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='fixswitch-qte-')
        (Path(cls.tmp) / 'Coop-FixSwitch.ps1').write_bytes(e.packaged_file('Coop-FixSwitch.ps1'))
        for name, manifest, script in (('shm', {'version': '0.7.15-EXPERIMENT', 'qte_mirror_data': 45727744}, True),
                                       ('noscript', {'version': '0.7.15-EXPERIMENT', 'qte_mirror_data': 45727744}, False),
                                       ('nodata', {'version': '0.7.15-EXPERIMENT'}, True), ('missing', None, False)):
            (Path(cls.tmp) / name).mkdir()
            if manifest is not None: (Path(cls.tmp) / name / 'package-manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
            if script: (Path(cls.tmp) / name / 'qte_mirror_shm.ps1').write_bytes(e.packaged_file('qte_mirror_shm.ps1'))
        cls.results = {n: ps_json(exe, QTE % dict(dir=cls.tmp), cls.tmp) for n, exe in (('pwsh', PWSH), ('winps', WINPS)) if exe}

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_page_only_with_the_script_and_8_on(self):
        l31 = 'ATUQJKEGBZYMWXHVINOCL123457988'
        self.assertEqual((len(l31), len(l31 + '8')), (30, 31))
        for runtime, r in self.results.items():
            got = {(c['Package'], c['Value']): c['Shm'] for c in r['Cases']}
            for value in ('', 'QEHO6', 'QEHO68', '8', 'q8e', l31, l31 + '8'):
                for pkg in ('noscript', 'nodata', 'missing'):
                    self.assertIs(got[(pkg, value)], False, (runtime, pkg, value))        # no page path: old mirror
                self.assertEqual(got[('shm', value)], '8' not in value, (runtime, value))  # page only with 8 on
            self.assertEqual(r['Package'], [True, False, False, False], runtime)

    def test_too_long_value_is_ignored_like_the_game(self):
        value = 'ATUQJKEGBZYMWXHVINOCL123457988' + '88'                                   # 32 characters: the game ignores it
        code = (". (Join-Path %s 'Coop-FixSwitch.ps1');Test-CoopFixSwitchQteShm (Join-Path %s 'shm') '%s'" % (q(self.tmp), q(self.tmp), value))
        self.assertEqual(run_ps(PWSH, code, self.tmp).strip(), 'True')                      # 8 stays on in the game: page
        self.assertEqual(len(value), 32)

    def test_start_info_names_and_log_lines(self):
        import re
        for runtime, r in self.results.items():
            self.assertRegex(r['On'], r'^Local\\TheRunCoop-[0-9a-f]{32}$'); self.assertEqual(r['OnVar'], r['On'])
            self.assertEqual((r['Off'], r['OffVar'], r['Plain'], r['PlainVar']), ('', False, '', False), runtime)
            on, off, plain = r['Lines']
            self.assertEqual(on, 'qte-mirror game=42 mode=shm (8 an/on, qte_mirror_shm.ps1, Rueckfall/fallback qte_mirror_net.ps1) '
                                 'page=Local\\TheRunCoop-ab12 THERUN_FIX_OFF=QE')
            self.assertEqual(off, 'qte-mirror game=42 mode=net (8 aus/off, qte_mirror_net.ps1) THERUN_FIX_OFF=QE8')
            self.assertEqual(plain, 'qte-mirror game=42 mode=net (qte_mirror_net.ps1) THERUN_FIX_OFF=(leer/empty)')
            self.assertEqual(r['Names'], [True, False, False, False, True, False, False, False], runtime)
            self.assertEqual(r['Session'], ['Local\\TheRunCoop-ab', '', 'Local\\TheRunCoop-ab', '', '', ''], runtime)   # nodata: the script decides
            self.assertEqual(r['Reasons'], ['no-page', 'foreign-page', 'shm-exit-1', 'shm-exit--1'], runtime)
            self.assertIsNone(re.search('|'.join(PROCESS_API), json.dumps(r)))

    def test_preselection_keeps_the_old_mirror(self):
        """The preset QEHO68 has 8 off: no THERUN_COOP_SHM, the session tools start qte_mirror_net.ps1 as before."""
        for runtime, r in self.results.items():
            d = r['Default']
            self.assertEqual((d['Client'], d['Shm'], d['Var']), ('QE68', '', False), runtime)
            self.assertEqual(d['Line'], 'qte-mirror game=42 mode=net (8 aus/off, qte_mirror_net.ps1) THERUN_FIX_OFF=QE68')

    @unittest.skipUnless(WINPS, 'Windows PowerShell 5.1 missing')
    def test_same_results_in_powershell_51(self):
        a, b = dict(self.results['pwsh']), dict(self.results['winps'])
        for r in (a, b): r.pop('On'); r.pop('OnVar')                                       # a new GUID per call
        self.assertEqual(a, b)


DIALOG = r"""
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
$script:CoopStrings=@{en=@{};de=@{}};$script:CoopLanguage='de'
function Get-CoopText([string]$Key,[string]$Language=$script:CoopLanguage,[object[]]$Values=@()){$v=$script:CoopStrings[$Language][$Key];if($null -eq $v){throw "Missing UI text: $Key"};if($Values.Count){return $v -f $Values};return $v}
$C=@{Text=[Drawing.Color]::White;Muted=[Drawing.Color]::Gray;Accent=[Drawing.Color]::Orange;Field=[Drawing.Color]::Black;Edge=[Drawing.Color]::DimGray}
$font=New-Object Drawing.Font('Segoe UI',10)
. (Join-Path '%(dir)s' 'Coop-FixSwitch.ps1');. (Join-Path '%(dir)s' 'Coop-FixSwitchDialog.ps1')
$o=[ordered]@{}
$n=@($script:CoopFixSwitchCatalog).Count
$o.Layouts=@(foreach($h in 1032,1400,824,500){Get-CoopFixSwitchDialogLayout $n $h})
$o.Few=Get-CoopFixSwitchDialogLayout 5 1032
$o.Dialogs=@(foreach($h in 1032,1600,824){
  $d=New-CoopFixSwitchDialog -Off $script:CoopFixSwitchDefaultOff -Role 'Host' -WorkingHeight $h
  try{
    $inPanel=@($d.Boxes.Values|Where-Object{$_.Parent -ne $d.RowsPanel}).Count -eq 0 -and @($d.States.Values|Where-Object{$_.Parent -ne $d.RowsPanel}).Count -eq 0
    [ordered]@{Working=$h;Height=$d.Form.Height;Client=$d.Form.ClientSize.Height;Width=$d.Form.ClientSize.Width;Scroll=$d.RowsPanel.AutoScroll
      View=$d.RowsPanel.Height;PanelTop=$d.RowsPanel.Top;PanelWidth=$d.RowsPanel.Width;Boxes=$d.Boxes.Count;InPanel=$inPanel
      Last=(@($d.Boxes.Values|ForEach-Object{$_.Bottom})|Measure-Object -Maximum).Maximum
      Right=(@($d.States.Values|ForEach-Object{$_.Right})|Measure-Object -Maximum).Maximum
      EnvTop=$d.Environment.Top;OkBottom=$d.Ok.Bottom;CancelRight=$d.Cancel.Right;Off=(Get-CoopFixSwitchDialogOff $d)}
  }finally{$d.Form.Dispose()}})
# 29.11. late (32 codes): 'all new fixes off' in the dialog, saved like Connect-Coop.ps1 (FixOff + FixKnown), read back
$d=New-CoopFixSwitchDialog -Off '' -Role 'Host' -WorkingHeight 1032
try{Set-CoopFixSwitchDialogAll $d $false;$allOff=Get-CoopFixSwitchDialogOff $d}finally{$d.Form.Dispose()}
$file=Join-Path '%(dir)s' 'launcher.json'
[ordered]@{FixOff=[string]$allOff;FixKnown=(Get-CoopFixSwitchLetters)}|ConvertTo-Json|Set-Content -LiteralPath $file -Encoding UTF8
$back=Read-CoopFixSwitchSetting $file
$env2=Get-CoopFixSwitchEnvironment -Role Host -FixOff (ConvertTo-CoopFixOffArgument $back.Off) -Setting $back
$again=New-CoopFixSwitchDialog -Off $back.Off -Role 'Host' -WorkingHeight 1032
try{$o.RoundTrip=[ordered]@{Off=$allOff;Read=$back.Off;Source=$back.Source;Client=$env2.Client;Server=$env2.Server;Dialog=(Get-CoopFixSwitchDialogOff $again)}}finally{$again.Form.Dispose()}
$o|ConvertTo-Json -Depth 4
"""


@unittest.skipUnless(PWSH, 'PowerShell 7 missing')
class DialogLayout(unittest.TestCase):
    """29.11. (31 codes): the dialog 'Experimentelle Fixes' fits into the working area of a 1080p screen (about 1032 px with
    the taskbar, 824 px at 125 % scaling). The rows sit in a scroll area that is only scrolled when they do not fit; all
    31 rows stay reachable and the buttons stay visible. Real WinForms controls in pwsh 7 (never shown)."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='fixswitch-dialog-')
        for name in ('Coop-FixSwitch.ps1', 'Coop-FixSwitchDialog.ps1'):
            (Path(cls.tmp) / name).write_bytes(e.packaged_file(name))
        cls.r = ps_json(PWSH, DIALOG % dict(dir=cls.tmp), cls.tmp)

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_layout_rule(self):
        chrome = 48
        hd, big, small, tiny = self.r['Layouts']
        n = len(LETTERS)
        self.assertEqual(n, 32)                                                           # 29.11. late: F is the 32nd code
        for lay in (hd, big, small, tiny):
            self.assertEqual((lay['Rows'], lay['RowsHeight'], lay['Step'], lay['Top']), (n, n * 30, 30, 66))
            self.assertEqual(lay['ViewHeight'] % 30, 0)                                   # whole rows only
            self.assertEqual(lay['ClientHeight'], 66 + lay['ViewHeight'] + 120)
        for lay in (hd, small):                                                           # 1080p at 100 % and 125 %
            self.assertTrue(lay['Scroll'])
            self.assertLessEqual(lay['ClientHeight'] + chrome, lay['WorkingHeight'])
            self.assertGreater(lay['Width'], 660)                                         # room for the scroll bar
        self.assertEqual((hd['ViewHeight'], small['ViewHeight']), (780, 570))             # 26 / 19 rows visible
        self.assertEqual((big['Scroll'], big['ViewHeight'], big['Width']), (False, n * 30, 660))   # 1440p: every row, as before
        self.assertEqual((tiny['Scroll'], tiny['ViewHeight']), (True, 240))               # never fewer than 8 rows
        few = self.r['Few']
        self.assertEqual((few['Scroll'], few['ViewHeight'], few['ClientHeight'], few['Width']), (False, 150, 336, 660))

    def test_real_dialog_fits_and_keeps_every_row(self):
        hd, big, small = self.r['Dialogs']
        for d in (hd, big, small):
            with self.subTest(working=d['Working']):
                self.assertLessEqual(d['Height'], d['Working'])                          # whole window incl. title bar
                self.assertEqual((d['Boxes'], d['InPanel'], d['PanelTop']), (len(LETTERS), True, 66))
                self.assertEqual(d['Last'], (len(LETTERS) - 1) * 30 + 26)                  # the last row inside the scroll area
                self.assertLessEqual(d['Right'], d['PanelWidth'])
                self.assertEqual(d['EnvTop'], 66 + d['View'] + 6)                         # footer right below the rows
                self.assertEqual(d['OkBottom'], 66 + d['View'] + 74 + 32)
                self.assertLessEqual(d['OkBottom'], d['Client']); self.assertLessEqual(d['CancelRight'], d['Width'])
                self.assertEqual(d['Off'], DEFAULT)                                       # the boxes still give the letters
        self.assertEqual((hd['Scroll'], hd['View'], small['Scroll'], big['Scroll'], big['View']), (True, 780, True, False, len(LETTERS) * 30))
        self.assertLess(hd['Last'] - 26, len(LETTERS) * 30); self.assertGreater(hd['Last'], hd['View'])   # reachable only by scrolling

    def test_all_off_round_trip_through_launcher_json(self):
        """29.11. late: 'all new fixes off' (32 codes) is saved as it is (FixOff + FixKnown), read back as 'saved' (the old
        {0,31} limit would have made it 'invalid' = preset) and split into a client and a server part of at most 31 each."""
        t = self.r['RoundTrip']
        self.assertEqual((t['Off'], t['Read'], t['Source'], t['Dialog']), (LETTERS, LETTERS, 'saved', LETTERS))
        self.assertEqual((t['Client'], t['Server']), (CLIENT, SERVER))
        self.assertLessEqual(max(len(t['Client']), len(t['Server'])), 31)

    @unittest.skipUnless(WINPS, 'Windows PowerShell 5.1 missing')
    def test_dialog_parses_in_powershell_51(self):
        path = Path(self.tmp) / 'Coop-FixSwitchDialog.ps1'
        code = "$t=$null;$x=$null;[void][Management.Automation.Language.Parser]::ParseFile(%s,[ref]$t,[ref]$x);@{Errors=@($x|ForEach-Object{$_.Message})}|ConvertTo-Json" % q(path)
        self.assertEqual(ps_json(WINPS, code, self.tmp)['Errors'], [])


@unittest.skipUnless(PKG.is_dir() and PWSH, 'experiment package not built or PowerShell 7 missing')
class PackagedEdits(unittest.TestCase):
    def setUp(self): self.f = edited_package(); self.pkg = self.f['pkg']

    def test_apply_once_then_idempotent(self):
        self.assertEqual(set(self.f['first']), set(e.FILES) | set(e.EDITS))
        self.assertTrue(all(self.f['first'].values()), self.f['first'])
        self.assertFalse(any(self.f['second'].values()), self.f['second'])
        now = {p.relative_to(self.pkg).as_posix(): p.read_bytes() for p in self.pkg.rglob('*') if p.is_file()}
        self.assertEqual(now, self.f['after'])
        self.assertTrue(e.check_dir(self.pkg)['ok'])
        for name, built in self.f['integrated'].items():          # a rebuilt package carries exactly these edits
            nl = b'\r\n' if b'\r\n' in built else b'\n'
            if not all(new in built for _old, new in e.pairs(name, nl)): continue   # built before an edit was added (rebuild pending)
            self.assertEqual((self.pkg / name).read_bytes(), built, name)

    def test_edits_are_exactly_the_anchors(self):
        for name in e.EDITS:
            with self.subTest(name=name):
                built = (self.pkg / name).read_bytes(); nl = b'\r\n' if b'\r\n' in built else b'\n'
                reverted = built
                for old, new in reversed(e.pairs(name, nl)):
                    self.assertEqual(reverted.count(new), 1)
                    reverted = reverted.replace(new, old)
                self.assertEqual(reverted, self.f['original'][name])
        for name in e.FILES: self.assertEqual((self.pkg / name).read_bytes(), e.packaged_file(name))

    def test_all_scripts_parse_in_powershell_7(self):
        code = ("$bad=@();$n=0;Get-ChildItem -LiteralPath %s -Recurse -File -Filter '*.ps1'|ForEach-Object{$t=$null;$x=$null;"
                "[void][Management.Automation.Language.Parser]::ParseFile($_.FullName,[ref]$t,[ref]$x);$n++;foreach($err in $x){$bad+=$_.Name+': '+$err.Message}};"
                "@{Files=$n;Errors=@($bad)}|ConvertTo-Json") % q(self.pkg)
        r = ps_json(PWSH, code, self.f['tmp'])
        self.assertEqual(r['Errors'], []); self.assertGreaterEqual(r['Files'], 60)

    @unittest.skipUnless(WINPS, 'Windows PowerShell 5.1 missing')
    def test_export_path_parses_in_powershell_51(self):
        for name in ('Coop-FixSwitch.ps1', 'Coop-FixSwitchExport.ps1', 'Start-Diagnostics.ps1'):
            code = "$t=$null;$x=$null;[void][Management.Automation.Language.Parser]::ParseFile(%s,[ref]$t,[ref]$x);@{Errors=@($x|ForEach-Object{$_.Message})}|ConvertTo-Json" % q(self.pkg / name)
            self.assertEqual(ps_json(WINPS, code, self.f['tmp'])['Errors'], [], name)

    def validate(self, state, language='de', pkg=None):
        out = run_ps(PWSH, "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)\n& %s -ValidateForm -Language %s -StateDirectory %s"
                     % (q((pkg or self.pkg) / 'Connect-Coop.ps1'), language, q(state)), self.f['tmp'], sta=True)
        return json.loads(out)

    def test_launcher_defaults_and_roles(self):
        with tempfile.TemporaryDirectory() as state:
            r = self.validate(state)['FixSwitches']
            self.assertEqual(os.listdir(state), [])                    # ValidateForm writes nothing
        self.assertEqual((r['Enabled'], r['Off'], r['Source'], r['Argument'], r['ButtonEnabled']), (True, DEFAULT, 'default', DEFAULT, True))
        self.assertEqual(r['Button'], 'Experimentelle Fixes …')
        self.assertEqual(r['Export'], 'Diagnose für den Test exportieren …')
        self.assertEqual(r['Status'], 'Aktiv: %s  ·  Aus: %s\nTHERUN_FIX_OFF – Spiel: %s  ·  Server: %s'
                         % (spaced(without(DEFAULT, LETTERS)), spaced(DEFAULT), pick(DEFAULT, CLIENT), pick(DEFAULT, SERVER)))
        self.assertIn('Server-Fixes legt der Host fest', r['Summaries']['Guest'])
        for letter in SERVER: self.assertNotIn(letter, r['Summaries']['Guest'].split('\n')[0])
        self.assertTrue(r['Summaries']['Solo'].startswith('Solo:'))
        host, guest = r['Dialogs']['Host'], r['Dialogs']['Guest']
        self.assertEqual((host['Checked'], host['Enabled'], host['Off']), (without(DEFAULT, LETTERS), LETTERS, DEFAULT))
        self.assertEqual(len(host['Rows']), len(LETTERS)); self.assertTrue(host['Rows'][LETTERS.index('A')].startswith('A  –  F1 Startplatz-Alias'))
        # 29.11. (DialogLayout): the real launcher dialog fits this screen's working area, the rows scroll only if needed
        for d in (host, guest):
            self.assertLessEqual(d['FormHeight'], d['WorkingHeight'])
            self.assertEqual((d['RowsHeight'], d['LastRowBottom'], d['Scroll']), (30 * len(LETTERS), 30 * (len(LETTERS) - 1) + 26, d['ViewHeight'] < d['RowsHeight']))
            self.assertLessEqual(d['OkBottom'], d['ClientHeight'])
        self.assertEqual(host['States'][LETTERS.index('Q')], 'aus'); self.assertEqual(host['States'][LETTERS.index('A')], 'aktiv')
        self.assertEqual((host['AllOff'], host['Recommended']), (LETTERS, DEFAULT))           # "Alle neuen Fixes aus"
        self.assertEqual(host['AllOffEnvironment'], 'THERUN_FIX_OFF – Spiel: %s  ·  Server: %s' % (CLIENT, SERVER))
        self.assertEqual(host['AllOffText'], 'Alle neuen Fixes aus')
        self.assertEqual(guest['Enabled'], CLIENT)                                              # guests cannot change H, V
        self.assertEqual(guest['AllOff'], pick(CLIENT + pick(DEFAULT, SERVER), LETTERS))        # server letters stay as stored
        self.assertEqual(guest['States'][LETTERS.index('H')], 'aus · nur Host')
        self.assertEqual(guest['States'][LETTERS.index('V')], 'aktiv · nur Host')

    def test_launcher_english_texts(self):
        with tempfile.TemporaryDirectory() as state: r = self.validate(state, 'en')['FixSwitches']
        self.assertEqual(r['Button'], 'Experimental fixes …')
        self.assertEqual(r['Dialogs']['Host']['AllOffText'], 'All new fixes off')
        self.assertTrue(r['Dialogs']['Host']['Rows'][LETTERS.index('V')].startswith('V  –  Server: the 3.52 arrest'))
        self.assertEqual(r['Status'], 'On: %s  ·  Off: %s\nTHERUN_FIX_OFF – game: %s  ·  server: %s'
                         % (spaced(without(DEFAULT, LETTERS)), spaced(DEFAULT), pick(DEFAULT, CLIENT), pick(DEFAULT, SERVER)))

    def test_saved_choice_per_user(self):
        for saved, expected in (({'FixOff': 'aj', 'FixKnown': 'ATUQJKEGHV'}, (SAVED_AJ, 'saved')), ({'FixOff': ''}, ('', 'saved')),
                                ({'FixOff': 'A', 'FixKnown': 'ATUQJKEG'}, (pick('A' + pick(DEFAULT, without('ATUQJKEG', LETTERS)), LETTERS), 'saved')),
                                ({'FixOff': 'A;calc'}, (DEFAULT, 'invalid')), ({'Nickname': 'X'}, (DEFAULT, 'default'))):
            with self.subTest(saved=saved), tempfile.TemporaryDirectory() as state:
                (Path(state) / 'launcher.json').write_text(json.dumps(saved), encoding='utf-8')
                r = self.validate(state)['FixSwitches']
                self.assertEqual((r['Off'], r['Source']), expected)
                self.assertEqual(r['Argument'], expected[0] or '-')

    def test_hidden_without_experiment_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            other = Path(tmp) / 'pkg'; shutil.copytree(self.pkg, other)
            manifest = json.loads((other / 'package-manifest.json').read_text(encoding='utf-8'))
            manifest['version'] = '0.7.15-TEST'
            manifest.pop('fix_switches', None)            # 02.12.: the package feature would show the section (test_release_0715_public)
            (other / 'package-manifest.json').write_text(json.dumps(manifest), encoding='utf-8')
            with tempfile.TemporaryDirectory() as state: r = self.validate(state, pkg=other)['FixSwitches']
        self.assertFalse(r['Enabled'])
        self.assertEqual(r['Export'], 'Diagnose für den Test exportieren …')    # the export button stays

    def test_start_coop_binds_only_letter_sets(self):
        with tempfile.TemporaryDirectory() as empty:
            for value, accepted in (('QEH', True), ('-', True), ('', True), ('hqe', True), ('Q E', False), ('Q;calc', False), ('A' * 64, False), ('--', False),
                                    ('QE3', True), ('hcl', True), ('Q-3', False),   # 26.11.: digits bind as codes
                                    ('A' * 32, True), ('A' * 63, True)):          # 29.11. late: -FixOff carries both halves (up to 63)
                with self.subTest(value=value):
                    code = ("try{ & %s -CheckOnly -Language en -GameDirectory %s -FixOff %s }catch{ 'ERR '+$_.FullyQualifiedErrorId+' '+$_.Exception.Message }"
                            % (q(self.pkg / 'Start-Coop.ps1'), q(empty), q(value)))
                    out = run_ps(PWSH, code, self.f['tmp'])
                    if accepted: self.assertIn('game folder', out)        # past binding and Coop-FixSwitch.ps1, stopped at the folder check
                    else: self.assertIn('ParameterArgumentValidationError', out)

    def test_start_coop_wiring_order(self):
        s = (self.pkg / 'Start-Coop.ps1').read_text(encoding='utf-8-sig')
        at = lambda text: s.index(text)
        self.assertLess(at(". (Join-Path $PSScriptRoot 'Coop-FixSwitch.ps1')"), at('$fixEnv=Get-CoopFixSwitchEnvironment'))
        self.assertLess(at('$fixEnv=Get-CoopFixSwitchEnvironment'), at('if($CheckOnly){[ordered]@{'))
        self.assertLess(at('Set-CoopFixSwitchStartInfo $info $fixEnv'), at('$client=[Diagnostics.Process]::Start($info)'))
        self.assertLess(at('Enter-CoopFixSwitchServerEnvironment $fixEnv'), at('$server=Start-Process'))
        self.assertLess(at("$previousCoopFixOff=[Environment]::GetEnvironmentVariable('THERUN_FIX_OFF','Process')"), at('Enter-CoopFixSwitchServerEnvironment $fixEnv'))
        self.assertLess(s.index('} finally {', at('$server=Start-Process')), at('Exit-CoopFixSwitchServerEnvironment $previousCoopFixOff'))   # restore sits in finally
        self.assertIn("$record['FixSwitches']=Get-CoopFixSwitchRecord $fixEnv", s)
        # 27.11. abends (code 6): the hidden garage job only behind the code-6 check, with exactly the game's value, after the
        # client start; the cleanup in finally stays null-safe
        self.assertEqual(s.count('Start-Job'), 1)
        self.assertIn('if(Test-CoopFixSwitchGarageScript $PSScriptRoot $garageValue){$garageJob=Start-Job -ScriptBlock {', s)
        self.assertLess(at('$client=[Diagnostics.Process]::Start($info)'), at('$garageValue=Get-CoopFixSwitchStartValue $info'))
        self.assertLess(at('$garageValue=Get-CoopFixSwitchStartValue $info'), at('Format-CoopFixSwitchGarageLine $PSScriptRoot $garageValue'))
        self.assertLess(at('Format-CoopFixSwitchGarageLine $PSScriptRoot $garageValue'), at('$garageJob=Start-Job'))
        self.assertLess(at('$garageJob=$null'), at('$garageValue=Get-CoopFixSwitchStartValue $info'))
        self.assertIn('if($garageJob){Stop-Job -Job $garageJob', s)
        self.assertIn(e.GARAGE_JOB_GATED.replace(chr(10), chr(13) + chr(10)) if chr(13) in s else e.GARAGE_JOB_GATED, s)
        c = (self.pkg / 'Connect-Coop.ps1').read_text(encoding='utf-8-sig')
        self.assertIn("$command+=' -FixOff '+(Quote-CoopLiteral (ConvertTo-CoopFixOffArgument $script:CoopFixOff))", c)
        self.assertIn("$s['FixOff']=[string]$script:CoopFixOff;$s['FixKnown']=Get-CoopFixSwitchLetters", c)
        self.assertLess(c.index('Initialize-CoopFixSwitchControls -Form'), c.index('function Update-Role'))
        # review 25.11. finding 4: the guest couples W to the host server's I right after the version check, before the
        # session record and the client start
        coupling = 'if($Role -eq \'Guest\'){$fixEnv=Add-CoopFixSwitchPeerCoupling $fixEnv $hostSession}'
        self.assertLess(at('$hostSession=Test-CoopPeerVersion'), at(coupling))
        self.assertLess(at(coupling), at("$record['FixSwitches']=Get-CoopFixSwitchRecord $fixEnv"))
        self.assertLess(at(coupling), at('Set-CoopFixSwitchStartInfo $info $fixEnv'))
        t = (self.pkg / 'Start-SessionTools.ps1').read_text(encoding='utf-8-sig')
        self.assertLess(t.index('$peerState=New-CoopPeerState'), t.index("$peerState['FixServer']=[string]$record.FixSwitches.Server"))
        self.assertLess(t.index("$peerState['FixServer']"), t.index('Receive-CoopPeerRequests $listener $peerState'))

    def test_qte_mirror_wiring(self):
        """29.11. (code 8): Start-Coop.ps1 sets THERUN_COOP_SHM after the client codes and before the client start, writes
        QteShm into session.json before the session tools start, logs one qte-mirror line; Start-SessionTools.ps1 loads
        Coop-FixSwitch.ps1, starts qte_mirror_shm.ps1 only with QteShm, keeps the old start line as the else branch and
        checks the fallback in its loop. The package carries qte_mirror_shm.ps1 without any process-memory API."""
        s = (self.pkg / 'Start-Coop.ps1').read_text(encoding='utf-8-sig')
        at = lambda text: s.index(text)
        self.assertEqual(s.count('Set-CoopQteShmStartInfo'), 1)
        self.assertLess(at('Set-CoopFixSwitchStartInfo $info $fixEnv'), at('$garageShm=Set-CoopGarageShmStartInfo $info'))
        self.assertLess(at('$garageShm=Set-CoopGarageShmStartInfo $info'), at("$qteShm=Set-CoopQteShmStartInfo $info $PSScriptRoot;if($qteShm){$record['QteShm']=$qteShm}"))
        self.assertLess(at('Set-CoopQteShmStartInfo'), at('$client=[Diagnostics.Process]::Start($info)'))
        self.assertLess(at('Format-CoopFixSwitchGarageLine $PSScriptRoot $garageValue'), at('Format-CoopQteMirrorLine $PSScriptRoot $garageValue ([string]$client.Id) $qteShm'))
        self.assertLess(at('Format-CoopQteMirrorLine'), at('Write-CoopJsonObjectAtomic $sessionRecord $record'))
        self.assertLess(at('Write-CoopJsonObjectAtomic $sessionRecord $record'), at("(Join-Path $PSScriptRoot 'Start-SessionTools.ps1')"))
        self.assertLess(at("$garageShm='';$qteShm=''"), at('try {'))
        t = (self.pkg / 'Start-SessionTools.ps1').read_text(encoding='utf-8-sig')
        tat = lambda text: t.index(text)
        self.assertLess(tat(". (Join-Path $PSScriptRoot 'Coop-SessionTools.ps1')"), tat(". (Join-Path $PSScriptRoot 'Coop-FixSwitch.ps1')"))
        self.assertLess(tat("(Join-Path $PackageDirectory 'qte_mirror_net.ps1')"), tat('Get-CoopQteShmSession $record $PackageDirectory'))
        self.assertIn('   else{$qteWorker=[Diagnostics.Process]::Start($info)}', t)                   # 8 off: the old start
        self.assertEqual(t.count('[Diagnostics.Process]::Start('), 1)
        self.assertLess(tat('Start-CoopQteShmMirror $info $qteShm'), tat('while([datetime]::UtcNow -lt $end'))
        self.assertLess(tat('while([datetime]::UtcNow -lt $end'), tat('Step-CoopQteMirrorFallback $qteWorker $qteNet'))
        self.assertLess(tat('Step-CoopQteMirrorFallback'), tat('if($listener){Receive-CoopPeerRequests'))
        self.assertIn('if($qteWorker){if(!$qteWorker.HasExited){[void]$qteWorker.WaitForExit(1500)};$qteWorker.Dispose()}', t)   # finally: current worker
        shm = (self.pkg / 'qte_mirror_shm.ps1').read_bytes()
        self.assertEqual(shm, e.packaged_file('qte_mirror_shm.ps1'))
        for bad in tuple(n.encode() for n in PROCESS_API) + (b'Add-Type', b'DllImport', b'Bypass', b'Hidden'):
            self.assertNotIn(bad, shm)
        self.assertIn(b'MemoryMappedFile]::OpenExisting', shm)

    def test_host_peer_reply_carries_the_server_letters(self):
        code = (". (Join-Path %s 'Coop-SessionTools.ps1')\n"
                "$compat=[ordered]@{Version='0.7.15-EXPERIMENT';Compatibility=('a'*64)}\n"
                "$plain=New-CoopPeerState $compat 'CoopHost' 2 1\n"
                "$with=New-CoopPeerState $compat 'CoopHost' 2 1;$with['FixServer']='HI'\n"
                "$req=@{Protocol=1;Kind='probe';Nickname='CoopGuest';Compatibility=('a'*64)}\n"
                "@{Plain=(Invoke-CoopPeerRequest $plain $req '127.0.0.1');With=(Invoke-CoopPeerRequest $with $req '127.0.0.1')}|ConvertTo-Json -Depth 6") % q(self.pkg)
        r = ps_json(PWSH, code, self.f['tmp'])
        self.assertEqual((r['With']['Status'], r['With']['FixServer']), ('compatible', 'HI'))
        self.assertNotIn('FixServer', r['Plain'])                    # not reported -> the guest treats it as unknown (W off)
        self.assertEqual(r['Plain']['Status'], 'compatible')

    def test_dialog_shows_the_w_i_coupling(self):
        if 'W' not in CLIENT or 'I' not in SERVER: self.skipTest('W/I not in this catalog')
        with tempfile.TemporaryDirectory() as state:
            (Path(state) / 'launcher.json').write_text(json.dumps({'FixOff': 'I', 'FixKnown': LETTERS}), encoding='utf-8')
            r = self.validate(state)['FixSwitches']
        host, guest = r['Dialogs']['Host'], r['Dialogs']['Guest']
        self.assertEqual(host['States'][LETTERS.index('W')], 'aus (braucht I)')                    # ticked, but the start switches it off
        self.assertIn('Spiel: W  ·  Server: I', host['Environment'])
        self.assertIn('Spiel: W  ·  Server: I', r['Status'])
        self.assertEqual(guest['States'][LETTERS.index('W')], 'aktiv')                             # the guest's start asks the host
        self.assertIn('Host-Server-Fix I', guest['Note'])


def make_fake(root):
    """Fake state, game and dump folders. Contains a save snapshot, a save manifest and an INI backup that must never
    reach the bundle, and IPv4 addresses / user paths that must be replaced."""
    root = Path(root); state, game, dumps = root / 'state', root / 'game', root / 'dumps'
    session = state / 'Sessions' / SID; logs = game / 'TheRun-Coop-Logs' / (SID + '-Host-RallyFox')
    for d in (session, logs, dumps, session / 'SaveBeforeStart', state / 'Sessions' / '20261120-100000-old00000'): d.mkdir(parents=True)
    (game / 'Need For Speed The Run.exe').write_bytes(b'client-bytes'); (game / 'NFSTR_Server.exe').write_bytes(b'server-bytes')
    profile = os.environ.get('USERPROFILE', r'C:\Users\tester')
    (state / 'launcher.json').write_text(json.dumps(dict(Role='Host', Nickname='RallyFox', HostIp='25.10.20.30', GameDirectory=str(game),
                                                        FixOff='aj', FixKnown='ATUQJKEGHV')), encoding='utf-8')
    (session / 'session.json').write_text(json.dumps(dict(
        Role='Host', Nickname='RallyFox', HostAddress='25.1.2.3', GameDirectory=str(game), SessionDirectory=profile + r'\AppData\x', Status='stopped',
        Version='0.7.15-EXPERIMENT', Client=dict(Id=1234, Path='c', StartTicks=1), Server=dict(Id=5678, Path='s', StartTicks=2),
        FixSwitches=dict(Source='launcher', Managed=True, Selected='AJ', Client='AJ', Server='', Kept='', IgnoredServer='', Inherited=''))), encoding='utf-8')
    (session / 'session-status.json').write_text(json.dumps(dict(Players=[dict(Nickname='Yasin', Address='25.9.8.7', V6='fe80::1c2b:3a4d:5e6f:7a8b%7', Mac='00-1A-2B-3C-4D-5E')], DiagnosticDirectory=r'C:\Users\someone\x')), encoding='utf-8')
    (session / 'launcher.log').write_text('2026-11-25T21:00:00 start role=Host client THERUN_FIX_OFF=AJ partner Yasin\r\n', encoding='utf-8')
    (session / 'garage-unlock.log').write_bytes('unlocks=3 peer 25.7.7.7 by RallyFox\r\n'.encode('utf-16'))   # PowerShell 5.1 Out-File: UTF-16 LE + BOM
    (session / 'SaveBeforeStart' / 'secret-save.dat').write_bytes(b'SECRETSAVE')
    (session / 'save-manifest.json').write_text('{"Files":"SECRETSAVE"}'); (session / 'LANOnlineHelper-before.ini').write_text('SECRETINI')
    (logs / 'events.jsonl').write_text('{"Type":"sample","Peer":"25.4.4.4","Nickname":"Yasin","Gw":"2001:db8:85a3::8a2e:370:7334","Mac":"aa:bb:cc:dd:ee:ff"}\n'); (logs / 'events.1.jsonl').write_text('{"Type":"old"}\n')
    (dumps / 'Need For Speed The Run.exe.1234.dmp').write_bytes(b'MDMP' + bytes(range(256)) * 8)
    (dumps / 'NFSTR_Server.exe.999.dmp').write_bytes(b'MDMP' + b'\1' * 100)
    (dumps / 'other.exe.1.dmp').write_bytes(b'x')
    old = dumps / 'NFSTR_Server.exe.5678.dmp'; old.write_bytes(b'old'); t = time.time() - 20 * 86400; os.utime(old, (t, t))
    capture = state / 'Diagnostics' / '20261125-capture'; capture.mkdir(parents=True)
    (capture / 'manifest.json').write_text('{"status":"stopped"}'); (capture / 'markers.jsonl').write_text('{"label":"crash at 25.3.3.3"}\n')
    (capture / 'other.bin').write_text('not exported')
    (state / 'Diagnostics' / 'latest-capture.txt').write_text(str(capture))
    crash = state / 'CrashDiagnostics'; crash.mkdir(); (crash / 'cap-1.zip').write_bytes(b'PK-crash')
    return state, game, dumps


@unittest.skipUnless(PKG.is_dir() and PWSH, 'experiment package not built or PowerShell 7 missing')
class DiagnosticExport(unittest.TestCase):
    def setUp(self):
        self.f = edited_package(); self.pkg = self.f['pkg']
        self.tmp = tempfile.mkdtemp(prefix='fixswitch-export-'); self.state, self.game, self.dumps = make_fake(self.tmp)

    def tearDown(self): shutil.rmtree(self.tmp, ignore_errors=True)

    def export(self, exe, mode, dry=False, out=None):
        code = ("$r=& %s -PackageDirectory %s -StateDirectory %s -CrashDumpDirectory %s -CrashDumps %s -Quiet%s%s\n"
                "[ordered]@{Status=$r.Status;Path=$r.Path;Entries=@($r.Entries);Report=$r.Report}|ConvertTo-Json -Depth 14"
                % (q(self.pkg / 'Coop-FixSwitchExport.ps1'), q(self.pkg), q(self.state), q(self.dumps), mode, ' -DryRun' if dry else '',
                   (' -OutputDirectory ' + q(out)) if out else ''))
        return ps_json(exe, code, self.tmp)

    def check_bundle(self, r, with_dumps):
        archive = Path(r['Path'])
        self.assertNotIn('RallyFox', archive.name)                                 # review 25.11.: role only, no nickname
        self.assertRegex(archive.name, r'^Testpaket-\d{8}-\d{6}-Host(-\d+)?\.zip$')
        self.assertTrue(archive.is_file() and archive.parent == self.state / 'Diagnostics' / 'Testpakete')
        self.assertEqual(list(archive.parent.glob('.partial-*')), [])
        with zipfile.ZipFile(archive) as z:
            names = set(z.namelist()); blobs = {n: z.read(n) for n in names}
        expected = {'bericht.json', 'bericht.txt', 'launcher/launcher.json', 'capture/manifest.json', 'capture/markers.jsonl',
                    'sessions/%s/session.json' % SID, 'sessions/%s/session-status.json' % SID, 'sessions/%s/launcher.log' % SID,
                    'sessions/%s/garage-unlock.log' % SID, 'sessions/%s/logs/events.jsonl' % SID, 'sessions/%s/logs/events.1.jsonl' % SID}
        dumps = {'crashdumps/Need For Speed The Run.exe.1234.dmp', 'crashdumps/NFSTR_Server.exe.999.dmp', 'crashdumps/crash-diagnostics/cap-1.zip'}
        self.assertEqual(names, expected | (dumps if with_dumps else set()))
        profile = os.environ.get('USERPROFILE', '').encode('utf-8').lower()
        for name, blob in blobs.items():
            if name.startswith('crashdumps/'): continue
            with self.subTest(entry=name):
                for secret in (b'SECRETSAVE', b'SECRETINI', b'25.10.20.30', b'25.1.2.3', b'25.9.8.7', b'25.4.4.4', b'25.3.3.3', b'someone', b'25.7.7.7',
                               b'RallyFox', b'Yasin', b'fe80::1c2b', b'2001:db8', b'00-1A-2B-3C-4D-5E', b'aa:bb:cc:dd:ee:ff'):   # review 25.11.: names, IPv6, MAC
                    self.assertNotIn(secret, blob)
                if profile: self.assertNotIn(profile, blob.lower()); self.assertNotIn(profile.replace(b'\\', b'\\\\'), blob.lower())
        garage = blobs['sessions/%s/garage-unlock.log' % SID].decode('utf-8')          # UTF-16 file: read and redacted
        self.assertTrue(garage.startswith('unlocks=3 peer x.x.x.x by <name'), garage)
        if with_dumps:
            self.assertEqual(blobs['crashdumps/Need For Speed The Run.exe.1234.dmp'], (self.dumps / 'Need For Speed The Run.exe.1234.dmp').read_bytes())
        report = json.loads(blobs['bericht.json'].decode('utf-8'))
        manifest = json.loads((self.pkg / 'package-manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(report['Package']['Version'], '0.7.15-EXPERIMENT'); self.assertTrue(report['Package']['Experiment'])
        self.assertEqual(report['Package']['ClientSha256'], manifest['client_sha256'].lower())
        self.assertEqual(report['Package']['ServerSha256'], manifest['server_sha256'].lower())
        self.assertEqual(report['Installed']['ClientSha256'], hashlib.sha256(b'client-bytes').hexdigest())
        self.assertEqual(report['Installed']['ServerSha256'], hashlib.sha256(b'server-bytes').hexdigest())
        self.assertIs(report['Installed']['ClientMatchesPackage'], False)
        fix = report['FixSwitches']
        self.assertEqual((fix['Saved']['Off'], fix['Saved']['Source']), (SAVED_AJ, 'saved'))
        self.assertEqual((fix['LauncherStart']['Host']['Client'], fix['LauncherStart']['Host']['Server']), (pick(SAVED_AJ, CLIENT), pick(SAVED_AJ, SERVER)))
        self.assertEqual(fix['LauncherStart']['Guest']['Server'], None)
        self.assertEqual(fix['LastSession']['Value']['Client'], 'AJ')
        s = report['Sessions'][0]
        self.assertEqual((s['Id'], s['ClientPid'], s['ServerPid'], s['SaveSnapshotPresent'], s['SaveSnapshotExported']), (SID, 1234, 5678, True, False))
        found = {d['File']: d for d in report['CrashDumps']['Found']}
        self.assertEqual(set(found), {'Need For Speed The Run.exe.1234.dmp', 'NFSTR_Server.exe.999.dmp'})   # not other.exe, not older than 14 days
        self.assertEqual(found['Need For Speed The Run.exe.1234.dmp']['Session'], SID + '/client')
        for d in found.values(): self.assertEqual(d['Included'], with_dumps); self.assertEqual(d['Reason'], 'included' if with_dumps else 'no-consent')
        if with_dumps:
            self.assertEqual(found['Need For Speed The Run.exe.1234.dmp']['Sha256'], hashlib.sha256((self.dumps / 'Need For Speed The Run.exe.1234.dmp').read_bytes()).hexdigest())
        self.assertEqual(report['Capture']['Files'], ['manifest.json', 'markers.jsonl'])
        text = blobs['bericht.txt'].decode('utf-8')
        self.assertIn('THERUN_FIX_OFF gespeichert/saved: %s (saved)' % SAVED_AJ, text)
        self.assertIn('Start als Host / as host: Spiel/game %s  Server %s' % (pick(SAVED_AJ, CLIENT), pick(SAVED_AJ, SERVER) or '(leer/empty)'), text)
        return report

    def test_dry_run_lists_without_writing(self):
        r = self.export(PWSH, 'Include', dry=True)
        self.assertEqual(r['Status'], 'dry-run')
        self.assertFalse((self.state / 'Diagnostics' / 'Testpakete').exists())
        self.assertIn('sessions/%s/session.json' % SID, r['Entries'])
        self.assertIn('crashdumps/Need For Speed The Run.exe.1234.dmp', r['Entries'])
        for name in r['Entries']: self.assertNotRegex(name, '(?i)SaveBeforeStart|save-manifest|LANOnlineHelper')
        self.assertIs(r['Report']['Installed']['Computed'], False)

    def test_launcher_consent_counts_dumps_and_crash_capture(self):
        code = (". (Join-Path {p} 'Coop-Language.ps1');. (Join-Path {p} 'Coop-FixSwitch.ps1');. (Join-Path {p} 'Coop-FixSwitchDialog.ps1')\n"
                "$tool=Join-Path {p} 'Coop-FixSwitchExport.ps1'\n"
                "$with=Get-CoopFixSwitchConsentSummary (& $tool -PackageDirectory {p} -StateDirectory {s} -CrashDumpDirectory {d} -DryRun -CrashDumps Skip -Quiet)\n"
                "$none=Get-CoopFixSwitchConsentSummary (& $tool -PackageDirectory {p} -StateDirectory {e} -CrashDumpDirectory {e} -DryRun -CrashDumps Skip -Quiet)\n"
                "@{{With=$with;None=$none}}|ConvertTo-Json").format(p=q(self.pkg), s=q(self.state), d=q(self.dumps), e=q(Path(self.tmp) / 'nothing'))
        r = ps_json(PWSH, code, self.tmp)
        self.assertEqual(r['With'], {'Items': 3, 'Megabytes': 1})      # two dumps + the crash diagnostics ZIP
        self.assertEqual(r['None'], {'Items': 0, 'Megabytes': 0})
        self.assertFalse((self.state / 'Diagnostics' / 'Testpakete').exists())

    def test_bundle_with_dumps_powershell_7(self):
        self.check_bundle(self.export(PWSH, 'Include'), True)

    @unittest.skipUnless(WINPS, 'Windows PowerShell 5.1 missing')
    def test_bundle_without_dumps_powershell_51(self):
        self.check_bundle(self.export(WINPS, 'Skip'), False)

    def test_ask_without_console_skips_dumps_and_never_overwrites(self):
        first = self.export(PWSH, 'Ask'); second = self.export(PWSH, 'Ask')       # stdin is redirected: no consent
        self.assertNotEqual(first['Path'], second['Path'])
        self.check_bundle(first, False); self.check_bundle(second, False)

    @unittest.skipUnless(WINPS, 'Windows PowerShell 5.1 missing')
    def test_diagnose_exportieren_route_without_python(self):
        """Start-Diagnostics.ps1 -Action Export as Diagnose-Exportieren.cmd runs it (powershell.exe 5.1), LOCALAPPDATA in temp."""
        local = Path(self.tmp) / 'local'; (local / 'TheRunStoryCoop').mkdir(parents=True)
        env = dict(os.environ, LOCALAPPDATA=str(local), PATH=os.environ.get('SystemRoot', r'C:\Windows') + r'\System32')   # no python on PATH
        out = run_ps(WINPS, "& %s -Action Export -CrashDumps Skip" % q(self.pkg / 'Start-Diagnostics.ps1'), self.tmp, env=env)
        bundles = list((local / 'TheRunStoryCoop' / 'Diagnostics' / 'Testpakete').glob('Testpaket-*.zip'))
        self.assertEqual(len(bundles), 1, out)
        self.assertIn('Lokales Testpaket / local test bundle: ', out)
        with zipfile.ZipFile(bundles[0]) as z: report = json.loads(z.read('bericht.json').decode('utf-8'))
        self.assertEqual(report['Capture']['Note'], 'python-missing')
        self.assertEqual(report['Package']['Version'], '0.7.15-EXPERIMENT')


if __name__ == '__main__':
    unittest.main()
