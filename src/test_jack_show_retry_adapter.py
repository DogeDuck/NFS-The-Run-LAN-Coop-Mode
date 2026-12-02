"""Unicorn: real ExternalAnimatableMesh Show 8D3D40 (callees stubbed by their real return sizes) + retry stubs.

Proves: a Show without resolvable target stays retryable and binds on a later frame once the car exists;
a Show with target behaves natively; Hide/destructor forget the mesh; give-up after 6 s restores the native latch;
level change and foreign latch drop the retry; singleplayer untouched.
"""
import struct, unittest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
from offline_test_images import image
from pe_image_readonly import PE32
import build_cutscene_night_candidate as cand
import cutscene_ai_adapter as ai
import jack_show_retry_adapter as a

CODE, DATA, H, STACK, RET, TICKFN = 0x31000000, 0x31010000, 0x32000000, 0x33000000, 0x34000000, 0x35000000
MESH, ENT, ENT_VT, HOLDER, BLOCK, TARGET_ENTITY, ONLINE_OBJ, NEXT = (H + x for x in (0x1000, 0x2000, 0x2800, 0x3000, 0x4000, 0x6000, 0x7000, 0x8000))
LEVEL = 0x0BADC0DE
RETS = {0x467AC0: 0, 0x45ACD0: 0x14, 0x44B9E0: 4, 0x8D35D0: 0, 0x452240: 0, 0x467AF0: 0, 0x454220: 0, 0x461E70: 0,
        0xFA69A0: 4, 0x8D1FF0: 0, 0x1187FF0: 4, H + 0x9000: 4}


class JackShowRetry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pe = PE32(image('client', 'integrated'))
        cls.r2 = PE32(cand.build_client(cand.base('client'))[0])

    def machine(self, online=True):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        for p in (0x8D3000, 0x8D4000, 0x8D5000, 0x2888000, 0x2A8B000, 0x467000, 0x45A000, 0x44B000, 0x452000, 0x454000,
                  0x461000, 0xFA6000, 0x8D1000, 0x8D2000, 0x1187000, 0x1188000): u.mem_map(p, 0x1000)
        for base, size in ((CODE, 0x2000), (DATA, 0x1000), (H, 0x10000), (STACK, 0x10000), (RET, 0x1000), (TICKFN, 0x1000)):
            u.mem_map(base, size)
        for p in (0x8D3000, 0x8D4000, 0x8D5000): u.mem_write(p, self.pe.read(p, 0x1000))
        put = lambda at, *v: u.mem_write(at, struct.pack('<%dI' % len(v), *v))
        self.u, self.put, self.tick, self.attached, self.resolvable, self.hides = u, put, 1000, [], False, 0
        put(ai.ONLINE, ONLINE_OBJ); u.mem_write(ONLINE_OBJ + 8, b'\0' if online else b'\1'); put(ONLINE_OBJ + 0xA4, 3)
        put(MESH, a.VT); put(MESH + 0x10, ENT); put(MESH + 0x24, 0x55)
        put(ENT, ENT_VT); put(ENT_VT + 0x2C, H + 0x9000)
        put(ai.CTL_GETTICK_IAT, TICKFN); u.mem_write(TICKFN, b'\xa1' + struct.pack('<I', TICKFN + 0x100) + b'\xc3')
        u.mem_write(NEXT, b'\xc3')
        u.mem_write(CODE, a.make_code(CODE, DATA, NEXT))
        for site in a.HIDE_SITES: u.mem_write(site, a.call_patch(site, CODE + a.HIDE_OFFSET))
        u.mem_write(a.SHOW_SITE, a.call_patch(a.SHOW_SITE, CODE + a.SHOW_OFFSET))
        def hook(emu, pc, size, d):
            if pc in RETS:
                sp = emu.reg_read(UC_X86_REG_ESP); back = struct.unpack('<I', emu.mem_read(sp, 4))[0]
                eax = 0
                if pc == 0x8D35D0:
                    put(HOLDER, BLOCK if self.resolvable else 0); put(BLOCK, TARGET_ENTITY + 0x350, 1); eax = HOLDER
                if pc == 0xFA69A0: self.attached.append(emu.reg_read(UC_X86_REG_ECX))
                if pc == 0x8D1FF0: self.hides += 1
                emu.reg_write(UC_X86_REG_EAX, eax)
                emu.reg_write(UC_X86_REG_ESP, sp + 4 + RETS[pc]); emu.reg_write(UC_X86_REG_EIP, back)
        u.hook_add(UC_HOOK_CODE, hook)

    def call(self, start, ecx, args=()):
        u = self.u; esp = STACK + 0x8000; self.put(esp, RET, *args)
        u.reg_write(UC_X86_REG_ESP, esp); u.reg_write(UC_X86_REG_ECX, ecx)
        for r in (UC_X86_REG_EBX, UC_X86_REG_EBP, UC_X86_REG_EDI): u.reg_write(r, 0x7100 + r)
        u.emu_start(start, RET, count=20000)
        for r in (UC_X86_REG_EBX, UC_X86_REG_EBP, UC_X86_REG_EDI): self.assertEqual(u.reg_read(r), 0x7100 + r)
        return u.reg_read(UC_X86_REG_ESP) - esp

    def event(self, eid):
        self.put(H + 0xA000, 0, eid)                       # event: [ev+4] = id
        self.assertEqual(self.call(0x8D5DF0, MESH, (H + 0xA000,)), 8)

    def frame(self, ms=16, level=LEVEL):
        self.tick += ms; self.put(TICKFN + 0x100, self.tick)
        self.assertEqual(self.call(CODE + a.FRAME_OFFSET, level), 4)

    def latch(self): return self.u.mem_read(MESH + a.LATCH, 1)[0]
    def stats(self): return a.decode(self.u.mem_read(DATA, a.DATA_SIZE))

    def test_sites_native_and_installed(self):
        for site, target in ((a.SHOW_SITE, a.SHOW), (0x8D5E11, a.HIDE), (0x8D3CEB, a.HIDE)):
            for pe in (self.pe, self.r2): self.assertEqual(pe.read(site, 5), a.call_patch(site, target), hex(site))
        self.assertEqual(struct.unpack('<I', self.pe.read(a.VT + 0xC, 4))[0], 0x8D5DF0)

    def test_native_show_with_target_unchanged(self):
        self.machine(); self.frame(); self.resolvable = True; self.event(0xD5EB06EF)
        self.assertEqual((self.latch(), self.attached), (1, [TARGET_ENTITY])); self.assertEqual(self.stats()['pending'], [])

    def test_failed_show_retried_until_target_exists(self):
        self.machine(); self.frame(); self.event(0xD5EB06EF)
        self.assertEqual((self.latch(), self.attached), (0, [])); self.assertEqual(self.stats()['pending'], [hex(MESH)])
        for _ in range(40): self.frame()                       # ~0.6 s: two retries, still no car
        self.assertGreaterEqual(self.stats()['retries'], 2); self.assertEqual(self.attached, [])
        self.resolvable = True
        for _ in range(20): self.frame()
        self.assertEqual((self.latch(), self.attached), (1, [TARGET_ENTITY]))
        self.assertEqual((self.stats()['pending'], self.stats()['retry_ok']), ([], 1))

    def test_hide_and_destructor_forget(self):
        self.machine(); self.frame(); self.event(0xD5EB06EF); self.event(0x6BA4096E)
        self.assertEqual((self.stats()['pending'], self.hides), ([], 1))
        for _ in range(60): self.frame()
        self.assertEqual(self.stats()['retries'], 0)
        self.machine(); self.frame(); self.event(0xD5EB06EF)
        u = self.u; u.reg_write(UC_X86_REG_ESP, STACK + 0x8000); u.reg_write(UC_X86_REG_ECX, MESH)
        stop = u.hook_add(UC_HOOK_CODE, lambda e, pc, n, d: e.emu_stop() if pc == 0x8D3CF0 else None)
        u.emu_start(0x8D3CE0, 0, count=200); u.hook_del(stop)  # real destructor head: VT, CALL Hide (patched)
        self.assertEqual(u.reg_read(UC_X86_REG_EIP), 0x8D3CF0)
        self.assertEqual(self.stats()['pending'], [])

    def test_giveup_restores_native_latch(self):
        self.machine(); self.frame(); self.event(0xD5EB06EF)
        for _ in range(400): self.frame()                      # 6.4 s
        self.assertEqual((self.latch(), self.stats()['giveup'], self.stats()['pending']), (1, 1, []))

    def test_level_change_and_foreign_latch_drop(self):
        self.machine(); self.frame(); self.event(0xD5EB06EF); self.frame(level=LEVEL + 4)
        self.assertEqual((self.stats()['pending'], self.stats()['dropped']), ([], 1))
        self.machine(); self.frame(); self.event(0xD5EB06EF); self.u.mem_write(MESH + a.LATCH, b'\1'); self.frame()
        self.assertEqual(self.stats()['pending'], [])

    def test_singleplayer_native(self):
        self.machine(online=False); self.frame(); self.event(0xD5EB06EF)
        self.assertEqual((self.latch(), self.stats()['pending']), (1, []))


if __name__ == '__main__':
    unittest.main()
