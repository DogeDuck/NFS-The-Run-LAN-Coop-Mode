"""13.41 tunnel catch-up and the pause menu (Claude 08.12.2026, OFFLINE ONLY, PAUSE-NACHHOLEN-1341-2026-12-08.md).

Unicorn on the REAL installed client 5507e4f9 (v0.7.17-TEST, frozen_builds; its 7 = tunnel1341_catchup_adapter Part 1-6
byte for byte, its intro_catchup = make_code(skip_151=True)) and on 5507e4f9 with the candidate pause1341_guard_adapter.
World as in test_tunnel1341_ols_part5 (route through real 13.41 level positions, One Last Shot, tunnel entry / exit on
every client, DT = 100 ms, the world applies every teleport). New here: the pause menu per client and frame
(.pausest ACTIVE = 1 and minimap byte 0 every frame while open; on closing ACTIVE = 0 and the byte back to REQ, M on),
a race-intro-like HUD hide that lets intro_catchup teleport (and arm its snapback check) before the tunnel, and an
optional server snapback of intro_catchup teleports.

  BaseBuild: what the pause does to the tunnel catch-up today ([Emu] for the analysis).
  Guard: the candidate (intro_catchup's snapback check never survives a pause menu in 13.41).
  Switches: codes 7 / 9, Part 5 MODE OFF, another challenge -> exactly the base events.
  Patch: what patch_client changes in the file (only .t41cu, the .t41cud tail and two VirtualSizes).
"""
import struct
import unittest

import intro_catchup_adapter as intro
import pause1341_guard_adapter as pg
import tunnel1341_catchup_adapter as c7
import test_tunnel1341_ols_part5 as p5
from pe_image_readonly import PE32

DT, NIS_F, ENV, G1341 = p5.DT, p5.NIS_F, p5.ENV, p5.G1341
S_ARM = p5.CUM[2]                                  # 1324 / 84 / 1493: 814 m from the NIS locator (Part 6: FAR)
ARM_F, ARM_FRAMES = 5, 60                          # race-intro-like HUD hide: frames 5 .. 65 (6 s)
BUILD = '5507e4f9'                                 # installed v0.7.17-TEST client
RETRY_ARMED = c7.INTRO_DATA + intro.RETRY_ARMED
_IMG = {}


def images():
    if not _IMG:
        import frozen_builds
        base = frozen_builds.image(BUILD)          # SkipTest if backup / package delta is missing
        _IMG.update(base=base, guard=pg.patch_client(base)[0])
    return _IMG


def section(raw, name):
    pe = PE32(raw)
    return [pe.base + s['rva'] for s in pe.sections if s['name'] == name][0]


class Client(p5.Car):
    def guard_stats(self):
        raw = bytes(self.u.mem_read(section(self.raw, c7.DATA_SECTION.decode()), pg.DATA_SIZE))
        return pg.decode(raw) if pg.layout_ok(raw) else None

    def armed(self): return self.dword(RETRY_ARMED)


def always(_f, _k): return False


def sim(img, cars, seconds=40, paused=always, arm=None, snap_intro=None, slow=None, env=ENV, guid=G1341, keep=False,
        setup=None, snap_once=False):
    """cars: [(route s, speed m/s)], slot = index = client. paused(f, k): client k in the pause menu in frame f (its car
    drives on at its speed: pause AI). arm: car that stands during the race-intro-like hide (frames ARM_F ..), so
    intro_catchup puts it behind the scene car at the hide end and arms its snapback check. snap_intro: frames after an
    intro_catchup teleport after which the server puts the car back on its old track (snapback). slow: (frame, car,
    speed) one car changes its speed. setup(clients) runs before the first frame (hooks). Returns (events, stats per
    client[, clients, s]); event = dict(f, client, car, by 'intro' / '7' / 'ols', before, after, lead (route s of the
    leading car before the teleport), paused)."""
    n = len(cars)
    s, v = [float(a) for a, _ in cars], [float(b) for _, b in cars]
    cl = [Client(img, k, n, env=env, challenge=guid) for k in range(n)]
    if setup: setup(cl)
    events, seen, was = [], [0] * n, [False] * n
    carry, crossed, hides, delayed = None, False, [], []
    if arm is not None: hides += [(ARM_F, 0), (ARM_F + ARM_FRAMES, 1)]
    for f in range(seconds * 1000 // DT):
        ev = [('hud', show) for hf, show in hides if hf == f]
        if slow and slow[0] == f: v[slow[1]] = float(slow[2])
        for df, car, ds in [d for d in delayed if d[0] == f]: s[car] = ds
        delayed = [d for d in delayed if d[0] != f]
        frozen = arm is not None and ARM_F <= f < ARM_F + ARM_FRAMES
        for i in range(n):
            ns = s[i] + (0.0 if frozen and i == arm else v[i]) * DT / 1000.0
            if not crossed and s[i] < p5.S_TRIG <= ns:              # One Last Shot (story car = slot 0)
                crossed, carry = True, (0, ns if i == 0 else s[0], f)
                ev.append(('hud', 0)); hides.append((f + NIS_F, 1))
            if s[i] < p5.S_ENTRY <= ns: ev.append(('hide',))
            if s[i] < p5.S_EXIT <= ns: ev.append(('unhide',))
            s[i] = ns
        if carry and f <= carry[2] + NIS_F:
            car, s0, f0 = carry
            s[car] = s0 + (p5.S_END - s0) * (f - f0) / NIS_F
        for k, c in enumerate(cl):
            for i in range(n): c.put(i, s[i])
            for e in ev:
                if e[0] == 'hud': c.set_visible(e[1])
                elif e[0] == 'hide': c.hide()
                else: c.unhide()
            now = paused(f, k)
            if now: c.pause(True)
            elif was[k]:                                             # pause closed: AI off, byte back to REQ (M on)
                c.pause(False)
                c.u.mem_write(p5.t7.tt.MINIMAP_OBJ + 4, bytes([c.t41()[c7.REQ]]))
            was[k] = now
        snap_s = list(s)
        for k, c in enumerate(cl):
            before = p5.counters(c)
            c.frame()
            after = p5.counters(c)
            for (t, car, p) in c.teleports[seen[k]:]:
                if car is None: continue
                by = 'ols' if after[0] > before[0] else 'intro' if after[1] > before[1] else '7'
                to = p5.project(p)
                events.append(dict(f=f, client=k, car=car, by=by, before=snap_s[car], after=to, lead=max(snap_s),
                                   paused=paused(f, k)))
                s[car] = to
                if by == 'intro' and snap_intro is not None:
                    delayed.append((f + 1 + snap_intro, car, snap_s[car] + v[car] * (snap_intro + 1) * DT / 1000.0))
                    if snap_once:
                        snap_intro = None
            seen[k] = len(c.teleports)
    stats = [dict(c7=c.c7_stats(), intro=c.intro_stats(), guard=c.guard_stats(), armed=c.armed()) for c in cl]
    return (events, stats, cl, s) if keep else (events, stats)


def mode_off(raw):
    """`raw` with Part 5 MODE OFF (.t41cud+658 = OLS_OFF in the file image)."""
    cd = pg._sections(raw)[c7.DATA_SECTION]
    out = bytearray(raw)
    struct.pack_into('<I', out, cd['raw'] + c7.O_MODE, c7.OLS_OFF)
    return bytes(out)


# ---- scenarios -------------------------------------------------------------------------------------------------------
# HOST (slot 0) drives 44 m/s from S_ARM; GAST (slot 1) stands 140 m behind during the race-intro-like hide, is put
# 8 m behind the HOST by intro_catchup at its end (snapback check armed), then the pause AI drives him at 30 m/s:
# ~600 m behind at the tunnel entry (02.12. Lauf 1: GAST paused at 18:21:02, 1 s after the start catch-up 18:21:01).
LIVE1 = [(S_ARM, 44.0), (S_ARM - 140.0, 30.0)]
PAUSE_AFTER_ARM = lambda f, k: k == 1 and f >= ARM_F + ARM_FRAMES + 2       # GAST: pause 0.2 s after the catch-up
PAUSE_ALL = lambda f, k: k == 1                                               # GAST paused the whole time
# the paused GAST leads: put 8 m behind the HOST at the hide end, then the pause AI drives him faster than the HOST
LEADER = [(S_ARM, 30.0), (S_ARM - 140.0, 44.0)]


def by_kind(events, client=None):
    return [(e['by'], e['car']) for e in events if client is None or e['client'] == client]


class _Base(unittest.TestCase):
    def setUp(self):
        self.img = images()

    def gap_at_end(self, s):
        return s[0] - s[1]


class BaseBuild(_Base):
    """The installed 5507e4f9: where the pause menu interferes with the tunnel catch-up ([Emu] for the analysis)."""

    def test_paused_follower_is_caught_up_by_7(self):
        """Pause alone does not block 7: GAST paused the whole time, ~750 m behind -> one 7 teleport 4.5 s after the
        entry, forward, while the pause menu is open."""
        events, st = sim(self.img['base'], [(S_ARM, 44.0), (S_ARM - 120.0, 30.0)], paused=PAUSE_ALL)
        self.assertEqual(by_kind(events), [('7', 1)], events)
        self.assertTrue(events[0]['paused'])
        self.assertEqual((st[1]['c7']['out'], st[1]['c7']['aborts']), (1, 0))

    def test_stale_snapback_check_fires_at_the_entry_and_cancels_7(self):
        """02.12. Lauf 1: intro_catchup's snapback check (armed by the start catch-up) waits through the pause (pause =
        'scene'); S2 masks the byte at the phase start -> the check teleports the GAST behind RETRY_SLOT (HOST) at the
        entry, 7 counts ABORTS 1 and never checks again."""
        events, st = sim(self.img['base'], LIVE1, paused=PAUSE_AFTER_ARM, arm=1)
        kinds = by_kind(events)
        self.assertEqual(kinds, [('intro', 1), ('intro', 1)], events)   # start catch-up, stale check at the entry
        self.assertEqual(st[1]['intro']['snapback_retries'], 1)
        self.assertEqual((st[1]['c7']['out'], st[1]['c7']['aborts'], st[1]['c7']['teleports']), (1, 1, 0))

    def test_stale_check_snapped_back_means_no_catch_up(self):
        """Same, the server restores the stale intro teleport (snapback): 7 aborted -> the GAST stays far behind for the
        rest of the tunnel (55 s: the release waits SUSPENDS after the intro teleport, then the abort)."""
        events, st, cl, s = sim(self.img['base'], LIVE1, paused=PAUSE_AFTER_ARM, arm=1, snap_intro=3, keep=True,
                                seconds=55)
        self.assertEqual(by_kind(events), [('intro', 1), ('intro', 1)], events)
        self.assertEqual((st[1]['c7']['aborts'], st[1]['c7']['teleports']), (1, 0))
        self.assertGreater(self.gap_at_end(s), 300.0)

    def test_paused_leader_is_moved_back(self):
        """The paused GAST leads at the entry: the stale check moves him BACK behind the HOST (RETRY_SLOT); then the
        HOST leads and his 7 has nobody to catch up to."""
        events, st = sim(self.img['base'], LEADER, paused=PAUSE_AFTER_ARM, arm=1, seconds=55)
        self.assertEqual(by_kind(events), [('intro', 1), ('intro', 1)], events)
        back = events[1]
        self.assertTrue(back['paused'])
        self.assertEqual(back['before'], back['lead'])                  # he was the leader ...
        self.assertLess(back['after'], back['before'] - 50.0)           # ... and is put back
        self.assertEqual(st[0]['c7']['teleports'], 0)


class Guard(_Base):
    """5507e4f9 + pause1341_guard_adapter: an armed snapback check of intro_catchup dies with the pause menu (13.41)."""

    def test_stale_check_voided_and_7_catches_up(self):
        """02.12. Lauf 1 with the guard: STALE 1, no intro teleport at the entry, one 7 teleport forward while the pause
        menu is open, no abort."""
        events, st = sim(self.img['guard'], LIVE1, paused=PAUSE_AFTER_ARM, arm=1, seconds=55)
        self.assertEqual(by_kind(events), [('intro', 1), ('7', 1)], events)
        e = events[1]
        self.assertTrue(e['paused'])
        self.assertGreater(e['after'], e['before'] + 300.0)
        self.assertEqual(st[1]['guard'], {'stale': 1})
        self.assertEqual((st[1]['armed'], st[1]['intro']['snapback_retries']), (0, 0))
        self.assertEqual((st[1]['c7']['out'], st[1]['c7']['aborts'], st[1]['c7']['teleports']), (1, 0, 1))
        self.assertEqual(st[0]['guard'], {'stale': 0})

    def test_same_tunnel_catch_up_as_without_the_stale_check(self):
        """The 7 teleport of the guarded run = the one of the same run without any pause (same frame, same target)."""
        events, _ = sim(self.img['guard'], LIVE1, paused=PAUSE_AFTER_ARM, arm=1, seconds=55)
        ref, _ = sim(self.img['base'], LIVE1, arm=1, seconds=55)
        pick = lambda ev: [(e['f'], e['car'], round(e['after'], 1)) for e in ev if e['by'] == '7']
        self.assertEqual(pick(events), pick(ref))
        self.assertEqual(len(pick(ref)), 1)

    def test_stale_check_snapped_back_is_no_longer_possible(self):
        """Even if the server would snap intro teleports back: the stale check never fires, 7 catches up, the GAST ends
        right behind the HOST."""
        events, st, cl, s = sim(self.img['guard'], LIVE1, paused=PAUSE_AFTER_ARM, arm=1, snap_intro=3, keep=True,
                                seconds=55)
        self.assertEqual(by_kind(events), [('intro', 1), ('7', 1)], events)
        self.assertEqual((st[1]['guard'], st[1]['c7']['aborts']), ({'stale': 1}, 0))
        self.assertLess(abs(self.gap_at_end(s)), 300.0)

    def test_paused_leader_stays_and_host_is_caught_up(self):
        """The paused GAST leads: not moved back; the HOST (follower) is caught up by his own 7."""
        events, st = sim(self.img['guard'], LEADER, paused=PAUSE_AFTER_ARM, arm=1, seconds=55)
        self.assertEqual([(e['by'], e['client'], e['car']) for e in events], [('intro', 1, 1), ('7', 0, 0)], events)
        self.assertGreater(events[1]['after'], events[1]['before'])
        self.assertEqual((st[1]['guard'], st[0]['c7']['teleports']), ({'stale': 1}, 1))

    def test_pause_alone_unchanged(self):
        """No armed check (no catch-up before the pause): events = base, STALE 0."""
        for cars in ([(S_ARM, 44.0), (S_ARM - 120.0, 30.0)], LIVE1):
            with self.subTest(cars=cars):
                eb, _ = sim(self.img['base'], cars, paused=PAUSE_ALL)
                events, st = sim(self.img['guard'], cars, paused=PAUSE_ALL)
                self.assertEqual(events, eb)
                self.assertEqual([x['guard'] for x in st], [{'stale': 0}] * 2)

    def test_fresh_check_without_pause_unchanged(self):
        """Without a pause the snapback check works as before: the server snapback at the start is undone again
        (snapback_retries 1), events = base, STALE 0."""
        for snap in (None, 3):
            with self.subTest(snap=snap):
                eb, sb = sim(self.img['base'], LIVE1, arm=1, snap_intro=snap, seconds=55)
                events, st = sim(self.img['guard'], LIVE1, arm=1, snap_intro=snap, seconds=55)
                self.assertEqual(events, eb)
                self.assertEqual(st[1]['intro']['snapback_retries'], 0 if snap is None else 1)
                self.assertEqual(st[1]['guard'], {'stale': 0})

    def test_guard_changes_only_the_two_dwords(self):
        """At every pass of the 30 guard bytes: EAX..EDI, EBP, ESP and 64 bytes at ESP unchanged; RETRY_ARMED 1 -> 0
        exactly once (the pass with the pause open)."""
        site = pg.guard_site(section(self.img['guard'], c7.CODE_SECTION.decode()),
                             section(self.img['guard'], c7.DATA_SECTION.decode()))
        regs = [getattr(p5.X, 'UC_X86_REG_' + r) for r in ('EAX', 'EBX', 'ECX', 'EDX', 'ESI', 'EDI', 'EBP', 'ESP')]
        passes = {}

        def setup(cl):
            for k, c in enumerate(cl):
                log = passes.setdefault(k, [])

                def at(u, pc, size, data, log=log):
                    esp = u.reg_read(p5.X.UC_X86_REG_ESP)
                    state = (tuple(u.reg_read(r) for r in regs), bytes(u.mem_read(esp, 0x40)),
                             struct.unpack('<I', u.mem_read(RETRY_ARMED, 4))[0])
                    if pc == site: log.append([state])
                    elif log and len(log[-1]) == 1: log[-1].append(state)
                c.u.hook_add(p5.UC_HOOK_CODE, at, begin=site, end=site)
                c.u.hook_add(p5.UC_HOOK_CODE, at, begin=site + pg.GUARD_LEN, end=site + pg.GUARD_LEN)

        sim(self.img['guard'], LIVE1, paused=PAUSE_AFTER_ARM, arm=1, seconds=30, setup=setup)
        self.assertGreater(len(passes[1]), 100)
        for k, log in passes.items():
            for p in log:
                self.assertEqual(len(p), 2)
                self.assertEqual(p[0][:2], p[1][:2])
            disarm = [p for p in log if (p[0][2], p[1][2]) == (1, 0)]
            self.assertEqual(len(disarm), 1 if k == 1 else 0)


class Switches(_Base):
    """Code 7, code 9, Part 5 MODE OFF and another challenge switch the guard off: events = base, STALE 0."""

    def test_switches(self):
        cases = ((ENV + '7', False, G1341), (ENV + '9', False, G1341), (ENV, True, G1341), (ENV, False, p5.OTHER))
        for env, off, guid in cases:
            with self.subTest(env=env, mode_off=off, other=guid != G1341):
                base, guard = (mode_off(self.img[n]) if off else self.img[n] for n in ('base', 'guard'))
                eb, _ = sim(base, LIVE1, paused=PAUSE_AFTER_ARM, arm=1, env=env, guid=guid, seconds=55)
                events, st = sim(guard, LIVE1, paused=PAUSE_AFTER_ARM, arm=1, env=env, guid=guid, seconds=55)
                self.assertEqual(events, eb)
                self.assertEqual([x['guard'] for x in st], [{'stale': 0}] * 2)


class Patch(_Base):
    """patch_client on the real 5507e4f9: what changes in the file."""

    def test_check(self):
        self.assertEqual((pg.check(self.img['base']), pg.check(self.img['guard'])), ('native', 'patched'))
        with self.assertRaises(ValueError):
            pg.patch_client(self.img['guard'])
        self.assertEqual((c7._ols.__module__, c7._ols.__name__), (c7.__name__, '_ols'))   # wrap gone after the build

    def test_layout(self):
        base, guard = self.img['base'], self.img['guard']
        sb, sg = pg._sections(base), pg._sections(guard)
        cu, cd = sg[c7.CODE_SECTION], sg[c7.DATA_SECTION]
        self.assertEqual((sb[c7.CODE_SECTION]['vs'], sb[c7.DATA_SECTION]['vs']), (0x1FF2, 0x740))
        self.assertEqual((cu['vs'], cd['vs']), (0x1FFA, 0x780))
        self.assertEqual({k: (v['va'], v['raw'], v['size']) for k, v in sb.items()},
                         {k: (v['va'], v['raw'], v['size']) for k, v in sg.items()})
        self.assertEqual(len(base), len(guard))
        site = pg.guard_site(cu['va'], cd['va'])
        off = cu['raw'] + site - cu['va']
        self.assertEqual(guard[off:off + pg.GUARD_LEN], pg._guard_bytes(cd['va']))
        init = cu['raw'] + pg.INIT_OFFSET
        expected_init = pg.fs.init_code(cu['va'] + pg.INIT_OFFSET, cd['va'], bits=c7.BITS, ready_last=True)
        self.assertEqual(guard[init:init + len(expected_init)], expected_init)
        self.assertEqual(guard[cu['raw']:cu['raw'] + c7.S2_OFFSET], base[cu['raw']:cu['raw'] + c7.S2_OFFSET])   # S1
        self.assertEqual(guard[cd['raw'] + pg.G_BASE:cd['raw'] + pg.DATA_SIZE], pg.data_tail())

    def test_only_t41cu_and_the_t41cud_tail_change(self):
        base, guard = self.img['base'], self.img['guard']
        sg = pg._sections(guard)
        cu, cd = sg[c7.CODE_SECTION], sg[c7.DATA_SECTION]
        allowed = [(cu['raw'], cu['raw'] + cu['size']), (cd['raw'] + pg.G_BASE, cd['raw'] + pg.DATA_SIZE),
                   (cu['header'] + 8, cu['header'] + 12), (cd['header'] + 8, cd['header'] + 12)]
        self.assertNotEqual(base, guard)
        masked = bytearray(guard)
        for a, b in allowed: masked[a:b] = base[a:b]
        self.assertEqual(bytes(masked), base)
        self.assertEqual(base[cd['raw']:cd['raw'] + pg.G_BASE], guard[cd['raw']:cd['raw'] + pg.G_BASE])

    def test_guard_reads_only_known_addresses(self):
        """The guard's operands: intro_catchup's RETRY_ARMED (twice), .pausest ACTIVE and the own STALE dword."""
        cd = pg._sections(self.img['guard'])[c7.DATA_SECTION]
        g = pg._guard_bytes(cd['va'])
        ops = [struct.unpack_from('<I', g, o)[0] for o in (2, 11, 20, 26)]
        self.assertEqual(ops, [RETRY_ARMED, pg.PAUSE_ACTIVE, RETRY_ARMED, cd['va'] + pg.G_STALE])
        self.assertEqual(pg.PAUSE_ACTIVE, 0x2B85000)


if __name__ == '__main__':
    unittest.main()
