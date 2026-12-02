"""Unicorn: post_finish_stop_adapter stub routes only the race-mode EnableAIControl to the native stop path (co-op)."""
import struct, unittest, uuid
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
import post_finish_stop_adapter as a

CODE, STATS, HEAP = 0x2C20000, 0x2C30000, 0x5000000
OTHER = uuid.UUID('43b33da0-670b-4965-8699-aa5fbe1a811d')        # 1.51 jump takeover setter (other event anyway)


def run(event, guid=a.SETTERS[0], mode=1, lan=True, connected=3):
    u = Uc(UC_ARCH_X86, UC_MODE_32)
    for base, size in ((CODE, 0x1000), (STATS, 0x1000), (HEAP, 0x10000), (0x2880000, 0x10000), (0x990000, 0x1000), (0x7000000, 0x10000)):
        u.mem_map(base, size)
    u.mem_write(CODE, a.make_code(CODE, STATS)); u.mem_write(STATS, a.stats_init(mode))
    online = HEAP + 0x100; u.mem_write(online + 8, b'\x00' if lan else b'\x01'); u.mem_write(online + 0xA4, struct.pack('<I', connected))
    u.mem_write(a.ONLINE, struct.pack('<I', online))
    data = HEAP + 0x1010; u.mem_write(data - 0x10, guid.bytes_le)
    setter = HEAP + 0x2000; u.mem_write(setter + 0x14, struct.pack('<I', data))
    for t in (a.NATIVE_RETURN, a.STOP_PATH, a.ENABLE_PATH): u.mem_write(t, b'\xf4')
    regs = {UC_X86_REG_EAX: event, UC_X86_REG_ESI: setter, UC_X86_REG_EDI: 0x7777, UC_X86_REG_EBX: 0x1111,
            UC_X86_REG_ECX: 0x2222, UC_X86_REG_EDX: 0x3333, UC_X86_REG_EBP: 0x5555, UC_X86_REG_ESP: 0x7008000}
    for r, v in regs.items(): u.reg_write(r, v)
    seen = []
    u.hook_add(UC_HOOK_CODE, lambda emu, pc, size, d: seen.append(pc) if pc in (a.NATIVE_RETURN, a.STOP_PATH, a.ENABLE_PATH) and emu.emu_stop() is None else None)
    u.emu_start(CODE, 0, count=300)
    for r, v in regs.items(): assert u.reg_read(r) == v, r
    stops = struct.unpack('<I', u.mem_read(STATS + a.STOPS, 4))[0]
    return seen[0], stops


class PostFinishStop(unittest.TestCase):
    def test_race_mode_setters_take_the_stop_path(self):
        for guid in a.SETTERS:
            self.assertEqual(run(a.ENABLE_AI, guid), (a.STOP_PATH, 1), guid)

    def test_other_setter_or_gates_keep_native_enable(self):
        self.assertEqual(run(a.ENABLE_AI, OTHER), (a.ENABLE_PATH, 0))
        for kw in (dict(mode=0), dict(lan=False), dict(connected=2)):
            self.assertEqual(run(a.ENABLE_AI, **kw), (a.ENABLE_PATH, 0), kw)

    def test_other_events_return_natively(self):
        for ev in (0x12345678, a.ENABLE_AI_STOP - 1, 0xF5CD8ECA):
            self.assertEqual(run(ev)[0], a.NATIVE_RETURN)


class Anchors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import build_cutscene_night_candidate as cand, build_handback_package as pkg
        cls.r2 = cand.build_client(cand.base('client'))[0]
        cls.pkg = pkg.client_image(cls.r2)[0]

    def test_handler_bytes_on_r2_and_package_client(self):
        from pe_image_readonly import PE32
        for raw in (self.r2, self.pkg):
            pe = PE32(raw)
            self.assertEqual(pe.read(0x99055C, 23), bytes.fromhex('8b47043d3375662c0f8f850000007468') + bytes.fromhex('3d3e86c3df740c'))
            if raw is self.r2: self.assertEqual(pe.read(a.SITE, 7), a.ORIGINAL)
            else:                                                                  # 0.7.14 package: already hooked
                code = int(__import__('build_handback_package').client_image(self.r2)[1]['post_finish_stop']['code'], 16)
                self.assertEqual(pe.read(a.SITE, 7), a.site_patch(code))
                self.assertEqual(pe.read(code, len(a.make_code(code, code + 0x1000))), a.make_code(code, code + 0x1000))
            self.assertEqual(pe.read(a.NATIVE_RETURN, 5), bytes.fromhex('5f5ec20400'))
            self.assertEqual(pe.read(a.STOP_PATH, 2), bytes.fromhex('8bce'))                       # mov ecx,esi; call 98C090
            self.assertEqual(pe.read(a.ENABLE_PATH, 6), bytes.fromhex('8b0df8248802'))
            self.assertEqual(pe.read(0x988950, 4), bytes.fromhex('8b4114c3'))                     # setter data at +14

    def test_patch_client(self):
        from pe_image_readonly import PE32
        out, info = a.patch_client(self.r2)
        pe = PE32(out); code = int(info['code'], 16)
        self.assertEqual(pe.read(a.SITE, 7), a.site_patch(code))
        diff = [i for i in range(len(self.r2)) if self.r2[i] != out[i]]
        site = PE32(self.r2).offset(a.SITE, 7)
        with self.assertRaises(ValueError): a.patch_client(self.pkg)                   # package already hooked
        self.assertTrue(all(site <= i < site + 7 or i < 0x1000 for i in diff))


if __name__ == '__main__':
    unittest.main()
