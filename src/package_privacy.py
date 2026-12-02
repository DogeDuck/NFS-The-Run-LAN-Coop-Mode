"""Build lock against local personal data in packages (Review 26.11.2026, Befund 1).

A file that goes into a package as `src` (or any other package file) must not contain
- the home path of the building account (backslash, forward-slash and escaped-backslash form),
- the account name (USERNAME/USER, at least 3 characters), the machine name (COMPUTERNAME/HOSTNAME),
- a path into the account's temp folder (AppData, Local, Temp joined by slashes), or an e-mail address (except the generic noreply addresses).
Values are read from the environment at run time, never hard-coded. Text is compared case-insensitively in
UTF-8 and UTF-16LE. The lock aborts with ValueError and names only file and kind, never the found value,
so a leak is fixed in the source instead of being replaced silently.

Offline, read-only except for the copy itself. Used by build_handback_package.py (src copies, final tree check)
and verify_handback_package.py (finished zip and setup-embedded zip).
"""
import io
import os
import re
import shutil
import zipfile
from pathlib import Path, PurePath

EMAIL_OK = (b'noreply@anthropic.com', b'users.noreply.github.com', b'noreply@github.com')
EMAIL = re.compile(rb'[A-Za-z0-9._%+-]{2,}@[A-Za-z0-9-]{2,}(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?![A-Za-z0-9-])')
APPDATA_TEMP = re.compile(rb'AppData(?:\\\\|\\|/)+Local(?:\\\\|\\|/)+Temp(?:\\\\|\\|/|\b)', re.I)
# Third-party binaries carry toolchain strings (e-mail patterns); only these may be skipped, never sources.
THIRD_PARTY_PREFIXES = ('addons/',)


def needles(env=None, home=None):
    """{kind: value} of the personal values to look for; short or empty values are dropped."""
    env = os.environ if env is None else env
    home = str(Path.home() if home is None else home)
    user = env.get('USERNAME') or env.get('USER') or PurePath(home).name
    host = env.get('COMPUTERNAME') or env.get('HOSTNAME') or ''
    out = {}
    if len(PurePath(home).parts) > 1:              # never a bare drive or '/'
        back = home.replace('/', '\\')
        out.update({'home-path': back, 'home-path-fwd': back.replace('\\', '/'),
                    'home-path-escaped': back.replace('\\', '\\\\')})
    if user and len(user) >= 3: out['user-name'] = user
    if host and len(host) >= 3: out['machine-name'] = host
    return out


def find_leaks(data, env=None, home=None):
    """{kind: count} for one blob; empty dict means clean."""
    if isinstance(data, str): data = data.encode('utf-8')
    low = data.lower()
    hits = {}
    for kind, value in needles(env, home).items():
        n = sum(low.count(value.lower().encode(enc)) for enc in ('utf-8', 'utf-16-le'))
        if n: hits[kind] = n
    narrow = data.replace(b'\x00', b'') if b'\x00' in data else None     # UTF-16LE text as ASCII
    for kind, rx in (('appdata-temp', APPDATA_TEMP), ('email', EMAIL)):
        found = []
        for blob in (data, narrow) if narrow is not None else (data,):
            found += [m.group(0) for m in rx.finditer(blob)]
        if kind == 'email':
            found = [f for f in found if not any(ok in f.lower() for ok in EMAIL_OK)
                     and not f.lower().endswith((b'.ps1', b'.py', b'.cmd', b'.json'))]
        if found: hits[kind] = len(found)
    return hits


def _describe(label, hits):
    return 'privacy lock: %s contains %s' % (label, ', '.join('%s=%d' % kv for kv in sorted(hits.items())))


def check_bytes(data, label, env=None, home=None):
    hits = find_leaks(data, env, home)
    if hits: raise ValueError(_describe(label, hits))


def copy_source_checked(src, dst, env=None, home=None):
    """shutil.copy2 that aborts before copying when the source carries personal data."""
    src = Path(src)
    check_bytes(src.read_bytes(), src.name, env, home)
    return shutil.copy2(src, dst)


def _skip(rel, skip):
    rel = rel.replace('\\', '/')
    return any(rel.startswith(p) or ('/' + p) in rel for p in skip)


def scan_tree(root, skip=THIRD_PARTY_PREFIXES, env=None, home=None):
    """[(relative path, hits)] for every file below root."""
    root = Path(root); report = []
    for path in sorted(root.rglob('*')):
        if not path.is_file(): continue
        rel = path.relative_to(root).as_posix()
        if _skip(rel, skip): continue
        hits = find_leaks(path.read_bytes(), env, home)
        if path.suffix.lower() == '.zip':
            report += scan_zip(path.read_bytes(), rel, skip, env, home)
        if hits: report.append((rel, hits))
    return report


def scan_zip(blob, label='zip', skip=THIRD_PARTY_PREFIXES, env=None, home=None):
    """[(label!member, hits)] for every member, nested zips included. skip matches below the top folder too."""
    report = []
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for info in z.infolist():
            if info.is_dir() or _skip(info.filename, skip): continue
            data = z.read(info)
            if info.filename.lower().endswith('.zip'):
                report += scan_zip(data, label + '!' + info.filename, skip, env, home)
            hits = find_leaks(data, env, home)
            if hits: report.append((label + '!' + info.filename, hits))
    return report


def embedded_zips(blob):
    """End-of-central-directory records inside a setup exe -> embedded zip slices."""
    out = []
    for m in re.finditer(rb'PK\x05\x06', blob):
        eocd = m.start()
        cd_size = int.from_bytes(blob[eocd + 12:eocd + 16], 'little')
        cd_off = int.from_bytes(blob[eocd + 16:eocd + 20], 'little')
        start = eocd - cd_size - cd_off
        if start >= 0:
            out.append(blob[start:eocd + 22 + int.from_bytes(blob[eocd + 20:eocd + 22], 'little')])
    return out


def scan_setup(blob, label='setup', skip=THIRD_PARTY_PREFIXES, env=None, home=None):
    """Raw setup exe plus each embedded zip that opens."""
    report = []
    hits = find_leaks(blob, env, home)
    if hits: report.append((label + ' (raw)', hits))
    opened = 0
    for i, z in enumerate(embedded_zips(blob)):
        try:
            report += scan_zip(z, '%s[zip%d]' % (label, i), skip, env, home); opened += 1
        except zipfile.BadZipFile:
            continue
    if not opened: report.append((label, {'no-embedded-zip': 1}))
    return report


def mask_home(obj, home=None):
    """Receipt helper: the home path (any slash form, any case) -> %USERPROFILE% in every string of a JSON-like value."""
    home = str(Path.home() if home is None else home).replace('/', '\\')
    if len(PurePath(home).parts) <= 1: return obj
    forms = sorted({home.replace('\\', '\\\\'), home, home.replace('\\', '/')}, key=len, reverse=True)
    rx = re.compile('|'.join(re.escape(f) for f in forms), re.I)
    def walk(v):
        if isinstance(v, str): return rx.sub(lambda m: '%USERPROFILE%', v)
        if isinstance(v, dict): return {walk(k): walk(x) for k, x in v.items()}
        if isinstance(v, (list, tuple)): return type(v)(walk(x) for x in v)
        return v
    return walk(obj)


def assert_clean(report, what):
    if report:
        raise ValueError('privacy lock (%s): %d file(s): %s' % (what, len(report), '; '.join(
            '%s [%s]' % (where, ', '.join('%s=%d' % kv for kv in sorted(h.items()))) for where, h in report[:20])))


def assert_tree_clean(root, what=None, **kw):
    assert_clean(scan_tree(root, **kw), what or Path(root).name)


def assert_zip_clean(path, **kw):
    path = Path(path); assert_clean(scan_zip(path.read_bytes(), path.name, **kw), path.name)


def assert_setup_clean(path, **kw):
    path = Path(path); assert_clean(scan_setup(path.read_bytes(), path.name, **kw), path.name)
