"""Unicorn: real setTimedGhost 691C70 and real per-frame ghost logic 6917A0..69180B with the no-blink stubs."""
import struct, unittest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
from offline_test_images import image
from pe_image_readonly import PE32
import build_cutscene_night_candidate as cand
import coop_hud_adapter as hud
import ghost_noblink_adapter as a

CODE, DATA, H, STACK, RET = 0x5000000, 0x5100000, 0x5200000, 0x5300000, 0x5400000
V = H + 0x1000
LAYER_PC = 0x69180B


class GhostNoBlink(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pe = PE32(image('client', 'integrated'))
        cls.r2 = PE32(cand.build_client(cand.base('client'))[0])

    def machine(self, patched=True, online=True):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        for p in (0x691000, 0x2300000, 0x2800000):
            u.mem_map(p, 0x1000 if p == 0x691000 else 0x100000)
        for base, size in ((CODE, 0x1000), (DATA, 0x1000), (H, 0x10000), (STACK, 0x10000), (RET, 0x1000)): u.mem_map(base, size)
        u.mem_write(0x691000, self.pe.read(0x691000, 0x1000)); u.mem_write(a.THREE, self.pe.read(a.THREE, 4))
        if patched:
            u.mem_write(CODE, a.make_code(CODE, DATA))
            s, t = a.stubs(CODE)
            u.mem_write(a.SET_SITE, a.site_patch(a.SET_SITE, s)); u.mem_write(a.TICK_SITE, a.site_patch(a.TICK_SITE, t))
        put = lambda at, *v: u.mem_write(at, struct.pack('<%dI' % len(v), *v))
        g = H + 0xF000
        put(hud.ONLINE, g if online else 0); u.mem_write(g + 8, b'\0'); put(g + 0xA4, 3)
        put(hud.MODE, H + 0xF800); put(H + 0xF804, 2)
        self.u, self.put = u, put
        return u

    def set_timed(self, on):
        u = self.u; esp = STACK + 0x8000; self.put(esp, RET, 1 if on else 0)
        u.reg_write(UC_X86_REG_ESP, esp); u.reg_write(UC_X86_REG_ECX, V)
        u.emu_start(a.SET_SITE, RET, count=500)
        self.assertEqual(u.reg_read(UC_X86_REG_ESP), esp + 8)

    def frame(self, dt=1 / 30):
        u = self.u; esp = STACK + 0x8000
        self.put(esp, RET, 0); u.mem_write(esp + 8, struct.pack('<f', dt))   # ret, arg1, arg2 = dt
        u.reg_write(UC_X86_REG_ESP, esp); u.reg_write(UC_X86_REG_ECX, V)
        got = {}
        def hook(emu, pc, size, d):
            if pc == LAYER_PC: got['bl'] = emu.reg_read(UC_X86_REG_BL); emu.emu_stop()
        h = u.hook_add(UC_HOOK_CODE, hook); u.emu_start(0x6917A0, 0, count=500); u.hook_del(h)
        return got['bl'], u.mem_read(V + a.AE2, 1)[0], u.mem_read(V + a.AE3, 1)[0]

    def ghost_frames(self, n):
        return [self.frame()[0] for _ in range(n)]

    def test_sites_native_and_r2meme(self):
        for at, orig in ((a.SET_SITE, a.SET_ORIGINAL), (a.TICK_SITE, a.TICK_ORIGINAL)):
            self.assertEqual(self.pe.read(at, 7), orig); self.assertEqual(self.r2.read(at, 7), orig)

    def test_native_timed_ghost_uses_ae2(self):
        self.machine(patched=False); self.set_timed(True)
        bl, ae2, ae3 = self.frame(); self.assertEqual((bl, ae2, ae3), (1, 1, 0))

    def test_lan_timed_ghost_becomes_ae3_for_ghost_seconds(self):
        self.machine(); self.set_timed(True)
        self.assertEqual((self.u.mem_read(V + a.AE2, 1)[0], self.u.mem_read(V + a.AE3, 1)[0]), (0, a.OURS))
        self.assertEqual(struct.unpack('<f', self.u.mem_read(V + a.TIMER, 4))[0], a.GHOST_SECONDS)
        n = int(a.GHOST_SECONDS * 30)
        frames = self.ghost_frames(n + 5)                    # GHOST_SECONDS at 30 fps, plus a few
        self.assertTrue(all(frames[:n - 5]), 'ghost layer during GHOST_SECONDS')
        self.assertEqual(frames[-1], 0)
        self.assertEqual(self.frame()[1:], (0, 0))           # AE2 never set, AE3 cleared
        self.assertEqual(struct.unpack('<3I', self.u.mem_read(DATA, 12))[:2], (1, 1))

    def test_off_from_network_writer_keeps_our_ghost(self):
        # live 17.11.: the network writer 12E82EE calls setTimedGhost(0) after every send -> our 3 s ghost survives
        self.machine(); self.set_timed(True)
        for _ in range(30): self.set_timed(False); self.frame()
        self.assertEqual(self.u.mem_read(V + a.AE3, 1)[0], a.OURS)
        self.assertEqual(struct.unpack('<I', self.u.mem_read(DATA + a.KEPT, 4))[0], 30)
        n = int(a.GHOST_SECONDS * 30) - 30
        frames = self.ghost_frames(n + 5)                     # ~1 s gone
        self.assertTrue(all(frames[:n - 5])); self.assertEqual(frames[-1], 0)
        self.machine(); self.set_timed(False); self.assertEqual(self.frame(), (0, 0, 0))   # plain off stays native

    def test_vehicle_reset_after_conversion_is_reasserted(self):
        # live 17.11.: Select -> setTimedGhost(1), then vehicle reset 69E480 writes AE3 = 0 (69E59C), B00 stays
        self.machine(); self.set_timed(True); self.u.mem_write(V + a.AE3, b'\0')
        bl, ae2, ae3 = self.frame()
        self.assertEqual((bl, ae2, ae3), (1, 0, a.OURS))
        self.assertEqual(struct.unpack('<I', self.u.mem_read(DATA + a.REASSERTED, 4))[0], 1)
        n = int(a.GHOST_SECONDS * 30)
        frames = self.ghost_frames(n + 5)
        self.assertTrue(all(frames[:n - 5])); self.assertEqual(frames[-1], 0)
        self.assertEqual(self.frame()[1:], (0, 0))

    def test_no_reassert_offline_or_for_native_leftovers(self):
        # singleplayer: a native AE2 ended early by 699997 leaves B00 > 0 - must stay native (no ghost)
        self.machine(online=False); self.u.mem_write(V + a.TIMER, struct.pack('<f', 2.0))
        self.assertEqual(self.frame(), (0, 0, 0))
        self.machine(); self.u.mem_write(V + a.AE3, b'\1'); self.u.mem_write(V + a.TIMER, struct.pack('<f', 2.0))
        self.assertEqual(self.frame()[2], 1)                                      # someone else's permanent ghost kept

    def test_permanent_ghost_kept(self):
        self.machine(); self.u.mem_write(V + a.AE3, b'\1'); self.set_timed(True)
        self.assertEqual(self.u.mem_read(V + a.AE3, 1)[0], 1); self.assertEqual(self.u.mem_read(V + a.AE2, 1)[0], 0)

    def test_offline_native(self):
        self.machine(online=False); self.set_timed(True)
        self.assertEqual(self.frame()[1:], (1, 0))

    def test_inline_tick_preserves_simd_registers_before_native_continuation(self):
        for marker in (0,1,a.OURS):
            u=self.machine();u.mem_write(V+a.AE3,bytes([marker]))
            u.mem_write(V+a.TIMER,struct.pack('<f',3.0))
            sp=STACK+0x8000;self.put(sp,RET,0);u.mem_write(sp+8,struct.pack('<f',1/30))
            u.reg_write(UC_X86_REG_ESP,sp-0xC) # native6917A0 prologue pushes3registers
            u.reg_write(UC_X86_REG_ESI,V)
            expected={UC_X86_REG_XMM0:0x112233445566778899AABBCCDD,UC_X86_REG_XMM1:0xFFEEDDCCBBAA99887766}
            for reg,value in expected.items():u.reg_write(reg,value)
            u.emu_start(a.TICK_SITE,a.TICK_RESUME,count=1000)
            for reg,value in expected.items():self.assertEqual(u.reg_read(reg),value)


if __name__ == '__main__':
    unittest.main()
