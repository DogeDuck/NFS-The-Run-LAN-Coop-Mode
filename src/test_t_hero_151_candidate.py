"""Unicorn: t_hero_151_candidate (T variant for the 1.51 end scene), mocked objects, old T as the reference."""
import struct, unittest, uuid
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
import start_grid_alias_adapter as f1
import start_grid_track_adapter as old
import t_hero_151_candidate as a

CODE, STATS = 0x2C00000, 0x2C10000
HEAP, GLOBALS, RET, STACK = 0x5000000, 0x2880000, 0x6000000, 0x7000000
EF_PAGE = a.EF1B10 & ~0xFFF
IAT_PAGE = f1.GETENV_IAT & ~0xFFF
GETENV, TICK, CALLER = RET + 0x100, RET + 0x200, RET + 0x300
OTHER = uuid.UUID('11111111-2222-4333-8444-555555555555')
GARAGE = (-1842.0, 301.0, -2379.0)
HILLTOP = (-3120.0, 466.0, -978.0)
AT_JUMP = (2246.0, 332.0, -2702.0)
ORIGIN = (0.0, 0.1, 0.0)                       # where the old T leaves the own car (live/solo)
TRACK_FIRST, TRACK_LAND, TRACK_END = (2236.8, 332.6, -2705.5), (2348.0, 318.0, -2736.0), (3459.0, 318.0, -2305.0)
COMMON = ('CALLS', 'MATCHED', 'REDIRECT', 'FAR', 'NO_OWN', 'LATCH_E', 'ROLE', 'ROLE_READS', 'LATCH_CHAL', 'UNLATCH')


class Game:
    def __init__(self, module=a, mode=a.ALL_CLIENTS, env='GUEST', lan=True, challenge=f1.CHALLENGE_151, pos=AT_JUMP,
                 own_in_vector=True):
        self.m = module
        u = self.u = Uc(UC_ARCH_X86, UC_MODE_32)
        for base, size in ((CODE, 0x1000), (STATS, 0x1000), (HEAP, 0x100000), (GLOBALS, 0x10000), (RET, 0x1000),
                           (STACK, 0x10000), (EF_PAGE, 0x1000), (IAT_PAGE, 0x1000), (0x2B80000, 0x2000)):
            u.mem_map(base, size)
        u.mem_write(CODE, module.make_code(CODE, STATS, a.SPNFIX)); u.mem_write(STATS, module.stats_init(mode))
        for stop in (CALLER, a.EF1B10, a.SPNFIX): u.mem_write(stop, b'\xf4')
        self.d(f1.GETENV_IAT, GETENV); self.env = env
        self.d(a.TICK_IAT, TICK); self.now = 100000; self.tick_calls = 0
        u.hook_add(UC_HOOK_CODE, self._getenv, begin=GETENV, end=GETENV)
        u.hook_add(UC_HOOK_CODE, self._tick, begin=TICK, end=TICK)
        self.next = HEAP
        online = self.alloc(0x100); self.w(online + 8, b'\0' if lan else b'\1'); self.d(online + 0xA4, 3)
        self.d(a.ONLINE, online)
        holder = self.alloc(0x20); self.d(holder + 0x10, self.data_object(challenge)); self.d(a.CHALLENGE, holder)
        self.V = self.alloc(0x1200); self.d(self.V, a.VEHICLE_VT); self.set_pos(pos)
        self.E = self.alloc(0x400); self.d(self.E, a.ENTITY_VT); self.d(self.E + 0xE4, self.V)
        self.own = self.spawner(f1.HUMAN_SLOTS[1], [self.alloc(0x40), self.E] if own_in_vector else [self.alloc(0x40)])
        self.d(self.E + a.OWN_SPAWNER, self.own)
        self.s7 = self.spawner(f1.PLAYER_SLOT_151, [self.alloc(0x40)])
        player = self.alloc(0x400); self.d(player + 0x318, self.E)
        local = self.alloc(0x100); self.d(local + 0xBC, player); self.d(a.LOCAL, local)
        self.T = self.alloc(0x40)

    def _getenv(self, emu, pc, size, data):
        sp = emu.reg_read(UC_X86_REG_ESP); back, name, out, n = struct.unpack('<4I', emu.mem_read(sp, 16))
        value = self.env.encode(); emu.mem_write(out, value + b'\0')
        emu.reg_write(UC_X86_REG_EAX, len(value)); emu.reg_write(UC_X86_REG_ESP, sp + 16); emu.reg_write(UC_X86_REG_EIP, back)

    def _tick(self, emu, pc, size, data):
        # GetTickCount (stdcall, no arguments): eax = ms, ecx/edx clobbered
        sp = emu.reg_read(UC_X86_REG_ESP); back = struct.unpack('<I', emu.mem_read(sp, 4))[0]; self.tick_calls += 1
        emu.reg_write(UC_X86_REG_EAX, self.now & 0xFFFFFFFF)
        emu.reg_write(UC_X86_REG_ECX, 0xBAD0C0C0); emu.reg_write(UC_X86_REG_EDX, 0xBAD0D0D0)
        emu.reg_write(UC_X86_REG_ESP, sp + 4); emu.reg_write(UC_X86_REG_EIP, back)

    def alloc(self, n):
        p = self.next; self.next += (n + 0x40) & ~0xF; return p

    def w(self, addr, b): self.u.mem_write(addr, b)
    def d(self, addr, v): self.u.mem_write(addr, struct.pack('<I', v))
    def r(self, addr): return struct.unpack('<I', self.u.mem_read(addr, 4))[0]
    def stat(self, name): return self.r(STATS + getattr(self.m, name))
    def set_pos(self, pos): self.w(self.V + a.POSITION, struct.pack('<3f', *pos))

    def data_object(self, guid):
        p = self.alloc(0x40); self.w(p, guid.bytes_le); return p + 0x10

    def new_challenge_instance(self, guid=f1.CHALLENGE_151):
        self.d(self.r(a.CHALLENGE) + 0x10, self.data_object(guid))

    def spawner(self, guid, entries):
        s = self.alloc(0x800); self.d(s, a.SPAWNER_VT); self.d(s + 0x14, self.data_object(guid))
        vec = self.alloc(4 * len(entries))
        for i, e in enumerate(entries): self.d(vec + 4 * i, e)
        self.d(s + 0x5C, vec); self.d(s + 0x60, vec + 4 * len(entries)); return s

    def track(self, spawner, trans=TRACK_LAND, dt=33, transform='own'):
        """Property call at EF21D7 after dt ms: (where it went, ECX there). Registers/stack checked like native."""
        u = self.u; self.now += dt
        arg = self.T if transform == 'own' else transform
        if arg == self.T:
            self.w(self.T, struct.pack('<16f', 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, trans[0], trans[1], trans[2], 0))
        regs = {UC_X86_REG_EBX: spawner, UC_X86_REG_EDX: 0x2222, UC_X86_REG_ESI: 0x3333, UC_X86_REG_EDI: 0x4444,
                UC_X86_REG_EBP: 0x5555, UC_X86_REG_EAX: 0x6666}
        for r, v in regs.items(): u.reg_write(r, v)
        sp = STACK + 0x8000; self.d(sp, CALLER); self.d(sp + 4, arg); self.d(sp + 8, 0x8888)
        u.reg_write(UC_X86_REG_ECX, spawner); u.reg_write(UC_X86_REG_ESP, sp); u.reg_write(UC_X86_REG_EFLAGS, 0x202)
        u.reg_write(UC_X86_REG_XMM0, 0x1234); u.reg_write(UC_X86_REG_XMM1, 0x5678)
        below = bytes(u.mem_read(sp, 0x20))
        u.emu_start(CODE, 0, count=3000)
        pc = u.reg_read(UC_X86_REG_EIP) - 1
        where = {a.EF1B10: 'EF1B10', a.SPNFIX: 'original', CALLER: 'dropped'}[pc]
        for r, v in regs.items(): assert u.reg_read(r) == v, r
        assert u.reg_read(UC_X86_REG_EFLAGS) & 0xFFF == 0x202
        assert (u.reg_read(UC_X86_REG_XMM0), u.reg_read(UC_X86_REG_XMM1)) == (0x1234, 0x5678)
        assert bytes(u.mem_read(sp, 0x20)) == below                    # return address, argument, caller frame
        if where == 'dropped':                                         # like `ret 4` of EF1B10
            assert u.reg_read(UC_X86_REG_ESP) == sp + 8 and u.reg_read(UC_X86_REG_ECX) == spawner
        else:                                                          # tail jump: the callee sees the caller's frame
            assert u.reg_read(UC_X86_REG_ESP) == sp
        if where == 'EF1B10':                                          # native [C]: EF1B18 |= 2, EF0D80 (EF0EB3) |= 4
            target = u.reg_read(UC_X86_REG_ECX)
            if self.r(target + 0x5C) != self.r(target + 0x60): self.w(target + 0x760, bytes([self.flags(target) | 6]))
        return where, u.reg_read(UC_X86_REG_ECX)

    def flags(self, spawner): return self.u.mem_read(spawner + 0x760, 1)[0]

    def release(self, spawner):
        """Native EF0EE0 [C]: nothing without bit 4 (EF0EE6), else bits 2/4 cleared (EF1072). True if it released."""
        if not self.flags(spawner) & 4: return False
        self.w(spawner + 0x760, bytes([self.flags(spawner) & 0xF9])); return True


class OriginFrame(unittest.TestCase):
    def test_origin_frame_is_dropped_and_latches(self):
        g = Game()
        self.assertEqual(g.track(g.s7, trans=(0.0, 0.0, 0.0)), ('dropped', g.s7))
        self.assertEqual([g.stat(n) for n in ('MATCHED', 'ORIGIN_DROP', 'REDIRECT', 'LATCH_E', 'FAR')], [1, 1, 0, g.E, 0])
        self.assertEqual(g.stat('LATCH_CHAL'), g.r(g.r(a.CHALLENGE) + 0x10))
        self.assertEqual(g.track(g.s7, trans=TRACK_FIRST), ('EF1B10', g.own))
        self.assertEqual([g.stat(n) for n in ('ORIGIN_DROP', 'REDIRECT', 'UNLATCH')], [1, 1, 0])

    def test_origin_radius(self):
        for trans, where in (((0.0, 0.1, 0.0), 'dropped'), ((60.0, -60.0, 50.0), 'dropped'), ((99.0, 0.0, 0.0), 'dropped'),
                             ((101.0, 0.0, 0.0), 'EF1B10'), ((60.0, 60.0, 60.0), 'EF1B10'), (TRACK_FIRST, 'EF1B10'),
                             (TRACK_END, 'EF1B10'), ((float('nan'), 0.0, 0.0), 'EF1B10'), ((0.0, float('inf'), 0.0), 'EF1B10')):
            g = Game(); self.assertEqual(g.track(g.s7, trans=trans)[0], where, trans)

    def test_null_transform_is_not_dropped(self):
        g = Game(); self.assertEqual(g.track(g.s7, transform=0), ('EF1B10', g.own))

    def test_origin_frame_inside_a_latched_track_is_dropped_too(self):
        g = Game(); g.track(g.s7, trans=TRACK_FIRST)
        self.assertEqual(g.track(g.s7, trans=(0.0, 0.0, 0.0)), ('dropped', g.s7))
        self.assertEqual(g.track(g.s7, trans=TRACK_LAND), ('EF1B10', g.own))

    def test_native_paths_keep_the_origin_frame(self):
        """Only the redirect path filters: far / no_own / other gates hand the origin frame to the original target."""
        zero = (0.0, 0.0, 0.0)
        g = Game(pos=GARAGE); self.assertEqual(g.track(g.s7, trans=zero), ('original', g.s7))
        self.assertEqual((g.stat('FAR'), g.stat('ORIGIN_DROP'), g.stat('LATCH_E')), (1, 0, 0))
        g = Game(own_in_vector=False); self.assertEqual(g.track(g.s7, trans=zero), ('original', g.s7))
        g = Game(); self.assertEqual(g.track(g.own, trans=zero), ('original', g.own))
        for kw in (dict(mode=a.OFF), dict(lan=False), dict(challenge=OTHER), dict(mode=a.HOST_ONLY, env='GUEST')):
            g = Game(**kw); self.assertEqual(g.track(g.s7, trans=zero), ('original', g.s7), kw)
            self.assertEqual(g.stat('ORIGIN_DROP'), 0)


class Latch(unittest.TestCase):
    def test_end_scene_as_live(self):
        """Live pattern of the old T (redirect 1, unlatch 1, far ~200) against the candidate (origin_drop 1, redirect N)."""
        frames = [(0.0, 0.0, 0.0)] + [TRACK_FIRST, TRACK_LAND, TRACK_END] * 66
        g, ref = Game(), Game(old)
        seen = []
        for t in frames:
            seen.append(g.track(g.s7, trans=t)[0])
            g.set_pos(TRACK_END if len(seen) > 100 else t if seen[-1] == 'EF1B10' else AT_JUMP)   # the track moves the car
        self.assertEqual(seen, ['dropped'] + ['EF1B10'] * 198)
        self.assertEqual([g.stat(n) for n in ('MATCHED', 'ORIGIN_DROP', 'REDIRECT', 'UNLATCH', 'FAR')], [199, 1, 198, 0, 0])
        ref_seen = []
        for t in frames:
            ref_seen.append(ref.track(ref.s7, trans=t)[0])
            if ref_seen[-1] == 'EF1B10': ref.set_pos(ORIGIN if t == frames[0] else t)
        self.assertEqual(ref_seen, ['EF1B10'] + ['original'] * 198)
        self.assertEqual([ref.stat(n) for n in ('REDIRECT', 'UNLATCH', 'FAR')], [1, 1, 198])

    def test_latch_holds_at_any_distance(self):
        g = Game(); g.track(g.s7, trans=TRACK_FIRST)
        for pos in (ORIGIN, (2223.459 + 1250.0, 336.0, -2705.508), GARAGE, HILLTOP, (float('nan'), 0.0, 0.0), (1e9, 0.0, 0.0)):
            g.set_pos(pos); self.assertEqual(g.track(g.s7), ('EF1B10', g.own), pos)
        g.d(g.E + 0xE4, 0); self.assertEqual(g.track(g.s7), ('EF1B10', g.own))        # latched: V is not needed
        self.assertEqual([g.stat(n) for n in ('REDIRECT', 'UNLATCH', 'FAR')], [8, 0, 0])

    def test_gap_boundary(self):
        g = Game(); g.track(g.s7); g.set_pos(ORIGIN)
        self.assertEqual(g.track(g.s7, dt=500), ('EF1B10', g.own))                    # exactly 500 ms: still latched
        self.assertEqual(g.track(g.s7, dt=501), ('original', g.s7))                   # more: fresh test, car far
        self.assertEqual([g.stat(n) for n in ('UNLATCH', 'UNLATCH_GAP', 'UNLATCH_CHAL', 'FAR', 'LATCH_E')], [1, 1, 0, 1, 0])
        self.assertEqual(g.track(g.s7, dt=33), ('original', g.s7))                    # stays native, no second unlatch
        self.assertEqual([g.stat(n) for n in ('UNLATCH', 'FAR')], [1, 2])

    def test_gap_is_measured_between_frames_not_from_the_latch(self):
        g = Game(); g.track(g.s7)
        for _ in range(40): self.assertEqual(g.track(g.s7, dt=400)[0], 'EF1B10')      # 16 s track, never 500 ms apart
        self.assertEqual(g.stat('UNLATCH'), 0); self.assertEqual(g.tick_calls, 41)

    def test_gap_with_the_car_still_at_the_finish_latches_again(self):
        g = Game(); g.track(g.s7)
        self.assertEqual(g.track(g.s7, dt=5000), ('EF1B10', g.own))
        self.assertEqual([g.stat(n) for n in ('UNLATCH_GAP', 'REDIRECT', 'LATCH_E')], [1, 2, g.E])

    def test_tick_wrap(self):
        g = Game(); g.now = 0xFFFFFF00; g.track(g.s7); g.set_pos(ORIGIN)
        self.assertEqual(g.track(g.s7, dt=0x180)[0], 'EF1B10')                        # wrapped, 384 ms
        self.assertEqual(g.track(g.s7, dt=600)[0], 'original')

    def test_stats_gap_is_tunable(self):
        g = Game(); g.d(STATS + a.GAP_MS, 2000); g.track(g.s7); g.set_pos(ORIGIN)
        self.assertEqual(g.track(g.s7, dt=1900)[0], 'EF1B10'); self.assertEqual(g.track(g.s7, dt=2100)[0], 'original')

    def test_wreckretry_back_at_the_racestart_stays_native(self):
        """Old review finding 7 (18.11.), now by the time gap: retry, same E and same challenge instance."""
        g = Game(); self.assertEqual(g.track(g.s7), ('EF1B10', g.own))
        for pos in (GARAGE, HILLTOP):
            g.set_pos(pos)
            self.assertEqual(g.track(g.s7, trans=pos, dt=8000), ('original', g.s7), pos)
            self.assertEqual(g.track(g.s7, trans=pos), ('original', g.s7), pos)
        self.assertEqual([g.stat(n) for n in ('REDIRECT', 'UNLATCH', 'UNLATCH_GAP', 'LATCH_E', 'FAR')], [1, 1, 1, 0, 4])
        g.set_pos(AT_JUMP); self.assertEqual(g.track(g.s7, dt=60000), ('EF1B10', g.own))   # the retry's own jump

    def test_new_challenge_instance_clears_the_latch(self):
        g = Game(); g.track(g.s7); g.new_challenge_instance(); g.set_pos(ORIGIN)
        self.assertEqual(g.track(g.s7), ('original', g.s7))
        self.assertEqual([g.stat(n) for n in ('UNLATCH', 'UNLATCH_CHAL', 'UNLATCH_GAP', 'FAR', 'LATCH_E')], [1, 1, 0, 1, 0])
        g = Game(); g.track(g.s7); g.new_challenge_instance()                         # new instance, car at the finish
        self.assertEqual(g.track(g.s7), ('EF1B10', g.own))
        self.assertEqual((g.stat('UNLATCH_CHAL'), g.stat('LATCH_CHAL')), (1, g.r(g.r(a.CHALLENGE) + 0x10)))
        g = Game(); g.track(g.s7); g.new_challenge_instance(OTHER)                    # other challenge: gate, latch untouched
        self.assertEqual(g.track(g.s7), ('original', g.s7)); self.assertEqual((g.stat('UNLATCH'), g.stat('LATCH_E')), (0, g.E))

    def test_other_car_entity_is_evaluated_fresh(self):
        g = Game(); g.track(g.s7); g.d(STATS + a.LATCH_E, 0xDEAD0000); g.set_pos(ORIGIN)
        self.assertEqual(g.track(g.s7), ('original', g.s7)); self.assertEqual((g.stat('UNLATCH'), g.stat('FAR')), (0, 1))

    def test_latched_target_is_still_checked(self):
        g = Game(); g.track(g.s7); g.d(g.E + a.OWN_SPAWNER, 0)
        self.assertEqual(g.track(g.s7), ('original', g.s7)); self.assertEqual(g.stat('NO_OWN'), 1)


class EndOfScene(unittest.TestCase):
    """Second pass 08.12.: native release seen through [X+760] bit 4, hitch hold, upper bound."""
    NEW = ('RELEASES', 'TIMEOUT', 'SWALLOWED', 'GAP_HELD', 'STATE')

    def new(self, g): return [g.stat(n) for n in self.NEW]

    def run_track(self, g, n=5, dt=33):
        for i in range(n):
            pos = (TRACK_FIRST[0] + 10.0 * i, 330.0, -2705.0)
            self.assertEqual(g.track(g.s7, trans=pos, dt=dt), ('EF1B10', g.own)); g.set_pos(pos)

    def test_redirect_marks_x_animated_like_native(self):
        g = Game(); self.assertEqual(g.flags(g.own), 0)
        g.track(g.s7, trans=(0.0, 0.0, 0.0)); self.assertEqual((g.flags(g.own), g.stat('STATE')), (0, a.STATE_NONE))
        g.track(g.s7); self.assertEqual((g.flags(g.own), g.flags(g.s7), g.stat('STATE')), (6, 0, a.STATE_ANIM))

    def test_release_then_trailing_frames_are_swallowed(self):
        g = Game(); self.run_track(g)
        self.assertTrue(g.release(g.own))                               # 0x32EDC051 on X / PlayerInfo -> EF0EE0
        for i in range(4): self.assertEqual(g.track(g.s7, trans=TRACK_END), ('dropped', g.s7))
        self.assertEqual(self.new(g), [1, 0, 4, 0, a.STATE_DONE])
        self.assertEqual([g.stat(n) for n in ('REDIRECT', 'UNLATCH', 'FAR', 'LATCH_E')], [5, 0, 0, g.E])
        self.assertEqual(g.flags(g.own), 0)                             # the released car is never taken again

    def test_double_release_event(self):
        g = Game(); self.run_track(g)
        self.assertTrue(g.release(g.own)); self.assertFalse(g.release(g.own))    # native: second EF0EE0 does nothing
        self.assertEqual(g.track(g.s7), ('dropped', g.s7))
        self.assertFalse(g.release(g.own))                              # a late third one after a trailing frame
        self.assertEqual(g.track(g.s7), ('dropped', g.s7))
        self.assertEqual(self.new(g), [1, 0, 2, 0, a.STATE_DONE])

    def test_release_on_slot_7_does_not_release_x(self):
        """The #7 release (as at the racestart) is a no-op: the redirect never set bit 4 on #7. X stays animated."""
        g = Game(); self.run_track(g)
        self.assertFalse(g.release(g.s7)); self.assertEqual(g.flags(g.own), 6)
        self.assertEqual(g.track(g.s7), ('EF1B10', g.own)); self.assertEqual(self.new(g), [0, 0, 0, 0, a.STATE_ANIM])

    def test_missing_release_event_leaves_x_animated(self):
        """Documents the open point: without EF0EE0 on X nothing in this stub clears bit 4 (no frame, no call)."""
        g = Game(); self.run_track(g, n=20)
        self.assertEqual(g.flags(g.own), 6); self.assertEqual(self.new(g), [0, 0, 0, 0, a.STATE_ANIM])
        g.set_pos(GARAGE)                                               # level restart: next #7 frame is native again
        self.assertEqual(g.track(g.s7, trans=GARAGE, dt=20000), ('original', g.s7))
        self.assertEqual([g.stat(n) for n in ('UNLATCH_GAP', 'LATCH_E', 'STATE')], [1, 0, a.STATE_NONE])

    def test_release_before_any_redirect_is_not_counted(self):
        g = Game(); g.track(g.s7, trans=(0.0, 0.0, 0.0))                # latched by the dropped origin frame only
        self.assertEqual(g.track(g.s7, trans=TRACK_FIRST), ('EF1B10', g.own)); self.assertEqual(g.stat('RELEASES'), 0)

    def test_new_track_after_a_release_and_a_pause(self):
        g = Game(); self.run_track(g); g.release(g.own); g.track(g.s7)
        g.set_pos(AT_JUMP)                                              # retry: the car is back at the jump
        self.assertEqual(g.track(g.s7, trans=TRACK_FIRST, dt=60000), ('EF1B10', g.own))
        self.assertEqual(self.new(g), [1, 0, 1, 0, a.STATE_ANIM]); self.assertEqual(g.stat('UNLATCH_GAP'), 1)
        g = Game(); self.run_track(g); g.release(g.own); g.track(g.s7); g.set_pos(TRACK_END)
        self.assertEqual(g.track(g.s7, dt=600), ('original', g.s7))     # released car far from the finish: native
        self.assertEqual((g.stat('FAR'), g.stat('LATCH_E')), (1, 0))

    def test_release_with_another_challenge_instance(self):
        g = Game(); self.run_track(g); g.release(g.own); g.new_challenge_instance(); g.set_pos(TRACK_END)
        self.assertEqual(g.track(g.s7), ('original', g.s7))
        self.assertEqual([g.stat(n) for n in ('UNLATCH_CHAL', 'RELEASES', 'SWALLOWED', 'STATE')], [1, 0, 0, a.STATE_NONE])

    def test_hitch_inside_the_animation_holds(self):
        g = Game(); self.run_track(g)
        for dt, pos in ((501, TRACK_LAND), (1500, (2900.0, 318.0, -2600.0)), (3000, TRACK_END)):
            g.set_pos(pos); self.assertEqual(g.track(g.s7, trans=pos, dt=dt), ('EF1B10', g.own), dt)
        self.assertEqual(self.new(g), [0, 0, 0, 3, a.STATE_ANIM])
        self.assertEqual([g.stat(n) for n in ('UNLATCH', 'UNLATCH_GAP', 'FAR', 'REDIRECT')], [0, 0, 0, 8])

    def test_hitch_limits(self):
        def after(dt, prepare=lambda g: None, **kw):
            g = Game(); self.run_track(g); g.set_pos(TRACK_END); prepare(g)
            got = g.track(g.s7, trans=TRACK_END, dt=dt, **kw)[0]; return got, g.stat('GAP_HELD'), g.stat('UNLATCH_GAP')
        self.assertEqual(after(3000), ('EF1B10', 1, 0))
        self.assertEqual(after(3001), ('original', 0, 1))                                  # longer than HOLD_MS
        self.assertEqual(after(600, lambda g: g.release(g.own)), ('original', 0, 1))       # released meanwhile
        self.assertEqual(after(600, lambda g: g.set_pos(ORIGIN)), ('original', 0, 1))      # 3.5 km from the finish
        self.assertEqual(after(600, lambda g: g.set_pos(GARAGE)), ('original', 0, 1))
        self.assertEqual(after(600, lambda g: g.set_pos(HILLTOP)), ('original', 0, 1))
        self.assertEqual(after(600, lambda g: g.set_pos((float('nan'), 0.0, 0.0))), ('original', 0, 1))
        self.assertEqual(after(600, lambda g: g.set_pos((2223.459 + 1999.0, 336.2622, -2705.508))), ('EF1B10', 1, 0))
        self.assertEqual(after(600, lambda g: g.set_pos((2223.459 + 2001.0, 336.2622, -2705.508))), ('original', 0, 1))
        self.assertEqual(after(600, lambda g: g.d(g.E + 0xE4, 0)), ('original', 0, 1))     # no vehicle: fail closed
        self.assertEqual(after(600, lambda g: g.d(g.V, 0x1234)), ('original', 0, 1))
        self.assertEqual(after(600, lambda g: g.d(g.E + a.OWN_SPAWNER, 0)), ('original', 0, 1))
        self.assertEqual(after(600, lambda g: g.d(STATS + a.HOLD_MS, 0)), ('original', 0, 1))   # hold switched off

    def test_hitch_before_the_first_redirect_or_after_the_release_does_not_hold(self):
        g = Game(); g.track(g.s7, trans=(0.0, 0.0, 0.0)); g.set_pos(TRACK_END)             # origin drop only
        self.assertEqual(g.track(g.s7, dt=600), ('original', g.s7)); self.assertEqual(g.stat('GAP_HELD'), 0)
        g = Game(); self.run_track(g); g.release(g.own); g.track(g.s7); g.w(g.own + 0x760, b'\x06')   # taken by others
        self.assertEqual(g.track(g.s7, dt=600), ('EF1B10', g.own))      # car still at the finish: a fresh latch
        self.assertEqual((g.stat('GAP_HELD'), g.stat('UNLATCH_GAP')), (0, 1))

    def test_upper_bound(self):
        g = Game(); self.assertEqual(g.track(g.s7), ('EF1B10', g.own))
        for _ in range(75): self.assertEqual(g.track(g.s7, dt=400)[0], 'EF1B10')           # 30.0 s: still inside
        self.assertEqual(self.new(g), [0, 0, 0, 0, a.STATE_ANIM])
        for _ in range(3): self.assertEqual(g.track(g.s7, dt=400), ('dropped', g.s7))
        self.assertEqual(self.new(g), [0, 1, 3, 0, a.STATE_DONE])
        self.assertEqual(g.flags(g.own), 6)                             # the bound stops the redirect, it releases nothing
        g.set_pos(TRACK_END); self.assertEqual(g.track(g.s7, dt=600), ('original', g.s7))  # pause: evaluated fresh
        self.assertEqual([g.stat(n) for n in ('UNLATCH_GAP', 'GAP_HELD', 'TIMEOUT')], [1, 0, 1])

    def test_upper_bound_counts_from_the_latch_and_restarts_with_it(self):
        g = Game(); g.track(g.s7, trans=(0.0, 0.0, 0.0))                # latch taken by the dropped origin frame
        for _ in range(75): self.assertEqual(g.track(g.s7, dt=400)[0], 'EF1B10')
        self.assertEqual(g.track(g.s7, dt=400)[0], 'dropped'); self.assertEqual(g.stat('TIMEOUT'), 1)
        self.assertEqual(g.track(g.s7, dt=5000), ('EF1B10', g.own))     # car at the finish after a pause: new latch
        for _ in range(70): self.assertEqual(g.track(g.s7, dt=400)[0], 'EF1B10')
        self.assertEqual(g.stat('TIMEOUT'), 1)

    def test_upper_bound_is_tunable_and_can_be_off(self):
        g = Game(); g.d(STATS + a.MAX_MS, 1000); g.track(g.s7)
        self.assertEqual([g.track(g.s7, dt=400)[0] for _ in range(4)], ['EF1B10', 'EF1B10', 'dropped', 'dropped'])
        g = Game(); g.d(STATS + a.MAX_MS, 0); g.track(g.s7)
        for _ in range(200): self.assertEqual(g.track(g.s7, dt=400)[0], 'EF1B10')          # 80 s
        self.assertEqual(g.stat('TIMEOUT'), 0)
        g = Game(); g.now = 0xFFFFFF00; g.track(g.s7)                   # tick wrap inside the bound
        for _ in range(10): self.assertEqual(g.track(g.s7, dt=400)[0], 'EF1B10')

    def test_swallowed_and_held_frames_keep_registers_and_stack(self):
        g = Game(); self.run_track(g); g.release(g.own)
        self.assertEqual(g.track(g.s7, transform=0), ('dropped', g.s7))                    # checks inside track()
        g = Game(); self.run_track(g); self.assertEqual(g.track(g.s7, dt=900), ('EF1B10', g.own))

    def test_stats_defaults(self):
        d = a.stats_init()
        self.assertEqual(struct.unpack_from('<II', d, a.MAX_MS), (30000, 3000))
        self.assertEqual(struct.unpack_from('<f', d, a.HOLD_R2)[0], 4000000.0)
        self.assertEqual(d[a.STATE:a.MAX_MS] + d[a.RELEASES:], bytes(8 + a.STATS_SIZE - a.RELEASES))
        end = sum((p - q) ** 2 for p, q in zip(TRACK_END, a.FINISH_151)) ** 0.5
        self.assertLess(end, a.HOLD_RADIUS - 500); self.assertGreater(a.MAX_DEFAULT_MS, 19467 + 5000)
        for far in (ORIGIN, GARAGE, HILLTOP):
            self.assertGreater(sum((p - q) ** 2 for p, q in zip(far, a.FINISH_151)) ** 0.5, a.HOLD_RADIUS + 1000)


class LikeOldT(unittest.TestCase):
    """Everything that is not the origin frame, the distance release or the time gap: same route, ECX and counters."""
    def both(self, **kw):
        return Game(a, **kw), Game(old, **kw)

    def same(self, g, ref, spawner, **kw):
        got = g.track(getattr(g, spawner), **kw); want = ref.track(getattr(ref, spawner), **kw)
        self.assertEqual(got, want)
        self.assertEqual([g.stat(n) for n in COMMON], [ref.stat(n) for n in COMMON])
        return got

    def test_gates(self):
        for kw in (dict(), dict(mode=a.OFF), dict(lan=False), dict(challenge=OTHER), dict(mode=a.HOST_ONLY, env='GUEST'),
                   dict(mode=a.HOST_ONLY, env='HOST'), dict(mode=a.HOST_ONLY, env='host'), dict(pos=GARAGE),
                   dict(pos=(float('nan'), 0.0, 0.0)), dict(own_in_vector=False),
                   dict(pos=(2223.459 + 249.0, 336.2622, -2705.508)), dict(pos=(2223.459 + 251.0, 336.2622, -2705.508))):
            with self.subTest(**kw):
                g, ref = self.both(**kw)
                for spawner in ('s7', 'own', 's7'): self.same(g, ref, spawner)

    def test_first_frame_and_flight_inside_the_old_radius(self):
        g, ref = self.both()
        self.assertEqual(self.same(g, ref, 's7', trans=TRACK_FIRST), ('EF1B10', g.own))
        for pos in (TRACK_FIRST, TRACK_LAND, (2600.0, 150.0, -2800.0), (2223.459 + 1150.0, 336.0, -2705.508)):
            g.set_pos(pos); ref.set_pos(pos); self.assertEqual(self.same(g, ref, 's7', trans=pos)[0], 'EF1B10')

    def test_broken_objects(self):
        def no_online(g): g.d(a.ONLINE, 0)
        def no_challenge(g): g.d(a.CHALLENGE, 0)
        def no_challenge_data(g): g.d(g.r(a.CHALLENGE) + 0x10, 0)
        def no_local(g): g.d(a.LOCAL, 0)
        def no_player(g): g.d(g.r(a.LOCAL) + 0xBC, 0)
        def no_car(g): g.d(g.r(g.r(a.LOCAL) + 0xBC) + 0x318, 0)
        def car_vt(g): g.d(g.E, 0x1234)
        def no_vehicle(g): g.d(g.E + 0xE4, 0)
        def vehicle_vt(g): g.d(g.V, 0x1234)
        def no_spawner(g): g.d(g.E + a.OWN_SPAWNER, 0)
        def spawner_vt(g): g.d(g.own, 0x1234)
        def spawner_is_7(g): g.d(g.E + a.OWN_SPAWNER, g.s7)
        def no_data(g): g.d(g.s7 + 0x14, 0)
        def not_connected(g): g.d(g.r(a.ONLINE) + 0xA4, 2)
        for breaker in (no_online, no_challenge, no_challenge_data, no_local, no_player, no_car, car_vt, no_vehicle,
                        vehicle_vt, no_spawner, spawner_vt, spawner_is_7, no_data, not_connected):
            with self.subTest(breaker.__name__):
                g, ref = self.both(); breaker(g); breaker(ref)
                self.assertEqual(self.same(g, ref, 's7'), ('original', g.s7))

    def test_stats_prefix_and_interface(self):
        self.assertEqual(a.stats_init()[:old.LATCH_R2], old.stats_init()[:old.LATCH_R2])
        self.assertEqual(a.stats_init(a.HOST_ONLY)[:4], struct.pack('<I', 1))
        for name in ('SITE', 'EF1B10', 'SPNFIX', 'MODE', 'CALLS', 'MATCHED', 'REDIRECT', 'FAR', 'NO_OWN', 'LATCH_E', 'ROLE',
                     'ROLE_READS', 'LATCH_CHAL', 'UNLATCH', 'OFF', 'HOST_ONLY', 'ALL_CLIENTS'):
            self.assertEqual(getattr(a, name), getattr(old, name), name)
        self.assertEqual(struct.unpack_from('<I', a.stats_init(), a.GAP_MS)[0], 500)
        self.assertEqual(struct.unpack_from('<f', a.stats_init(), a.ORIGIN_R2)[0], 10000.0)
        self.assertGreater(min(sum(x * x for x in p) for p in (TRACK_FIRST, TRACK_LAND, TRACK_END, GARAGE, HILLTOP)),
                           100 * a.ORIGIN_RADIUS ** 2)                 # every known track point is > 1 km from the origin

    def test_no_tick_call_before_the_gates(self):
        for kw in (dict(mode=a.OFF), dict(lan=False), dict(challenge=OTHER)):
            g = Game(**kw); g.track(g.s7); g.track(g.own); self.assertEqual(g.tick_calls, 0, kw)


class Anchors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import build_cutscene_night_candidate as cand, build_handback_package as pkg
        cls.r2 = cand.build_client(cand.base('client'))[0]
        cls.pkg = pkg.client_image(cls.r2)[0]

    def test_patch_client_like_old_t(self):
        from pe_image_readonly import PE32
        out, info = a.patch_client(self.pkg); ref, ref_info = old.patch_client(self.pkg)
        pe = PE32(out)
        for key in ('code', 'stats', 'site', 'original', 'mode'): self.assertEqual(info[key], ref_info[key], key)
        code, stats = int(info['code'], 16), int(info['stats'], 16)
        self.assertEqual(pe.read(a.SITE, 5), a.site_call(a.SITE, code))
        expect = a.make_code(code, stats); self.assertEqual(pe.read(code, len(expect)), expect)
        self.assertEqual(pe.read(stats, a.STATS_SIZE), a.stats_init())
        self.assertEqual([s['name'] for s in pe.sections], [s['name'] for s in PE32(ref).sections])
        site = PE32(self.pkg).offset(a.SITE, 5)
        diff = [i for i in range(len(self.pkg)) if self.pkg[i] != out[i]]
        self.assertTrue(all(site <= i < site + 5 or i < 0x1000 for i in diff))
        with self.assertRaises(ValueError): a.patch_client(out)        # sections already present
        with self.assertRaises(ValueError): a.patch_client(ref)        # old T installed: the two exclude each other

    def test_anchors_on_r2_and_package(self):
        from pe_image_readonly import PE32
        from scene_load_hold_adapter import iat_name
        for raw in (self.r2, self.pkg):
            pe = PE32(raw)
            self.assertEqual(a.original_target(pe), a.SPNFIX)
            self.assertEqual(iat_name(raw, a.TICK_IAT), 'GetTickCount')
            self.assertEqual(pe.read(0xEF21D4, 8), bytes.fromhex('508bcbe8') + pe.read(0xEF21D8, 4))  # push eax; mov ecx,ebx; call
            self.assertEqual(pe.read(0xEF1BE7, 4), bytes.fromhex('8b542428'))    # EF1B10: edx = transform* -> vt+140
            self.assertEqual(pe.read(0xEF1C09, 3), bytes.fromhex('c20400'))      # ret 4

    def test_code_fits_and_runs_at_the_patched_address(self):
        out, info = a.patch_client(self.pkg)
        self.assertLess(len(a.make_code(int(info['code'], 16), int(info['stats'], 16))), 0x1000)


if __name__ == '__main__':
    unittest.main()
