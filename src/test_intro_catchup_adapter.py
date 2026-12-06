"""Unicorn: intro catch-up frame stub with a simulated race intro (scene car drives, local car frozen).

F1A850 is a recording stub with its real return size (ret 0x14). Checks target position, orientation, velocity,
rank spacing for 3 humans, and the no-teleport cases (could drive, scene car did not move, already close, offline).
"""
import math, struct, unittest
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
from pe_image_readonly import PE32
import build_cutscene_night_candidate as cand
import cutscene_ai_adapter as ai
import intro_catchup_adapter as a

CODE, DATA, H, STACK, RET, TICKFN = 0x31000000, 0x31010000, 0x32000000, 0x33000000, 0x34000000, 0x35000000
NIGHT, NEXT, MGR, TAB, ONLINE_OBJ, CTRL = H + 0x30000, H + 0x31000, H + 0x500, H + 0x600, H + 0x700, H + 0x800
PAUSE = H + 0x900
FWD = (0.6, 0.0, 0.8)


class IntroCatchup(unittest.TestCase):
    def machine(self, humans=2, local=1, scene=0, online=True, skip_151=False, challenge=None):
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        for p in (0x2880000, 0x2882000, 0x2888000, 0x2A8B000, 0xF1A000): u.mem_map(p, 0x1000)
        for base, size in ((CODE, 0x1000), (DATA, 0x1000), (H, 0x40000), (STACK, 0x10000), (RET, 0x1000), (TICKFN, 0x1000)):
            u.mem_map(base, size)
        put = lambda at, *v: u.mem_write(at, struct.pack('<%dI' % len(v), *v))
        self.u, self.put, self.tick, self.calls, self.apply_tp = u, put, 1000, [], True
        put(ai.ONLINE, ONLINE_OBJ); u.mem_write(ONLINE_OBJ + 8, b'\0' if online else b'\1'); put(ONLINE_OBJ + 0xA4, 3)
        put(ai.CONTROL_OBJ, CTRL); u.mem_write(CTRL + 4, b'\0')
        put(ai.PLAYERS, MGR); put(MGR + 8, humans + 1); put(MGR + 0xC0, TAB)
        self.cars = []
        for i in range(humans + 1):                       # last slot is a bot
            P, E, V = H + 0x1000 + i * 0x4000, H + 0x2000 + i * 0x4000, H + 0x3000 + i * 0x4000
            put(TAB + 4 * i, P); put(P, a.PLAYER_VT); u.mem_write(P + 0x260, bytes([i == humans]))
            put(P + 0x318, E); put(E, ai.ENTITY_VT); put(E + 0xE4, V); put(V, ai.VEHICLE_VT)
            self.cars.append((P, E, V)); self.place(i, (100.0 * i, 10.0, 0.0))
        put(MGR + 0xBC, self.cars[local][0]); self.local, self.scene = local, scene
        put(NIGHT + ai.QUIET, 30); put(NIGHT + ai.QUIET_LIMIT, 15)
        put(ai.CTL_GETTICK_IAT, TICKFN); u.mem_write(TICKFN, b'\xa1' + struct.pack('<I', TICKFN + 0x100) + b'\xc3')
        u.mem_write(NEXT, b'\xc3')
        u.mem_write(CODE, a.make_code(CODE, DATA, NEXT, night=NIGHT, pause_data=PAUSE, skip_151=skip_151)); u.mem_write(DATA, a.data_init())
        if challenge is not None:                         # [28824E8] -> challenge, [+10] -> data, GUID at data-0x10
            chal, cdata = H + 0xA00, H + 0xB10
            put(a.CHALLENGE, chal); put(chal + 0x10, cdata); u.mem_write(cdata - 0x10, challenge.bytes_le)
        def hook(emu, pc, size, d):
            if pc == a.TELEPORT:
                sp = emu.reg_read(UC_X86_REG_ESP); back, m, v, w, ghost, byte = struct.unpack('<6I', emu.mem_read(sp, 24))
                self.calls.append(dict(ecx=emu.reg_read(UC_X86_REG_ECX), matrix=struct.unpack('<16f', emu.mem_read(m, 64)),
                                       vel=struct.unpack('<4f', emu.mem_read(v, 16)), ang=struct.unpack('<4f', emu.mem_read(w, 16)),
                                       ghost=ghost, byte=byte, host=self.pos(self.scene)))
                if self.apply_tp: self.u.mem_write(self.cars[self.local][2] + 0x1070, bytes(emu.mem_read(m, 64)))
                emu.reg_write(UC_X86_REG_ESP, sp + 4 + 0x14); emu.reg_write(UC_X86_REG_EIP, back)
        u.hook_add(UC_HOOK_CODE, hook)

    def place(self, i, pos):
        V = self.cars[i][2]; right = (FWD[2], 0.0, -FWD[0])
        m = list(right) + [0.0, 0.0, 1.0, 0.0, 0.0] + list(FWD) + [0.0] + list(pos) + [1.0]
        self.u.mem_write(V + 0x1070, struct.pack('<16f', *m))

    def pos(self, i): return struct.unpack('<3f', self.u.mem_read(self.cars[i][2] + 0x10A0, 12))

    def frame(self, running, ms=16, drive=None, sequence=True, night=True):
        self.tick += ms; self.put(TICKFN + 0x100, self.tick)
        if drive:                                       # scene car moves along FWD with 'drive' m/s
            d = drive * ms / 1000
            movers = [self.scene] + ([self.local] if self.calls and self.apply_tp else [])   # teleported car keeps its speed
            for i in movers:
                p = self.pos(i); self.place(i, tuple(p[k] + FWD[k] * d for k in range(3)))
        self.put(NIGHT + ai.RUNNING, 1 if running and night else 0); self.put(NIGHT + ai.CUR_N, 1 if running and sequence and night else 0)
        q = struct.unpack('<I', self.u.mem_read(NIGHT + ai.QUIET, 4))[0]
        self.put(NIGHT + ai.QUIET, 0 if running else q + 1)
        esp = STACK + 0x8000; self.put(esp, RET); self.u.reg_write(UC_X86_REG_ESP, esp); self.u.reg_write(UC_X86_REG_ECX, 0x1234)
        for r in (UC_X86_REG_EBX, UC_X86_REG_EBP, UC_X86_REG_ESI, UC_X86_REG_EDI): self.u.reg_write(r, 0x7100 + r)
        self.u.emu_start(CODE, RET, count=20000)
        self.assertEqual(self.u.reg_read(UC_X86_REG_ESP), esp + 4)
        for r in (UC_X86_REG_EBX, UC_X86_REG_EBP, UC_X86_REG_ESI, UC_X86_REG_EDI): self.assertEqual(self.u.reg_read(r), 0x7100 + r)

    def intro(self, seconds=10, speed=30.0, control_frame=None, sequence=True, night=True):
        for _ in range(5): self.frame(False)
        n = int(seconds * 1000 / 16)
        for k in range(n):
            if control_frame == k: self.u.mem_write(CTRL + 4, b'\1')
            self.frame(True, drive=speed, sequence=sequence, night=night)
        self.u.mem_write(CTRL + 4, b'\1')
        for _ in range(4): self.frame(False, drive=speed)

    def stats(self): return a.decode(self.u.mem_read(DATA, a.DATA_SIZE))

    def test_frozen_guest_follows_scene_car_with_speed(self):
        self.machine(); self.intro()
        self.assertEqual(len(self.calls), 1); c = self.calls[0]
        self.assertEqual(c['ecx'], self.cars[1][1]); self.assertEqual((c['ghost'], c['byte']), (1, 0))
        host = self.pos(0); target = c['matrix'][12:15]
        expect = [host[k] - FWD[k] * 8.0 for k in range(3)]
        self.assertLess(math.dist(target, expect), 1.0, (target, expect))
        self.assertEqual([round(x, 4) for x in c['matrix'][8:11]], list(FWD))
        speed = math.sqrt(sum(x * x for x in c['vel'][:3]))
        self.assertAlmostEqual(speed, 30.0, delta=1.5)
        self.assertGreater(sum(c['vel'][k] * FWD[k] for k in range(3)), 0)
        self.assertEqual(c['ang'], (0.0, 0.0, 0.0, 0.0))

    def test_three_humans_spaced_by_rank(self):
        targets = []
        for local in (1, 2):
            self.machine(humans=3, local=local); self.intro()
            targets.append(self.calls[0]['matrix'][12:15])
        host = self.pos(0)
        self.assertAlmostEqual(math.dist(targets[0], host), 8.0, delta=1.0)
        self.assertAlmostEqual(math.dist(targets[1], host), 16.0, delta=1.0)

    def test_could_drive_but_far_behind_is_caught_up(self):
        self.machine(); self.intro(control_frame=100)              # 13.41 tunnel: drove, but ended far behind
        self.assertEqual(len(self.calls), 1); self.assertEqual(self.stats()['behind_teleports'], 1)

    def test_could_drive_and_ahead_or_close_is_never_moved(self):
        self.machine(); self.place(1, (400.0, 10.0, 600.0)); self.intro(control_frame=100)   # far ahead of scene car
        self.assertEqual(self.calls, []); self.assertEqual(self.stats()['skip_ahead'], 1)
        self.machine(); self.place(1, (150.0, 10.0, 220.0)); self.intro(control_frame=100)   # ~40 m behind: < 60 m
        self.assertEqual(self.calls, []); self.assertEqual(self.stats()['skip_near'], 1)

    def test_scene_car_not_moved_or_already_close(self):
        self.machine(); self.intro(speed=1.0); self.assertEqual(self.calls, []); self.assertEqual(self.stats()['skip_not_moved'], 1)
        self.machine(); self.place(1, (28.0, 10.0, 37.0)); self.intro(seconds=1.5, speed=30.0)   # already at the end point
        self.assertEqual(self.calls, []); self.assertEqual(self.stats()['skip_near'], 1)

    def test_host_frozen_follows_guest_scene_car(self):
        self.machine(local=0, scene=1); self.intro()
        self.assertEqual(len(self.calls), 1); self.assertEqual(self.calls[0]['ecx'], self.cars[0][1])

    def test_short_control_loss_without_sequence_never_teleports(self):
        self.machine(); self.intro(seconds=3, speed=30.0, sequence=False)    # wreck/reset (< 4 s) while the other drives on
        self.assertEqual(self.calls, [])

    def test_long_intro_without_sequence_catches_up_far_behind_player(self):
        self.machine(); self.intro(seconds=10, speed=30.0, sequence=False)   # live 13.41: night block saw no sequence
        self.assertEqual(len(self.calls), 1); self.assertEqual(self.stats()['behind_teleports'], 1)

    def test_long_scene_without_sequence_never_moves_player_ahead(self):
        self.machine(); self.place(1, (400.0, 10.0, 600.0)); self.intro(seconds=10, speed=30.0, sequence=False)
        self.assertEqual(self.calls, [])

    def test_snapback_gets_exactly_one_retry(self):
        self.machine(); self.apply_tp = False; self.intro()            # teleport 'does not stick'
        for _ in range(300): self.frame(False, drive=30.0)             # ~4.8 s
        self.assertEqual(len(self.calls), 2); self.assertEqual(self.stats()['snapback_retries'], 1)
        second = self.calls[1]['matrix'][12:15]; host = self.calls[1]['host']
        self.assertLess(abs(math.dist(second, host) - 8.0), 2.5)          # recomputed from the CURRENT scene car pose

    def test_control_loss_only_intro_without_night_scene(self):
        # live 17.11.: night CFG_CONTROL off -> RUNNING stays 0; only PlayerHasVehicleControl == 0 marks the intro
        self.machine(); self.intro(seconds=10, speed=30.0, sequence=False, night=False)
        self.assertEqual(len(self.calls), 1); self.assertEqual(self.stats()['behind_teleports'], 1)

    def test_short_control_loss_only_never_teleports(self):
        self.machine(); self.intro(seconds=3, speed=30.0, sequence=False, night=False)
        self.assertEqual(self.calls, [])

    def test_pause_phase_never_teleports(self):
        # live 17.11.: one client paused while the other drove on -> paused player must not be teleported on resume
        self.machine(); self.put(PAUSE, 1); self.intro(seconds=10, speed=30.0, sequence=False, night=False)
        self.assertEqual(self.calls, [])

    def test_151_scene_end_never_teleports_with_skip_151(self):
        """06.12.: in 1.51 G1 places the cars; a catch-up teleport on top led to a checkpoint rewind and a black screen."""
        self.machine(skip_151=True, challenge=a.CHALLENGE_151); self.intro()
        for _ in range(200): self.frame(False, drive=30.0)                # no snapback retry either
        st = self.stats()
        self.assertEqual((self.calls, st['skip_151'], st['teleports'], st['snapback_retries']), ([], 1, 0, 0))
        self.machine(skip_151=True, challenge=a.CHALLENGE_151); self.intro(seconds=10, speed=30.0, sequence=False, night=False)
        self.assertEqual((self.calls, self.stats()['skip_151']), ([], 1))   # long control loss without sequence too

    def test_skip_151_leaves_every_other_race_and_a_missing_challenge_alone(self):
        import uuid
        for challenge in (uuid.UUID('11111111-2222-3333-4444-555555555555'), None):
            with self.subTest(challenge=challenge):
                self.machine(skip_151=True, challenge=challenge); self.intro()
                self.assertEqual((len(self.calls), self.stats()['skip_151']), (1, 0))
        self.machine(challenge=a.CHALLENGE_151); self.intro()              # without the option: old behaviour in 1.51
        self.assertEqual((len(self.calls), self.stats()['skip_151']), (1, 0))
        self.assertEqual(a.make_code(CODE, DATA, NEXT), a.make_code(CODE, DATA, NEXT, skip_151=False))
        self.assertLessEqual(0x200 + a.DATA_SIZE, 0x500)                     # handback INTRO_DATA .. ROADBLOCK_DATA

    def test_offline_and_once_per_scene(self):
        self.machine(online=False); self.intro(); self.assertEqual(self.calls, [])
        self.machine(); self.intro()
        for _ in range(100): self.frame(False, drive=30.0)
        self.assertEqual(len(self.calls), 1)


if __name__ == '__main__':
    unittest.main()
