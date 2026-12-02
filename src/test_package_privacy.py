"""Build lock package_privacy (Review 26.11.2026, Befund 1). Offline, synthetic values only.

The synthetic personal values below are assembled at run time so that this file itself (it is packaged as src)
never carries a literal path, temp path or e-mail address that the lock would block.
"""
import ast
import io
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path

import package_privacy as pp

ROOT = Path(__file__).resolve().parent
B = chr(92)
USER = 'zqx' + 'user7'
HOST = 'ZQX' + 'BOX-42'
HOME = B.join(['C:', 'Users', USER])
ENV = {'USERNAME': USER, 'COMPUTERNAME': HOST}
TEMP = B.join(['App' + 'Data', 'Local', 'Temp', 'x'])
MAIL = 'jane.doe' + '@' + 'example' + '.org'


def leaks(data):
    return pp.find_leaks(data, ENV, HOME)


def zip_bytes(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items(): z.writestr(name, data)
    return buf.getvalue()


def source_lists():
    tree = ast.parse((ROOT / 'build_handback_package.py').read_text(encoding='utf-8'))
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], 'id', '') in ('HANDBACK_SOURCES', 'EXPERIMENT_SOURCES'):
            out[node.targets[0].id] = ast.literal_eval(node.value)
    return out


class Detection(unittest.TestCase):
    def test_needles_come_from_the_environment(self):
        n = pp.needles(ENV, HOME)
        self.assertEqual(n['user-name'], USER); self.assertEqual(n['machine-name'], HOST)
        self.assertEqual(n['home-path-fwd'], HOME.replace(B, '/'))
        self.assertEqual(n['home-path-escaped'], HOME.replace(B, B + B))
        self.assertEqual(pp.needles({'USERNAME': 'ab', 'COMPUTERNAME': 'pc'}, 'C:' + B), {})   # short values, bare drive

    def test_every_kind_and_form_is_found(self):
        cases = {
            'home-path': "x = r'" + HOME + B + "Downloads'",
            'home-path-fwd': 'p = "' + HOME.replace(B, '/').lower() + '/y"',
            'home-path-escaped': '"' + HOME.replace(B, B + B) + B + B + 'z"',
            'user-name': 'nick ' + USER.upper(),
            'machine-name': 'pc ' + HOST.lower(),
            'appdata-temp': 'tmp ' + TEMP,
            'email': 'mail ' + MAIL,
        }
        for kind, text in cases.items():
            with self.subTest(kind=kind):
                self.assertIn(kind, leaks(text))
                self.assertIn(kind, leaks(text.encode('utf-16-le')), 'UTF-16LE')
        self.assertIn('appdata-temp', leaks(TEMP.replace(B, '/')))
        self.assertIn('appdata-temp', leaks(TEMP.replace(B, B + B)))

    def test_clean_text_and_allowed_addresses(self):
        self.assertEqual(leaks('Path.home() / "Downloads" / "XML"; C:' + B + 'Users' + B + 'Public; %USERPROFILE%'), {})
        self.assertEqual(leaks('Co-Authored-By: Claude <' + 'noreply' + '@' + 'anthropic.com>'), {})
        self.assertEqual(leaks('1' + '@' + 'users.noreply.github.com'), {})
        self.assertEqual(leaks('Coop-Fix' + '@' + 'Switch.ps1'), {})       # script names, not addresses


class Lock(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='privacy-lock-'))

    def tearDown(self): shutil.rmtree(self.tmp, ignore_errors=True)

    def test_copy_aborts_without_value_and_without_target(self):
        src = self.tmp / 'dirty.py'; src.write_text("ROOT = r'" + HOME + B + "x'\n", encoding='utf-8')
        dst = self.tmp / 'out.py'
        with self.assertRaises(ValueError) as cm:
            pp.copy_source_checked(src, dst, ENV, HOME)
        self.assertFalse(dst.exists())
        msg = str(cm.exception)
        self.assertIn('dirty.py', msg); self.assertIn('home-path', msg)
        self.assertNotIn(USER.lower(), msg.lower())                       # never the value itself

    def test_copy_of_clean_source(self):
        src = self.tmp / 'clean.py'; src.write_text('ROOT = Path.home()\n', encoding='utf-8')
        pp.copy_source_checked(src, self.tmp / 'copy.py', ENV, HOME)
        self.assertEqual((self.tmp / 'copy.py').read_bytes(), src.read_bytes())

    def test_tree_skips_only_third_party_addons(self):
        (self.tmp / 'addons').mkdir(); (self.tmp / 'src').mkdir()
        (self.tmp / 'addons' / 'thing.asi').write_bytes(b'\x00' + MAIL.encode() + b'\x00')
        (self.tmp / 'src' / 'ok.py').write_text('x = 1\n', encoding='utf-8')
        self.assertEqual(pp.scan_tree(self.tmp, env=ENV, home=HOME), [])
        pp.assert_tree_clean(self.tmp, env=ENV, home=HOME)
        (self.tmp / 'src' / 'bad.md').write_text('host ' + HOST, encoding='utf-8')
        with self.assertRaises(ValueError): pp.assert_tree_clean(self.tmp, env=ENV, home=HOME)

    def test_zip_nested_and_setup_embedded(self):
        inner = zip_bytes({'note.txt': 'by ' + USER})
        blob = zip_bytes({'Pkg/src/a.py': 'x = 1', 'Pkg/addons/t.asi': MAIL, 'Pkg/diag.zip': inner})
        report = pp.scan_zip(blob, 'pkg.zip', env=ENV, home=HOME)
        self.assertEqual([w for w, _ in report], ['pkg.zip!Pkg/diag.zip!note.txt'])
        clean = zip_bytes({'Pkg/src/a.py': 'x = 1', 'Pkg/addons/t.asi': MAIL})
        self.assertEqual(pp.scan_setup(b'MZ' + b'\x00' * 64 + clean + b'\x00' * 16, 'setup.exe', env=ENV, home=HOME), [])
        self.assertTrue(pp.scan_setup(b'MZ' + b'\x00' * 64 + blob, 'setup.exe', env=ENV, home=HOME))
        self.assertEqual(pp.scan_setup(b'MZ no zip', 'setup.exe', env=ENV, home=HOME), [('setup.exe', {'no-embedded-zip': 1})])

    def test_mask_home_for_receipts(self):
        r = pp.mask_home({'zip': HOME + B + 'pkg.zip', 'out': [HOME.replace(B, '/').upper() + '/x'], 'n': 3}, HOME)
        self.assertEqual(r, {'zip': '%USERPROFILE%' + B + 'pkg.zip', 'out': ['%USERPROFILE%/x'], 'n': 3})


class Wiring(unittest.TestCase):
    def test_build_uses_the_lock_at_every_src_copy(self):
        s = (ROOT / 'build_handback_package.py').read_text(encoding='utf-8')
        self.assertNotIn("shutil.copy2(ROOT / name, DEST / 'src' / name)", s)
        self.assertIn("privacy.copy_source_checked(ROOT / name, DEST / 'src' / name)", s)
        self.assertIn('privacy.assert_tree_clean(DEST', s)
        lists = source_lists()
        self.assertIn('package_privacy.py', lists['HANDBACK_SOURCES'])          # src copy of build/verify imports it
        self.assertIn('race_team_finish_scope.py', lists['EXPERIMENT_SOURCES'])

    def test_verify_has_privacy_step(self):
        s = (ROOT / 'verify_handback_package.py').read_text(encoding='utf-8')
        self.assertIn('privacy.assert_zip_clean(archive)', s); self.assertIn('privacy.assert_setup_clean(exe)', s)

    def test_all_package_sources_pass_the_lock_now(self):
        """The real lock with the real environment over every src file of the next 0.7.14/experiment build."""
        lists = source_lists(); bad = {}
        for name in lists['HANDBACK_SOURCES'] + lists['EXPERIMENT_SOURCES']:
            path = ROOT / name
            self.assertTrue(path.is_file(), name)
            hits = pp.find_leaks(path.read_bytes())
            if hits: bad[name] = sorted(hits)                                  # kinds only, never values
        self.assertEqual(bad, {})


if __name__ == '__main__':
    unittest.main()
