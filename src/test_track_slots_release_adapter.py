"""Unicorn: X release follow (track_slots_release_adapter) with the real stub bytes, the REAL native EF1AC0 bytes
(spawner onEvent 0x32EDC051 -> EF1AFF call) of the R2/package client, the X stub (generated, and the bytes of the
installed client when it is there), mocked game objects and a recording EF0EE0. Reproduces the live 07.12. counters
(2.5: swallowed 0, releases 0, latch kept) without the fix and shows the release with it."""
import os, struct, unittest, uuid
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
import start_grid_alias_adapter as f1
import start_grid_slots
import track_slots_adapter as ts
import track_slots_release_adapter as r

CODE, STATS = 0x2C00000, 0x2C10000
HEAP, RET, STACK = 0x5000000, 0x6000000, 0x7000000
GLOBALS = 0x2880000
IAT_PAGE = f1.GETENV_IAT & ~0xFFF
GETENV, TICKFN, TICKVAR = RET + 0x100, RET + 0x200, RET + 0x300
LOG, LOGPTR = RET + 0x800, RET + 0x7F0
EVT_BACK = RET + 0x40
BACK = 0xEF21DC                                     # return address of the CALL at EF21D7
RELEASE_EVENT = 0x32EDC051
SLOT = {race: sp for race, _c, _p, sp in start_grid_slots.SLOTS}
CHAL = {race: c for race, c, _p, _sp in start_grid_slots.SLOTS}
GRID = start_grid_slots.STARTGRID_ORDER                # #1 .. #12
EXE = r'X:\EA Games\Need for Speed The Run\Need for Speed The Run\Need For Speed The Run.exe'
INSTALLED = dict(code=0x2BC1000, stats=0x2BC2000, original=0x2BA8340)   # 5507e4f9 (v0.7.17-TEST), X after the G wrapper

_IMG = {}


def images():
    if not _IMG:
        import build_cutscene_night_candidate as cand, build_handback_package as pkg
        _IMG['r2'] = cand.build_client(cand.base('client'))[0]
        _IMG['pkg'] = pkg.client_image(_IMG['r2'])[0]
    return _IMG


def native_ef1ac0():
    from pe_image_readonly import PE32
    return PE32(images()['pkg']).read(r.EF1AC0, 0x48)


class Rig:
    """One host client: own car E on #1 (spawner X), the race's solo slot, other human #2, #6."""

    def __init__(self, race='2.5', mode=ts.INTRO, env='HOST', release_mode=r.FOLLOW, patched=True, installed=None):
        u = self.u = Uc(UC_ARCH_X86, UC_MODE_32)
        if installed:
            self.code, self.stats, self.original = installed['code'], installed['stats'], installed['original']
        else:
            self.code, self.stats, self.original = CODE, STATS, ts.SPNFIX
        self.rel = self.code + r.RELEASE_OFFSET
        code_size = min(0x2000, self.stats - self.code) if self.stats > self.code else 0x2000
        pages = {self.code: code_size, self.stats: 0x1000, HEAP: 0x100000, GLOBALS: 0x10000, RET: 0x1000,
                 STACK: 0x10000, 0xEF0000: 0x3000, IAT_PAGE: 0x1000, self.original & ~0xFFF: 0x1000}
        for base, size in pages.items(): u.mem_map(base, size)
        if installed:
            u.mem_write(self.code, installed['xcode']); stats = bytearray(installed['xstats'])
            stats += bytes(r.STATS_SIZE - len(stats)); struct.pack_into('<I', stats, ts.MODE, mode)
            struct.pack_into('<I', stats, r.REL_MODE, release_mode); u.mem_write(self.stats, bytes(stats))
        else:
            u.mem_write(self.code, ts.make_code(self.code, self.stats, self.original))
            u.mem_write(self.stats, r.stats_init(mode, release_mode))
        u.mem_write(self.rel, r.make_code(self.rel, self.stats))
        ef1ac0 = installed['ef1ac0'] if installed else native_ef1ac0()
        u.mem_write(r.EF1AC0, ef1ac0)
        if patched: u.mem_write(r.SITE, b'\xe8' + struct.pack('<i', self.rel - r.SITE - 5))
        # recording EF0EE0: log ecx, clear bits 2|4 like the native release, clobber xmm0, ret
        u.mem_write(r.EF0EE0, b'\xa1' + struct.pack('<I', LOGPTR) + b'\x89\x08\x83\x05' + struct.pack('<I', LOGPTR)
                    + b'\x04\x80\xa1\x60\x07\x00\x00\xf9\x0f\x57\xc0\xc3')
        self.d(LOGPTR, LOG)
        for addr in (ts.EF1B10, self.original, BACK, EVT_BACK): u.mem_write(addr, b'\xf4')
        self.d(f1.GETENV_IAT, GETENV); self.env = env
        u.hook_add(UC_HOOK_CODE, self._getenv, begin=GETENV, end=GETENV)
        u.mem_write(TICKFN, b'\xa1' + struct.pack('<I', TICKVAR) + b'\xb9\x99\x99\x00\x00\xba\x77\x77\x00\x00\xc3')
        self.d(ts.TICK_IAT, TICKFN); self.tick(100000)
        self.entries = []
        u.hook_add(UC_HOOK_CODE, self._entry, begin=r.EF0EE0, end=r.EF0EE0)
        self.next = HEAP
        online = self.alloc(0x100); self.w(online + 8, b'\0'); self.d(online + 0xA4, 3); self.d(ts.ONLINE, online)
        self.online = online
        self.chal_holder = self.alloc(0x20); self.set_challenge(CHAL[race]); self.d(ts.CHALLENGE, self.chal_holder)
        self.V = self.alloc(0x1200); self.d(self.V, ts.VEHICLE_VT)
        self.E = self.new_car()
        self.own = self.spawner(GRID[0], [self.alloc(0x40), self.E]); self.d(self.E + ts.OWN_SPAWNER, self.own)
        self.solo = self.spawner(SLOT[race], [self.alloc(0x40)])
        self.other = self.spawner(GRID[1], [self.alloc(0x40)])
        self.six = self.spawner(GRID[5], [self.alloc(0x40)])
        self.player = self.alloc(0x400); self.d(self.player + 0x318, self.E)
        local = self.alloc(0x100); self.d(local + 0xBC, self.player); self.d(ts.LOCAL, local)

    # ---- helpers
    def _getenv(self, emu, pc, size, data):
        sp = emu.reg_read(UC_X86_REG_ESP); back, name, out, n = struct.unpack('<4I', emu.mem_read(sp, 16))
        value = self.env.encode(); emu.mem_write(out, value + b'\0')
        emu.reg_write(UC_X86_REG_EAX, len(value)); emu.reg_write(UC_X86_REG_ESP, sp + 16); emu.reg_write(UC_X86_REG_EIP, back)

    def _entry(self, emu, pc, size, data):
        regs = (UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_EBX, UC_X86_REG_ESP, UC_X86_REG_EBP,
                UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EFLAGS, UC_X86_REG_XMM0, UC_X86_REG_XMM1)
        self.entries.append(tuple(emu.reg_read(x) for x in regs))

    def alloc(self, n):
        p = self.next; self.next += (n + 0x40) & ~0xF; return p
    def w(self, addr, b): self.u.mem_write(addr, b)
    def d(self, addr, v): self.u.mem_write(addr, struct.pack('<I', v))
    def r(self, addr): return struct.unpack('<I', self.u.mem_read(addr, 4))[0]
    def stat(self, off): return self.r(self.stats + off)
    def tick(self, ms): self.d(TICKVAR, ms & 0xFFFFFFFF)
    def set_challenge(self, guid):
        p = self.alloc(0x40); self.w(p, guid.bytes_le); self.d(self.chal_holder + 0x10, p + 0x10)
    def new_car(self):
        e = self.alloc(0x400); self.d(e, ts.ENTITY_VT); self.d(e + 0xE4, self.V); return e
    def registered(self, spawner, on=True): self.d(spawner + r.REGISTERED, 4 if on else 0)
    def is_registered(self, spawner): return bool(self.r(spawner + r.REGISTERED) & 4)
    def log(self): return [self.r(a) for a in range(LOG, self.r(LOGPTR), 4)]

    def spawner(self, guid, entries):
        s = self.alloc(0x800); self.d(s, ts.SPAWNER_VT)
        data = self.alloc(0x40); self.w(data, guid.bytes_le); self.d(s + 0x14, data + 0x10)
        vec = self.alloc(4 * len(entries))
        for i, e in enumerate(entries): self.d(vec + 4 * i, e)
        self.d(s + 0x5C, vec); self.d(s + 0x60, vec + 4 * len(entries)); return s

    def track(self, spawner):
        """Property frame at EF21D7 -> ('EF1B10' | 'original', ECX) or ('swallowed', None); EF1B10 registers X."""
        u = self.u
        regs = {UC_X86_REG_EBX: spawner, UC_X86_REG_EDX: 0x2222, UC_X86_REG_ESI: 0x3333, UC_X86_REG_EDI: 0x4444,
                UC_X86_REG_EBP: 0x5555, UC_X86_REG_EAX: 0x6666}
        for k, v in regs.items(): u.reg_write(k, v)
        sp = STACK + 0x8000; self.d(sp, BACK); self.d(sp + 4, 0x7777)
        u.reg_write(UC_X86_REG_ECX, spawner); u.reg_write(UC_X86_REG_ESP, sp); u.reg_write(UC_X86_REG_EFLAGS, 0x202)
        u.emu_start(self.code, 0, count=5000)
        pc = u.reg_read(UC_X86_REG_EIP) - 1
        if pc == BACK: return 'swallowed', None
        ecx = u.reg_read(UC_X86_REG_ECX)
        if pc == ts.EF1B10: self.registered(ecx); return 'EF1B10', ecx         # EF0D80: [X+760] |= 4
        assert pc == self.original, hex(pc)
        return 'original', ecx

    def release(self, spawner, event=RELEASE_EVENT):
        """Spawner event through the REAL EF1AC0 bytes; returns the EF0EE0 log of this call."""
        u = self.u; before = len(self.log())
        ev = self.alloc(0x10); self.d(ev + 4, event)
        regs = {UC_X86_REG_EBX: 0x1111, UC_X86_REG_EDX: 0x2222, UC_X86_REG_ESI: 0x3333, UC_X86_REG_EDI: 0x4444,
                UC_X86_REG_EBP: 0x5555, UC_X86_REG_EAX: 0x6666}
        for k, v in regs.items(): u.reg_write(k, v)
        sp = STACK + 0x9000; self.d(sp, EVT_BACK); self.d(sp + 4, ev)
        u.reg_write(UC_X86_REG_ECX, spawner); u.reg_write(UC_X86_REG_ESP, sp); u.reg_write(UC_X86_REG_EFLAGS, 0x246)
        u.reg_write(UC_X86_REG_XMM0, 0x1234); u.reg_write(UC_X86_REG_XMM1, 0x5678)
        u.emu_start(r.EF1AC0, 0, count=5000)
        assert u.reg_read(UC_X86_REG_EIP) - 1 == EVT_BACK
        assert u.reg_read(UC_X86_REG_ESP) == sp + 8                             # ret 4
        assert (u.reg_read(UC_X86_REG_EBX), u.reg_read(UC_X86_REG_ESI), u.reg_read(UC_X86_REG_EDI),
                u.reg_read(UC_X86_REG_EBP)) == (0x1111, 0x3333, 0x4444, 0x5555)
        return self.log()[before:]


def intro(g, frames=3):
    """2.5 intro as measured: PlayerCar frames on the solo slot only (no own-slot frame, see module docstring)."""
    for _ in range(frames):
        assert g.track(g.solo) == ('EF1B10', g.own)


class Live0712(unittest.TestCase):
    def test_without_fix_the_host_car_stays_registered(self):              # [L] swallowed 0, releases 0, latch set
        g = Rig('2.5', patched=False)
        intro(g, 50)
        self.assertEqual(g.release(g.solo), [g.solo])                       # #7 release: no-op on the empty #7
        self.assertEqual(g.release(g.six), [g.six])
        self.assertTrue(g.is_registered(g.own))                             # X never released
        self.assertEqual((g.stat(ts.REDIRECT), g.stat(ts.SWALLOWED), g.stat(ts.RELEASES)), (50, 0, 0))
        self.assertEqual((g.stat(ts.LATCH_E), g.stat(ts.LATCH_X)), (g.E, g.own))

    def test_with_fix_the_release_follows_the_solo_slot(self):
        for race in ('2.5', '6.1', '6.21'):
            with self.subTest(race=race):
                g = Rig(race)
                intro(g, 5)
                self.assertEqual(g.release(g.solo), [g.own, g.solo])        # EF0EE0(X) first, then native #7
                self.assertFalse(g.is_registered(g.own))
                self.assertEqual((g.stat(r.REL_MATCHED), g.stat(r.REL_FOLLOWED), g.stat(r.REL_LAST_X)), (1, 1, g.own))
                self.assertEqual((g.stat(ts.RELEASES), g.stat(ts.RELEASED_E), g.stat(ts.LATCH_E)), (1, g.E, 0))
                self.assertEqual(g.stat(ts.RELEASED_CHAL), g.r(g.chal_holder + 0x10))
                self.assertEqual(g.track(g.solo), ('original', g.solo))     # trailing frame: no re-grab
                self.assertEqual(g.release(g.solo), [g.solo])                # second report (EventSync): native only
                self.assertEqual(g.stat(r.REL_FOLLOWED), 1)


class Guards(unittest.TestCase):
    def test_not_latched_or_other_slot_is_native(self):
        g = Rig('2.5', mode=ts.DEFAULT_MODE)                                # INTRO off: X never latches
        self.assertEqual(g.track(g.solo), ('original', g.solo))
        self.assertEqual(g.release(g.solo), [g.solo]); self.assertEqual(g.stat(r.REL_MATCHED), 0)
        g = Rig('2.5', env='GUEST')                                         # guest: X is host-only
        self.assertEqual(g.track(g.solo), ('original', g.solo))
        self.assertEqual(g.release(g.solo), [g.solo]); self.assertEqual(g.stat(r.REL_MATCHED), 0)
        g = Rig('2.5'); intro(g)
        for other in (g.six, g.other):                                      # #6 release, other human
            self.assertEqual(g.release(other), [other])
        self.assertEqual(g.stat(r.REL_MATCHED), 0); self.assertTrue(g.is_registered(g.own))
        self.assertEqual(g.release(g.own), [g.own])                         # X's own release stays native
        self.assertEqual((g.stat(r.REL_MATCHED), g.stat(ts.LATCH_E)), (0, g.E))

    def test_x_already_released_closes_the_run(self):                     # 6.1: own-slot release came first
        g = Rig('6.1'); intro(g)
        self.assertEqual(g.release(g.own), [g.own]); self.assertFalse(g.is_registered(g.own))
        self.assertEqual(g.release(g.solo), [g.solo])
        self.assertEqual((g.stat(r.REL_ALREADY), g.stat(r.REL_FOLLOWED), g.stat(ts.RELEASES), g.stat(ts.LATCH_E)),
                         (1, 0, 1, 0))
        self.assertEqual(g.track(g.solo), ('original', g.solo))

    def test_stale_latch_is_left_alone(self):
        g = Rig('2.5'); intro(g)
        g.set_challenge(CHAL['2.5'])                                        # retry: new challenge data
        self.assertEqual(g.release(g.solo), [g.solo]); self.assertEqual(g.stat(r.REL_SKIPPED), 1)
        self.assertEqual(g.stat(ts.LATCH_E), g.E)
        g = Rig('2.5'); intro(g)
        g.d(g.player + 0x318, g.new_car())                                  # new own car entity
        self.assertEqual(g.release(g.solo), [g.solo]); self.assertEqual(g.stat(r.REL_SKIPPED), 1)
        g = Rig('2.5'); intro(g)
        g.d(g.E + ts.OWN_SPAWNER, g.other)                                  # car moved to another spawner
        self.assertEqual(g.release(g.solo), [g.solo]); self.assertEqual(g.stat(r.REL_SKIPPED), 1)
        g = Rig('2.5'); intro(g)
        g.d(g.own + 0x60, g.r(g.own + 0x5C) + 4)                            # X no longer holds E
        self.assertEqual(g.release(g.solo), [g.solo]); self.assertEqual(g.stat(r.REL_SKIPPED), 1)
        g = Rig('2.5'); intro(g)
        g.w(g.online + 8, b'\1')                                            # left the LAN session
        self.assertEqual(g.release(g.solo), [g.solo]); self.assertEqual(g.stat(r.REL_SKIPPED), 1)
        self.assertTrue(g.is_registered(g.own))

    def test_release_modes(self):
        g = Rig('2.5', release_mode=r.OFF); intro(g)
        self.assertEqual(g.release(g.solo), [g.solo])
        self.assertEqual((g.stat(r.REL_CALLS), g.stat(r.REL_MATCHED)), (1, 0)); self.assertTrue(g.is_registered(g.own))
        g = Rig('2.5', release_mode=r.COUNT_ONLY); intro(g)
        self.assertEqual(g.release(g.solo), [g.solo])
        self.assertEqual((g.stat(r.REL_WOULD), g.stat(ts.RELEASES), g.stat(ts.LATCH_E)), (1, 0, g.E))

    def test_retry_regrabs_and_is_released_again(self):
        g = Rig('2.5'); intro(g); g.release(g.solo)
        g.tick(100000 + 60000)                                              # retry: intro plays again (> 8 s)
        self.assertEqual(g.track(g.solo), ('EF1B10', g.own)); self.assertEqual(g.stat(ts.REARMS), 1)
        self.assertEqual(g.release(g.solo), [g.own, g.solo]); self.assertEqual(g.stat(ts.RELEASES), 2)


class Abi(unittest.TestCase):
    def test_native_release_sees_the_callers_state(self):
        ref = Rig('2.5', patched=False); intro(ref); ref.release(ref.solo)
        for mode in (r.FOLLOW, r.OFF, r.COUNT_ONLY):
            g = Rig('2.5', release_mode=mode); intro(g); g.release(g.solo)
            native = g.entries[-1]
            self.assertEqual(native[1], g.solo)
            # registers, flags, esp and xmm0/xmm1 at EF0EE0(R) equal the unpatched run (ecx = R differs by object only)
            self.assertEqual(native[0:1] + native[2:], ref.entries[-1][0:1] + ref.entries[-1][2:], mode)
        g = Rig('2.5'); intro(g); g.release(g.solo)
        self.assertEqual(g.entries[0][1], g.own)
        self.assertEqual(g.entries[0][4] & 0xF, 0xC)                       # call inside the aligned FXSAVE frame


class Anchors(unittest.TestCase):
    def test_combined_build_equals_x_plus_the_link(self):
        from pe_image_readonly import PE32
        for key in ('r2', 'pkg'):
            raw = images()[key]
            out, info = r.patch_client_with_release(raw)
            plain, pinfo = ts.patch_client(raw, mode=ts.INTRO)
            self.assertEqual((info['code'], info['stats'], info['original']), (pinfo['code'], pinfo['stats'], pinfo['original']))
            pe, pp = PE32(out), PE32(plain); code, stats = int(info['code'], 16), int(info['stats'], 16)
            self.assertEqual(pe.read(ts.SITE, 5), pp.read(ts.SITE, 5))
            self.assertEqual(pe.read(r.SITE, 5), b'\xe8' + struct.pack('<i', code + r.RELEASE_OFFSET - r.SITE - 5))
            self.assertEqual(pp.read(r.SITE, 5), r.SITE_BYTES)
            x = ts.make_code(code, stats, int(info['original'], 16))
            self.assertEqual(pe.read(code, len(x)), x)
            rel = r.make_code(code + r.RELEASE_OFFSET, stats)
            self.assertEqual(pe.read(code + r.RELEASE_OFFSET, len(rel)), rel)
            self.assertEqual(pe.read(stats, ts.STATS_SIZE), ts.stats_init(ts.INTRO))
            self.assertEqual(pe.read(stats + r.REL_MODE, 4), struct.pack('<I', r.FOLLOW))
            secs = {s['name']: s for s in pe.sections}; psecs = {s['name']: s for s in pp.sections}
            self.assertEqual(secs['.trkslt']['rva'], psecs['.trkslt']['rva'])
            self.assertEqual(secs['.trksls']['rva'], psecs['.trksls']['rva'])
            self.assertLessEqual(secs['.trkslt']['virtual_size'], 0x1000)
            with self.assertRaises(ValueError): r.patch_client_with_release(out)

    def test_native_anchors(self):
        from pe_image_readonly import PE32
        for key in ('r2', 'pkg'):
            pe = PE32(images()[key]); r.check_anchors(pe); self.assertEqual(r.release_original(pe), r.EF0EE0)
        self.assertEqual(r.SITE_BYTES, bytes.fromhex('e8dcf3ffff'))
        self.assertLess(len(ts.make_code(CODE, STATS)), r.RELEASE_OFFSET)
        self.assertLessEqual(r.RELEASE_OFFSET + len(r.make_code(CODE + r.RELEASE_OFFSET, STATS)), 0x1000)


@unittest.skipUnless(os.path.exists(EXE), 'installed client not present')
class InstalledClient(unittest.TestCase):
    """The installed v0.7.17-TEST client (read only): its X is exactly ts.make_code; the release stub works with those bytes."""

    @classmethod
    def setUpClass(cls):
        from pe_image_readonly import PE32
        import frozen_builds                       # 08.12.: v0.7.18-TEST is installed now; these tests keep the 0.7.17-TEST client 5507e4f9 (frozen_builds)
        raw = frozen_builds.image('5507e4f9')
        cls.pe = PE32(raw)
        cls.installed = dict(INSTALLED, xcode=cls.pe.read(INSTALLED['code'], 0x510),
                             xstats=cls.pe.read(INSTALLED['stats'], ts.STATS_SIZE), ef1ac0=cls.pe.read(r.EF1AC0, 0x48))

    def test_installed_x_is_the_generator_and_ef1aff_is_native(self):
        pe = self.pe
        if pe.read(ts.SITE, 5)[0] != 0xE8: self.skipTest('EF21D7 not a call')
        self.assertEqual(self.installed['xcode'], ts.make_code(INSTALLED['code'], INSTALLED['stats'], INSTALLED['original']))
        self.assertEqual(pe.read(r.SITE, 5), r.SITE_BYTES); r.check_anchors(pe)
        self.assertEqual(self.installed['ef1ac0'], native_ef1ac0())

    def test_live_state_and_fix_on_the_installed_x_bytes(self):
        g = Rig('2.5', installed=self.installed, patched=False)
        intro(g, 20); g.release(g.solo)
        self.assertEqual((g.stat(ts.SWALLOWED), g.stat(ts.RELEASES), g.stat(ts.LATCH_E)), (0, 0, g.E))
        self.assertTrue(g.is_registered(g.own))                             # = the live picture of 07.12.
        g = Rig('2.5', installed=self.installed)
        intro(g, 20)
        self.assertEqual(g.release(g.solo), [g.own, g.solo]); self.assertFalse(g.is_registered(g.own))
        self.assertEqual(g.track(g.solo), ('original', g.solo))             # installed X chains to the G wrapper
        self.assertEqual((g.stat(ts.RELEASES), g.stat(r.REL_FOLLOWED)), (1, 1))


if __name__ == '__main__':
    unittest.main()
