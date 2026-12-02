"""Unicorn: real AIControlSetter onEvent 990540 + real vehicle vtable slot 69E2E0 + real stop reader 6924A0.

Proves (1) EnableAIControlStop sets V+AEB and AI-on, DisableAIControl clears it, (2) a set AEB forces
throttle 0 / brake 1.0 natively, (3) the orphan-stop stub releases it only under all guards for 1.5 s.
"""
import struct, unittest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
from offline_test_images import image
from pe_image_readonly import PE32
import build_cutscene_night_candidate as cand
import cutscene_ai_adapter as ai
import orphan_stop_release_adapter as a

CODE, DATA, H, STACK, RET, TICKFN = 0x31000000, 0x31010000, 0x32000000, 0x33000000, 0x34000000, 0x35000000
NIGHT = H + 0x30000
PLAYER, E, V, INPUT, AIHOLD, AIP, CTRL, ONLINE_OBJ = (H + x for x in (0x1000, 0x2000, 0x4000, 0x7000, 0x8000, 0x9000, 0xA000, 0xB000))
SETTER, EVENT = H + 0xC000, H + 0xD000
STUBS = {0x1187FF0: 4, 0xF26530: 0, 0xF2E090: 0, 0xF11920: 0, 0xF29820: 12, 0x863270: 0}
LOOP_END = 0x6924DB


class OrphanStop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pe = PE32(image('client', 'integrated'))
        cls.r2 = PE32(cand.build_client(cand.base('client'))[0])

    def machine(self, patched=True):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        pages = {0x692000, 0x69E000, 0x990000, 0x1187000, 0x1188000, 0xF26000, 0xF2E000, 0xF11000, 0xF29000,
                 0x863000, 0x98C000, 0x2400000, 0x23DE000, 0x2880000, 0x2882000, 0x2888000, 0x2A8B000}
        for p in sorted(pages): u.mem_map(p, 0x1000)
        for base, size in ((CODE, 0x1000), (DATA, 0x1000), (H, 0x40000), (STACK, 0x10000), (RET, 0x1000), (TICKFN, 0x1000)):
            u.mem_map(base, size)
        for p in (0x692000, 0x69E000, 0x990000, 0x98C000, 0x2400000, 0x23DE000): u.mem_write(p, self.pe.read(p, 0x1000))
        put = lambda at, *v: u.mem_write(at, struct.pack('<%dI' % len(v), *v))
        self.u, self.put, self.calls, self.tick = u, put, [], 1000
        # game objects
        put(ai.ONLINE, ONLINE_OBJ); u.mem_write(ONLINE_OBJ + 8, b'\0'); put(ONLINE_OBJ + 0xA4, 3)
        put(ai.PLAYERS, H + 0x500); put(H + 0x5BC, PLAYER); put(PLAYER + 0x318, E); put(PLAYER + 0x320, 1)
        put(E, ai.ENTITY_VT); put(E + 0xE4, V); put(E + 0x7C, AIHOLD); put(AIHOLD + 8, AIP); put(AIP, ai.AIPLAYER_VT)
        put(V, ai.VEHICLE_VT); put(V + 0x134, INPUT)
        put(a.CONTROL_OBJ, CTRL); u.mem_write(CTRL + 4, b'\1')
        put(NIGHT + ai.QUIET, 30); put(NIGHT + ai.QUIET_LIMIT, 15)
        put(SETTER + 8, 1 << 15)                                   # component enabled bit
        put(a.GETTICK_IAT, TICKFN); u.mem_write(TICKFN, b'\xa1' + struct.pack('<I', TICKFN + 0x100) + b'\xc3')
        if patched:
            u.mem_write(CODE, a.make_code(CODE, DATA, night=NIGHT)); u.mem_write(a.SITE, a.site_patch(CODE))
        def hook(emu, pc, size, d):
            if pc in STUBS:
                sp = emu.reg_read(UC_X86_REG_ESP); back = struct.unpack('<I', emu.mem_read(sp, 4))[0]
                result = {0xF26530: PLAYER, 0xF2E090: E, 0xF11920: V}.get(pc, 0)
                if pc == 0xF29820:
                    self.calls.append(struct.unpack('<3I', emu.mem_read(sp + 4, 12)))
                    emu.mem_write(AIP + 0x20, bytes([self.calls[-1][0] & 1]))
                emu.reg_write(UC_X86_REG_EAX, result)
                emu.reg_write(UC_X86_REG_ESP, sp + 4 + STUBS[pc]); emu.reg_write(UC_X86_REG_EIP, back)
        u.hook_add(UC_HOOK_CODE, hook)
        return u

    def event(self, eid):
        u = self.u; esp = STACK + 0x8000; self.put(EVENT + 4, eid); self.put(esp, RET, EVENT)
        u.reg_write(UC_X86_REG_ESP, esp); u.reg_write(UC_X86_REG_ECX, SETTER)
        u.emu_start(0x990540, RET, count=5000)

    def vehicle_update(self, ms=17):
        """Runs real 6924A0 until it either returns (stop forced) or reaches the normal driving branch."""
        u = self.u; self.tick += ms; self.put(TICKFN + 0x100, self.tick)
        u.mem_write(INPUT + 0x20, struct.pack('<f', 0.8)); u.mem_write(INPUT + 0x28, struct.pack('<f', 0.0))
        esp = STACK + 0x8000; self.put(esp, RET, 0); u.mem_write(esp + 8, struct.pack('<f', 1 / 60))
        u.reg_write(UC_X86_REG_ESP, esp); u.reg_write(UC_X86_REG_ECX, V)
        regs = {r: 0x7100 + r for r in (UC_X86_REG_EBX, UC_X86_REG_EBP, UC_X86_REG_EDI, UC_X86_REG_EDX, UC_X86_REG_ESI)}
        for r, v in regs.items(): u.reg_write(r, v)
        def end(emu, pc, size, d):
            if pc == LOOP_END: emu.emu_stop()
        h = u.hook_add(UC_HOOK_CODE, end); u.emu_start(0x6924A0, RET, count=2000); u.hook_del(h)
        pc = u.reg_read(UC_X86_REG_EIP); self.assertIn(pc, (RET, LOOP_END))
        stopped = [pc == RET]
        if stopped[0]:                                     # native ret 8: callee-saved esi restored
            for r, v in regs.items(): self.assertEqual(u.reg_read(r), v)
        else:                                              # mid-function: esi = vehicle, rest untouched
            self.assertEqual(u.reg_read(UC_X86_REG_ESI), V)
            for r, v in regs.items():
                if r != UC_X86_REG_ESI: self.assertEqual(u.reg_read(r), v)
        throttle, brake = struct.unpack('<f', u.mem_read(INPUT + 0x20, 4))[0], struct.unpack('<f', u.mem_read(INPUT + 0x28, 4))[0]
        return stopped[0], round(throttle, 4), round(brake, 4)

    def stop(self): return self.u.mem_read(V + a.STOP, 1)[0]

    def stats(self): return a.decode(self.u.mem_read(DATA, 20))

    def test_sites_native_and_installed(self):
        self.assertEqual(self.pe.read(a.SITE, 7), a.ORIGINAL); self.assertEqual(self.r2.read(a.SITE, 7), a.ORIGINAL)
        self.assertEqual(self.pe.read(0x2400150 + 0x368, 4), struct.pack('<I', 0x69E2E0))
        for at, n in ((0x6924A0, 0x40), (0x69E2E0, 0x10), (0x990540, 0x110), (0x98C090, 0x30)):
            self.assertEqual(self.r2.read(at, n), self.pe.read(at, n), hex(at))
        # installed cutscene AI data layout the guard reads
        sec = [s for s in self.r2.sections if s['name'] == '.csnstat'][0]
        self.assertEqual(self.r2.base + sec['rva'], a.NIGHT_DATA)

    def test_native_stop_event_sets_flag_and_ai_disable_clears(self):
        self.machine(patched=False)
        self.event(0x2C667533)                                  # EnableAIControlStop
        self.assertEqual(self.stop(), 1); self.assertEqual(self.calls[-1][0], 1)
        self.assertEqual(self.vehicle_update(), (True, 0.0, 1.0))  # native: throttle 0, brake 1
        self.event(0xDFC3863E)                                  # DisableAIControl
        self.assertEqual(self.stop(), 0); self.assertEqual(self.calls[-1][0], 0)
        self.assertFalse(self.vehicle_update()[0])

    def test_native_orphan_stays_stopped_forever(self):
        self.machine(patched=False); self.event(0x2C667533); self.u.mem_write(AIP + 0x20, b'\0')  # AI off via F29820 only
        for _ in range(300): self.assertTrue(self.vehicle_update()[0])
        self.assertEqual(self.stop(), 1)

    def test_orphan_released_after_hold(self):
        self.machine(); self.event(0x2C667533); self.u.mem_write(AIP + 0x20, b'\0')
        frames = [self.vehicle_update()[0] for _ in range(100)]   # 100 * 17 ms = 1.7 s
        self.assertTrue(all(frames[:85]), 'held during the 1.5 s window')
        self.assertFalse(frames[-1]); self.assertEqual(self.stop(), 0)
        self.assertEqual(self.stats()['released'], 1)
        self.assertEqual(self.vehicle_update()[1:], (0.8, 0.0))   # player input untouched again

    def test_no_release_while_native_ai_holds_or_scene_or_lock(self):
        for case in ('ai_on', 'external', 'animated', 'no_control', 'scene_running', 'scene_quiet_short', 'offline', 'other_vehicle'):
            with self.subTest(case=case):
                self.machine(); self.event(0x2C667533)
                if case != 'ai_on': self.u.mem_write(AIP + 0x20, b'\0')
                if case == 'external': self.u.mem_write(V + a.EXTERNAL, b'\1')
                if case == 'animated': self.u.mem_write(V + a.ANIMATED, b'\1')
                if case == 'no_control': self.u.mem_write(CTRL + 4, b'\0')
                if case == 'scene_running': self.put(NIGHT + ai.RUNNING, 1)
                if case == 'scene_quiet_short': self.put(NIGHT + ai.QUIET, 3)
                if case == 'offline': self.u.mem_write(ONLINE_OBJ + 8, b'\1')
                if case == 'other_vehicle': self.put(E + 0xE4, V + 0x8000); self.put(V + 0x8000, ai.VEHICLE_VT)
                for _ in range(200): self.assertTrue(self.vehicle_update()[0])
                self.assertEqual(self.stop(), 1); self.assertEqual(self.stats()['released'], 0)

    def test_interrupted_hold_restarts(self):
        self.machine(); self.event(0x2C667533); self.u.mem_write(AIP + 0x20, b'\0')
        for _ in range(60): self.vehicle_update()                # ~1.0 s
        self.u.mem_write(CTRL + 4, b'\0'); self.vehicle_update(); self.u.mem_write(CTRL + 4, b'\1')
        for _ in range(60): self.assertTrue(self.vehicle_update()[0])   # new window, still held
        for _ in range(40): self.vehicle_update()
        self.assertEqual(self.stop(), 0)

    def test_fast_path_without_stop_is_native(self):
        self.machine()
        for _ in range(5): self.assertEqual(self.vehicle_update(), (False, 0.8, 0.0))
        self.assertEqual(self.stats()['candidate_frames'], 0)


if __name__ == '__main__':
    unittest.main()
