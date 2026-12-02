"""pe_header_room, review H2 (Claude 29.11.2026, offline, PE-KOPF-PLATZ-2026-11-29.md).

Synthetic: a small PE32 with DOS stub, Rich header and 12 sections whose table leaves 8 bytes free; the move, every
refusal and the idempotence are checked on it, without the game.
Real: the INSTALLED client and server (read only, copy in memory; frozen_builds.installed). Once the installed client
has the moved header, the frozen EXPERIMENT_0715F pair 4330d7c0 / 458ebe3c is used instead, so the native case keeps
being tested. Nothing is written into the game folder.
Windows loader: temporary copies under outputs/ (deleted afterwards) are mapped with CreateFileMappingW(SEC_IMAGE) +
MapViewOfFile, i.e. by the kernel image loader (a 64-bit Python maps the x86 image at 0x400000; the machine mismatch is
only an informational status). Before, after and after + two appended test pairs must map with the same regions,
protections and section contents. dbghelp (ImageNtHeader / ImageDirectoryEntryToDataEx) is the second, independent
parser (pefile is not under outputs/test-libs).
"""
import ctypes
import hashlib
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import pe_adapter
import pe_header_room as hr
from pe_image_readonly import PE32

ROOT = Path(__file__).resolve().parent
GAME = Path(r'X:\EA Games\Need for Speed The Run\Need for Speed The Run')
FROZEN = {'client': '4330d7c0', 'server': '458ebe3c'}          # EXPERIMENT_0715F, installed 29.11.2026
SLOTS_AFTER = {'client': 5, 'server': 24}                       # 0x28 + 0xA0 = 0xC8 / 0x320 + 0xA0 = 0x3C0
_IMG = {}


def native(side):
    """(bytes, label) of a client/server whose header has not been moved yet."""
    if side not in _IMG:
        import frozen_builds as fb
        data, digest = fb.installed(side)
        if data is not None and hr.state(data) == 'native': _IMG[side] = data, 'installed ' + digest[:8]
        else: _IMG[side] = fb.image(FROZEN[side]), 'frozen ' + FROZEN[side]     # SkipTest without backups
    return _IMG[side]


def adapter_code(code_va, stats_va):
    """Tiny adapter body for append_adapter: mov eax,[stats]; inc eax; mov [stats],eax; ret."""
    return b'\xa1' + struct.pack('<I', stats_va) + b'\x40\xa3' + struct.pack('<I', stats_va) + b'\xc3'


def two_pairs(image):
    out = pe_adapter.append_adapter(image, adapter_code, b'.hrt1c', b'.hrt1d')[0]
    return bytes(pe_adapter.append_adapter(out, adapter_code, b'.hrt2c', b'.hrt2d')[0])


# ---------------------------------------------------------------- synthetic PE32 (DOS stub + Rich + 12 sections)
DOS = bytes.fromhex('4d5a90000300000004000000ffff0000b8000000000000004000000000000000') + bytes(28)
RICH_KEY = 0x1BADB002


def rich_header(key=RICH_KEY):
    words = [hr.DANS ^ key, key, key, key, 0x00010000 ^ key, 3 ^ key, 0x00930000 ^ key, 7 ^ key]
    return struct.pack('<8I', *words) + b'Rich' + struct.pack('<I', key)


def synthetic(count=12, lfanew=0x120, rich=True, dirs=None, debug_raw=None):
    """Valid PE32 (loads as SEC_IMAGE): SizeOfHeaders 0x400, sections of 0x200 raw bytes at 0x1000 steps."""
    soh, fa, sa = 0x400, 0x200, 0x1000
    head = bytearray(soh)
    head[:0x3C] = DOS; struct.pack_into('<I', head, 0x3C, lfanew); head[0x40:0x80] = hr.STUB
    if rich: r = rich_header(); head[0x80:0x80 + len(r)] = r
    size_of_image = sa * (count + 1)
    struct.pack_into('<4sHHIIIHH', head, lfanew, b'PE\0\0', 0x14C, count, 0x4E000000, 0, 0, 0xE0, 0x0103)
    opt = lfanew + 24
    struct.pack_into('<HBBIIIIIIIIIHHHHHHIIIIHHIIIIII', head, opt, 0x10B, 10, 0, fa, fa * (count - 1), 0, sa, sa, 2 * sa,
                     0x400000, sa, fa, 5, 1, 0, 0, 5, 1, 0, size_of_image, soh, 0, 2, 0, 0x100000, 0x1000, 0x100000,
                     0x1000, 0, 16)
    body = bytearray()
    for i in range(count):
        flags = 0x60000020 if i == 0 else 0xC0000040 if i % 2 else 0x40000040
        struct.pack_into('<8sIIIIIIHHI', head, opt + 0xE0 + 40 * i, b'.s%02d' % i, 0x180, sa * (i + 1), fa,
                         soh + fa * i, 0, 0, 0, 0, flags)
        body += hashlib.sha256(b'section %d' % i).digest() * (fa // 32)
    for index, (rva, size) in (dirs or {}).items(): struct.pack_into('<II', head, opt + 96 + 8 * index, rva, size)
    if debug_raw is not None:                      # one IMAGE_DEBUG_DIRECTORY at the start of section 1 (RVA 0x2000)
        struct.pack_into('<II', head, opt + 96 + 8 * hr.DEBUG, 2 * sa, 28)
        struct.pack_into('<IIHHIIII', body, fa, 0, 0, 0, 0, 2, 0x40, 0, debug_raw)
    return bytes(head + body)


class Synthetic(unittest.TestCase):
    def test_move_to_0x80_keeps_stub_drops_rich_and_every_section(self):
        raw = synthetic(); self.assertEqual(hr.room(raw)['slots'], 0); self.assertEqual(hr.state(raw), 'native')
        self.assertRaises(ValueError, pe_adapter.append_adapter, raw, adapter_code)        # H2 in small
        out, info = hr.make_header_room(raw)
        self.assertEqual((info['moved'], info['rich_removed'], info['new_lfanew'], info['table']), (True, True, '0x80', '0x178'))
        self.assertEqual((len(out), out[0x400:], out[:0x3C], out[0x40:0x80]), (len(raw), raw[0x400:], raw[:0x3C], hr.STUB))
        self.assertEqual(struct.unpack_from('<I', out, 0x3C)[0], 0x80)
        block = raw[0x120:0x3F8]                                   # PE signature .. end of the 12-entry table
        self.assertEqual(out[0x80:0x80 + len(block)], block)       # CheckSum is 0 in the synthetic image
        self.assertFalse(any(out[0x80 + len(block):0x400]))
        self.assertEqual(PE32(out).sections, PE32(raw).sections)
        self.assertEqual((hr.room(out)['free'], hr.room(out)['slots'], hr.state(out)), (8 + 0xA0, 4, 'moved'))
        self.assertEqual(sorted(i for i in range(len(raw)) if raw[i] != out[i])[0], 0x3C)
        self.assertTrue(all(0x3C <= i < 0x40 or 0x80 <= i < 0x3F8 for i in range(len(raw)) if raw[i] != out[i]))
        pairs = two_pairs(out)
        self.assertEqual([s['name'] for s in PE32(pairs).sections][-4:], ['.hrt1c', '.hrt1d', '.hrt2c', '.hrt2d'])
        self.assertRaises(ValueError, pe_adapter.append_adapter, pairs, adapter_code)      # 8 bytes left

    def test_move_to_0x40_drops_the_stub_too(self):
        raw = synthetic(); out, info = hr.make_header_room(raw, 0x40)
        self.assertEqual((info['new_lfanew'], info['slots_after'], out[0x40:0x44]), ('0x40', 5, b'PE\0\0'))
        self.assertEqual(out[0x400:], raw[0x400:])
        via80 = hr.make_header_room(hr.make_header_room(raw)[0], 0x40)[0]                # 0x80 first, then 0x40
        self.assertEqual(via80, out)

    def test_idempotent(self):
        out, _ = hr.make_header_room(synthetic())
        again, info = hr.make_header_room(out)
        self.assertEqual((again, info['moved'], info['new_lfanew']), (out, False, '0x80'))
        self.assertEqual(hr.make_header_room(again)[0], out)

    def test_without_rich_header(self):
        out, info = hr.make_header_room(synthetic(rich=False))
        self.assertEqual((info['moved'], info['rich_removed'], info['slots_after']), (True, False, 4))

    def test_refusals(self):
        raw = synthetic()
        cases = {
            'bound import in the header': synthetic(dirs={11: (0x300, 0x20)}),
            'import directory in the header': synthetic(dirs={1: (0x3F0, 0x14)}),
            'certificate at a header offset': synthetic(dirs={hr.SECURITY: (0x200, 0x10)}),
            'debug data in the header': synthetic(debug_raw=0x3F0),
            'byte behind the table': raw[:0x3FF] + b'\x01' + raw[0x400:],
            'unknown stub data': raw[:0xA0] + b'\x01' + raw[0xA1:],
            'damaged Rich start': raw[:0x80] + b'\0' + raw[0x81:],
            'data behind Rich': raw[:0x110] + b'\x01' + raw[0x111:],
            'non-standard stub': raw[:0x50] + b'X' + raw[0x51:],
            'PE32+ magic': raw[:0x138] + b'\x0b\x02' + raw[0x13A:],
            'AMD64 machine': raw[:0x124] + b'\x64\x86' + raw[0x126:],
            'no MZ': b'ZM' + raw[2:],
        }
        for name, image in cases.items():
            with self.subTest(name): self.assertRaises(ValueError, hr.make_header_room, image)
        self.assertRaises(ValueError, hr.make_header_room, raw, 0x60)
        self.assertEqual(hr.make_header_room(synthetic(debug_raw=0x600))[1]['moved'], True)   # debug data in a section


# ---------------------------------------------------------------- the real client and server
class Real(unittest.TestCase):
    def check_side(self, side):
        raw, label = native(side)
        out, info = hr.make_header_room(raw)
        before, after = PE32(raw), PE32(out)
        lay0, lay1 = hr.layout(raw), hr.layout(out)
        self.assertEqual((lay0['lfanew'], lay0['table']), (0x120, 0x218), label)
        self.assertEqual((info['moved'], info['rich_removed'], lay1['lfanew'], lay1['table'], lay1['end']),
                         (True, True, 0x80, 0x178, lay0['end'] - 0xA0), label)
        self.assertEqual((len(out), out[0x1000:], out[:0x3C], out[0x40:0x80]), (len(raw), raw[0x1000:], raw[:0x3C], hr.STUB))
        self.assertEqual(raw[0x40:0x80], hr.STUB, 'standard DOS stub at 0x40..0x80')
        self.assertEqual(before.sections, after.sections, label)
        self.assertEqual((lay1['dirs'], lay1['size_of_headers'], lay1['first_raw']), (lay0['dirs'], 0x1000, 0x1000))
        opt0, opt1 = lay0['opt'], lay1['opt']
        self.assertEqual(struct.unpack_from('<I', out, opt1 + 56), struct.unpack_from('<I', raw, opt0 + 56))   # SizeOfImage
        self.assertEqual(out[opt1 - 24:opt1 + 64] + out[opt1 + 68:lay1['end']], raw[opt0 - 24:opt0 + 64] + raw[opt0 + 68:lay0['end']])
        self.assertEqual(struct.unpack_from('<I', raw, opt0 + 64)[0], 0, 'CheckSum was already 0')
        self.assertFalse(any(out[lay1['end']:0x1000]))
        # 30.11.: the gain is always 0xA0; the absolute count holds for the frozen pair (an installed server with more
        # sections, e.g. 0c394aa6 with code F, has 2 slots fewer but still a native header)
        expect = SLOTS_AFTER[side] if label.startswith('frozen') else (hr.room(raw)['free'] + 0xA0) // hr.SLOT
        self.assertEqual((info['slots_after'], hr.state(out)), (expect, 'moved'), label)
        self.assertEqual(info['free_after'], info['free_before'] + 0xA0, label)
        diff = [i for i in range(0x1000) if raw[i] != out[i]]
        self.assertTrue(all(0x3C <= i < 0x40 or 0x80 <= i < lay0['end'] for i in diff), label)
        for s in before.sections:                                       # every section byte, read through each header
            if s['size']: self.assertEqual(before.read(before.base + s['rva'], s['size']), after.read(after.base + s['rva'], s['size']))
        again, info2 = hr.make_header_room(out)
        self.assertEqual((again, info2['moved']), (out, False))
        pairs = two_pairs(out)
        self.assertEqual([s['name'] for s in PE32(pairs).sections][:-4], [s['name'] for s in before.sections])
        self.assertEqual(pairs[0x1000:len(raw)], raw[0x1000:])
        from build_test_package import delta, apply
        change = delta('x', raw, out)
        self.assertTrue(all(c['Offset'] < 0x1000 for c in change['Changes']) and not change['Append'])
        self.assertEqual(apply(raw, change), out)
        return raw, out, pairs

    def test_client_two_more_pairs_after_the_move(self):
        raw, out, pairs = self.check_side('client')
        self.assertRaises(ValueError, pe_adapter.append_adapter, raw, adapter_code)        # review H2 as measured
        third = pe_adapter.append_adapter                                               # 0x28 left: no third pair
        self.assertRaises(ValueError, third, pairs, adapter_code, b'.hrt3c', b'.hrt3d')
        self.assertEqual(hr.room(pairs)['slots'], 1)

    def test_server_unchanged_contents(self):
        self.check_side('server')

    def test_dbghelp_parses_the_same_directories(self):
        if sys.platform != 'win32': self.skipTest('dbghelp is Windows only')
        dbg = ctypes.WinDLL('dbghelp')
        dbg.ImageNtHeader.restype = ctypes.c_void_p; dbg.ImageNtHeader.argtypes = [ctypes.c_void_p]
        dbg.ImageDirectoryEntryToDataEx.restype = ctypes.c_void_p
        dbg.ImageDirectoryEntryToDataEx.argtypes = [ctypes.c_void_p, ctypes.c_ubyte, ctypes.c_ushort,
                                                    ctypes.POINTER(ctypes.c_ulong), ctypes.POINTER(ctypes.c_void_p)]

        def parse(data):
            buf = ctypes.create_string_buffer(data, len(data)); base = ctypes.addressof(buf); rows = {}
            nt = dbg.ImageNtHeader(base)
            for index in range(16):
                size, sec = ctypes.c_ulong(), ctypes.c_void_p()
                p = dbg.ImageDirectoryEntryToDataEx(base, 0, index, ctypes.byref(size), ctypes.byref(sec))
                if p: rows[index] = (p - base, size.value, sec.value - base if sec.value else None)
            return nt - base, rows
        for side in ('client', 'server'):
            raw, label = native(side); out = hr.make_header_room(raw)[0]
            (nt0, d0), (nt1, d1) = parse(raw), parse(out)
            self.assertEqual((nt0, nt1), (0x120, 0x80), label)
            self.assertTrue({1, 2, 6, 9, 10, 12} <= set(d0), label)          # imports, resources, debug, TLS, load config, IAT
            self.assertEqual({k: v[:2] for k, v in d0.items()}, {k: v[:2] for k, v in d1.items()}, label)
            self.assertEqual({k: v[2] - 0xA0 for k, v in d0.items() if v[2]}, {k: v[2] for k, v in d1.items() if v[2]})


# ---------------------------------------------------------------- the Windows image loader (SEC_IMAGE)
class Loader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if sys.platform != 'win32': raise unittest.SkipTest('SEC_IMAGE needs Windows')
        from ctypes import wintypes as w
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.CreateFileW.restype = w.HANDLE
        k.CreateFileW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ctypes.c_void_p, w.DWORD, w.DWORD, w.HANDLE]
        k.CreateFileMappingW.restype = w.HANDLE
        k.CreateFileMappingW.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD, w.DWORD, w.DWORD, w.LPCWSTR]
        k.MapViewOfFile.restype = ctypes.c_void_p
        k.MapViewOfFile.argtypes = [w.HANDLE, w.DWORD, w.DWORD, w.DWORD, ctypes.c_size_t]
        k.UnmapViewOfFile.argtypes = [ctypes.c_void_p]; k.CloseHandle.argtypes = [w.HANDLE]

        class MBI(ctypes.Structure):
            _fields_ = [('BaseAddress', ctypes.c_void_p), ('AllocationBase', ctypes.c_void_p), ('AllocationProtect', w.DWORD),
                        ('PartitionId', w.WORD), ('RegionSize', ctypes.c_size_t), ('State', w.DWORD),
                        ('Protect', w.DWORD), ('Type', w.DWORD)]
        k.VirtualQuery.restype = ctypes.c_size_t
        k.VirtualQuery.argtypes = [ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
        cls.k, cls.MBI = k, MBI
        (ROOT / 'outputs').mkdir(exist_ok=True)
        cls.tmp = Path(tempfile.mkdtemp(prefix='pe-header-room-', dir=ROOT / 'outputs'))
        if GAME in cls.tmp.parents: raise AssertionError('temporary copies must never be in the game folder')

    @classmethod
    def tearDownClass(cls):
        for p in cls.tmp.glob('*'): p.unlink()
        cls.tmp.rmdir()

    def view(self, data, name, keep_from=None):
        """Map a temporary copy as SEC_IMAGE: (base, [(offset, size, state, protect, sha256 or None)], header page,
        {offset: bytes} of the readable regions at or above keep_from)."""
        path = self.tmp / (name + '.peimg'); path.write_bytes(data); k = self.k
        try:
            h = k.CreateFileW(str(path), 0x80000000, 1, None, 3, 0x80, None)            # GENERIC_READ, share read
            if h in (None, ctypes.c_void_p(-1).value): raise OSError(ctypes.get_last_error(), 'CreateFileW')
            try:
                m = k.CreateFileMappingW(h, None, 0x02 | 0x1000000, 0, 0, None)         # PAGE_READONLY | SEC_IMAGE
                if not m: raise OSError(ctypes.get_last_error(), 'CreateFileMappingW(SEC_IMAGE) refused ' + name)
                try:
                    base = k.MapViewOfFile(m, 0x4, 0, 0, 0)                               # FILE_MAP_READ
                    if not base: raise OSError(ctypes.get_last_error(), 'MapViewOfFile ' + name)
                    try:
                        regions, kept, at, mbi = [], {}, base, self.MBI()
                        while k.VirtualQuery(at, ctypes.byref(mbi), ctypes.sizeof(mbi)) and mbi.AllocationBase == base:
                            readable = mbi.State == 0x1000 and mbi.Protect & 0xEE and not mbi.Protect & 0x101
                            content = ctypes.string_at(at, mbi.RegionSize) if readable else None
                            regions.append((at - base, mbi.RegionSize, mbi.State, mbi.Protect,
                                            hashlib.sha256(content).hexdigest() if readable else None))
                            if readable and keep_from is not None and at - base >= keep_from: kept[at - base] = content
                            at += mbi.RegionSize
                        return base, regions, ctypes.string_at(base, 0x1000), kept
                    finally: k.UnmapViewOfFile(base)
                finally: k.CloseHandle(m)
            finally: k.CloseHandle(h)
        finally: path.unlink()

    def view_or_skip(self, data, name):
        try: return self.view(data, name)
        except OSError as exc: self.skipTest('the unmodified image does not map here: %s' % (exc,))

    def check(self, raw, label):
        out = hr.make_header_room(raw)[0]; pairs = two_pairs(out)
        size_of_image = struct.unpack_from('<I', raw, hr.layout(raw)['opt'] + 56)[0]
        b0, r0, h0, _ = self.view_or_skip(raw, 'before')
        b1, r1, h1, _ = self.view(out, 'after')
        b2, r2, h2, kept = self.view(pairs, 'pairs', keep_from=size_of_image)
        self.assertEqual((b0, b1, b2), (0x400000,) * 3, label)
        self.assertEqual((r0[0][:2], sum(r[1] for r in r0)), ((0, 0x1000), size_of_image), label)
        self.assertTrue(all(r[4] for r in r0), 'every page of the image is committed and readable')
        soh = hr.layout(raw)['size_of_headers']                                         # the loader maps SizeOfHeaders
        self.assertEqual((h0, h1, h2), tuple(d[:soh] + bytes(0x1000 - soh) for d in (raw, out, pairs)), 'header page')
        self.assertEqual(r1[1:], r0[1:], label)                                          # same regions, protections, bytes
        self.assertEqual(r1[0][:4], r0[0][:4])
        self.assertEqual(r2[1:len(r0)], r0[1:], label)
        new = PE32(pairs).sections[-4:]
        self.assertEqual([(r[0], r[1], r[3]) for r in r2[len(r0):]],
                         [(s['rva'], 0x1000, 0x20 if s['flags'] & 0x20000000 else 0x08) for s in new], label)
        for s in new:                         # VirtualSize bytes from the file, the rest of the page as the loader fills it
            page, vs = kept[s['rva']], s['virtual_size']
            self.assertEqual(page[:vs], pairs[s['raw']:s['raw'] + vs], s['name'])
            self.assertIn(page[vs:], (bytes(0x1000 - vs), pairs[s['raw'] + vs:s['raw'] + s['size']] + bytes(0x1000 - s['size'])))

    def test_synthetic(self):
        self.check(synthetic(), 'synthetic')

    def test_loader_rejects_broken_moved_headers(self):
        """Negative control: the SEC_IMAGE check really validates the moved header (ERROR_BAD_EXE_FORMAT 193)."""
        out = hr.make_header_room(synthetic())[0]
        self.view_or_skip(out, 'control')
        for name, at, fmt, value in (('signature', 0x80, '<2s', b'PX'), ('e_lfanew', 0x3C, '<I', 0x84),
                                     ('SizeOfImage', 0x80 + 24 + 56, '<I', 0x2000), ('NumberOfSections', 0x80 + 6, '<H', 13)):
            bad = bytearray(out); struct.pack_into(fmt, bad, at, value)
            with self.subTest(name), self.assertRaises(OSError) as ctx: self.view(bytes(bad), 'bad-' + name)
            self.assertEqual(ctx.exception.errno, 193, name)

    def test_real_client(self):
        self.check(*native('client'))

    def test_real_server(self):
        self.check(*native('server'))


if __name__ == '__main__':
    unittest.main()
