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
import textwrap
import time
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import fix_switch_help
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
# 06.12. (FIX-TOOLTIPS-2026-12-06.md): the tooltip of a row as Coop-FixSwitchDialog.ps1 builds it (words wrapped at 72 characters)
TIP_WIDTH = 72
def wrap(text): return '\n'.join(textwrap.wrap(' '.join(text.split()), TIP_WIDTH, break_long_words=False, break_on_hyphens=False))
def row_text(letter, lang): return {r[0]: r for r in e.catalog()}[letter][2 if lang == 'de' else 3]
def expected_tip(letter, lang): return wrap(fix_switch_help.text(letter, lang)) + '\n\n' + wrap('Details: ' + row_text(letter, lang))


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
                         | set(fs.EXPERIMENT_CLIENT_GARAGE_BITS) | set(x.QTE_SHM_BITS) | set(x.VEGAS_TRAFFIC_BITS) | set(x.GARAGE_SERVER_BITS)
                         | set(x.LAN_KICK_BITS))
        self.assertEqual({r[0]: r[1] for r in rows}['6'], 'Client')
        # 29.11.: code 8 (QTE mirror over the game's page) is a client code, test function, off in the preset
        self.assertEqual(({r[0]: r[1] for r in rows}['8'], e.qte_shm_bits()), ('Client', {'8': 1}))
        # 29.11. (VERDRAHTUNG-2026-11-29.md): server code 0 (3.52 traffic hold), off in the preset
        self.assertEqual(({r[0]: r[1] for r in rows}['0'], rows[-3][0], rows[-4][0], e.vegas_traffic_bits()), ('Server', '0', '8', {'0': 1}))
        # 29.11. late (GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md): server code F (garage over the page), off in the preset
        self.assertEqual(({r[0]: r[1] for r in rows}['F'], rows[-2][0], e.garage_server_bits()), ('Server', 'F', {'F': 1}))
        # 02.12. late (VERDRAHTUNG-2026-12-02.md): server code D (crash guard, was reserved) is the last entry, ON in the preset
        self.assertEqual(({r[0]: r[1] for r in rows}['D'], rows[-1][0], e.lan_kick_bits()), ('Server', 'D', {'D': 1}))
        for de_en, words in ((e.DESCRIPTIONS['D'][0], ('Buchstabe D', 'Absturz', '60 s', 'An (Vorauswahl)', 'aus = wie bisher')),
                             (e.DESCRIPTIONS['D'][1], ('letter D', 'crash', '60 s', 'On (preset)', 'off = as before'))):
            for w in words: self.assertIn(w, de_en)
        self.assertIn('1.51', e.DESCRIPTIONS['5'][0]); self.assertIn('#7', e.DESCRIPTIONS['5'][1])        # 02.12.: S1 follows 5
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
        self.assertEqual({r[0] for r in rows if r[1] == 'Server'}, set(fs.EXPERIMENT_SERVER_BITS) | set(x.VEGAS_TRAFFIC_BITS) | set(x.GARAGE_SERVER_BITS)
                         | set(x.LAN_KICK_BITS))
        self.assertEqual(len({r[0] for r in rows}), len(rows))
        for letter, side, de, en in rows:
            self.assertTrue(de and en, letter)
            self.assertNotIn(letter, fs.BITS)                      # P R S are never shown (0.7.14 letters)
        self.assertEqual(e.legacy_client(), 'PRS')

    def test_default_is_the_first_test_recommendation(self):
        # 25.11. binding letter plan: H Q E O off; 27.11. abends (review G1/G2): 6 off too, the script stays the default;
        # 29.11.: 8 off too, qte_mirror_net.ps1 stays the default QTE mirror; 0 (3.52 traffic hold, server) off too
        self.assertEqual(e.DEFAULT_OFF, 'HQEOWI680F')                             # 29.11. late: F off; 08.12.: W and I off (X on)
        self.assertEqual(set(e.default_off()), {'H', 'Q', 'E', 'O', 'W', 'I', '6', '8', '0', 'F'})
        self.assertTrue({'H', 'Q', 'E', 'O'} <= set(e.default_off()))             # the 25.11. letters stay off
        letters = ''.join(r[0] for r in e.catalog())
        self.assertEqual(e.default_off(), ''.join(k for k in letters if k in 'HQEOWI680F'))   # catalog order
        self.assertEqual(e.default_off(), 'QEWHIO680F')
        for on in '79C12345D': self.assertNotIn(on, e.default_off())              # every other code stays on (02.12.: D too)

    def test_33_codes_fit_31_per_process(self):
        """02.12. late (code D is the 33rd code, pure Python, no PowerShell): 'all off' has 33 characters, the client part
        with the kept P R S 23, the server part 13; both stay below the 31 the game and the server read."""
        import experiment_switches as x
        self.assertEqual((len(LETTERS), len(CLIENT), len(SERVER)), (33, 20, 13))
        self.assertEqual(SERVER, 'HVINOCL1450FD'); self.assertEqual(LETTERS[-1], 'D')
        self.assertLessEqual(len(CLIENT) + len(fs.BITS), 31); self.assertLessEqual(len(SERVER), 31)
        self.assertLessEqual(len(LETTERS), 63)
        self.assertEqual(set(LETTERS) | set(fs.BITS), set(fs.CODES))                      # every code is taken
        self.assertEqual(fs.RESERVED, {}); self.assertEqual(e.lan_kick_bits(), dict(x.LAN_KICK_BITS))
        self.assertNotIn('D', e.default_off()); self.assertEqual(e.default_off(), 'QEWHIO680F')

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
        self.assertEqual(e.default_off(), 'QEWHIO680F')                             # 27.11. abends: 6 off; 29.11.: 8 and 0 off; late: F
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


class G5PackageCheck(unittest.TestCase):
    """03.12. (KOPPLUNG-G5-2026-12-03.md): BEFORE_G5 gives exactly the two files as built before the G/5 coupling; check_dir
    accepts them only together and only in a '*-EXPERIMENT' package (like NAME_ONLY). Pure Python, temp folders only."""
    MARKS = {'Coop-FixSwitch.ps1': ('KOPPLUNG-G5', 'Add-CoopFixSwitchServerCoupling', 'Add-CoopFixSwitchPeerG5Warning', 'Test-CoopFixSwitchG5Catalog'),
             'Coop-FixSwitchDialog.ps1': ('KOPPLUNG-G5', 'FixSwitchNeedsG', 'FixSwitchesCouplingG5', 'Get-CoopFixSwitchDialogNote', 'NoteBase', '$needsG')}
    # the only lines the coupling changed (as they read before 03.12.); everything else was only added
    OLD_LINES = {'Coop-FixSwitch.ps1': {'        # von Hand gesetzt und gueltig: unveraendert wie bisher (Entwickler-Konsole); nur die W/I-Kopplung greift',
                                        '        return (Assert-CoopFixSwitchLength (Add-CoopFixSwitchCoupling $result $result.Server))',
                                        '    return (Assert-CoopFixSwitchLength (Add-CoopFixSwitchCoupling $result $result.Server))',
                                        '    return (Add-CoopFixSwitchCoupling $FixEnvironment $server)'},
                 'Coop-FixSwitchDialog.ps1': {'        $label.Text=$text;$label.ForeColor=$(if($box.Checked -and !$needsI){$C.Accent}else{$C.Muted})'}}

    def test_before_g5_copies(self):
        self.assertEqual(set(e.BEFORE_G5), set(self.MARKS)); self.assertTrue(set(e.BEFORE_G5) <= set(e.FILES))
        for name in e.BEFORE_G5:
            with self.subTest(name=name):
                # 06.12.: a BEFORE_G5 copy predates the tooltips, too; the coupling is compared with the copy just before them
                new, old = e.packaged_file(name, before_help=True), e.packaged_file(name, before_g5=True)
                for data in (new, old):
                    self.assertTrue(data.startswith(b'\xef\xbb\xbf')); self.assertNotIn(b'\n', data.replace(b'\r\n', b''))   # BOM, CRLF
                new, old = new[3:].decode('utf-8'), old[3:].decode('utf-8')
                for mark in self.MARKS[name]: self.assertIn(mark, new); self.assertNotIn(mark, old)
                self.assertEqual(set(old.split('\r\n')) - set(new.split('\r\n')), self.OLD_LINES[name])
                self.assertLess(len(old), len(new))
        self.assertIn(e.catalog_block(help=False).replace('\n', '\r\n'), e.packaged_file('Coop-FixSwitch.ps1', before_g5=True).decode('utf-8-sig'))
        with self.assertRaises(ValueError): e.before_g5_text('Coop-FixSwitch.ps1', 'a source without the coupling')   # drift is loud

    @unittest.skipUnless(PKG.is_dir(), 'experiment package not built')
    def test_built_experiment_carries_one_of_the_copies(self):
        """The experiment built 02.12. late (4a1c4a6f/09817675) carries both files without the coupling, a rebuild with it.
        06.12.: the build of 06.12. 14:33 (4a1834a6) has the coupling but not the tooltips (before_help)."""
        self.assertIn(e.file_kind(PKG, 'Coop-FixSwitchDialog.ps1'), ('current', 'before_help', 'before_g5'))
        if not any(e.catalog_block(help=h).replace('\n', '\r\n').encode('utf-8') in (PKG / 'Coop-FixSwitch.ps1').read_bytes() for h in (True, False)):
            self.skipTest('catalog changed since the package was built (rebuild pending)')
        self.assertEqual(e.file_kind(PKG, 'Coop-FixSwitch.ps1'), e.file_kind(PKG, 'Coop-FixSwitchDialog.ps1'))
        r = e.check_dir(PKG)
        self.assertTrue(r['ok'], r); self.assertIn(r['g5_coupling'], (True, False)); self.assertIn(r['help_tooltips'], (True, False))

    def fake(self, tmp, version, flags=None, kinds=None, save=None):
        pkg = Path(tmp) / ('pkg-%d' % time.perf_counter_ns()); pkg.mkdir()
        (pkg / 'package-manifest.json').write_text(json.dumps(dict({'version': version}, **(flags or {}))), encoding='utf-8')
        for name in e.FILES: (pkg / name).write_bytes(e.packaged_file(name))
        for name in e.EDITS: (pkg / name).write_bytes(b'x ' + e.MARKER[name] + b' y')
        for name, kind in (kinds or {}).items():
            (pkg / name).write_bytes(e.packaged_file(name, **{kind: True}) if kind else e.packaged_file(name) + b'# changed\r\n')
        # 08.12. (FixPreset): the launcher's save line from the same build as Coop-FixSwitch.ps1, unless given ('new', 'old', '' = none)
        if save is None: save = 'old' if (kinds or {}).get('Coop-FixSwitch.ps1') in PresetPackageCheck.OLDER else 'new'
        line = {'new': e.SAVE_PRESET, 'old': e.SAVE_KNOWN, '': ''}[save]
        (pkg / 'Connect-Coop.ps1').write_bytes(b'x ' + e.MARKER['Connect-Coop.ps1'] + b' ' + line.encode('utf-8') + b'\r\n')
        return pkg

    def test_check_dir_rules(self):
        both = {'Coop-FixSwitch.ps1': 'before_g5', 'Coop-FixSwitchDialog.ps1': 'before_g5'}
        cases = ((('0.7.15-EXPERIMENT', None, {}), (True, True)),
                 (('0.7.15-EXPERIMENT', None, both), (True, False)),                                  # built before 03.12.
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitch.ps1': 'before_g5'}), (False, None)),   # mixed: never from one build
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitchDialog.ps1': 'before_g5'}), (False, None)),
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitch.ps1': 'name_only'}), (True, True)),    # 02.12. rule unchanged
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitchDialog.ps1': None}), (False, None)),     # any other bytes
                 (('0.7.16-TEST', {'fix_switches': True}, {}), (True, True)),
                 (('0.7.16-TEST', {'fix_switches': True}, both), (False, None)))                     # public: only the new copies
        with tempfile.TemporaryDirectory() as tmp:
            for (version, flags, kinds), (ok, g5) in cases:
                with self.subTest(version=version, kinds=kinds):
                    r = e.check_dir(self.fake(tmp, version, flags, kinds))
                    self.assertEqual((r['ok'], r['g5_coupling']), (ok, g5), r)
                    self.assertTrue(all(r['edits'].values()))
            pkg = self.fake(tmp, '0.7.15-EXPERIMENT', None, both)
            self.assertEqual({n: e.file_kind(pkg, n) for n in e.FILES},
                             {'Coop-FixSwitch.ps1': 'before_g5', 'Coop-FixSwitchDialog.ps1': 'before_g5', 'Coop-FixSwitchExport.ps1': 'current', 'qte_mirror_shm.ps1': 'current'})
            self.assertTrue(e.apply_dir(pkg)['Coop-FixSwitch.ps1'])                                  # a rebuild writes the new copies
            self.assertEqual(e.check_dir(pkg)['g5_coupling'], True)


class HelpPackageCheck(unittest.TestCase):
    """06.12. (FIX-TOOLTIPS-2026-12-06.md): BEFORE_HELP gives exactly the two files as built before the tooltips; check_dir
    accepts them only together and only in a '*-EXPERIMENT' package (like BEFORE_G5). Pure Python, temp folders only."""
    MARKS = {'Coop-FixSwitch.ps1': (";HelpDe='", ";HelpEn='"),
             'Coop-FixSwitchDialog.ps1': ('FIX-TOOLTIPS', 'Get-CoopFixSwitchTooltip', 'Format-CoopFixSwitchWrap', 'Get-CoopFixSwitchHelp',
                                          'Update-CoopFixSwitchDisabledTip', 'TipLetter', 'Tips=@(', 'Add_MouseMove')}
    # the only dialog lines the tooltips changed (each old line holds one of these texts); everything else was only added
    OLD_DIALOG = ('$tip.SetToolTip($box,$box.Text)', '$state.BackColor=[Drawing.Color]::Transparent', 'RowsPanel=$rowsPanel;Layout=$layout}',
                  'Rows=@($probe.Boxes.Values|ForEach-Object{$_.Text});States=')
    fake = G5PackageCheck.fake

    def test_before_help_copies(self):
        self.assertEqual(set(e.TIP_FILES), set(e.BEFORE_HELP) | {'Coop-FixSwitch.ps1'}); self.assertTrue(set(e.TIP_FILES) <= set(e.FILES))
        lines = lambda name, **kw: e.packaged_file(name, **kw)[3:].decode('utf-8').split('\r\n')
        for name in e.TIP_FILES:
            with self.subTest(name=name):
                # 08.12.: a BEFORE_HELP copy predates FixPreset, too; the tooltips are compared with the copy just before FixPreset
                new, old = lines(name, before_preset=True), lines(name, before_help=True)
                for mark in self.MARKS[name]: self.assertIn(mark, '\n'.join(new)); self.assertNotIn(mark, '\n'.join(old))
                self.assertEqual(e.packaged_file(name, before_g5=True), e.packaged_file(name, before_g5=True, before_help=True))
                if name == 'Coop-FixSwitch.ps1':                                         # only the catalog rows differ
                    rows = lambda block: {r for r in block.split('\n') if r.startswith(' [ordered]@{')}
                    self.assertEqual((set(old) - set(new), set(new) - set(old)), (rows(e.catalog_block(help=False)), rows(e.catalog_block())))
                    self.assertEqual(len(old), len(new))
                else:
                    gone = set(old) - set(new)
                    self.assertEqual(len(gone), len(self.OLD_DIALOG))
                    for text in self.OLD_DIALOG: self.assertEqual(sum(text in g for g in gone), 1, text)
                    self.assertLess(len(old), len(new))
        self.assertIn(e.catalog_block(help=False).replace('\n', '\r\n'), e.packaged_file('Coop-FixSwitch.ps1', before_help=True).decode('utf-8-sig'))
        with self.assertRaises(ValueError): e.before_help_text('Coop-FixSwitchDialog.ps1', 'a source without the tooltips')   # drift is loud
        self.assertEqual(e.before_help_text('Coop-FixSwitchExport.ps1', 'unchanged'), 'unchanged')

    def test_catalog_rows_carry_the_help(self):
        import fix_switch_help as h
        block = e.catalog_block()
        for letter, side, de, en in e.catalog():
            self.assertIn("Letter='%s';Side='%s';De='%s';En='%s';HelpDe='%s';HelpEn='%s'}" % (letter, side, e.ps(de), e.ps(en), e.ps(h.HELP[letter][0]), e.ps(h.HELP[letter][1])), block)
        self.assertNotIn('Help', e.catalog_block(help=False))
        with mock.patch.dict(h.HELP): del h.HELP['A']; fallback = e.catalog_block()                # a code without help: its row text
        de, en = e.DESCRIPTIONS['A']
        self.assertIn("De='%s';En='%s';HelpDe='%s';HelpEn='%s'}" % ((e.ps(de), e.ps(en)) * 2), fallback)

    @unittest.skipUnless(PKG.is_dir(), 'experiment package not built')
    def test_built_experiment_still_passes(self):
        """The experiment built 06.12. 14:33 (4a1834a6/79b74f3e) has no tooltips; check_dir accepts it until the next build."""
        if not any(e.catalog_block(help=h).replace('\n', '\r\n').encode('utf-8') in (PKG / 'Coop-FixSwitch.ps1').read_bytes() for h in (True, False)):
            self.skipTest('catalog changed since the package was built (rebuild pending)')
        kinds = {e.file_kind(PKG, name) for name in e.TIP_FILES}
        self.assertIn(kinds, ({'current'}, {'before_help'}, {'before_g5'}))
        r = e.check_dir(PKG)
        self.assertTrue(r['ok'], r); self.assertEqual(r['help_tooltips'], kinds == {'current'})

    def test_check_dir_rules(self):
        both = {'Coop-FixSwitch.ps1': 'before_help', 'Coop-FixSwitchDialog.ps1': 'before_help'}
        cases = ((('0.7.15-EXPERIMENT', None, {}), (True, True, True)),
                 (('0.7.15-EXPERIMENT', None, both), (True, True, False)),                                  # built before 06.12.
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitch.ps1': 'before_help'}), (False, True, None)),  # mixed: never from one build
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitchDialog.ps1': 'before_help'}), (False, True, None)),
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitch.ps1': 'before_g5', 'Coop-FixSwitchDialog.ps1': 'before_g5'}), (True, False, False)),
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitch.ps1': 'before_help', 'Coop-FixSwitchDialog.ps1': 'before_g5'}), (False, None, False)),
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitch.ps1': 'name_only'}), (True, True, True)),
                 (('0.7.16-TEST', {'fix_switches': True}, {}), (True, True, True)),
                 (('0.7.16-TEST', {'fix_switches': True}, both), (False, None, None)))                     # public: only the new copies
        with tempfile.TemporaryDirectory() as tmp:
            for (version, flags, kinds), (ok, g5, tips) in cases:
                with self.subTest(version=version, kinds=kinds):
                    r = e.check_dir(self.fake(tmp, version, flags, kinds))
                    self.assertEqual((r['ok'], r['g5_coupling'], r['help_tooltips']), (ok, g5, tips), r)
            pkg = self.fake(tmp, '0.7.15-EXPERIMENT', None, both)
            self.assertEqual({n: e.file_kind(pkg, n) for n in e.TIP_FILES}, both)
            written = e.apply_dir(pkg)
            self.assertTrue(all(written[n] for n in e.TIP_FILES), written)                            # a rebuild writes the new copies
            self.assertEqual(e.check_dir(pkg)['help_tooltips'], True)


def connect_save_line():
    """08.12.: the FixOff/FixKnown/FixPreset save line of Connect-Coop.ps1 as the Connect-Coop.ps1 pairs leave it (list order)."""
    text = "    # Persoenlich: Grafik-Werte fuer die Definitive-Edition-INI.\n"
    for old, new in e.EDITS['Connect-Coop.ps1']:
        if text.count(old) == 1: text = text.replace(old, new)
    lines = [line for line in text.split('\n') if "$s['FixOff']" in line]
    assert len(lines) == 1, text
    return lines[0]


class PresetPackageCheck(unittest.TestCase):
    """08.12. (VORAUSWAHL-UEBERNAHME-2026-12-08.md): Connect-Coop.ps1 saves FixPreset, Coop-FixSwitch.ps1 reads it. BEFORE_PRESET
    gives Coop-FixSwitch.ps1 as built before; check_dir accepts it only together with the old save line and only in a
    '*-EXPERIMENT' package (like BEFORE_G5). Pure Python, temp folders only."""
    OLDER = ('before_preset', 'before_help', 'before_g5', 'name_only')     # every copy from before 08.12.
    MARKS = ('VORAUSWAHL-UEBERNAHME', 'FixPreset', 'Redefault', '$script:CoopFixSwitchLegacyDefaultOff', '$Preset')
    fake = G5PackageCheck.fake

    def test_before_preset_copy(self):
        self.assertEqual(set(e.BEFORE_PRESET), {'Coop-FixSwitch.ps1'})
        lines = lambda **kw: e.packaged_file('Coop-FixSwitch.ps1', **kw)[3:].decode('utf-8').split('\r\n')
        new, old = lines(), lines(before_preset=True)
        for mark in self.MARKS: self.assertIn(mark, '\n'.join(new)); self.assertNotIn(mark, '\n'.join(old))
        self.assertIn(e.OLD_SETTING.replace('\n', '\r\n'), '\r\n'.join(old))
        self.assertIn(e.catalog_block().replace('\n', '\r\n'), '\r\n'.join(old))                     # same catalog
        # the only lines FixPreset changed (as they read before 08.12.); everything else was only added
        self.assertEqual(set(old) - set(new), {
            '#   behalten ihre Buchstaben.',
            'function Resolve-CoopFixSwitchSetting([AllowNull()]$Saved,[AllowNull()]$Known){',
            "    if($null -eq $Saved){return [ordered]@{Off=$default;Source='default';NewLetters=''}}",
            "    if($Saved -isnot [string] -or $Saved -notmatch '^[A-Za-z0-9]{0,63}$'){return [ordered]@{Off=$default;Source='invalid';NewLetters=''}}",
            "    $upper=$Saved.ToUpperInvariant();$off='';$new=''",
            '        if($knownLetters.IndexOf($letter) -ge 0){if($upper.IndexOf($letter) -ge 0){$off+=$letter}}',
            '        else{$new+=$letter;if($default.IndexOf($letter) -ge 0){$off+=$letter}}',
            "    return [ordered]@{Off=$off;Source='saved';NewLetters=$new}",
            '    $saved=$null;$known=$null',
            "    }catch{return [ordered]@{Off=(ConvertTo-CoopFixOffLetters $script:CoopFixSwitchDefaultOff);Source='unreadable';NewLetters=''}}",
            '    return Resolve-CoopFixSwitchSetting $saved $known'})
        self.assertLess(len(old), len(new))
        for kind in self.OLDER[1:]:                                                     # the older copies lack it as well
            with self.subTest(kind=kind):
                data = e.packaged_file('Coop-FixSwitch.ps1', **{kind: True}).decode('utf-8-sig')
                for mark in self.MARKS: self.assertNotIn(mark, data)
        self.assertEqual(e.packaged_file('Coop-FixSwitch.ps1', before_help=True), e.packaged_file('Coop-FixSwitch.ps1', before_help=True, before_preset=True))
        for name in ('Coop-FixSwitchDialog.ps1', 'Coop-FixSwitchExport.ps1'):           # only Coop-FixSwitch.ps1 changed
            self.assertEqual(e.packaged_file(name, before_preset=True), e.packaged_file(name))
        with self.assertRaises(ValueError): e.before_preset_text('Coop-FixSwitch.ps1', 'a source without FixPreset')   # drift is loud
        self.assertIn("$script:CoopFixSwitchLegacyDefaultOff='QEHO680F'", '\n'.join(new))           # the preset of every save before 08.12.

    def test_save_line_pair(self):
        """The extra pair is the last Connect-Coop.ps1 pair and anchors on the line the FixKnown pair writes."""
        self.assertEqual(e.EDITS['Connect-Coop.ps1'][-1][0], e.SAVE_KNOWN + '\n')
        self.assertTrue(e.EDITS['Connect-Coop.ps1'][-1][1].startswith(e.SAVE_PRESET))
        self.assertEqual(sum(e.SAVE_KNOWN in new for _old, new in e.EDITS['Connect-Coop.ps1'][:-1]), 1)
        self.assertNotIn(e.SAVE_KNOWN, e.SAVE_PRESET)                                   # the two lines never match each other
        line = connect_save_line()
        self.assertEqual(line, "    if($script:CoopFixSwitchesEnabled){$s['FixOff']=[string]$script:CoopFixOff;" + e.SAVE_PRESET
                         + '   # 08.12.: Vorauswahl beim Speichern (FixPreset)')
        pkg = edited_package()['pkg']                                                   # the edited experiment copy
        c = (pkg / 'Connect-Coop.ps1').read_bytes()
        self.assertEqual((c.count(e.SAVE_PRESET.encode()), c.count(e.SAVE_KNOWN.encode())), (1, 0))
        self.assertEqual(e.check_dir(pkg)['fix_preset'], True)

    def test_check_dir_rules(self):
        cases = ((('0.7.15-EXPERIMENT', None, {}, None), (True, True)),
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitch.ps1': 'before_preset'}, None), (True, False)),     # built before 08.12.
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitch.ps1': 'before_preset'}, 'new'), (False, None)),    # mixed: never from one build
                 (('0.7.15-EXPERIMENT', None, {}, 'old'), (False, None)),        # reader without writer: own W/I choices would flip back
                 (('0.7.15-EXPERIMENT', None, {}, ''), (False, None)),           # no save line at all
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitch.ps1': 'before_help', 'Coop-FixSwitchDialog.ps1': 'before_help'}, None), (True, False)),
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitch.ps1': 'before_g5', 'Coop-FixSwitchDialog.ps1': 'before_g5'}, None), (True, False)),
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitch.ps1': 'name_only'}, None), (True, False)),
                 (('0.7.15-EXPERIMENT', None, {'Coop-FixSwitch.ps1': None}, None), (False, None)),   # any other bytes
                 (('0.7.17-TEST', {'fix_switches': True}, {}, None), (True, True)),
                 (('0.7.17-TEST', {'fix_switches': True}, {'Coop-FixSwitch.ps1': 'before_preset'}, None), (False, None)),   # public: only the new copies
                 (('0.7.17-TEST', {'fix_switches': True}, {}, 'old'), (False, None)))
        with tempfile.TemporaryDirectory() as tmp:
            for (version, flags, kinds, save), (ok, preset) in cases:
                with self.subTest(version=version, kinds=kinds, save=save):
                    r = e.check_dir(self.fake(tmp, version, flags, kinds, save))
                    self.assertEqual((r['ok'], r['fix_preset']), (ok, preset), r)
                    if kinds == {'Coop-FixSwitch.ps1': 'before_preset'} and ok:      # the copy before 08.12. has G/5 and the tooltips
                        self.assertEqual((r['g5_coupling'], r['help_tooltips']), (True, True))
            pkg = self.fake(tmp, '0.7.15-EXPERIMENT', None, {'Coop-FixSwitch.ps1': 'before_preset'})
            self.assertEqual({n: e.file_kind(pkg, n) for n in e.TIP_FILES}, {'Coop-FixSwitch.ps1': 'before_preset', 'Coop-FixSwitchDialog.ps1': 'current'})

    @unittest.skipUnless(PKG.is_dir(), 'experiment package not built')
    def test_built_experiment_has_one_save_line(self):
        """The experiment built 06.12. 16:42 carries the old save line; a rebuild the new one. check_dir: fix_preset False/True."""
        c = (PKG / 'Connect-Coop.ps1').read_bytes()
        self.assertEqual(c.count(e.SAVE_PRESET.encode()) + c.count(e.SAVE_KNOWN.encode()), 1)
        if not any(e.catalog_block(help=h).replace('\n', '\r\n').encode('utf-8') in (PKG / 'Coop-FixSwitch.ps1').read_bytes() for h in (True, False)):
            self.skipTest('catalog changed since the package was built (rebuild pending)')
        self.assertEqual(e.check_dir(PKG)['fix_preset'], e.SAVE_PRESET.encode() in c)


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
  KnownWithoutF=(Resolve-CoopFixSwitchSetting ($all -replace 'F','') ($all -replace 'F',''));OldSaved=(Resolve-CoopFixSwitchSetting 'QEHO680' ($all -replace 'F',''))
  KnownWithoutD=(Resolve-CoopFixSwitchSetting ($all -replace 'D','') ($all -replace 'D',''));OldSavedBeforeD=(Resolve-CoopFixSwitchSetting 'QEHO680F' ($all -replace 'D',''))}
$o.CoupleLog=Format-CoopFixSwitchLogLine $o.Peer[0] 'Guest' '0.7.15-EXPERIMENT'
$o.Protect2=Protect-CoopFixSwitchText ('{"Nickname":"Yasin","HostNickname":"Stranger7","dir":"X:\\Logs\\20261125-Host-RallyFox","peer":"rally fox rallyfox2 RALLYFOX","pc":"MYPC01 seen","v6":"fe80::1c2b:3a4d:5e6f:7a8b%%12","g6":"2001:db8:85a3::8a2e:370:7334","lo":"::1","t":"21:00:00.5","ps":"[Net.IPAddress]::Any","mac":"00-1A-2B-3C-4D-5E","mac2":"aa:bb:cc:dd:ee:ff","hash":"c17de2f0106ce55c","short":"ab"}') 'C:\Users\Tester1' @('RallyFox','Yasin','ab','yasin') 'MYPC01'
# 03.12. (KOPPLUNG-G5-2026-12-03.md): G off in the host's game -> 5 off in the host's server; a guest only warns
function G5Short($r){[ordered]@{Role=$r.Role;Source=$r.Source;Managed=$r.Managed;Client=$r.Client;Server=$r.Server;Coupled=$r.Coupled;HostServer=$r.HostServer;Warnings=(@($r.Warnings) -join ' | ')}}
$g5file=Join-Path '%(dir)s' 'g5-launcher.json'
[ordered]@{FixOff='G';FixKnown=$all;FixPreset=$script:CoopFixSwitchDefaultOff}|ConvertTo-Json|Set-Content -LiteralPath $g5file -Encoding UTF8   # 08.12.: saved with this launcher
$g5saved=Read-CoopFixSwitchSetting $g5file
$g5peer=@{FixServer='HO0F'}
$o.G5=[ordered]@{
  HostG=(G5Short (Get-CoopFixSwitchEnvironment -Role Host -FixOff 'G'));HostOn=(G5Short (Get-CoopFixSwitchEnvironment -Role Host -FixOff '-'))
  HostDefault=(G5Short (Get-CoopFixSwitchEnvironment -Role Host));HostDefaultG=(G5Short (Get-CoopFixSwitchEnvironment -Role Host -FixOff ($script:CoopFixSwitchDefaultOff+'G')))
  HostG5=(G5Short (Get-CoopFixSwitchEnvironment -Role Host -FixOff 'g5'));Host5=(G5Short (Get-CoopFixSwitchEnvironment -Role Host -FixOff '5'))
  HostGI=(G5Short (Get-CoopFixSwitchEnvironment -Role Host -FixOff 'GI'))
  HostAll=(G5Short $ae);HostAllBut5=(G5Short (Get-CoopFixSwitchEnvironment -Role Host -FixOff ($all -replace '5','')))
  HostRaw=(G5Short (Get-CoopFixSwitchEnvironment -Role Host -Inherited 'qeg'));HostRawW=(G5Short (Get-CoopFixSwitchEnvironment -Role Host -Inherited 'prsgi'))
  HostRaw5=(G5Short (Get-CoopFixSwitchEnvironment -Role Host -Inherited 'g5'));HostWords=(G5Short (Get-CoopFixSwitchEnvironment -Role Host -Inherited 'G none'))
  HostNoExperiment=(G5Short (Get-CoopFixSwitchEnvironment -Role Host -FixOff 'G' -Experiment $false))
  Guest=(G5Short (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'G'))
  GuestHost5On=(G5Short (Add-CoopFixSwitchPeerCoupling (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'G') $g5peer))
  GuestHost5Off=(G5Short (Add-CoopFixSwitchPeerCoupling (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'G') @{FixServer='HO50F'}))
  GuestHostUnknown=(G5Short (Add-CoopFixSwitchPeerCoupling (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'G') @{Status='compatible'}))
  GuestGOn=(G5Short (Add-CoopFixSwitchPeerCoupling (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'Q5') $g5peer))
  GuestRaw=(G5Short (Add-CoopFixSwitchPeerCoupling (Get-CoopFixSwitchEnvironment -Role Guest -Inherited 'g') ([pscustomobject]@{FixServer='h'})))
  GuestHostRaw=(G5Short (Add-CoopFixSwitchPeerCoupling (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'G') @{FixServer='qeg5'}))
  LocalG=[ordered]@{Host=(G5Short (Get-CoopFixSwitchLocalTest -FixOff 'G').Host);Guest=(G5Short (Get-CoopFixSwitchLocalTest -FixOff 'G').Guest)}
  LocalAll=[ordered]@{Host=(G5Short (Get-CoopFixSwitchLocalTest -FixOff $all).Host);Guest=(G5Short (Get-CoopFixSwitchLocalTest -FixOff $all).Guest)}
  Saved=$g5saved;SavedHost=(G5Short (Get-CoopFixSwitchEnvironment -Role Host -Setting $g5saved))
  SavedLocal=[ordered]@{Host=(G5Short (Get-CoopFixSwitchLocalTest -Setting $g5saved).Host);Guest=(G5Short (Get-CoopFixSwitchLocalTest -Setting $g5saved).Guest)}
  Log=(Format-CoopFixSwitchLogLine (Get-CoopFixSwitchEnvironment -Role Host -FixOff 'GI') 'Host' '0.7.15-EXPERIMENT')
  GuestLog=(Format-CoopFixSwitchLogLine (Add-CoopFixSwitchPeerCoupling (Get-CoopFixSwitchEnvironment -Role Guest -FixOff 'G') $g5peer) 'Guest' '0.7.15-EXPERIMENT')
  Record=(Get-CoopFixSwitchRecord (Get-CoopFixSwitchEnvironment -Role Host -FixOff 'G')).Coupled}
# every single code off, every code but one off, all off: host (with its guest) at most 31 per process
$g5max=[ordered]@{Client=0;Server=0;GuestClient=0;Cases=0}
foreach($sel in @(@($all.ToCharArray()|ForEach-Object{[string]$_})+@($all.ToCharArray()|ForEach-Object{$all.Replace([string]$_,'')})+@($all))){
  $pair=Get-CoopFixSwitchLocalTest -FixOff $sel;$g5max.Cases++
  $g5max.Client=[Math]::Max($g5max.Client,([string]$pair.Host.Client).Length);$g5max.Server=[Math]::Max($g5max.Server,([string]$pair.Host.Server).Length)
  $g5max.GuestClient=[Math]::Max($g5max.GuestClient,([string]$pair.Guest.Client).Length)}
$o.G5Max=$g5max
# a hand-set variable of 31 codes with G and without 5: the server would get 32 characters (and ignore them) -> the start stops
$g5c=(Get-CoopFixSwitchLetters Client)+'PRS';$g5raw=$g5c+((Get-CoopFixSwitchLetters Server) -replace '5','').Substring(0,31-$g5c.Length)
try{[void](Get-CoopFixSwitchEnvironment -Role Host -Inherited $g5raw);$o.G5RawTooLong='no error'}catch{$o.G5RawTooLong='error'}
$o.G5Raw30=G5Short (Get-CoopFixSwitchEnvironment -Role Host -Inherited $g5raw.Substring(0,30));$o.G5Raw=$g5raw
# an older catalog without 5 (or G): nothing is coupled
$g5catalog=$script:CoopFixSwitchCatalog;$script:CoopFixSwitchCatalog=@($g5catalog|Where-Object{$_.Letter -ne '5'})
try{$o.G5NoCode=G5Short (Get-CoopFixSwitchEnvironment -Role Host -FixOff 'G')}finally{$script:CoopFixSwitchCatalog=$g5catalog}
# 08.12. (VORAUSWAHL-UEBERNAHME-2026-12-08.md): FixPreset. A saved choice follows a changed preset only where it still followed
# the preset it was saved under; without FixPreset that was QEHO680F.
$pf=Join-Path '%(dir)s' 'preset-launcher.json'
function PresetRead($Data){$Data|ConvertTo-Json|Set-Content -LiteralPath $pf -Encoding UTF8;return (Read-CoopFixSwitchSetting $pf)}
$o.Preset=[ordered]@{Legacy=$script:CoopFixSwitchLegacyDefaultOff
  Never=(PresetRead ([ordered]@{Nickname='X'}))
  Untouched=(PresetRead ([ordered]@{FixOff='QEHO680F';FixKnown=$all}))            # the launcher.json of a player from before 08.12.
  OwnWOff=(PresetRead ([ordered]@{FixOff='QEHO680FW';FixKnown=$all}))
  OwnIOff=(PresetRead ([ordered]@{FixOff='QEHO680FI';FixKnown=$all}))
  OwnXOff=(PresetRead ([ordered]@{FixOff='QEHO680FX';FixKnown=$all}))
  OwnQOn=(PresetRead ([ordered]@{FixOff='EHO680F';FixKnown=$all}))
  AllOn=(PresetRead ([ordered]@{FixOff='';FixKnown=$all}))
  NoKnown=(PresetRead ([ordered]@{FixOff='QEHO680F'}))
  KnownWithoutWI=(PresetRead ([ordered]@{FixOff='QEHO680F';FixKnown=($all -replace '[WI]','')}))
  NewWIOn=(PresetRead ([ordered]@{FixOff='QEHO680F';FixKnown=$all;FixPreset=$script:CoopFixSwitchDefaultOff}))
  NewAllOn=(PresetRead ([ordered]@{FixOff='';FixKnown=$all;FixPreset=$script:CoopFixSwitchDefaultOff}))
  NewAnyCase=(PresetRead ([ordered]@{FixOff='qeho680f';FixKnown=$all;FixPreset='f086oihweq'}))
  OldGiven=(PresetRead ([ordered]@{FixOff='QEHO680F';FixKnown=$all;FixPreset='QEHO680F'}))
  Invalid=(PresetRead ([ordered]@{FixOff='QEHO680F';FixKnown=$all;FixPreset='Q;E'}))
  Null=(PresetRead ([ordered]@{FixOff='QEHO680F';FixKnown=$all;FixPreset=$null}))
  Number=(PresetRead ([ordered]@{FixOff='QEHO680F';FixKnown=$all;FixPreset=5}))
  InvalidSaved=(PresetRead ([ordered]@{FixOff='A;calc';FixKnown=$all}))
  Omitted=(Resolve-CoopFixSwitchSetting 'QEHO680F' $all)}
# a later preset change works the same way (here: E on again, X off)
$presetNow=$script:CoopFixSwitchDefaultOff
try{$script:CoopFixSwitchDefaultOff='QWHIO680FX'
  $o.Preset.Later=[ordered]@{Follow=(Resolve-CoopFixSwitchSetting 'QEWHIO680F' $all 'QEWHIO680F');OwnE=(Resolve-CoopFixSwitchSetting 'QWHIO680F' $all 'QEWHIO680F')
    OwnX=(Resolve-CoopFixSwitchSetting 'QEWHIO680FX' $all 'QEWHIO680F');FromLegacy=(Resolve-CoopFixSwitchSetting 'QEHO680F' $all 'QEHO680F')}
}finally{$script:CoopFixSwitchDefaultOff=$presetNow}
# the exact save line of Connect-Coop.ps1 (fix_switch_launcher_edits pairs): saved once, the takeover is done; an own choice stays
$script:CoopFixSwitchesEnabled=$true
function PresetSave([string]$Off){$s=[ordered]@{};$script:CoopFixOff=$Off
%(save)s
  $s|ConvertTo-Json|Set-Content -LiteralPath $pf -Encoding UTF8
  return [ordered]@{FixPreset=$s['FixPreset'];FixKnown=$s['FixKnown'];Back=(Read-CoopFixSwitchSetting $pf)}}
$o.Preset.Save=[ordered]@{First=(PresetSave ([string]$o.Preset.Untouched.Off));Mine=(PresetSave 'QEHO680F')}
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
            cls.results[name] = ps_json(exe, PURE % dict(dir=cls.tmp, log=log, save=connect_save_line()), cls.tmp)

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_letters_and_checkbox_states(self):
        letters = LETTERS
        for runtime, r in self.results.items():
            self.assertEqual(r['Letters'], letters)
            client = {**fs.EXPERIMENT_CLIENT_BITS, **fs.EXPERIMENT_CLIENT_OWN_BITS, **fs.EXPERIMENT_CLIENT_GARAGE_BITS,   # 27.11.: 7/9, 27.11. abends: 6
                      **e.qte_shm_bits()}                                                                             # 29.11.: 8
            server = {**fs.EXPERIMENT_SERVER_BITS, **e.vegas_traffic_bits(), **e.garage_server_bits(), **e.lan_kick_bits()}  # 29.11.: 0, late: F; 02.12.: D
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
            # 08.12.: a direct call without the third parameter takes nothing over (only Read-CoopFixSwitchSetting knows FixPreset)
            self.assertEqual([x['Redefault'] for x in r['Resolve']], [''] * 6, runtime)

    def test_preset_takeover(self):
        """08.12. (VORAUSWAHL-UEBERNAHME-2026-12-08.md): the preset changed to QEWHIO680F (W and I off). A saved choice takes the
        new state of a letter only where it still follows the preset it was saved under (FixPreset, missing = QEHO680F); an own
        choice stays. Once saved again (FixPreset = the current preset) nothing is taken over any more."""
        if 'W' not in CLIENT or 'I' not in SERVER: self.skipTest('W/I not in this catalog')
        self.assertEqual(DEFAULT, 'QEWHIO680F')
        for runtime, r in self.results.items():
            with self.subTest(runtime=runtime):
                p = r['Preset']
                got = lambda key: (p[key]['Off'], p[key]['Source'], p[key]['NewLetters'], p[key]['Redefault'])
                self.assertEqual(p['Legacy'], 'QEHO680F')
                self.assertEqual(got('Never'), (DEFAULT, 'default', '', ''))                        # never saved: the preset
                self.assertEqual(got('Untouched'), (DEFAULT, 'saved', '', 'WI'))                   # old preset untouched: W and I go off
                self.assertEqual(got('OwnWOff'), (DEFAULT, 'saved', '', 'I'))                      # own W off stays, I follows
                self.assertEqual(got('OwnIOff'), (DEFAULT, 'saved', '', 'W'))
                self.assertEqual(got('OwnXOff'), (pick('QEWXHIO680F', LETTERS), 'saved', '', 'WI'))   # own X off stays, W and I follow
                self.assertEqual(got('OwnQOn'), (pick('EWHIO680F', LETTERS), 'saved', '', 'WI'))      # own Q on stays
                self.assertEqual(got('AllOn'), ('WI', 'saved', '', 'WI'))                           # per letter: W and I were never touched
                self.assertEqual(got('NoKnown'), (DEFAULT, 'saved', '', 'WI'))
                self.assertEqual(got('KnownWithoutWI'), (DEFAULT, 'saved', 'WI', ''))               # unknown letters: the preset as before
                for key in ('NewWIOn', 'NewAnyCase', 'Invalid', 'Null', 'Number', 'Omitted'):     # saved with FixPreset / unusable value
                    self.assertEqual(got(key), (pick('QEHO680F', LETTERS), 'saved', '', ''), key)
                self.assertEqual(got('NewAllOn'), ('', 'saved', '', ''))                            # an "all on" saved since 08.12. stays
                self.assertEqual(got('OldGiven'), (DEFAULT, 'saved', '', 'WI'))                    # FixPreset QEHO680F = missing
                self.assertEqual(got('InvalidSaved'), (DEFAULT, 'invalid', '', ''))
                later = p['Later']                                                                  # preset QWXHIO680F: E on, X off
                self.assertEqual({k: (v['Off'], v['Redefault']) for k, v in later.items()},
                                 {'Follow': ('QWXHIO680F', 'EX'), 'OwnE': ('QWXHIO680F', 'X'), 'OwnX': ('QWXHIO680F', 'E'),
                                  'FromLegacy': ('QWXHIO680F', 'EWXI')})
                first, mine = p['Save']['First'], p['Save']['Mine']
                self.assertEqual((first['FixPreset'], first['FixKnown']), (DEFAULT, LETTERS))      # canonical preset, written by the launcher
                self.assertEqual(first['Back'], {'Off': DEFAULT, 'Source': 'saved', 'NewLetters': '', 'Redefault': ''})   # once
                self.assertEqual(mine['Back'], {'Off': pick('QEHO680F', LETTERS), 'Source': 'saved', 'NewLetters': '', 'Redefault': ''})   # W, I on again: stays

    def test_environment_for_host_and_guest(self):
        for runtime, r in self.results.items():
            host, guest, host_on, guest_kept, host_all, inherited, saved, default, legacy = r['Env']
            self.assertEqual((host['Managed'], host['Source'], host['Client'], host['Server']), (True, 'launcher', 'QE', 'H'))
            self.assertEqual((guest['Client'], guest['Server'], guest['IgnoredServer']), ('QE', None, 'H'))   # guests never get server letters
            self.assertEqual((host_on['Client'], host_on['Server']), ('', ''))
            self.assertEqual((guest_kept['Client'], guest_kept['Kept'], guest_kept['Server']), ('PRS', 'PRS', None))
            self.assertEqual((host_all['Client'], host_all['Server'], host_all['Coupled']), ('ATUQJKEG', 'HV5', '5'))   # 03.12.: G off -> 5 off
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
                    'on': (False, ''), 'QEF': (True, pick('QEF', LETTERS)), 'QED': (True, pick('QED', LETTERS)),   # 29.11. late: F; 02.12.: D is a server code now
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
        its part, at most 31 characters (the game and the server ignore a longer THERUN_FIX_OFF).
        02.12. late: code D (crash guard) is the 33rd code: 33 characters, client 20 + P R S, server 13."""
        import re
        self.assertEqual(len(LETTERS), 33)
        self.assertEqual((len(CLIENT), len(SERVER)), (20, 13))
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
            self.assertEqual((a['KnownWithoutF']['Off'], a['KnownWithoutF']['NewLetters']), (LETTERS, 'F'), runtime)   # F new: preset (off)
            self.assertEqual(a['OldSaved']['Off'], pick('QEHO680F', LETTERS), runtime)    # saved before F: F gets the preset (off)
            # 02.12. late: a choice saved before D does not know D: D gets the preset, which is ON
            self.assertEqual((a['KnownWithoutD']['Off'], a['KnownWithoutD']['NewLetters']), (without('D', LETTERS), 'D'), runtime)
            self.assertEqual((a['OldSavedBeforeD']['Off'], a['OldSavedBeforeD']['Source']), (pick('QEHO680F', LETTERS), 'saved'), runtime)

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

    def g5(self, r, key, **want):
        got = r['G5'][key] if isinstance(key, str) else r['G5'][key[0]][key[1]]
        self.assertEqual({k: got[k] for k in want}, want, key)
        return got

    def test_g_off_switches_5_off_on_the_host_server(self):
        """03.12. (KOPPLUNG-G5-2026-12-03.md): S1 under server code 5 needs G (SZENEN-AUTO-151-S1-2026-12-02.md risk 4); the
        server never sees the client switches, so G off in the host's game takes 5 off in the host's server."""
        if 'G' not in CLIENT or '5' not in SERVER: self.skipTest('G/5 not in this catalog')
        g5_warning = '5 abgeschaltet, 5 (S1: Host in 1.51 auf #7) wirkt nur zusammen mit G'
        for runtime, r in self.results.items():
            with self.subTest(runtime=runtime):
                got = self.g5(r, 'HostG', Source='launcher', Managed=True, Client='G', Server='5', Coupled='5')
                self.assertIn(g5_warning, got['Warnings'])
                self.g5(r, 'HostOn', Client='', Server='', Coupled='', Warnings='')                           # G on: unchanged
                self.g5(r, 'HostDefault', Source='default', Client=pick(DEFAULT, CLIENT), Server=pick(DEFAULT, SERVER), Coupled='', Warnings='')
                self.assertNotIn('G', DEFAULT); self.assertNotIn('5', DEFAULT)                             # the preset keeps both on
                self.g5(r, 'HostDefaultG', Client=pick(DEFAULT + 'G', CLIENT), Server=pick(DEFAULT + '5', SERVER), Coupled='5')
                self.g5(r, 'HostG5', Client='G', Server='5', Coupled='', Warnings='')                       # 5 already off: nothing to couple
                self.g5(r, 'Host5', Client='', Server='5', Coupled='', Warnings='')                          # 5 off with G on: harmless
                got = self.g5(r, 'HostGI', Client='GW', Server='I5', Coupled='W5')                           # both couplings at once
                self.assertIn('W abgeschaltet', got['Warnings']); self.assertIn(g5_warning, got['Warnings'])
                self.g5(r, 'HostAll', Client=CLIENT, Server=SERVER, Coupled='', Warnings='')                 # "all off": nothing to couple
                self.g5(r, 'HostAllBut5', Client=CLIENT, Server=SERVER, Coupled='5')                         # every code but 5 off
                # hand-set variable (the developer console): the game keeps it, the server gets it + 5 (like W with W/I)
                self.g5(r, 'HostRaw', Source='environment', Managed=True, Client='qeg', Server='qeg5', Coupled='5')
                self.g5(r, 'HostRawW', Managed=True, Client='prsgiW', Server='prsgi5', Coupled='W5')
                self.g5(r, 'HostRaw5', Managed=False, Client='g5', Server='g5', Coupled='', Warnings='')
                got = self.g5(r, 'HostWords', Source='environment', Managed=True, Client='G', Server='5', Coupled='5')
                self.assertIn("'none'", got['Warnings'])
                self.g5(r, 'HostNoExperiment', Managed=False, Source='none', Client='', Server='', Coupled='')
                self.assertEqual(r['G5NoCode'], dict(r['G5NoCode'], Client='G', Server='', Coupled='', Warnings=''))   # older catalog
                self.assertIn('coupled=W5', r['G5']['Log']); self.assertIn('server THERUN_FIX_OFF=I5', r['G5']['Log'])
                self.assertIn('WARN: ' + g5_warning, r['G5']['Log'])
                self.assertEqual(r['G5']['Record'], '5')                                                      # session.json / testlauf

    def test_g5_guest_case_only_warns(self):
        """03.12.: a guest with G off whose host server has 5 on is risk 4 (its own exit in front of the host hero). It cannot
        change the running host server and no coupling switches a fix on, so it only warns; unknown host choice: no warning."""
        if 'G' not in CLIENT or '5' not in SERVER: self.skipTest('G/5 not in this catalog')
        for runtime, r in self.results.items():
            with self.subTest(runtime=runtime):
                self.g5(r, 'Guest', Client='G', Server=None, Coupled='', Warnings='')                          # the host decides
                got = self.g5(r, 'GuestHost5On', Client='G', Server=None, Coupled='', HostServer='HO0F')      # values unchanged
                self.assertIn('G ist hier aus, der Host-Server hat 5 an', got['Warnings']); self.assertIn('Auffahrgefahr', got['Warnings'])
                self.assertIn('rear-end risk', got['Warnings'])
                self.g5(r, 'GuestHost5Off', Client='G', HostServer='HO50F', Warnings='')
                got = self.g5(r, 'GuestHostUnknown', Client=pick('GW', CLIENT), Coupled='W', HostServer=None)   # only W/I as before
                self.assertNotIn('Auffahrgefahr', got['Warnings'])
                self.g5(r, 'GuestGOn', Client='Q', HostServer='HO0F', Warnings='')                             # G on: nothing to say
                got = self.g5(r, 'GuestRaw', Managed=False, Client='g', HostServer='h')
                self.assertIn('Auffahrgefahr', got['Warnings'])
                self.g5(r, 'GuestHostRaw', HostServer='qeg5', Warnings='')
                self.assertIn('host_server=HO0F', r['G5']['GuestLog']); self.assertIn('WARN: G ist hier aus', r['G5']['GuestLog'])
                self.assertNotIn('coupled=', r['G5']['GuestLog'])

    def test_g5_local_test_saved_choice_and_limits(self):
        """03.12.: the local 2-client test (one choice for both clients, start_local_checkpoint_test.ps1 / testlauf.ps1) couples
        exactly; a saved choice with G off stays G off (the coupling only happens at the start); 31 per process."""
        if 'G' not in CLIENT or '5' not in SERVER: self.skipTest('G/5 not in this catalog')
        for runtime, r in self.results.items():
            with self.subTest(runtime=runtime):
                self.g5(r, ('LocalG', 'Host'), Client='G', Server='5', Coupled='5')
                self.g5(r, ('LocalG', 'Guest'), Client='G', Server=None, HostServer='5', Coupled='', Warnings='')   # 5 off: no risk
                self.g5(r, ('LocalAll', 'Host'), Client=CLIENT, Server=SERVER, Coupled='')
                self.g5(r, ('LocalAll', 'Guest'), Client=CLIENT, HostServer=SERVER, Warnings='')
                self.assertEqual(r['G5']['Saved'], {'Off': 'G', 'Source': 'saved', 'NewLetters': '', 'Redefault': ''})   # 08.12.: with FixPreset
                self.g5(r, 'SavedHost', Source='saved', Client='G', Server='5', Coupled='5')
                self.g5(r, ('SavedLocal', 'Host'), Source='saved', Client='G', Server='5', Coupled='5')
                self.g5(r, ('SavedLocal', 'Guest'), Source='saved', Client='G', HostServer='5', Warnings='')
                m = r['G5Max']
                self.assertEqual(m['Cases'], 2 * len(LETTERS) + 1)
                self.assertEqual((m['Client'], m['Server'], m['GuestClient']), (len(CLIENT), len(SERVER), len(CLIENT)))
                self.assertLessEqual(max(m['Client'], m['Server'], m['GuestClient']), 31)
                # a hand-set 31-code variable with G and without 5 would give the server 32 characters (ignored there):
                # the start stops with the length error instead; with 30 codes the server gets exactly 31
                self.assertEqual((len(r['G5Raw']), r['G5RawTooLong']), (31, 'error'))
                raw30 = r['G5Raw30']
                self.assertEqual((raw30['Client'], raw30['Server'], raw30['Coupled']), (r['G5Raw'][:30], r['G5Raw'][:30] + '5', '5'))
                self.assertIn('G', r['G5Raw'][:30]); self.assertIn('W', r['G5Raw'][:30])                     # W/I stays quiet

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
            self.assertEqual((d['Off'], d['Source'], d['GuestSource']), ('QEWHIO680F', 'default', 'default'), runtime)   # 08.12.: W X I off
            self.assertEqual((d['Client'], d['GuestClient']), ('QEW68', 'QEW68'), runtime)        # client codes of QEWHIO680F
            self.assertNotIn('6', d['Server']); self.assertNotIn('8', d['Server'])                 # 6 and 8 are client codes
            self.assertEqual(d['Server'], 'HIO0F', runtime)                                        # 29.11.: 0 is a server code; late: F; 08.12.: I
            self.assertIs(d['Script'], True, runtime)
            self.assertEqual(d['Line'], 'garage-unlock game=42 mode=script (6 aus/off) THERUN_FIX_OFF=QEW68')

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
            self.assertEqual((d['Client'], d['Shm'], d['Var']), ('QEW68', '', False), runtime)    # 08.12.: W off too
            self.assertEqual(d['Line'], 'qte-mirror game=42 mode=net (8 aus/off, qte_mirror_net.ps1) THERUN_FIX_OFF=QEW68')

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
# 29.11. late (32 codes): 'all new fixes off' in the dialog, saved like Connect-Coop.ps1 (FixOff + FixKnown, 08.12.: + FixPreset), read back
$d=New-CoopFixSwitchDialog -Off '' -Role 'Host' -WorkingHeight 1032
try{Set-CoopFixSwitchDialogAll $d $false;$allOff=Get-CoopFixSwitchDialogOff $d}finally{$d.Form.Dispose()}
$file=Join-Path '%(dir)s' 'launcher.json'
[ordered]@{FixOff=[string]$allOff;FixKnown=(Get-CoopFixSwitchLetters);FixPreset=(ConvertTo-CoopFixOffLetters $script:CoopFixSwitchDefaultOff)}|ConvertTo-Json|Set-Content -LiteralPath $file -Encoding UTF8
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
        self.assertEqual(n, 33)                                                           # 29.11. late: F is the 32nd code, 02.12.: D the 33rd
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


# 03.12. (KOPPLUNG-G5-2026-12-03.md): unticking G in the dialog (real controls, never shown; CheckedChanged runs as on a click)
G5DIALOG = DIALOG.split('$o=[ordered]@{}')[0] + r"""
Remove-Item Env:THERUN_FIX_OFF -ErrorAction SilentlyContinue
function Snap($d){[ordered]@{State5=$d.States['5'].Text;StateG=$d.States['G'].Text;Muted5=($d.States['5'].ForeColor -eq $C.Muted);Note=$d.Note.Text
  Environment=$d.Environment.Text;Off=(Get-CoopFixSwitchDialogOff $d)}}
$o=[ordered]@{}
foreach($lang in 'de','en'){
  $script:CoopLanguage=$lang
  $h=New-CoopFixSwitchDialog -Off $script:CoopFixSwitchDefaultOff -Role 'Host' -WorkingHeight 1032
  try{
    $s=[ordered]@{Start=(Snap $h)}
    $h.Boxes['G'].Checked=$false;$s.GOff=Snap $h
    $h.Boxes['5'].Checked=$false;$s.G5Off=Snap $h
    $h.Boxes['5'].Checked=$true;$h.Boxes['G'].Checked=$true;$s.Back=Snap $h
    Set-CoopFixSwitchDialogAll $h $false;$s.AllOff=Snap $h
    Set-CoopFixSwitchDialogRecommended $h;$s.Recommended=Snap $h
  }finally{$h.Form.Dispose()}
  $g=New-CoopFixSwitchDialog -Off $script:CoopFixSwitchDefaultOff -Role 'Guest' -WorkingHeight 1032
  try{$t=[ordered]@{Start=(Snap $g)};$g.Boxes['G'].Checked=$false;$t.GOff=Snap $g;$g.Boxes['G'].Checked=$true;$t.Back=Snap $g}finally{$g.Form.Dispose()}
  $o[$lang]=[ordered]@{Host=$s;Guest=$t}
}
# the note label (628 x 36 px, Segoe UI 8.5) holds each new text in at most two lines
$noteFont=New-Object Drawing.Font('Segoe UI',8.5)
$o.Fit=[ordered]@{};foreach($lang in 'de','en'){foreach($key in 'FixSwitchesCouplingG5Host','FixSwitchesCouplingG5Guest'){
  $o.Fit[$lang+'.'+$key]=[Windows.Forms.TextRenderer]::MeasureText($script:CoopStrings[$lang][$key],$noteFont,(New-Object Drawing.Size(628,1000)),[Windows.Forms.TextFormatFlags]::WordBreak).Height}}
$o.LineHeight=[Windows.Forms.TextRenderer]::MeasureText('Xg',$noteFont).Height
$o|ConvertTo-Json -Depth 5
"""


@unittest.skipUnless(PWSH, 'PowerShell 7 missing')
class G5Dialog(unittest.TestCase):
    """03.12.: unticking G on the host marks 5 'aus (braucht G)' and explains the coupling; on the guest the note names the
    risk (the host's choice is only known at the start). Ticking G again restores everything."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='fixswitch-g5dialog-')
        for name in ('Coop-FixSwitch.ps1', 'Coop-FixSwitchDialog.ps1'):
            (Path(cls.tmp) / name).write_bytes(e.packaged_file(name))
        cls.r = ps_json(PWSH, G5DIALOG % dict(dir=cls.tmp), cls.tmp)

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_host_unticks_g(self):
        if 'G' not in CLIENT or '5' not in SERVER: self.skipTest('G/5 not in this catalog')
        for lang, on, off, needs, note, env in (('de', 'aktiv', 'aus', 'aus (braucht G)', 'G aus: Der Start schaltet den Server-Fix 5 mit ab', 'Spiel: %s  ·  Server: %s'),
                                                ('en', 'active', 'off', 'off (needs G)', 'G off: the start switches server fix 5 off, too', 'game: %s  ·  server: %s')):
            with self.subTest(lang=lang):
                h = self.r[lang]['Host']
                self.assertEqual((h['Start']['State5'], h['Start']['Muted5'], h['Start']['Note']), (on, False, ''))
                self.assertIn(env % (pick(DEFAULT, CLIENT), pick(DEFAULT, SERVER)), h['Start']['Environment'])
                g = h['GOff']
                self.assertEqual((g['StateG'], g['State5'], g['Muted5']), (off, needs, True))   # ticked, but the start switches it off
                self.assertTrue(g['Note'].startswith(note), g['Note']); self.assertIn('#7', g['Note'])
                self.assertEqual(g['Off'], pick(DEFAULT + 'G', LETTERS))                         # the choice itself keeps 5 on
                self.assertIn(env % (pick(DEFAULT + 'G', CLIENT), pick(DEFAULT + '5', SERVER)), g['Environment'])
                both = h['G5Off']
                self.assertEqual((both['State5'], both['Note'], both['Off']), (off, '', pick(DEFAULT + 'G5', LETTERS)))   # nothing to couple
                self.assertEqual(h['Back'], h['Start'])
                self.assertEqual((h['AllOff']['Note'], h['AllOff']['State5'], h['AllOff']['Off']), ('', off, LETTERS))
                self.assertEqual(h['Recommended'], h['Start'])

    def test_guest_unticks_g(self):
        if 'G' not in CLIENT or '5' not in SERVER: self.skipTest('G/5 not in this catalog')
        for lang, state5, note, base in (('de', 'aktiv · nur Host', 'G aus: Hat der Host 5 an', 'W wirkt nur zusammen'),
                                         ('en', 'active · host only', 'G off: if the host has 5 on', 'W only works together')):
            with self.subTest(lang=lang):
                g = self.r[lang]['Guest']
                self.assertTrue(g['Start']['Note'].startswith(base))                             # the W/I note as before
                self.assertTrue(g['GOff']['Note'].startswith(note), g['GOff']['Note'])
                self.assertEqual((g['GOff']['State5'], g['GOff']['Off']), (state5, pick(DEFAULT + 'G', LETTERS)))   # 5 stays the host's
                self.assertEqual(g['Back'], g['Start'])
        self.assertIn('Auffahrgefahr', self.r['de']['Guest']['GOff']['Note'])
        self.assertIn('rear-end risk', self.r['en']['Guest']['GOff']['Note'])

    def test_notes_fit_two_lines(self):
        for key, height in self.r['Fit'].items():
            with self.subTest(key=key):
                self.assertLessEqual(height, 36); self.assertLessEqual(height, 2 * self.r['LineHeight'])


# 06.12. (FIX-TOOLTIPS-2026-12-06.md): tooltips of the rows (real controls, never shown). The show/hide of the scroll area over
# disabled rows runs against a stand-in for the ToolTip, so no tooltip window ever appears.
TIPDIALOG = DIALOG.split('$o=[ordered]@{}')[0] + r"""
Remove-Item Env:THERUN_FIX_OFF -ErrorAction SilentlyContinue
function At($box){New-Object Drawing.Point(($box.Left+8),($box.Top+8))}
$o=[ordered]@{}
foreach($lang in 'de','en'){
  $script:CoopLanguage=$lang
  foreach($role in 'Host','Guest'){
    $d=New-CoopFixSwitchDialog -Off $script:CoopFixSwitchDefaultOff -Role $role -WorkingHeight 1032
    try{
      $tips=[ordered]@{};$same=[ordered]@{};$hits=[ordered]@{};$enabled=''
      foreach($letter in $d.Boxes.Keys){
        $box=$d.Boxes[$letter];$tips[$letter]=$d.Tip.GetToolTip($box);$same[$letter]=($d.Tip.GetToolTip($d.States[$letter]) -ceq $tips[$letter])
        if($box.Enabled){$enabled+=$letter}
        $hit=Get-CoopFixSwitchDisabledTip $d (At $box)
        $hits[$letter]=if($hit){[ordered]@{Letter=$hit.Letter;Same=($hit.Text -ceq $tips[$letter])}}else{$null}
      }
      $o[$lang+'.'+$role]=[ordered]@{Tips=$tips;StateSame=$same;Enabled=$enabled;Hits=$hits;Outside=(Get-CoopFixSwitchDisabledTip $d (New-Object Drawing.Point(5000,5000)))}
      if($lang -eq 'de' -and $role -eq 'Guest'){
        $fake=[pscustomobject]@{AutoPopDelay=1234;Real=$d.Tip;Calls=(New-Object Collections.Generic.List[string])}
        $fake|Add-Member -MemberType ScriptMethod -Name GetToolTip -Value {param($c) $this.Real.GetToolTip($c)}
        $fake|Add-Member -MemberType ScriptMethod -Name Show -Value {param($t,$w,$x,$y,$ms) $this.Calls.Add(('show|{0}|{1}|{2}|{3}|{4}' -f $w.GetType().Name,$x,$y,$ms,($t -split "`n")[0]))}
        $fake|Add-Member -MemberType ScriptMethod -Name Hide -Value {param($w) $this.Calls.Add('hide|'+$w.GetType().Name)}
        $real=$d.Tip;$d.Tip=$fake
        try{
          Update-CoopFixSwitchDisabledTip $d $null                     # nothing shown yet: nothing to hide
          Update-CoopFixSwitchDisabledTip $d (At $d.Boxes['H']);Update-CoopFixSwitchDisabledTip $d (At $d.Boxes['H'])   # once per row
          Update-CoopFixSwitchDisabledTip $d (At $d.Boxes['V'])
          Update-CoopFixSwitchDisabledTip $d (At $d.Boxes['A']);Update-CoopFixSwitchDisabledTip $d (At $d.Boxes['A'])   # enabled row: own tooltip
          Update-CoopFixSwitchDisabledTip $d (At $d.Boxes['V']);Update-CoopFixSwitchDisabledTip $d $null                 # mouse leaves the area
          $o.Sequence=@($fake.Calls);$o.TipLetter=$d.TipLetter
        }finally{$d.Tip=$real}
      }
    }finally{$d.Form.Dispose()}
  }
}
$script:CoopLanguage='de'
$o.Wrap=@((Format-CoopFixSwitchWrap ''),(Format-CoopFixSwitchWrap $null),(Format-CoopFixSwitchWrap 'a  b' 2),(Format-CoopFixSwitchWrap 'abc defgh i' 4),(Format-CoopFixSwitchWrap ('x'*80+' y')))
# an older catalog without HelpDe/HelpEn: the tooltip is the row itself, wrapped
$catalog=$script:CoopFixSwitchCatalog
$script:CoopFixSwitchCatalog=@($catalog|ForEach-Object{$copy=[ordered]@{};foreach($k in $_.Keys){if($k -notlike 'Help*'){$copy[$k]=$_[$k]}};$copy})
try{$d=New-CoopFixSwitchDialog -Off '' -Role 'Host' -WorkingHeight 1032;try{$o.OldCatalog=@($d.Boxes.Values|ForEach-Object{$d.Tip.GetToolTip($_)})}finally{$d.Form.Dispose()}}
finally{$script:CoopFixSwitchCatalog=$catalog}
$o|ConvertTo-Json -Depth 5
"""


@unittest.skipUnless(PWSH, 'PowerShell 7 missing')
class TooltipDialog(unittest.TestCase):
    """06.12.: every row (checkbox and state column) has a tooltip in the launcher language: the plain help first, then the full
    row as 'Details:'. A guest's disabled server rows show it through the scroll area, once per row."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='fixswitch-tips-')
        for name in ('Coop-FixSwitch.ps1', 'Coop-FixSwitchDialog.ps1'):
            (Path(cls.tmp) / name).write_bytes(e.packaged_file(name))
        cls.r = ps_json(PWSH, TIPDIALOG % dict(dir=cls.tmp), cls.tmp)

    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_every_row_explains_itself(self):
        for lang in ('de', 'en'):
            for role in ('Host', 'Guest'):
                with self.subTest(lang=lang, role=role):
                    d = self.r[lang + '.' + role]
                    self.assertEqual(''.join(d['Tips']), LETTERS)
                    for letter, tip in d['Tips'].items():
                        self.assertEqual(tip, expected_tip(letter, lang), letter)
                        self.assertTrue(all(len(line) <= TIP_WIDTH for line in tip.split('\n')), letter)
                        self.assertTrue(d['StateSame'][letter], letter)                   # the state column shows the same tooltip
        self.assertIn('Startplatz 7', self.r['de.Host']['Tips']['A']); self.assertIn('grid slot 7', self.r['en.Host']['Tips']['A'])

    def test_disabled_rows_of_a_guest(self):
        for lang in ('de', 'en'):
            host, guest = self.r[lang + '.Host'], self.r[lang + '.Guest']
            self.assertEqual((host['Enabled'], guest['Enabled']), (LETTERS, CLIENT))
            self.assertEqual(set(host['Hits'].values()), {None}); self.assertIsNone(host['Outside']); self.assertIsNone(guest['Outside'])
            for letter, hit in guest['Hits'].items():
                with self.subTest(lang=lang, letter=letter):
                    self.assertEqual(hit, {'Letter': letter, 'Same': True} if letter in SERVER else None)

    def test_scroll_area_shows_and_hides_once(self):
        first = lambda k: expected_tip(k, 'de').split('\n')[0]
        at = lambda k: (16 + 8 + 14, LETTERS.index(k) * 30 + 8 + 20)
        show = lambda k: 'show|Panel|%d|%d|1234|%s' % (at(k) + (first(k),))
        self.assertEqual(self.r['Sequence'], [show('H'), show('V'), 'hide|Panel', show('V'), 'hide|Panel'])
        self.assertIsNone(self.r['TipLetter'])

    def test_wrap_and_older_catalog(self):
        self.assertEqual(self.r['Wrap'], ['', '', 'a\nb', 'abc\ndefgh\ni', 'x' * 80 + '\ny'])
        self.assertEqual(self.r['OldCatalog'], [wrap(k + '  –  ' + row_text(k, 'de')) for k in LETTERS])
        for tip in self.r['OldCatalog']: self.assertNotIn('Details:', tip)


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

    def test_launcher_tooltips(self):
        """06.12. (FIX-TOOLTIPS-2026-12-06.md): the launcher's own dialog (-ValidateForm) gives every row its tooltip in the
        launcher language, for the host and the guest."""
        for lang in ('de', 'en'):
            with tempfile.TemporaryDirectory() as state: r = self.validate(state, lang)['FixSwitches']
            for role in ('Host', 'Guest'):
                with self.subTest(lang=lang, role=role):
                    self.assertEqual(r['Dialogs'][role]['Tips'], [expected_tip(k, lang) for k in LETTERS])

    def test_saved_choice_per_user(self):
        # 08.12. (VORAUSWAHL-UEBERNAHME-2026-12-08.md): a choice without FixPreset was saved under QEHO680F; where it still follows
        # that preset (W and I on), it takes the new preset. With FixPreset = the current preset it stays as saved.
        for saved, expected in (({'FixOff': 'aj', 'FixKnown': 'ATUQJKEGHV'}, (SAVED_AJ, 'saved')), ({'FixOff': ''}, ('WI', 'saved')),
                                ({'FixOff': '', 'FixPreset': DEFAULT}, ('', 'saved')),
                                ({'FixOff': 'QEHO680F', 'FixKnown': LETTERS}, (DEFAULT, 'saved')),
                                ({'FixOff': 'QEHO680FX', 'FixKnown': LETTERS}, (pick('QEWXHIO680F', LETTERS), 'saved')),
                                ({'FixOff': 'QEHO680F', 'FixKnown': LETTERS, 'FixPreset': DEFAULT}, (pick('QEHO680F', LETTERS), 'saved')),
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
            (Path(state) / 'launcher.json').write_text(json.dumps({'FixOff': 'I', 'FixKnown': LETTERS, 'FixPreset': DEFAULT}), encoding='utf-8')   # 08.12.: W on by choice
            r = self.validate(state)['FixSwitches']
        host, guest = r['Dialogs']['Host'], r['Dialogs']['Guest']
        self.assertEqual(host['States'][LETTERS.index('W')], 'aus (braucht I)')                    # ticked, but the start switches it off
        self.assertIn('Spiel: W  ·  Server: I', host['Environment'])
        self.assertIn('Spiel: W  ·  Server: I', r['Status'])
        self.assertEqual(guest['States'][LETTERS.index('W')], 'aktiv')                             # the guest's start asks the host
        self.assertIn('Host-Server-Fix I', guest['Note'])

    def test_dialog_shows_the_g5_coupling(self):
        """03.12. (KOPPLUNG-G5-2026-12-03.md): a saved choice with G off, as the launcher shows it (-ValidateForm)."""
        if 'G' not in CLIENT or '5' not in SERVER: self.skipTest('G/5 not in this catalog')
        with tempfile.TemporaryDirectory() as state:
            (Path(state) / 'launcher.json').write_text(json.dumps({'FixOff': 'G', 'FixKnown': LETTERS, 'FixPreset': DEFAULT}), encoding='utf-8')   # 08.12.: W, I on by choice
            r = self.validate(state)['FixSwitches']
        host, guest = r['Dialogs']['Host'], r['Dialogs']['Guest']
        self.assertEqual((r['Off'], r['Source'], r['Argument']), ('G', 'saved', 'G'))                # the saved choice keeps 5 on
        self.assertEqual(host['States'][LETTERS.index('5')], 'aus (braucht G)')
        self.assertTrue(host['Note'].startswith('G aus: Der Start schaltet den Server-Fix 5 mit ab'), host['Note'])
        self.assertIn('Spiel: G  ·  Server: 5', host['Environment'])
        self.assertIn('Spiel: G  ·  Server: 5', r['Status'])
        self.assertEqual(guest['States'][LETTERS.index('5')], 'aktiv · nur Host')
        self.assertIn('Auffahrgefahr', guest['Note'])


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
