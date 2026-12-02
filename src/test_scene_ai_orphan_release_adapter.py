"""Unicorn: real AIControlSetter onEvent 990540 (EnableAIControl / DisableAIControl) + the orphan release frame stub.

F29820 (network AI request) is a recording stub that sets the AIPlayer byte like the native local update.
Proves: scene AI-on without a matching AI-off is given back after 6 s of 'no scene', exactly via the native
Disable path; a Disable that arrives in time, a running scene, owned AI, pause AI and control loss keep it native.
"""
import struct, unittest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
from offline_test_images import image
from pe_image_readonly import PE32
import build_cutscene_night_candidate as cand
import cutscene_ai_adapter as ai
import pause_ai_adapter as pause
import scene_ai_orphan_release_adapter as a

CODE, DATA, H, STACK, RET, TICKFN = 0x31000000, 0x31010000, 0x32000000, 0x33000000, 0x34000000, 0x35000000
NIGHT, PAUSE, NIGHT_FRAME = H + 0x30000, H + 0x31000, H + 0x32000
PLAYER, E, V, AIHOLD, AIP, CTRL, ONLINE_OBJ, SETTER, EVENT = (H + x for x in (0x1000, 0x2000, 0x4000, 0x8000, 0x9000, 0xA000, 0xB000, 0xC000, 0xD000))
STUBS = {0x1187FF0: 4, 0xF26530: 0, 0xF2E090: 0, 0xF11920: 0, 0xF29820: 12, 0x863270: 0}
ENABLE, DISABLE, ENABLE_STOP = 0xF5CD8ECB, 0xDFC3863E, 0x2C667533


class OrphanSceneAI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pe = PE32(image('client', 'integrated'))
        cls.raw, cls.rep = cand.build_client(cand.base('client'))
        cls.r2 = PE32(cls.raw)

    def machine(self):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        pages = {0x69E000, 0x990000, 0x1187000, 0x1188000, 0xF26000, 0xF2E000, 0xF11000, 0xF29000, 0x863000, 0x98C000,
                 0x2400000, 0x2880000, 0x2882000, 0x2888000, 0x2A8B000}
        for p in sorted(pages): u.mem_map(p, 0x1000)
        for base, size in ((CODE, 0x1000), (DATA, 0x1000), (H, 0x40000), (STACK, 0x10000), (RET, 0x1000), (TICKFN, 0x1000)):
            u.mem_map(base, size)
        for p in (0x69E000, 0x990000, 0x98C000, 0x2400000): u.mem_write(p, self.pe.read(p, 0x1000))
        put = lambda at, *v: u.mem_write(at, struct.pack('<%dI' % len(v), *v))
        self.u, self.put, self.calls, self.tick = u, put, [], 5000
        put(ai.ONLINE, ONLINE_OBJ); u.mem_write(ONLINE_OBJ + 8, b'\0'); put(ONLINE_OBJ + 0xA4, 3)
        put(ai.PLAYERS, H + 0x500); put(H + 0x5BC, PLAYER); put(PLAYER + 0x318, E); put(PLAYER + 0x320, 1)
        put(E, ai.ENTITY_VT); put(E + 0xE4, V); put(E + 0x7C, AIHOLD); put(AIHOLD + 8, AIP); put(AIP, ai.AIPLAYER_VT)
        put(V, ai.VEHICLE_VT)
        put(ai.CONTROL_OBJ, CTRL); u.mem_write(CTRL + 4, b'\1')
        put(NIGHT + ai.QUIET, 30); put(NIGHT + ai.QUIET_LIMIT, 15)
        put(SETTER + 8, 1 << 15)
        put(ai.CTL_GETTICK_IAT, TICKFN); u.mem_write(TICKFN, b'\xa1' + struct.pack('<I', TICKFN + 0x100) + b'\xc3')
        u.mem_write(NIGHT_FRAME, b'\xff\x05' + struct.pack('<I', NIGHT_FRAME + 0x100) + b'\xc3')   # night frame: count + ret
        u.mem_write(CODE, a.make_code(CODE, DATA, night_frame=NIGHT_FRAME, night=NIGHT, pause_data=PAUSE))
        def hook(emu, pc, size, d):
            if pc in STUBS:
                sp = emu.reg_read(UC_X86_REG_ESP); back = struct.unpack('<I', emu.mem_read(sp, 4))[0]
                result = {0xF26530: PLAYER, 0xF2E090: E, 0xF11920: V}.get(pc, 0)
                if pc == 0xF29820:
                    self.assertEqual(emu.reg_read(UC_X86_REG_ECX), E)
                    self.assertFalse(emu.reg_read(UC_X86_REG_EFLAGS) & 0x400, 'DF must be clear for native code')
                    self.calls.append(struct.unpack('<3I', emu.mem_read(sp + 4, 12)))
                    if self.apply_ai: emu.mem_write(AIP + 0x20, bytes([self.calls[-1][0] & 1]))
                emu.reg_write(UC_X86_REG_EAX, result)
                emu.reg_write(UC_X86_REG_ESP, sp + 4 + STUBS[pc]); emu.reg_write(UC_X86_REG_EIP, back)
        self.apply_ai = True
        u.hook_add(UC_HOOK_CODE, hook)
        return u

    def event(self, eid):
        u = self.u; esp = STACK + 0x8000; self.put(EVENT + 4, eid); self.put(esp, RET, EVENT)
        u.reg_write(UC_X86_REG_ESP, esp); u.reg_write(UC_X86_REG_ECX, SETTER)
        u.emu_start(0x990540, RET, count=5000)

    def frame(self, ms=16):
        u = self.u; self.tick += ms; self.put(TICKFN + 0x100, self.tick)
        esp = STACK + 0x8000; self.put(esp, RET)
        regs = {r: 0x7100 + r for r in (UC_X86_REG_EBX, UC_X86_REG_EBP, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_ECX)}
        for r, v in regs.items(): u.reg_write(r, v)
        u.reg_write(UC_X86_REG_ESP, esp)
        u.emu_start(CODE, RET, count=5000)
        self.assertEqual(u.reg_read(UC_X86_REG_ESP), esp + 4)
        for r, v in regs.items():
            if r != UC_X86_REG_ECX: self.assertEqual(u.reg_read(r), v)

    def ai_on(self): return self.u.mem_read(AIP + 0x20, 1)[0]
    def stats(self): return a.decode(self.u.mem_read(DATA, 32))
    def night_frames(self): return struct.unpack('<I', self.u.mem_read(NIGHT_FRAME + 0x100, 4))[0]

    def test_installed_sites(self):
        self.assertEqual(int(self.rep['entries']['frame'], 16), a.NIGHT_FRAME)
        self.assertEqual(self.r2.read(a.SITE, 5), b'\xe8' + struct.pack('<i', a.NIGHT_FRAME - a.SITE - 5))
        for at, n in ((0x990540, 0x110), (0x98C090, 0x30), (0x69E2E0, 0x10)):
            self.assertEqual(self.r2.read(at, n), self.pe.read(at, n), hex(at))
        sec = {s['name']: self.r2.base + s['rva'] for s in self.r2.sections}
        self.assertEqual(sec['.csnstat'], a.NIGHT_DATA)
        self.assertEqual(cand.PAUSE_DATA, a.PAUSE_DATA)

    def test_orphan_scene_ai_released_after_6s_via_native_disable_path(self):
        self.machine(); self.event(ENABLE); self.assertEqual(self.ai_on(), 1)
        for _ in range(370): self.frame()                       # 5.9 s
        self.assertEqual(self.ai_on(), 1); self.assertEqual(self.stats()['released'], 0)
        for _ in range(20): self.frame()
        self.assertEqual(self.ai_on(), 0); self.assertEqual(self.calls[-1], (0, 0, 0))
        self.assertEqual(self.stats()['released'], 1)
        self.assertEqual(self.night_frames(), 390)              # installed night frame still runs every frame

    def test_enable_stop_also_clears_brake_flag(self):
        self.machine(); self.event(ENABLE_STOP); self.assertEqual(self.u.mem_read(V + a.STOP, 1)[0], 1)
        for _ in range(400): self.frame()
        self.assertEqual((self.ai_on(), self.u.mem_read(V + a.STOP, 1)[0]), (0, 0))

    def test_disable_in_time_keeps_native(self):
        self.machine(); self.event(ENABLE)
        for _ in range(200): self.frame()
        self.event(DISABLE)
        for _ in range(600): self.frame()
        self.assertEqual(self.stats()['released'], 0); self.assertEqual(len(self.calls), 2)

    def test_guards(self):
        cases = {
            'scene_running': lambda: self.put(NIGHT + ai.RUNNING, 1),
            'scene_just_ended': lambda: self.put(NIGHT + ai.QUIET, 2),
            'night_owns_ai': lambda: self.put(NIGHT + ai.ENGAGED, E),
            'pause_owns_ai': lambda: self.put(PAUSE + pause.ACTIVE, 1),
            'no_control': lambda: self.u.mem_write(CTRL + 4, b'\0'),
            'external': lambda: self.u.mem_write(V + 0xA7C, b'\1'),
            'animated': lambda: self.u.mem_write(V + 0xA7D, b'\1'),
            'singleplayer': lambda: self.u.mem_write(ONLINE_OBJ + 8, b'\1'),
            'unknown_ai_layout': lambda: self.put(AIP, 0x1234),
        }
        for name, setup in cases.items():
            with self.subTest(name):
                self.machine(); self.event(ENABLE); setup()
                for _ in range(800): self.frame()
                self.assertEqual(self.stats()['released'], 0)
                self.assertEqual(len(self.calls), 1)

    def test_interrupted_window_restarts(self):
        self.machine(); self.event(ENABLE)
        for _ in range(300): self.frame()
        self.put(NIGHT + ai.RUNNING, 1); self.frame(); self.put(NIGHT + ai.RUNNING, 0)
        for _ in range(300): self.frame()
        self.assertEqual(self.stats()['released'], 0)
        for _ in range(100): self.frame()
        self.assertEqual(self.stats()['released'], 1)

    def test_async_ai_off_not_spammed_then_retried(self):
        self.machine(); self.apply_ai = False                    # server never confirms
        self.u.mem_write(AIP + 0x20, b'\1')
        for _ in range(400): self.frame()
        self.assertEqual(self.stats()['released'], 1)
        for _ in range(500): self.frame()                        # 8 s: waits, no second request
        self.assertEqual(len(self.calls), 1)
        for _ in range(200): self.frame()                        # > 10 s since release: one retry
        self.assertEqual((len(self.calls), self.stats()['retries']), (2, 1))


if __name__ == '__main__':
    unittest.main()
