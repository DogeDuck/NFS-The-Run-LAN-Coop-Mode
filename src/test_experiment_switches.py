"""0.7.15-EXPERIMENT (topic H): proofs on the BUILT bytes.

- the default build and THERUN_PKG_VERSION=0.7.14-TEST / 0.7.14-HANDBACK-CANDIDATE still give exactly 0.7.14;
- every candidate stub sits where experiment_switches put it, regenerated from its module;
- every wrapper (Unicorn, real bytes): no letter -> fix, its letter -> exactly the previous target, other letters ->
  fix; registers, EFLAGS and ESP unchanged; THERUN_FIX_OFF read once per process; Q replays the original jne;
- the 25906C4 chain J -> SV -> A -> F1 -> native runs end to end in every letter combination;
- task I: E (stage end) from the real sites 993654/99C03B through wrapper, stub or relocated native pair to the native
  continuation (LAN connected / offline x E on / off); G at EF21D7 in chain order G wrapper -> G2 -> T wrapper -> T
  track -> .spnfix for every G/T combination, and G1 at 2B8027A.
- 25.11. rebuild (B Z Y M W X, server I N O): every new stub regenerated from its module; every new wrapper on the real
  bytes (generic Wrappers test, plus letter sets above the low byte); chains through shared places in every letter
  combination: EF21D7 X -> G -> T -> .spnfix, 23E288C W -> B -> 447720, 2581C2C W -> K -> 11540A0, E60AF7 Y -> Z ->
  E11B70, 246F2B4 Y -> J -> .qtelbus; the M block from 901604 to 901617 (result byte, native vs fixed); server I from
  1356831 to 1356836/1356870 (stub vs relocated native compare).
- 26.11. (server C and L, digit codes): C from 13E7116 through the wrapper to .csg or the relocated native 7 bytes ->
  13E711D; L from CALL 13CC31E through the wrapper to .teamfin (1.2/11.4 -> ForceEndRace, other -> .racefin) or
  straight to .racefin; the switch routine with digit codes 0-9 (raw byte compare before 'and al,0DF').
- 26.11. day (codes 2 3 4 5, PAKET-EXPERIMENT-2026-11-18.md section 13): client 2 from 98CF9C through the wrapper to
  .ac26tm (own record native, foreign record skipped) or Codex' .cooptmr; client 3 (bit 10000, 'test byte [flags+2]')
  from 990A50 to .btlrg or .btlphg; server 4 from 1404300 to .csdl or the relocated 9 bytes -> 1404309; server 5:
  CALL 13D6446 and 127EAA1 through the same flag to the convoy selector/matrix or the shipped S2, with real 13DAD50:
  two humans get exactly the S2 slots and poses (ConvoySpawn), humans 3/4 go behind the roster.
"""
import json, os, struct, subprocess, sys, unittest
from pathlib import Path
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
import build_cutscene_night_candidate as cand
import build_handback_package as pkg
import experiment_switches as x
import fix_switches as fs
from pe_image_readonly import PE32
from build_test_package import sha

ROOT = Path(__file__).resolve().parent
CLIENT_0714, SERVER_0714 = x.CLIENT_0714, x.SERVER_0714
GETENV, STACK, RET = 0x50000000, 0x51000000, 0x52000000
REGS = (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP)
ZF, CF, SF = 0x40, 0x01, 0x80


def fb_image_458():
    """29.11. late: the experiment server before code F (458ebe3c, frozen_builds) stays readable by experiment_live_stats."""
    import frozen_builds as fb
    return fb.image('458ebe3c')


def section(pe, name):
    s = [v for v in pe.sections if v['name'] == name]
    assert len(s) == 1, name
    return pe.base + s[0]['rva'], s[0]


def images():
    if not hasattr(images, 'cache'):
        c = pkg.client_image(cand.build_client(cand.base('client'))[0])[0]   # 0.7.14 path (no -EXPERIMENT here)
        s = pkg.server_final(pkg.server_before())[0]
        xc, rc = x.client(c); xs, rs = x.server(s)
        images.cache = c, s, xc, xs, rc, rs
    return images.cache


class Machine:
    """Experiment section + data + IAT; every target page filled with NOPs; stops at the first stop address."""
    def __init__(self, raw, code_name, data_name, env, stops, extra=()):
        pe = PE32(raw); self.pe = pe
        u = self.u = Uc(UC_ARCH_X86, UC_MODE_32); mapped = set()
        def map_page(page):
            if page not in mapped: u.mem_map(page, 0x1000); mapped.add(page)
        for name in (code_name, data_name) + tuple(extra):
            va, s = section(pe, name)
            for p in range(va, va + ((s['size'] + 0xFFF) & ~0xFFF), 0x1000): map_page(p)
            u.mem_write(va, pe.read(va, s['size']))
        self.code, _ = section(pe, code_name); self.data, _ = section(pe, data_name)
        for target in stops:
            page = target & ~0xFFF
            if page not in mapped: map_page(page); u.mem_write(page, b'\x90' * 0x1000)
        for page in (x.GETENV_IAT & ~0xFFF, GETENV, RET): map_page(page)
        u.mem_map(STACK, 0x10000)
        u.mem_write(x.GETENV_IAT, struct.pack('<I', GETENV)); u.mem_write(GETENV, b'\xc3'); u.mem_write(RET, b'\x90')
        self.env, self.getenv, self.stops, self.stopped, self.first = env, 0, set(stops), None, True
        u.hook_add(UC_HOOK_CODE, self.hook)

    def hook(self, emu, pc, size, d):
        if pc == GETENV:
            self.getenv += 1
            sp = emu.reg_read(UC_X86_REG_ESP); back, name, buf, n = struct.unpack('<4I', emu.mem_read(sp, 16))
            assert bytes(emu.mem_read(name, len(fs.ENV_NAME))) == fs.ENV_NAME
            if self.env is None: emu.reg_write(UC_X86_REG_EAX, 0)
            else:
                v = self.env.encode()
                if len(v) < n: emu.mem_write(buf, v + b'\0'); emu.reg_write(UC_X86_REG_EAX, len(v))
                else: emu.reg_write(UC_X86_REG_EAX, len(v) + 1)
            emu.reg_write(UC_X86_REG_ESP, sp + 16); emu.reg_write(UC_X86_REG_EIP, back)
        elif self.first: self.first = False                          # the start itself may be a stop (A wrapper)
        elif pc in self.stops and self.stopped is None:
            self.stopped = pc; emu.emu_stop()

    def run(self, start, eflags=0x202 | ZF, setup=lambda u: None):
        u = self.u; esp = STACK + 0x8000; self.stopped, self.first = None, True
        u.mem_write(esp, struct.pack('<II', 0x13572468, 0x2468ACE0))       # caller's return address + an argument
        u.reg_write(UC_X86_REG_ESP, esp)
        for i, r in enumerate(REGS): u.reg_write(r, 0x01010101 * (i + 1))
        u.reg_write(UC_X86_REG_EFLAGS, eflags); setup(u)
        before = [u.reg_read(r) for r in REGS] + [u.reg_read(UC_X86_REG_EFLAGS) & 0xCD5]
        u.emu_start(start, 0, count=5000)
        after = [u.reg_read(r) for r in REGS] + [u.reg_read(UC_X86_REG_EFLAGS) & 0xCD5]
        return self.stopped, before, after, u.reg_read(UC_X86_REG_ESP) - esp, bytes(u.mem_read(esp, 8))

    def counters(self, i): return struct.unpack('<II', self.u.mem_read(self.data + 8 * i, 8))
    def flags(self): return struct.unpack('<I', self.u.mem_read(self.data + fs.FLAGS, 4))[0]


class DefaultVariants(unittest.TestCase):
    """Requirement 1: without -EXPERIMENT the package bytes are exactly 0.7.14 (subprocess per THERUN_PKG_VERSION)."""
    def variant(self, version):
        env = dict(os.environ); env.pop('THERUN_PKG_VERSION', None)
        if version is not None: env['THERUN_PKG_VERSION'] = version
        code = ('import json, build_handback_package as b, build_cutscene_night_candidate as cand\n'
                'from build_test_package import sha\n'
                "c, _, s, _ = b.final_images(cand.build_client(cand.base('client'))[0], b.server_before())\n"
                "print(json.dumps(dict(version=b.VERSION, dest=b.DEST.relative_to(b.ROOT).as_posix(), experiment=b.EXPERIMENT,"
                " public=b.PUBLIC, client=sha(c), server=sha(s))))\n")
        p = subprocess.run([sys.executable, '-c', code], cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout.strip().splitlines()[-1])

    def test_default_and_0714_versions_are_byte_identical(self):
        for version, dest in ((None, 'outputs/handback-0.7.14/TheRun-Coop-v0.7.14-HANDBACK-CANDIDATE'),
                              ('0.7.14-HANDBACK-CANDIDATE', 'outputs/handback-0.7.14/TheRun-Coop-v0.7.14-HANDBACK-CANDIDATE'),
                              ('0.7.14-TEST', 'outputs/release-0.7.14/TheRun-Coop-v0.7.14-TEST')):
            with self.subTest(version=version):
                r = self.variant(version)
                self.assertEqual((r['client'], r['server']), (CLIENT_0714, SERVER_0714))
                self.assertEqual(r['dest'], dest); self.assertFalse(r['experiment'])
                receipt = json.loads((ROOT / dest).parent.joinpath('handback-receipt.json').read_text(encoding='utf-8-sig'))
                self.assertEqual((receipt['client_sha256'], receipt['server_sha256']), (CLIENT_0714, SERVER_0714))

    def test_experiment_version(self):
        r = self.variant('0.7.15-EXPERIMENT')
        _, _, xc, xs, _, _ = images()
        self.assertEqual(r['dest'], 'outputs/experiment-0.7.15/TheRun-Coop-v0.7.15-EXPERIMENT')
        self.assertTrue(r['experiment']); self.assertFalse(r['public'])
        fxc, _, fxs, _ = pkg.fixes_151_on_switch_images(xc, xs)        # 06.12. evening: 1.51 fixes on top (final_images)
        self.assertEqual((r['client'], r['server']), (sha(fxc), sha(fxs)))
        self.assertNotIn(r['client'], (CLIENT_0714,)); self.assertNotEqual(r['server'], SERVER_0714)


class Placement(unittest.TestCase):
    """Every candidate stub (regenerated from its module) and every rewired place, on the experimental images."""
    @classmethod
    def setUpClass(cls):
        cls.c, cls.s, cls.xc, cls.xs, cls.rc, cls.rs = images()
        cls.pc, cls.ps = PE32(cls.xc), PE32(cls.xs)

    def entry(self, i, server=False):
        return int((self.rs if server else self.rc)['switch_code'], 16) + x.ENTRY * i

    def test_iat_is_getenv(self):
        for raw in (self.c, self.s, self.xc, self.xs): self.assertEqual(x.import_name(raw, x.GETENV_IAT), x.GETENV_NAME)

    def test_client_stubs_and_sites(self):
        import start_grid_alias_adapter as f1, t_hero_151_candidate as track, takeover_151_gate_adapter as tk   # 08.12.: T
        import qtelbus_any_mode_switch as q, jack_parent_vehicle_adapter as jack, scene_camera_gate_adapter as cam
        import stage_end_lan_continue as stage, racestart151_adapter as rs
        pe, rd = self.pc, self.pc.read
        dw = lambda va: struct.unpack('<I', rd(va, 4))[0]
        code, _ = section(pe, '.expsw'); data, _ = section(pe, '.expswd')
        self.assertEqual(rd(code + x.INIT_OFFSET, len(fs.init_code(0, 0, bits=fs.EXPERIMENT_CLIENT_BITS, ready_last=True))),
                         fs.init_code(code + x.INIT_OFFSET, data, x.GETENV_IAT, fs.EXPERIMENT_CLIENT_BITS, ready_last=True))
        self.assertEqual(rd(data, x.DATA_SIZE), x.data_init())
        a, ad = section(pe, '.gridali')[0], section(pe, '.gridals')[0]
        blob = f1.make_code(a, ad); self.assertEqual(rd(a, len(blob)), blob)
        self.assertEqual(rd(ad, f1.STATS_SIZE), f1.stats_init(f1.HYBRID))
        t, td = section(pe, '.gridtrk')[0], section(pe, '.gridtrs')[0]
        blob = track.make_code(t, td, track.SPNFIX); self.assertEqual(rd(t, len(blob)), blob)
        self.assertEqual(rd(td, track.STATS_SIZE), track.stats_init())
        g, gd = section(pe, '.tkgate')[0], section(pe, '.tkgates')[0]
        blob = tk.make_code(g, gd); self.assertEqual(rd(g, len(blob)), blob); self.assertEqual(rd(gd, tk.STATS_SIZE), tk.stats_init())
        j, jd = section(pe, '.jkparc')[0], section(pe, '.jkpard')[0]
        blob, entries = jack.make_code(j, jd, 0x2B92000, self.entry(0))        # J2 chains .qtelbus and the A wrapper
        self.assertEqual(rd(j, len(blob)), blob); self.assertEqual(rd(jd, jack.STATS_SIZE), jack.stats_init())
        k, kd = section(pe, '.scamg')[0], section(pe, '.scamd')[0]
        blob = cam.make_code(k, kd); self.assertEqual(rd(k, len(blob)), blob); self.assertEqual(rd(kd, cam.STATS_SIZE), cam.stats_init())
        e, ed = section(pe, '.stgend')[0], section(pe, '.stgendd')[0]
        blob, off_b = stage.make_code(e, ed); self.assertEqual(rd(e, len(blob)), blob); self.assertEqual(rd(ed, stage.STATS_SIZE), stage.stats_init())
        replay, replay_b = x.stage_end_replay(code + x.REPLAY_OFFSET)
        self.assertEqual(rd(code + x.REPLAY_OFFSET, len(replay)), replay)
        self.assertEqual(replay[:4], stage.ORIG_A[:4]); self.assertEqual(replay[replay_b:replay_b + 2], stage.ORIG_B[:2])
        r, rdat = section(pe, '.rs151c')[0], section(pe, '.rs151d')[0]
        blob = rs.make_code(r, rdat, self.entry(1)); self.assertEqual(rd(r, len(blob)), blob)     # G2 chains the T wrapper
        self.assertEqual(rd(rdat, rs.STATS_SIZE), rs.stats_init())
        # 25.11. rebuild
        import hill151_gate_adapter as hill, scene_load_hold_adapter as slh, vegas352_rest_mesh_adapter as mesh
        import tunnel1341_minimap_proxy_adapter as tm, takeover_gate_table as tgt, takeover_gate_table_adapter as tga
        import track_slots_adapter as ts
        b, bd = section(pe, '.hlgate')[0], section(pe, '.hlgates')[0]
        blob = hill.make_code(b, bd); self.assertEqual(rd(b, len(blob)), blob); self.assertEqual(rd(bd, hill.STATS_SIZE), hill.stats_init())
        z, zd = section(pe, '.slhldc')[0], section(pe, '.slhldd')[0]
        blob = slh.make_code(z, zd); self.assertEqual(rd(z, len(blob)), blob)
        init = slh.stats_init(); self.assertEqual(rd(zd, len(init)), init)
        y, yd = section(pe, '.v352mc')[0], section(pe, '.v352md')[0]
        blob = mesh.make_code(y, yd, self.entry(7), self.entry(19))                 # Y chains the J and the Z wrapper
        self.assertEqual(rd(y, len(blob)), blob); self.assertEqual(rd(yd, mesh.DATA_SIZE), mesh.data_init())
        rows_w = [row for row in tgt.ROWS if row[0] != '1.51']
        w, wd = section(pe, '.tkgtab')[0], section(pe, '.tkgtas')[0]
        blob, w_entries = tga.make_code(w, wd, rows_w); self.assertEqual(rd(w, len(blob)), blob)
        init = tga.stats_init({0: 0x990540, 1: self.entry(14), 2: self.entry(9)}, rows_w); self.assertEqual(rd(wd, len(init)), init)
        self.assertEqual(sorted(w_entries), [0, 1, 2])                              # no CompareFloat/EventGate rows (U)
        xt, xd = section(pe, '.trkslt')[0], section(pe, '.trksls')[0]
        blob = ts.make_code(xt, xd, self.entry(13)); self.assertEqual(rd(xt, len(blob)), blob)   # X chains the G wrapper
        self.assertEqual(rd(xd, ts.STATS_SIZE), ts.stats_init(ts.INTRO))
        fixed, native = x.minimap_copies(code + x.REPLAY_OFFSET)
        self.assertEqual(rd(code + x.MINIMAP_FIX_OFFSET, len(fixed)), fixed); self.assertEqual(rd(code + x.MINIMAP_OFF_OFFSET, len(native)), native)
        self.assertEqual(fixed[:19], tm.BLOCK_BYTES.replace(tm.ORIGINAL, tm.PATCH)); self.assertEqual(native[:19], tm.BLOCK_BYTES)
        self.assertEqual(rd(tm.BLOCK, 19), x.rel('e9', tm.BLOCK, self.entry(23)) + b'\x90' * 14)
        for va, i in ((hill.SLOT, 25), (slh.EVSYNC_SLOT, 15), (slh.SUB_SLOT, 16), (slh.STREAMED_SLOT, 17), (slh.INSTANCE_SLOT, 18),
                      (0x248729C, 24)):
            self.assertEqual(dw(va), self.entry(i))
        for site, i in ((mesh.SHOW_SITE, 21),):
            self.assertEqual(rd(site, 5), x.rel('e8', site, self.entry(i)))
        # 27.11. abends: E60AF7 calls the code 6 head link (.gunlk), whose fallback is the Y wrapper (entry 22) as before
        import garage_unlock_native_adapter as gu
        gc, gd = section(pe, '.gunlk')[0], section(pe, '.gunlkd')[0]
        self.assertEqual(rd(slh.FRAME_SITE, 5), x.rel('e8', slh.FRAME_SITE, gc + gu.ENTRY_SWITCH))
        blob = gu.make_code(gc, gd, self.entry(22)); self.assertEqual(rd(gc, len(blob)), blob)
        # Scene-load hold replaces both the train106 code and its data section.
        names = {v['name'] for v in pe.sections}
        self.assertNotIn('.tr106c', names)
        self.assertNotIn('.tr106d', names)
        # rewired places -> wrappers; wrappers -> (fix, previous)
        self.assertEqual(dw(f1.SLOT), self.entry(8)); self.assertEqual(dw(jack.FIGURE_SLOT), self.entry(20))    # 25.11.: Y outermost
        self.assertEqual(dw(tk.SLOT), self.entry(2)); self.assertEqual(dw(tk.GATE_SLOT), self.entry(3)); self.assertEqual(dw(cam.SLOT), self.entry(26))
        for site, i in ((track.SITE, 27), (jack.CHILD_SITE, 5), (jack.PV_SITE, 6), (rs.LANE_SITE, 12)):
            self.assertEqual(rd(site, 5), x.rel('e8', site, self.entry(i)))
        self.assertEqual(rd(q.SITE, 6), x.rel('e9', q.SITE, self.entry(4)) + b'\x90')
        self.assertEqual(rd(stage.SITE_A, 9), x.rel('e9', stage.SITE_A, self.entry(10)) + b'\x90' * 4)
        self.assertEqual(rd(stage.SITE_B, 7), x.rel('e9', stage.SITE_B, self.entry(11)) + b'\x90' * 2)
        want = [(a, 0xEDA3D0), (t, 0x2B80000), (g, 0x44B8B0), (tk.camera_entry(g, gd), 0x42B710), (q.SITE + 6, 0x2B920F1),
                (entries['CA'], 0x45ACD0), (entries['CB'], 0x45ACD0), (entries['SF'], 0x2B92000), (entries['SV'], self.entry(0)), (k, 0x11540A0),
                (e, code + x.REPLAY_OFFSET), (e + off_b, code + x.REPLAY_OFFSET + replay_b),
                (r + rs.LANE_CODE_OFFSET, rs.F1A850), (r, self.entry(1)),
                (b, hill.NATIVE),
                (z + slh.ENTRY_EVSYNC, slh.EVSYNC_NATIVE), (z + slh.ENTRY_SUB, slh.SUB_NATIVE), (z + slh.ENTRY_STREAMED, slh.STREAMED_NATIVE),
                (z + slh.ENTRY_INSTANCE, slh.INSTANCE_NATIVE), (z + slh.ENTRY_FRAME, slh.FRAME_TARGET),
                (y + mesh.ENTRY_SLOT, self.entry(7)), (y + mesh.ENTRY_SHOW, mesh.SHOW), (y + mesh.ENTRY_FRAME, self.entry(19)),
                (code + x.MINIMAP_FIX_OFFSET, code + x.MINIMAP_OFF_OFFSET),
                (w_entries[0], 0x990540), (w_entries[1], self.entry(14)), (w_entries[2], self.entry(9)),
                (xt, self.entry(13))]
        # 26.11. day: codes 2 and 3
        import altcode26_cooptmr_own_record as ac26, altcode26b_battle_rival_guard as rg
        tm, tmd = section(pe, '.ac26tm')[0], section(pe, '.ac26td')[0]
        old_tm = PE32(self.c).read(ac26.SITE, 6); old_tm = ac26.SITE + 5 + struct.unpack('<i', old_tm[1:5])[0]
        blob = ac26.make_code(tm, tmd, old_tm); self.assertEqual(rd(tm, len(blob)), blob); self.assertEqual(rd(tmd, ac26.STATS_SIZE), bytes(8))
        bp, bpd = section(pe, '.btlrg')[0], section(pe, '.btlrgd')[0]
        old_bp = rg.old_target(self.c)
        blob = rg.make_code(bp, bpd); self.assertEqual(rd(bp, len(blob)), blob); self.assertEqual(rd(bpd, rg.STATS_SIZE), bytes(12))
        self.assertEqual(rd(ac26.SITE, 6), x.rel('e9', ac26.SITE, self.entry(28)) + b'\x90')
        self.assertEqual(rd(rg.SITE, 6), x.rel('e9', rg.SITE, self.entry(29)) + b'\x90')
        self.assertEqual(rd(old_tm, 0x40), PE32(self.c).read(old_tm, 0x40))           # Codex' .cooptmr unchanged
        self.assertEqual(rd(old_bp, 0x40), PE32(self.c).read(old_bp, 0x40))           # Codex' .btlphg unchanged
        want += [(tm, old_tm), (bp, old_bp)]
        # 08.12. night: code 2 also on the try-again getter 991237 (wrapper 30, fix .ac26tm+80, off 98D300)
        import checkpoint_tryagain_fix as cpt
        want += [(tm + cpt.HOST_CODE_OFFSET, cpt.NATIVE_GETTER)]
        self.assertEqual(rd(cpt.SITE, 5), x.rel('e8', cpt.SITE, self.entry(30)))
        self.assertEqual(rd(tm + cpt.HOST_CODE_OFFSET, len(cpt.make_code(tm + cpt.HOST_CODE_OFFSET, tmd + cpt.HOST_STATS_OFFSET))), cpt.make_code(tm + cpt.HOST_CODE_OFFSET, tmd + cpt.HOST_STATS_OFFSET))
        self.assertEqual([(int(w['fix'], 16), int(w['off'], 16)) for w in self.rc['wrappers']], want)
        self.assertEqual([w['letter'] for w in self.rc['wrappers']], [h[0] for h in x.CLIENT_HOOKS])

    def test_server_stubs_and_sites(self):
        import vegas_qte_milestones as vegas, heli_outro_gather as heli, qte_host_milestones_race as mile
        pe, rd = self.ps, self.ps.read
        gate, stats = section(pe, '.racemil')[0], section(pe, '.racesta')[0]
        new = vegas.make_code(gate, stats); self.assertEqual(rd(gate, len(new)), new)
        code, _ = section(pe, '.expsv'); data, _ = section(pe, '.expsvd')
        copy = mile.make_code(code + x.SHIPPED_GATE_OFFSET, stats)
        self.assertEqual(rd(code + x.SHIPPED_GATE_OFFSET, len(copy)), copy)
        self.assertEqual(PE32(self.s).read(gate, len(mile.make_code(gate, stats))), mile.make_code(gate, stats))   # 0.7.14 = shipped
        self.assertEqual(rd(heli.SITE, 5), x.rel('e8', heli.SITE, self.entry(0, True)))
        # 27.11.: 12A3AC0 is the head link of the garage cars hold (.csgc, H1); its fall-through is the V wrapper
        # 29.11.: in front of it the code-0 head link (.v352t wrapper H, 3.52 traffic hold); 0 off -> .csgc
        import review26b_images as rv
        v352t = section(pe, '.v352t')[0]
        self.assertEqual(rd(mile.HANDLER, 5), x.rel('e9', mile.HANDLER, v352t))
        self.assertEqual(rv.wrapper_at(pe, v352t)['off'], section(pe, '.csgc')[0])
        self.assertEqual(self.rs['traffic_hold']['chain_next'], hex(section(pe, '.csgc')[0]))
        self.assertEqual(self.rs['garage_cars']['chain_next'], hex(self.entry(1, True)))
        sctele = section(pe, '.sctele')[0]
        helio, heliod = section(pe, '.helio')[0], section(pe, '.heliod')[0]        # review fix 18.11.: 11.4 only
        blob = heli.make_code(helio, heliod, sctele); self.assertEqual(rd(helio, len(blob)), blob)
        self.assertEqual(rd(heliod, heli.STATS_SIZE), bytes(heli.STATS_SIZE))
        import atlas_tp_inputlock_adapter as ipl, atlas_tp_warp_adapter as wrp, exit_all_table_adapter as exa
        i, idat = section(pe, '.ipl')[0], section(pe, '.ipld')[0]
        blob = ipl.make_code(i, idat); self.assertEqual(rd(i, len(blob)), blob); self.assertEqual(rd(idat, ipl.STATS_SIZE), ipl.stats_init())
        n, ndat = section(pe, '.wrp')[0], section(pe, '.wrpd')[0]
        blob = wrp.make_code(n, ndat); self.assertEqual(rd(n, len(blob)), blob); self.assertEqual(rd(ndat, wrp.STATS_SIZE), wrp.stats_init())
        o, odat = section(pe, '.exalltc')[0], section(pe, '.exalltd')[0]
        blob = exa.make_code(o, odat); self.assertEqual(rd(o, len(blob)), blob)
        init = exa.data_init(None, exa.ON); self.assertEqual(rd(odat, len(init)), init)
        replay = x.inputlock_replay(code + x.INPUTLOCK_REPLAY_OFFSET); self.assertEqual(rd(code + x.INPUTLOCK_REPLAY_OFFSET, len(replay)), replay)
        for site, i_, op, n_ in ((ipl.SITE, 2, 'e9', 5), (wrp.SITE, 3, 'e8', 5), (exa.SITE, 4, 'e8', 5)):
            self.assertEqual(rd(site, n_), x.rel(op, site, self.entry(i_, True)))
        import carselect_all_humans_gate as csg, race_team_finish_scope as scope, race_first_human_finish as rf
        cs, csd = section(pe, '.csg')[0], section(pe, '.csgd')[0]                     # 26.11.: C
        blob = csg.make_code(cs, csd); self.assertEqual(rd(cs, len(blob)), blob); self.assertEqual(rd(csd, csg.STATS_SIZE), csg.stats_init())
        replay = x.carselect_replay(code + x.CARSELECT_REPLAY_OFFSET)
        self.assertEqual(rd(code + x.CARSELECT_REPLAY_OFFSET, len(replay)), replay)
        self.assertEqual(rd(csg.SITE, 7), x.rel('e9', csg.SITE, self.entry(5, True)) + bytes.fromhex('9090'))
        racefin, tf, tfs = section(pe, '.racefin')[0], section(pe, '.teamfin')[0], section(pe, '.teamfst')[0]   # L
        self.assertEqual(rd(racefin, 0x100), PE32(self.s).read(racefin, 0x100))       # shipped .racefin unchanged
        blob = scope.make_server_code(tf, tfs, scope.L_GUIDS, fallback=racefin)   # 05.12.: 1.2, 11.4, 13.41
        self.assertEqual(rd(tf, len(blob)), blob); self.assertEqual(rd(tfs, 8), bytes(8))
        import checkpoint_coop_finish as cpf                                          # 26.11. early: code 1
        self.assertEqual(rd(rf.SITE, 5), x.rel('e8', rf.SITE, self.entry(7, True)))      # CALL -> 1 wrapper (outermost)
        self.assertEqual(rd(cpf.BANK_SITE, 5), x.rel('e9', cpf.BANK_SITE, self.entry(8, True)))
        self.assertEqual(PE32(self.s).read(rf.SITE, 5), x.rel('e8', rf.SITE, racefin))  # 0.7.14: CALL .racefin
        self.assertEqual(PE32(self.s).read(cpf.BANK_SITE, 5), cpf.BANK_ORIGINAL)        # 0.7.14: native movss
        cpc, cpd = section(pe, '.cpfin')[0], section(pe, '.cpfind')[0]
        blob = cpf.make_trigger_code(cpc, cpd, self.entry(6, True))                      # falls back to the L wrapper
        self.assertEqual(rd(cpc, len(blob)), blob)
        blob = cpf.make_bank_code(cpc + cpf.BANK_OFFSET, cpd); self.assertEqual(rd(cpc + cpf.BANK_OFFSET, len(blob)), blob)
        self.assertEqual(rd(cpd, 0x10), bytes(0x10))
        replay = x.checkpoint_bank_replay(code + x.CHECKPOINT_BANK_REPLAY_OFFSET)
        self.assertEqual(rd(code + x.CHECKPOINT_BANK_REPLAY_OFFSET, len(replay)), replay)
        self.assertEqual([(int(w['fix'], 16), int(w['off'], 16)) for w in self.rs['wrappers']],
                         [(helio, sctele), (gate, code + x.SHIPPED_GATE_OFFSET), (i, code + x.INPUTLOCK_REPLAY_OFFSET),
                          (n, wrp.NATIVE), (o, exa.SELECTOR), (cs, code + x.CARSELECT_REPLAY_OFFSET), (tf, racefin),
                          (cpc, self.entry(6, True)), (cpc + cpf.BANK_OFFSET, code + x.CHECKPOINT_BANK_REPLAY_OFFSET),
                          # 26.11. day: 4 (deadline for C) and 5 (convoy start slots next to the shipped S2)
                          (section(pe, '.csdl')[0], code + x.DEADLINE_REPLAY_OFFSET),
                          (section(pe, '.cvgrid')[0], section(pe, '.spngrid')[0]),
                          (section(pe, '.cvgrid')[0] + x.CONVOY_MATRIX_OFFSET, section(pe, '.spnpose')[0])])
        import carselect_deadline_adapter as dl, convoy_spawn_adapter as cv, story_start_spawn_adapter as s2
        dc, dd = section(pe, '.csdl')[0], section(pe, '.csdld')[0]
        blob = dl.make_code(dc, dd, csd); self.assertEqual(rd(dc, len(blob)), blob); self.assertEqual(rd(dd, dl.STATS_SIZE), dl.stats_init())
        replay = x.deadline_replay(code + x.DEADLINE_REPLAY_OFFSET); self.assertEqual(rd(code + x.DEADLINE_REPLAY_OFFSET, len(replay)), replay)
        # 29.11.: the code-0 head link (.v352t tick wrapper +40) is in front of the 4 wrapper; 0 off -> the 4 wrapper
        import review26b_images as rv
        v352t = section(pe, '.v352t')[0]
        self.assertEqual(rd(dl.SITE, 9), x.rel('e9', dl.SITE, v352t + 0x40) + b'\x90' * 4)
        self.assertEqual(rv.wrapper_at(pe, v352t + 0x40)['off'], self.entry(9, True))
        self.assertEqual(PE32(self.s).read(dl.SITE, 9), dl.SITE_BYTES)                 # 0.7.14: native GameMode::update
        cvc, cvd = section(pe, '.cvgrid')[0], section(pe, '.cvstat')[0]
        guids = x.convoy_guids(); self.assertEqual(len(guids), 39)
        blob = x.convoy_code(cvc, cvd, guids); self.assertEqual(rd(cvc, len(blob)), blob)
        self.assertEqual(blob[:len(cv.selector_code(cvc, cvd, guids, True))], cv.selector_code(cvc, cvd, guids, True))
        self.assertEqual(rd(cvd, x.CONVOY_STATS_SIZE), x.convoy_stats_init())
        self.assertEqual([struct.unpack_from('<4f', x.convoy_stats_init(), cv.OFFSET + 16 * k) for k in range(4)],
                         [(8.0 * k, 8.0 * k, 8.0 * k, 0.0) for k in range(4)])
        sg, ss, sp = section(pe, '.spngrid')[0], section(pe, '.spnstat')[0], section(pe, '.spnpose')[0]
        for va, blob in ((sg, s2.selector_code(sg, ss, guids, True)), (sp, s2.matrix_code(sp, ss, guids))):   # S2 untouched
            self.assertEqual(rd(va, len(blob)), blob); self.assertEqual(PE32(self.s).read(va, len(blob)), blob)
        # 02.12. late: S1 (.h151s1) is the head link at 13D6446 in front of the 5 selector wrapper (entry 10)
        import story_grid_151_hero_adapter as s1
        h151, h151d = section(pe, '.h151s1')[0], section(pe, '.h151s1d')[0]
        self.assertEqual(rd(cv.SELECT_SITE, 5), x.rel('e8', cv.SELECT_SITE, h151))
        blob = s1.make_code(h151, h151d, self.entry(10, True), code + x.INIT_OFFSET, int(self.rs['flags'], 16),
                            target_slot=x.S1_TARGET_SLOT)                    # 05.12.: S1-neu (host on #2)
        self.assertEqual(rd(h151, len(blob)), blob); self.assertEqual(rd(h151d, s1.STATS_SIZE), s1.stats_init())
        self.assertEqual(s1.check(self.xs), 'patched')
        self.assertEqual(rd(cv.MATRIX_SITE, 9), x.rel('e9', cv.MATRIX_SITE, self.entry(11, True)) + b'\x90' * 4)
        self.assertEqual(PE32(self.s).read(cv.SELECT_SITE, 5), x.rel('e8', cv.SELECT_SITE, sg))      # 0.7.14: CALL .spngrid
        self.assertEqual(PE32(self.s).read(cv.MATRIX_SITE, 9), x.rel('e9', cv.MATRIX_SITE, sp) + b'\x90' * 4)
        for hook, at in ((mile.RESET, gate + mile.RESET_OFFSET),):                # reset hook unchanged, shared stats
            self.assertEqual(rd(hook, 5), x.rel('e9', hook, at))
        self.assertEqual(struct.unpack('<I', rd(mile.SUB_SLOT, 4))[0], gate + mile.SUB_OFFSET)

    def test_fix_switches_shipped_routine_unchanged(self):
        """The 0.7.14 P/R/S routine in .handbk is byte-identical in the experiment client."""
        code, _ = section(PE32(self.c), '.handbk'); data, _ = section(PE32(self.c), '.handbkd')
        shipped = fs.init_code(code + fs.INIT_OFFSET, data)
        self.assertEqual(self.pc.read(code + fs.INIT_OFFSET, len(shipped)), shipped)
        self.assertEqual(fs.init_code(0x1000, 0x2000), fs.init_code(0x1000, 0x2000, bits=fs.BITS, ready_last=False))


class Wrappers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, _, cls.xc, cls.xs, cls.rc, cls.rs = images()

    def machine(self, server, env):
        report = self.rs if server else self.rc
        stops = [int(w[k], 16) for w in report['wrappers'] for k in ('fix', 'off')]
        names = ('.expsv', '.expsvd') if server else ('.expsw', '.expswd')
        return Machine(self.xs if server else self.xc, *names, env, stops), report

    def check(self, server, letters):
        for env in (None, '', 'prs', ''.join(sorted(set(fs.EXPERIMENT_CLIENT_BITS) | set(fs.EXPERIMENT_SERVER_BITS))), letters.lower(), 'X' * 40):
            m, report = self.machine(server, env)
            for i, w in enumerate(report['wrappers']):
                with self.subTest(env=env, entry=i, letter=w['letter']):
                    off = env is not None and len(env) < 0x20 and w['letter'] in env.upper()
                    for eflags in (0x202 | ZF, 0x202 | CF | SF):
                        stopped, before, after, desp, stack = m.run(int(w['wrapper'], 16), eflags)
                        if w['kind'] == 'jcc':
                            want = int(w['off'], 16) if off and not eflags & ZF else int(w['fix'], 16)
                        else: want = int(w['off' if off else 'fix'], 16)
                        self.assertEqual(stopped, want); self.assertEqual(before, after); self.assertEqual(desp, 0)
                        self.assertEqual(stack, struct.pack('<II', 0x13572468, 0x2468ACE0))
                    on, offc = m.counters(i)
                    self.assertEqual((on, offc), (0, 2) if off else (2, 0))
            self.assertEqual(m.getenv, 1)                                   # once per process, for all wrappers
            bits = fs.EXPERIMENT_SERVER_BITS if server else fs.EXPERIMENT_CLIENT_BITS
            want = 0 if env is None or len(env) >= 0x20 else sum(b for k, b in bits.items() if k in env.upper())
            self.assertEqual(m.flags(), want)

    def test_client_wrappers(self):
        self.check(False, 'AJ')

    def test_client_wrappers_above_the_low_byte(self):            # 25.11.: bits 100..2000 ('test byte [flags+1]')
        self.check(False, 'GBX')
        self.check(False, 'zymw')
        self.check(False, '2')                                     # 26.11. day: digit codes in the client routine
        self.check(False, '3')                                     # bit 10000: 'test byte [flags+2],1'
        self.check(False, 'x23')

    def test_server_wrappers(self):
        self.check(True, 'H')
        self.check(True, 'INO')
        self.check(True, 'CL')                                     # 26.11.
        self.check(True, 'hc')
        self.check(True, '1')                                      # 26.11. early: digit code, bit 80
        self.check(True, 'l1')
        self.check(True, '4')                                      # 26.11. day: bits 100 and 200 ('test byte [flags+1]')
        self.check(True, '5')
        self.check(True, 'c45')

    def test_letters(self):
        self.assertEqual(fs.EXPERIMENT_CLIENT_BITS, {'A': 1, 'T': 2, 'U': 4, 'J': 8, 'Q': 0x10, 'K': 0x20, 'E': 0x40, 'G': 0x80,
                                                     'B': 0x100, 'Z': 0x200, 'Y': 0x400, 'M': 0x800, 'W': 0x1000, 'X': 0x2000,
                                                     '2': 0x8000, '3': 0x10000})
        self.assertEqual(fs.EXPERIMENT_SERVER_BITS, {'H': 1, 'V': 2, 'I': 4, 'N': 8, 'O': 0x10, 'C': 0x20, 'L': 0x40, '1': 0x80,
                                                     '4': 0x100, '5': 0x200})
        self.assertEqual(''.join(x.LETTERS), 'ATUQJKEGBZYMWXHVINOCL1234567980FD')   # launcher catalog order (27.11.: 7, 9; 27.11. abends: 6; 29.11.: 8, 0, late F; 02.12.: D)
        self.assertEqual((x.LAN_KICK_BITS, x.LETTERS['D'][1]), ({'D': 1}, 'gamemode_lan_kick_guard_adapter'))   # 02.12. late: server code D
        self.assertFalse(set(x.LAN_KICK_BITS) & (set(fs.EXPERIMENT_CLIENT_BITS) | set(fs.EXPERIMENT_SERVER_BITS) | set(fs.EXPERIMENT_CLIENT_OWN_BITS)
                                                 | set(fs.EXPERIMENT_CLIENT_GARAGE_BITS) | set(fs.BITS) | set(x.QTE_SHM_BITS)
                                                 | set(x.VEGAS_TRAFFIC_BITS) | set(x.GARAGE_SERVER_BITS)))
        self.assertEqual((x.GARAGE_SERVER_BITS, x.LETTERS['F'][1]), ({'F': 1}, 'garage_server_shm_adapter'))   # 29.11. late: server code F
        self.assertFalse(set(x.GARAGE_SERVER_BITS) & (set(fs.EXPERIMENT_CLIENT_BITS) | set(fs.EXPERIMENT_SERVER_BITS) | set(fs.EXPERIMENT_CLIENT_OWN_BITS)
                                                     | set(fs.EXPERIMENT_CLIENT_GARAGE_BITS) | set(fs.BITS) | set(fs.RESERVED) | set(x.QTE_SHM_BITS)
                                                     | set(x.VEGAS_TRAFFIC_BITS)))
        self.assertEqual(set(fs.CODES) - set(x.LETTERS) - set(fs.BITS), set(fs.RESERVED))   # 02.12.: with D every code is taken
        self.assertEqual(set(fs.CODES) - set(x.LETTERS) - set(fs.BITS), set())
        self.assertEqual((x.VEGAS_TRAFFIC_BITS, x.LETTERS['0'][1]), ({'0': 1}, 'vegas352_traffic_hold_adapter'))   # 29.11.: server code 0
        self.assertFalse(set(x.VEGAS_TRAFFIC_BITS) & (set(fs.EXPERIMENT_CLIENT_BITS) | set(fs.EXPERIMENT_SERVER_BITS) | set(fs.EXPERIMENT_CLIENT_OWN_BITS)
                                                     | set(fs.EXPERIMENT_CLIENT_GARAGE_BITS) | set(fs.BITS) | set(fs.RESERVED) | set(x.QTE_SHM_BITS)))
        self.assertEqual((x.QTE_SHM_BITS, x.LETTERS['8'][1]), ({'8': 1}, 'qte_shm_adapter'))   # 29.11.: own routine of the QTE mirror
        self.assertFalse(set(x.QTE_SHM_BITS) & (set(fs.EXPERIMENT_CLIENT_BITS) | set(fs.EXPERIMENT_SERVER_BITS) | set(fs.EXPERIMENT_CLIENT_OWN_BITS)
                                                | set(fs.EXPERIMENT_CLIENT_GARAGE_BITS) | set(fs.BITS) | set(fs.RESERVED)))
        self.assertEqual(fs.EXPERIMENT_CLIENT_OWN_BITS, {'7': 1, '9': 2})             # own routine of the candidate 7
        self.assertEqual({x.LETTERS[k][1] for k in '79'}, {'tunnel1341_catchup_adapter'})
        self.assertEqual(fs.EXPERIMENT_CLIENT_GARAGE_BITS, {'6': 1})                 # 27.11. abends: own routine of the garage unlock
        self.assertEqual(x.LETTERS['6'][1], 'garage_unlock_native_adapter')
        self.assertFalse(set(fs.EXPERIMENT_CLIENT_GARAGE_BITS) & set(fs.EXPERIMENT_CLIENT_OWN_BITS))   # 6 is not a .t41cud bit
        self.assertEqual([x.LETTERS[k][1] for k in '2345'], ['altcode26_cooptmr_own_record', 'altcode26b_battle_rival_guard',
                                                            'carselect_deadline_adapter', 'convoy_spawn_adapter'])
        self.assertNotIn(0x4000, fs.EXPERIMENT_CLIENT_BITS.values())                 # was left free for the reserved D (still free)
        self.assertEqual(x.LETTERS['1'][1], 'checkpoint_coop_finish')
        self.assertEqual(fs.RESERVED, {}); self.assertIn('D', x.LETTERS)            # 02.12.: D freed (server crash guard)
        self.assertIn('S1', x.LETTERS['5'][0])                                       # 02.12.: S1 follows code 5
        self.assertEqual(fs.CODES, 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')
        self.assertEqual(fs.BITS, {'P': 1, 'R': 2, 'S': 4})
        self.assertEqual(set(x.LETTERS), set(fs.EXPERIMENT_CLIENT_BITS) | set(fs.EXPERIMENT_SERVER_BITS) | set(fs.EXPERIMENT_CLIENT_OWN_BITS)
                         | set(fs.EXPERIMENT_CLIENT_GARAGE_BITS) | set(x.QTE_SHM_BITS) | set(x.VEGAS_TRAFFIC_BITS)
                         | set(x.GARAGE_SERVER_BITS) | set(x.LAN_KICK_BITS))   # 29.11.: 8, 0; late: F; 02.12.: D
        self.assertIn('Garagenautos', x.LETTERS['C'][0])                              # 27.11.: the hold follows C


class CarSlotChain(unittest.TestCase):
    """Slot 25906C4 end to end on the real bytes: J wrapper -> J2 SV -> A wrapper -> F1 -> native [ecx+6C], LAN offline."""
    def test_chain_every_combination(self):
        import start_grid_alias_adapter as f1
        _, _, xc, _, rc, _ = images()
        pe = PE32(xc); slot = struct.unpack('<I', pe.read(f1.SLOT, 4))[0]
        for env, j_off, a_off in ((None, 0, 0), ('J', 1, 0), ('A', 0, 1), ('AJ', 1, 1), ('PRSTUQKHV', 0, 0)):
            with self.subTest(env=env):
                m = Machine(xc, '.expsw', '.expswd', env, [RET], extra=('.gridali', '.gridals', '.jkparc', '.jkpard'))
                for page in (0xEDA000, 0x2888000):
                    m.u.mem_map(page, 0x1000); m.u.mem_write(page, pe.read(page, 0x1000) if page == 0xEDA000 else bytes(0x1000))
                m.u.mem_map(0x60000000, 0x1000); m.u.mem_write(0x60000000 + 0x6C, struct.pack('<I', 0xBEEF1234))
                def setup(u): u.reg_write(UC_X86_REG_ECX, 0x60000000); u.mem_write(STACK + 0x8000, struct.pack('<I', RET))
                stopped, before, after, desp, _ = m.run(slot, setup=setup)
                self.assertEqual(stopped, RET); self.assertEqual(desp, 4)
                self.assertEqual(m.u.reg_read(UC_X86_REG_EAX), 0xBEEF1234)
                self.assertEqual(before[1:], after[1:])                       # only EAX (the result) changes
                self.assertEqual(m.counters(8), (1 - j_off, j_off)); self.assertEqual(m.counters(0), (1 - a_off, a_off))
                if not a_off: self.assertEqual(struct.unpack('<I', m.u.mem_read(section(pe, '.gridals')[0] + f1.CALLS, 4))[0], 1)


class StageEndChain(unittest.TestCase):
    """E on the real bytes: site -> E wrapper -> .stgend stub (fix) or relocated native pair (off) -> native continuation.
    Connected LAN client: fix skips QuittingBackToFe / the FE load request; offline and letter E: the native call."""
    QUIT, FE = 0x226AB50, 0x99BD80

    def machine(self, env, lan):
        import stage_end_lan_continue as stage
        _, _, xc, _, _, _ = images()
        pe = PE32(xc)
        m = Machine(xc, '.expsw', '.expswd', env, [], extra=('.stgend', '.stgendd'))
        u = m.u
        for page in (0x993000, 0x99C000, 0x99B000, 0x226A000):
            u.mem_map(page, 0x1000); u.mem_write(page, pe.read(page, 0x1000))
        u.mem_write(self.QUIT, b'\xc3'); u.mem_write(self.FE, b'\xc3')            # ctor / FE request: plain ret
        u.mem_map(0x2888000, 0x1000); u.mem_map(0x61000000, 0x1000)
        u.mem_write(0x61000000 + 0xA4, struct.pack('<I', 3))                       # +8 IsSinglePlayer 0, +A4 connected
        u.mem_write(stage.ONLINE, struct.pack('<I', 0x61000000 if lan else 0))
        m.stops = {stage.NEXT_A, stage.SKIP_A, stage.NEXT_B}
        m.calls = []
        for target in (self.QUIT, self.FE):
            u.hook_add(UC_HOOK_CODE, lambda emu, pc, size, d: m.calls.append(
                (pc, emu.reg_read(UC_X86_REG_ECX), emu.reg_read(UC_X86_REG_ESP))), begin=target, end=target)
        return m

    def test_sites_every_combination(self):
        import stage_end_lan_continue as stage
        esp0 = STACK + 0x8000
        stats = section(PE32(images()[2]), '.stgendd')[0]
        for env in (None, 'E', 'e', 'ATUQJKG', 'PRSHV'):
            for lan in (True, False):
                e_off = env is not None and 'E' in env.upper()
                with self.subTest(env=env, lan=lan):
                    m = self.machine(env, lan)
                    stopped, before, after, desp, _ = m.run(stage.SITE_A)
                    skip = lan and not e_off
                    self.assertEqual(stopped, stage.SKIP_A if skip else stage.NEXT_A)
                    self.assertEqual(m.calls, [] if skip else [(self.QUIT, esp0 + 0xC, esp0 - 4)])   # lea ecx,[esp+0C]
                    self.assertEqual(desp, 0); self.assertEqual(before[:2] + before[3:7], after[:2] + after[3:7])  # all but ECX/EFLAGS
                    m.calls = []
                    stopped, before, after, desp, _ = m.run(stage.SITE_B)
                    self.assertEqual(stopped, stage.NEXT_B)
                    esi = before[4]
                    self.assertEqual(m.calls, [] if skip else [(self.FE, esi, esp0 - 4)])            # mov ecx,esi
                    self.assertEqual(desp, 0); self.assertEqual(before[:2] + before[3:7], after[:2] + after[3:7])
                    self.assertEqual(m.counters(10), (0, 1) if e_off else (1, 0))
                    self.assertEqual(m.counters(11), (0, 1) if e_off else (1, 0))
                    counts = struct.unpack('<5I', m.u.mem_read(stats, 20))                 # MODE, QUIT_/FE_SKIPPED, QUIT_/FE_NATIVE
                    self.assertEqual(counts, (1, 0, 0, 0, 0) if e_off else (1, 1, 1, 0, 0) if lan else (1, 0, 0, 1, 1))
                    self.assertEqual(m.getenv, 1)


class RaceStartChain(unittest.TestCase):
    """G on the real bytes. EF21D7: G wrapper -> G2 (.rs151c) -> T wrapper -> T track (.gridtrk) -> .spnfix 2B80000,
    LAN offline, so both stubs chain; letter G skips G2 only, letter T skips the T track only. 2B8027A: G wrapper ->
    G1 lanes -> F1A850 (no vehicle -> native arguments), letter G -> F1A850 directly."""
    def machine(self, env):
        _, _, xc, _, rc, _ = images()
        import racestart151_adapter as rs
        m = Machine(xc, '.expsw', '.expswd', env, [rs.SPNFIX, rs.EF1B10, rs.F1A850],
                    extra=('.rs151c', '.rs151d', '.gridtrk', '.gridtrs', '.trkslt', '.trksls'))
        m.u.mem_map(0x2888000, 0x1000); m.u.mem_map(0x60000000, 0x1000)                    # ONLINE/LOCAL 0, spawner zeros
        return m

    def test_track_chain_order(self):
        """25.11.: X (track slot table, intro rows) is outermost: X wrapper -> X -> G wrapper -> G2 -> T wrapper -> T."""
        import racestart151_adapter as rs, t_hero_151_candidate as track, track_slots_adapter as ts
        _, _, xc, _, rc, _ = images()
        pe = PE32(xc)
        start = rs.TRACK_SITE + 5 + struct.unpack('<i', pe.read(rs.TRACK_SITE + 1, 4))[0]
        self.assertEqual(start, int(rc['wrappers'][27]['wrapper'], 16))
        g_stats, t_stats, x_stats = section(pe, '.rs151d')[0], section(pe, '.gridtrs')[0], section(pe, '.trksls')[0]
        for env in (None, 'G', 'T', 'GT', 'tg', 'X', 'XG', 'XT', 'xgt', 'AUQJKEBZYMW'):
            off = lambda k: env is not None and k in env.upper()
            with self.subTest(env=env):
                m = self.machine(env)
                stopped, before, after, desp, stack = m.run(start, setup=lambda u: u.reg_write(UC_X86_REG_ECX, 0x60000000))
                self.assertEqual(stopped, rs.SPNFIX); self.assertEqual(before, after); self.assertEqual(desp, 0)
                self.assertEqual(stack, struct.pack('<II', 0x13572468, 0x2468ACE0))       # return address, transform*
                self.assertEqual(m.counters(27), (0, 1) if off('X') else (1, 0))
                self.assertEqual(m.counters(13), (0, 1) if off('G') else (1, 0))          # G wrapper reached either way
                self.assertEqual(m.counters(1), (0, 1) if off('T') else (1, 0))           # T wrapper reached either way
                calls = lambda va: struct.unpack('<I', m.u.mem_read(va, 4))[0]
                self.assertEqual(calls(x_stats + ts.CALLS), 0 if off('X') else 1)
                self.assertEqual(calls(g_stats + rs.CALLS), 0 if off('G') else 1)
                self.assertEqual(calls(t_stats + track.CALLS), 0 if off('T') else 1)
                self.assertEqual(m.getenv, 1)

    def test_lane_site(self):
        import racestart151_adapter as rs
        _, _, xc, _, rc, _ = images()
        pe = PE32(xc)
        start = rs.LANE_SITE + 5 + struct.unpack('<i', pe.read(rs.LANE_SITE + 1, 4))[0]
        self.assertEqual(start, int(rc['wrappers'][12]['wrapper'], 16))
        for env in (None, 'G', 'T'):
            g_off = env == 'G'
            with self.subTest(env=env):
                m = self.machine(env)
                stopped, before, after, desp, stack = m.run(start, setup=lambda u: u.reg_write(UC_X86_REG_ECX, 0x60000000))
                self.assertEqual(stopped, rs.F1A850); self.assertEqual(before, after); self.assertEqual(desp, 0)
                self.assertEqual(m.counters(12), (0, 1) if g_off else (1, 0))


class ReviewedCandidates27(unittest.TestCase):
    """27.11. (PAKET-EXPERIMENT-2026-11-18.md section 15): the two reviewed candidates on the experimental images, applied
    after the finished wrappers. Their behaviour is proven in their own tests (test_carselect_garage_cars_hold,
    test_tunnel1341_catchup_adapter); here: exactly the module's bytes, the reviewed candidate images, nothing else moved."""
    @classmethod
    def setUpClass(cls):
        cls.c, cls.s, cls.xc, cls.xs, cls.rc, cls.rs = images()
        cls.pc, cls.ps = PE32(cls.xc), PE32(cls.xs)

    def test_garage_hold_stubs_and_sites(self):
        import carselect_garage_cars_hold as gh
        pe, rd = self.ps, self.ps.read
        code, data = section(pe, '.csgc')[0], section(pe, '.csgcd')[0]
        self.assertEqual([s['name'] for s in pe.sections][-10:], ['.csgc', '.csgcd', '.v352t', '.v352td', '.garsrv', '.garsrvd',
                                                                  '.h151s1', '.h151s1d', '.lankick', '.lankicd'])   # 29.11.: code 0 after the hold, late: F; 02.12.: S1, D last
        g = {k: int(v, 16) for k, v in self.rs['garage_cars'].items() if isinstance(v, str) and v.startswith('0x')}
        sw = dict(mode=g['csgd_mode'], init=g['switch_init'], flags=g['switch_flags'], bit=g['c_bit'])
        self.assertEqual(sw['init'], int(self.rs['routine'], 16)); self.assertEqual(sw['flags'], int(self.rs['flags'], 16))
        blob = gh.make_code(code, data, sw, g['chain_next'])
        self.assertEqual(rd(code, len(blob)), blob)
        self.assertEqual(rd(data, gh.STATS_SIZE), bytes(gh.STATS_SIZE))
        self.assertEqual(rd(gh.SET_STATE, 8), x.rel('e9', gh.SET_STATE, code + gh.RELEASE_OFFSET) + b'\x90' * 3)
        self.assertEqual(sw['bit'], fs.EXPERIMENT_SERVER_BITS['C'])                   # no own code: the C bit
        self.assertEqual(self.rs['garage_cars']['c_wrapper'], hex(int(self.rs['switch_code'], 16) + x.ENTRY * gh.C_ENTRY))
        # 29.11.: the server with the hold alone was e3e77294 (= the reviewed candidate on 7ff97db8); code 0 follows it, the
        # built server is exactly vegas352_traffic_hold_adapter.patch_server(e3e77294) (test_vegas352_traffic_hold_adapter) = 458ebe3c;
        # 29.11. late: code F follows as the last link, garage_server_shm_adapter.patch_server(458ebe3c) = 0c394aa6
        # 02.12. late: then S1 (under 5) and D (crash guard) = 09817675
        # 05.12.: L table + 13.41 (.teamfin) and S1-neu instead of S1 (target_slot 1) = 79b74f3e
        self.assertEqual(self.rs['sha256'][:8], '79b74f3e')

    def test_tunnel_catchup_stubs_and_sites(self):
        import tunnel1341_catchup_adapter as tc
        pe, rd = self.pc, self.pc.read
        code, data = section(pe, '.t41cu')[0], section(pe, '.t41cud')[0]
        self.assertEqual([s['name'] for s in pe.sections][-11:-7], ['.t41cu', '.t41cud', '.gunlk', '.gunlkd'])   # 27.11. abends: 6 after 7 (29.11.: then .gunlkm, 8; 03.12.: .jkrbc/.jkrbd; 05.12.: .p0512c/.p0512d)
        import pause1341_guard_adapter as p41   # 08.12. night: part 7 (guarded ols_check, routine copy +1F78, data +740..)
        blob = p41.block(code, data); self.assertEqual(rd(code, len(blob)), blob)
        self.assertEqual(rd(data, tc.DATA_SIZE), tc.data_init())
        self.assertEqual(rd(data + p41.G_BASE, p41.DATA_SIZE - p41.G_BASE), p41.data_tail()); self.assertEqual(p41.check(pe.data), 'patched')
        self.assertEqual(rd(tc.SITE, 10), tc.site_patch(code))
        for s in tc.INTRO_SITES: self.assertEqual(rd(s, 6), tc.intro_patch(s, code))
        self.assertEqual(tc.check(rd), 'patched'); self.assertEqual(tc.m_state(rd), 'experiment')
        self.assertEqual(self.rc['tunnel_catchup']['own_codes'], {'7': 1, '9': 2})
        # 27.11. abends: = the previous experiment 41745363 with exactly the v2 of 7 and then code 6 (no other byte);
        # 29.11.: then the menu link of 6 and code 8, in build order; 29.11. late: then the header move (H2)
        # 03.12.: then the Jack mesh rebind link under Y (jack_mesh_rebind_adapter.patch_experiment, JACK_REBIND_MODE)
        import frozen_builds, garage_unlock_native_adapter as gu, garage_unlock_menu_adapter as gm, qte_shm_adapter as qs
        import pe_header_room as hroom, jack_mesh_rebind_adapter as jr
        expected = gu.patch_client(p41.patch_client(tc.patch_client(frozen_builds.image(frozen_builds.EXPERIMENT_0715['client']))[0])[0])[0]
        expected = hroom.make_header_room(qs.patch_client(gm.patch_client(expected)[0])[0])[0]
        expected = jr.patch_experiment(expected, x.JACK_REBIND_MODE)[0]
        # 05.12.: then the shared pair of the three 05.12. client fixes (client_pair_0512), last
        import client_pair_0512 as p5
        # 05.12. night: the pair also carries the parenting loop skip and child guard (PARENTING_GUARD_MODE/_LOOP_MODE)
        # 06.12.: and the checkpoint music filter (CHECKPOINT_MUSIC_MODE)
        expected = p5.patch_experiment(expected, x.JACK_SHOW_MODE, *x.QUIT_SELECT_MODES, x.SCENE_SWAP_MODE,
                                       x.PARENTING_GUARD_MODE, x.PARENTING_LOOP_MODE, x.CHECKPOINT_MUSIC_MODE)[0]
        # 05.12. night: G1 lanes along the road (6d69ad0, data only): .rs151d holds the new racestart151_adapter.stats_init()
        import racestart151_adapter as rs
        lanes, pe_e = rs.stats_init(), PE32(expected)
        at = pe_e.offset(section(pe_e, '.rs151d')[0], len(lanes))
        self.assertNotEqual(expected[at:at + len(lanes)], lanes)             # a813952c still had the old lanes
        expected = expected[:at] + lanes + expected[at + len(lanes):]
        # 08.12. (c03ad59): X carries the release follow (built in the middle of the chain, not rebuilt here):
        # .trkslt = the X code above + tsr stub at +0x600, .trksls = tsr.stats_init, EF1AFF calls the stub;
        # every other section (the pair with the 08.12. relay included) is byte for byte the chain above.
        import track_slots_release_adapter as tsr, track_slots_adapter as ts, checkpoint_tryagain_fix as cpt
        pe_x = PE32(expected)
        self.assertEqual(pe_x.read(cpt.SITE, 5), cpt.call_bytes(cpt.SITE, cpt.NATIVE_GETTER))
        self.assertEqual([(s['name'], s['rva']) for s in pe_x.sections], [(s['name'], s['rva']) for s in pe.sections])
        tcode, tdata = section(pe, '.trkslt')[0], section(pe, '.trksls')[0]
        old_x = pe_x.read(tcode, tsr.RELEASE_OFFSET).rstrip(b'\xcc')
        self.assertEqual(rd(tcode, len(old_x)), old_x)
        stub = tsr.make_code(tcode + tsr.RELEASE_OFFSET, tdata, tsr.EF0EE0)
        self.assertEqual(rd(tcode + tsr.RELEASE_OFFSET, len(stub)), stub)
        self.assertEqual(rd(tdata, tsr.STATS_SIZE), tsr.stats_init(ts.INTRO))
        self.assertEqual(pe_x.read(tsr.SITE, 5), tsr.SITE_BYTES)
        self.assertEqual(rd(tsr.SITE, 5), x.rel('e8', tsr.SITE, tcode + tsr.RELEASE_OFFSET))
        for sx, sb in zip(pe_x.sections, pe.sections):
            # 08.12. night: the 2 try-again wiring changes .ac26tm/.ac26td (getter +80, stats +10) and adds wrapper 30 to
            # .expsw/.expswd (checked in Placement.test_client_stubs_and_sites) and CALL 991237 in .text
            # 08.12. night: T is t_hero_151_candidate (.gridtrk/.gridtrs, checked in Placement.test_client_stubs_and_sites)
            if sb['name'] in ('.trkslt', '.trksls', '.ac26tm', '.ac26td', '.expsw', '.expswd', '.gridtrk', '.gridtrs'): continue
            a = bytearray(pe_x.bytes(sx['raw'], sx['size'])) if sx['size'] else b''
            b = pe.bytes(sb['raw'], sb['size']) if sb['size'] else b''
            lo = tsr.SITE - pe.base - sb['rva']
            if 0 <= lo < len(a): a[lo:lo + 5] = x.rel('e8', tsr.SITE, tcode + tsr.RELEASE_OFFSET)
            lo = cpt.SITE - pe.base - sb['rva']
            if 0 <= lo < len(a): a[lo:lo + 5] = rd(cpt.SITE, 5)
            self.assertEqual(bytes(a) == b, True, sb['name'])
        # the own routine knows exactly 7 and 9 (bits 1/2 in .t41cud), the .expswd routine neither
        self.assertEqual(rd(code + p41.INIT_OFFSET, len(fs.init_code(0, 0, bits=tc.BITS, ready_last=True))),
                         fs.init_code(code + p41.INIT_OFFSET, data, bits=tc.BITS, ready_last=True))
        self.assertFalse(set('79') & set(fs.EXPERIMENT_CLIENT_BITS))

    def test_garage_unlock_stubs_and_sites(self):
        """27.11. abends (section 16): code 6 = HEAD link at E60AF7 in front of the Y wrapper, the module's exact bytes."""
        import garage_unlock_native_adapter as gu
        pe, rd = self.pc, self.pc.read
        code, data = section(pe, '.gunlk')[0], section(pe, '.gunlkd')[0]
        self.assertEqual([s['name'] for s in pe.sections][-9:-7], ['.gunlk', '.gunlkd'])   # 29.11.: then .gunlkm, .qteshm/.qteshmd; 03.12.: .jkrbc/.jkrbd; 05.12.: .p0512c/.p0512d
        y = int(self.rc['switch_code'], 16) + x.ENTRY * 22                             # Y wrapper (CLIENT_HOOKS entry 22)
        self.assertEqual(x.CLIENT_HOOKS[22], ('Y', 'call', gu.FRAME_SITE))
        blob = gu.make_code(code, data, y); self.assertEqual(rd(code, len(blob)), blob)
        self.assertEqual(rd(data, gu.DATA_SIZE), gu.data_init())
        self.assertEqual(rd(gu.FRAME_SITE, 5), x.rel('e8', gu.FRAME_SITE, code + gu.ENTRY_SWITCH))
        self.assertEqual(gu.check(self.xc), 'patched')
        g = self.rc['garage_unlock']
        self.assertEqual((g['previous'], g['chain'], g['own_codes'], g['wired']), (hex(y), 'Y wrapper (.expsw entry 22)', {'6': 1}, True))
        # the own routine knows exactly 6 (bit 1 in .gunlkd); neither the .expswd routine nor the .t41cud routine knows it
        self.assertEqual(rd(code + gu.INIT_OFFSET, len(fs.init_code(0, 0, bits=gu.BITS, ready_last=True))),
                         fs.init_code(code + gu.INIT_OFFSET, data, bits=gu.BITS, ready_last=True))
        self.assertFalse(set('6') & (set(fs.EXPERIMENT_CLIENT_BITS) | set(fs.EXPERIMENT_CLIENT_OWN_BITS)))
        self.assertEqual(self.rc['modes']['6'], 'garage unlock in the client (own code 6 off -> Unlock-Coop-Garage.ps1 as before)'
                                                '; menu link E6073A (also before the first stage)')              # 29.11.: menu link


class LiveStatsReader(unittest.TestCase):
    """experiment_live_stats (read-only tool for the installed experiment) decodes the built data sections."""
    def test_rows_on_the_built_images(self):
        import experiment_live_stats as live
        c, s, xc, xs, _, _ = images()
        pc, ps = PE32(xc), PE32(xs)
        row = live.client_row(pc.read, live.sections(xc, live.CLIENT_SECTIONS))
        self.assertEqual(row['switch'], dict(ready=0, off=None, wrappers=['%s:0/0' % h[0] for h in x.CLIENT_HOOKS]))
        self.assertEqual(row['A']['role'], 0); self.assertEqual(row['J']['redirected'], 0); self.assertEqual(row['K']['skipped'], 0)
        self.assertEqual(row['E'], dict(mode=1, quit_skipped=0, fe_skipped=0, quit_native=0, fe_native=0))
        self.assertEqual((row['G']['track_mode'], row['G']['lane_mode'], row['G']['teleports'], row['G']['redirect']), (3, 1, 0, 0))
        row = live.server_row(ps.read, live.sections(xs, live.SERVER_SECTIONS))
        self.assertEqual(row['switch']['wrappers'], ['H:0/0', 'V:0/0', 'I:0/0', 'N:0/0', 'O:0/0', 'C:0/0', 'L:0/0', '1:0/0', '1:0/0',
                                                     '4:0/0', '5:0/0', '5:0/0'])
        import carselect_deadline_adapter as dl                                        # 26.11. day: codes 4 and 5
        self.assertEqual(row['4'], dict(calls=0, armed=0, stale=0, timeout=0, gated=0, elapsed_ms=0, busy=0, deadline_ms=dl.DEADLINE_MS))
        self.assertEqual({k: v for k, v in row['5'].items() if k != 'hero151'},
                         dict(selections=0, matrix=[0, 0, 0, 0], fallback=0, reserved=0, enabled=0))   # 02.12.: + hero151 (S1)
        self.assertEqual(row['racemile']['fired'], 0)
        self.assertEqual(row['1'], dict(forced=0, native=0, inherited=0, bank_native=0))  # 26.11. early: .cpfind
        self.assertEqual(row['C'], dict(mode=1, calls=0, native=0, waiting=0, released=0, no_sender=0, single=0, too_many=0,
                                        epochs=0, mask=0, humans=0, shrink=0, revisit=0, wait_ms=0,
                                        hits=[0, 0, 0, 0], garage=row['C']['garage']))   # 26.11.: part-2 counters (REVIEW-2026-11-26-NEUBAU finding 3)
        self.assertEqual((row['L'], row['racefin']), (dict(forced=0, native=0), dict(forced=0, native=0)))
        self.assertNotIn('R', row)                     # Review 26.11. Befund 6: R is the rival leash letter, not .racefin
        self.assertEqual((row['I']['mode'], row['N']['mode'], row['O']['mode'], len(row['O']['rows'])), (1, 1, 1, 4))
        crow = live.client_row(pc.read, live.sections(xc, live.CLIENT_SECTIONS))
        self.assertEqual((crow['B']['mode'], crow['Z']['mode'], len(crow['Z']['rows']), crow['Y']['mode'], crow['W']['mode'], crow['X']['mode']),
                         (1, 1, 6, 1, 3, 2))
        # review fixes 25.11.: Y STALE/REPLACED, Z R_STALE/R_SUB_OUT per row, X REARMS (all zero in the built image)
        self.assertEqual((crow['Y']['stale'], crow['Y']['replaced'], crow['X']['rearms']), (0, 0, 0))
        self.assertEqual({(r['stale'], r['sub_out']) for r in crow['Z']['rows']}, {(0, 0)})
        self.assertEqual((crow['2'], crow['3']), (dict(own_skips=0, no_own=0, try_presumed=0, try_had_data=0, try_native=0), dict(dropped=0, passed=0, calls=0)))   # 26.11. day (08.12. night: + try-again)
        # 27.11.: code 7 (.t41cud, own switch routine not run yet) and the garage cars hold inside the C row (.csgcd)
        t = crow['7']
        self.assertEqual((t['switch_ready'], t['switch_off'], t['forced'], t['req'], t['lead'], t['own_idx']), (0, None, 0, 1, -1, 0))
        self.assertEqual((t['phases'], t['teleports'], t['out'], t['in'], t['off']), (0, 0, 0, 0, 0))
        self.assertEqual(set(row['C']['garage'].values()), {0})
        self.assertEqual(len(row['C']['garage']), 24)
        self.assertEqual(live.letters_off(0x3, fs.EXPERIMENT_CLIENT_OWN_BITS), '79')
        self.assertEqual(set(live.sections(xs, ('.expsvd', '.csgcd', '.t41cud'))), {'.expsvd', '.csgcd'})   # optional: skipped
        # 27.11. abends: code 6 (.gunlkd, own switch routine not run yet); optional for 8e4fd973 and older
        u = crow['6']
        self.assertEqual((u['switch_ready'], u['switch_off'], u['calls'], u['passes'], u['unlocked'], u['bad_index'], u['last_array']),
                         (0, None, 0, 0, 0, -1, '0x0'))
        self.assertEqual(live.letters_off(0x1, fs.EXPERIMENT_CLIENT_GARAGE_BITS), '6')
        self.assertEqual(live.garage_unlock_row(pc.read, {}), {})
        # 29.11. (VERDRAHTUNG-2026-11-29.md): menu-link counters in row 6, row 8 (.qteshmd), server row 0 (.v352td); all optional
        self.assertEqual({k: u[k] for k in ('m_sw_on', 'm_sw_off', 'm_passes', 'm_unlocked', 'm_fe_calls', 'm_first_state')},
                         dict(m_sw_on=0, m_sw_off=0, m_passes=0, m_unlocked=0, m_fe_calls=0, m_first_state=0))
        at = live.sections(xc, live.CLIENT_SECTIONS); at.pop('.gunlkm')
        self.assertNotIn('m_passes', live.garage_unlock_row(pc.read, at)['6'])           # without the menu link: no m_* keys
        q = crow['8']
        self.assertEqual((q['switch_ready'], q['switch_off'], q['state'], q['calls'], q['recv_copies']), (0, None, 0, 0, 0))
        z = row['0']
        self.assertEqual((z['mode'], z['timeout_ms'], z['switch_ready'], z['switch_off'], z['t_calls'], z['end']['state'], z['tag']['held']),
                         (1, 20000, 0, None, 0, 0, 0))
        self.assertEqual((live.letters_off(0x1, x.VEGAS_TRAFFIC_BITS), live.letters_off(0x1, x.QTE_SHM_BITS)), ('0', '8'))
        self.assertEqual((live.qte_shm_row(pc.read, {}), live.traffic_hold_row(ps.read, {})), ({}, {}))
        f = row['F']                                                                     # 29.11. late: server row F (.garsrvd)
        self.assertEqual((f['switch_ready'], f['switch_off'], f['state'], f['calls'], f['overrides'], f['last_slot'], f['last_key']),
                         (0, None, 0, 0, 0, -1, '0x0'))
        self.assertNotIn('view', f); self.assertEqual(live.letters_off(0x1, x.GARAGE_SERVER_BITS), 'F')
        self.assertEqual(live.garage_server_row(ps.read, {}), {})
        # 02.12. late (VERDRAHTUNG-2026-12-02.md): server row D (.lankicd), S1 inside row 5 (.h151s1d), client row intro
        d = row['D']
        self.assertEqual((d['switch_ready'], d['switch_off'], d['entered'], d['skipped'], d['native'], d['last_vt'], d['session'],
                          d['sw_on'], d['sw_off'], d['c_calls']), (0, None, 0, 0, 0, '0x0', '', 0, 0, 0))
        self.assertEqual(live.letters_off(0x1, x.LAN_KICK_BITS), 'D'); self.assertEqual(live.lan_kick_row(ps.read, {}), {})
        h = row['5']['hero151']
        self.assertEqual((h['mode'], h['calls'], h['hero'], h['matched'], h['last_slot'], h['last_player']), (1, 0, 0, 0, 0, '0x0'))
        self.assertEqual(live.hero151_part(ps.read, {}), {})
        self.assertEqual(h['host_first'], dict(calls=0, host_hits=0, native=0, role=0))   # .storyst of host_first_human
        self.assertNotIn('.lankicd', live.sections(fb_image_458(), live.SERVER_SECTIONS))
        import build_handback_package as bp, intro_catchup_adapter as ic
        self.assertEqual(live.INTRO_DATA, bp.INTRO_DATA)
        intro = crow['intro']
        self.assertEqual(intro, dict(layout_ok=1, state=0, frozen=0, saw_sequence=0, saw_pause=0, mode=0, scenes=0, teleports=0,
                                     behind_teleports=0, skip_not_moved=0, skip_near=0, skip_ahead=0, retry_armed=0,
                                     retry_guard=0, snap_retries=0, skip_151=0))
        self.assertEqual(live.intro_row(lambda a, n: bytes(n), {'.handbkd': 0}), {'intro': dict(layout_ok=0)})
        self.assertEqual(live.intro_row(pc.read, {}), {})
        self.assertEqual(pc.read(live.sections(xc, ('.handbkd',))['.handbkd'] + live.INTRO_DATA + ic.CONST, 20), ic.data_init()[ic.CONST:ic.CONST + 20])
        self.assertNotIn('.garsrvd', live.sections(fb_image_458(), live.SERVER_SECTIONS))
        import frozen_builds as fb                                                       # e3e77294 / f9c78023 stay readable
        self.assertNotIn('.v352td', live.sections(fb.image(fb.EXPERIMENT_0715B['server']), live.SERVER_SECTIONS))
        self.assertFalse({'.gunlkm', '.qteshmd', '.jkrbd'} & set(live.sections(fb.image('f9c78023'), live.CLIENT_SECTIONS)))
        # 03.12. (JACK-REBIND-VERDRAHTUNG-2026-12-03.md): client row 'rebind' (.jkrbd, follows Y), optional
        import jack_mesh_rebind_adapter as jr
        rb = crow['rebind']
        self.assertEqual(rb, dict({k: 0 for k in jr.NAMES}, mode=x.JACK_REBIND_MODE, last_mesh='0x0', last_before='0x0',
                                  last_after='0x0', last_state=0))
        self.assertEqual(live.jack_rebind_row(pc.read, {}), {})
        raw = bytearray(jr.data_init(0)); struct.pack_into('<3I', raw, jr.LAST_MESH, 0x6000040, 0, 0)
        self.assertEqual(live.jack_rebind_row(lambda a, n: bytes(raw), {'.jkrbd': 0})['rebind']['last_state'], 2)   # missing
        struct.pack_into('<I', raw, jr.LAST_BEFORE, 0x6000400)
        self.assertEqual(live.jack_rebind_row(lambda a, n: bytes(raw), {'.jkrbd': 0})['rebind']['last_state'], 1)   # alive
        import frozen_builds                                                            # the installed 8e4fd973 stays readable
        self.assertNotIn('.gunlkd', live.sections(frozen_builds.image(frozen_builds.EXPERIMENT_0715B['client']), live.CLIENT_SECTIONS))
        self.assertEqual(live.tunnel_row(pc.read, {}), {}); self.assertEqual(live.garage_row(ps.read, {}), {})
        self.assertEqual(live.letters_off(0x18000, fs.EXPERIMENT_CLIENT_BITS), '23')
        self.assertEqual(live.letters_off(0x320, fs.EXPERIMENT_SERVER_BITS), 'C45')
        import vegas352_rest_mesh_adapter as mesh
        self.assertEqual(pc.read(live.sections(xc, ('.v352md',))['.v352md'], mesh.DATA_SIZE), mesh.data_init())
        self.assertEqual(live.letters_off(0x09, fs.EXPERIMENT_CLIENT_BITS), 'AJ')
        self.assertEqual(live.letters_off(0x61, fs.EXPERIMENT_SERVER_BITS), 'HCL')
        self.assertEqual(live.letters_off(0xC0, fs.EXPERIMENT_SERVER_BITS), 'L1')
        with self.assertRaises(SystemExit): live.sections(c, live.CLIENT_SECTIONS)     # plain 0.7.14 is refused


class SharedPlaceChains(unittest.TestCase):
    """25.11. rebuild: the shared places end to end on the real bytes, LAN offline ([2888F7C] = 0), so every stub takes
    its pass path and the chain must reach the next link (or the native target) in every letter combination."""
    ENTITY, DATA, EVENT = 0x60000000, 0x60000100, 0x60000200

    def machine(self, env, stops, extra):
        _, _, xc, _, _, _ = images()
        m = Machine(xc, '.expsw', '.expswd', env, stops, extra=extra)
        m.u.mem_map(0x2888000, 0x1000); m.u.mem_map(0x2882000, 0x1000); m.u.mem_map(0x60000000, 0x1000)
        return m

    def stat(self, m, name, off):
        return struct.unpack('<I', m.u.mem_read(section(m.pe, name)[0] + off, 4))[0]

    def run_slot(self, m, slot, data_off, guid, event):
        pe = m.pe; start = struct.unpack('<I', pe.read(slot, 4))[0]
        def setup(u):
            u.reg_write(UC_X86_REG_ECX, self.ENTITY)
            u.mem_write(self.ENTITY + data_off, struct.pack('<I', self.DATA)); u.mem_write(self.DATA - 0x10, guid.bytes_le)
            u.mem_write(self.EVENT + 4, struct.pack('<I', event)); u.mem_write(STACK + 0x8004, struct.pack('<I', self.EVENT))
        u = m.u; esp = STACK + 0x8000
        u.mem_write(esp, struct.pack('<II', 0x13572468, self.EVENT)); u.reg_write(UC_X86_REG_ESP, esp)
        return m.run(start, setup=setup)

    def test_sequence_slot_w_then_b(self):
        import hill151_gate_adapter as hill, takeover_gate_table_adapter as tga
        for env in (None, 'W', 'B', 'BW', 'wb', 'UKAJ'):
            off = lambda k: env is not None and k in env.upper()
            with self.subTest(env=env):
                m = self.machine(env, [hill.NATIVE], ('.hlgate', '.hlgates', '.tkgtab', '.tkgtas'))
                stopped, before, after, desp, stack = self.run_slot(m, hill.SLOT, 0x10, hill.ESTABLISH_GUID, hill.START)
                self.assertEqual(stopped, hill.NATIVE); self.assertEqual(before, after); self.assertEqual(desp, 0)
                self.assertEqual(m.counters(25), (0, 1) if off('W') else (1, 0))
                self.assertEqual(m.counters(14), (0, 1) if off('B') else (1, 0))          # B wrapper reached either way
                self.assertEqual(self.stat(m, '.tkgtas', tga.CALLS), 0 if off('W') else 1)
                self.assertEqual(self.stat(m, '.hlgates', hill.CALLS), 0 if off('B') else 1)
                self.assertEqual(self.stat(m, '.hlgates', hill.MATCHED), 0 if off('B') else 1)   # matched, LAN offline -> native

    def test_cinebot_slot_w_then_k(self):
        import scene_camera_gate_adapter as cam, takeover_gate_table_adapter as tga, uuid
        for env in (None, 'W', 'K', 'KW'):
            off = lambda k: env is not None and k in env.upper()
            with self.subTest(env=env):
                m = self.machine(env, [0x11540A0], ('.scamg', '.scamd', '.tkgtab', '.tkgtas'))
                stopped, before, after, desp, stack = self.run_slot(m, cam.SLOT, 0x14, uuid.UUID(int=0), 0x12345678)
                self.assertEqual(stopped, 0x11540A0); self.assertEqual(before, after); self.assertEqual(desp, 0)
                self.assertEqual(m.counters(26), (0, 1) if off('W') else (1, 0))
                self.assertEqual(m.counters(9), (0, 1) if off('K') else (1, 0))
                self.assertEqual(self.stat(m, '.tkgtas', tga.CALLS), 0 if off('W') else 1)

    def test_frame_call_y_then_z(self):
        import scene_load_hold_adapter as slh, vegas352_rest_mesh_adapter as mesh
        _, _, xc, _, _, _ = images()
        import garage_unlock_native_adapter as gu
        pe = PE32(xc); head = slh.FRAME_SITE + 5 + struct.unpack('<i', pe.read(slh.FRAME_SITE + 1, 4))[0]
        # 27.11. abends: E60AF7 -> code 6 head link (.gunlk) -> Y wrapper; the Y/Z chain itself starts at the head's fallback
        self.assertEqual(head, section(pe, '.gunlk')[0] + gu.ENTRY_SWITCH)
        start = int(images()[4]['garage_unlock']['previous'], 16)
        for env in (None, 'Y', 'Z', 'YZ', 'zy', 'MWX'):
            off = lambda k: env is not None and k in env.upper()
            with self.subTest(env=env):
                m = self.machine(env, [slh.FRAME_TARGET], ('.slhldc', '.slhldd', '.v352mc', '.v352md'))
                stopped, before, after, desp, stack = m.run(start)
                self.assertEqual(start, int(images()[4]['wrappers'][22]['wrapper'], 16))
                self.assertEqual(stopped, slh.FRAME_TARGET); self.assertEqual(before, after); self.assertEqual(desp, 0)
                self.assertEqual(m.counters(22), (0, 1) if off('Y') else (1, 0))
                self.assertEqual(m.counters(19), (0, 1) if off('Z') else (1, 0))          # Z wrapper reached either way
                self.assertEqual(self.stat(m, '.slhldd', slh.FRAMES), 0 if off('Z') else 1)
        # with 6 off the head link goes straight on to the Y wrapper: same chain, nothing of the unlock stub runs
        for env in ('6', '6Y', '6Z', 'QEHO6'):
            off = lambda k: k in env.upper()
            with self.subTest(head_env=env):
                m = self.machine(env, [slh.FRAME_TARGET], ('.slhldc', '.slhldd', '.v352mc', '.v352md', '.gunlk', '.gunlkd'))
                stopped, before, after, desp, stack = m.run(head)
                self.assertEqual(stopped, slh.FRAME_TARGET); self.assertEqual(before, after); self.assertEqual(desp, 0)
                self.assertEqual(m.counters(22), (0, 1) if off('Y') else (1, 0))
                self.assertEqual(m.counters(19), (0, 1) if off('Z') else (1, 0))
                self.assertEqual((self.stat(m, '.gunlkd', gu.SW_ON), self.stat(m, '.gunlkd', gu.SW_OFF),
                                  self.stat(m, '.gunlkd', gu.CALLS)), (0, 1, 0))

    def test_figure_slot_y_then_j(self):
        """246F2B4: Y wrapper -> Y slot (CALLs its previous) -> J wrapper -> J2 SF -> .qtelbus (here: mov eax; ret)."""
        import jack_parent_vehicle_adapter as jack
        _, _, xc, _, _, _ = images()
        pe = PE32(xc); start = struct.unpack('<I', pe.read(jack.FIGURE_SLOT, 4))[0]
        for env in (None, 'Y', 'J', 'JY'):
            off = lambda k: env is not None and k in env.upper()
            with self.subTest(env=env):
                m = self.machine(env, [RET], ('.jkparc', '.jkpard', '.v352mc', '.v352md'))
                m.u.mem_map(0x2B92000, 0x1000); m.u.mem_write(0x2B92000, bytes.fromhex('b8341200f0c3'))   # .qtelbus stand-in
                m.u.mem_map(0xEDA000, 0x1000); m.u.mem_write(0xEDA000, pe.read(0xEDA000, 0x1000))
                def setup(u): u.reg_write(UC_X86_REG_ECX, self.ENTITY); u.mem_write(STACK + 0x8000, struct.pack('<I', RET))
                stopped, before, after, desp, _ = m.run(start, setup=setup)
                self.assertEqual(stopped, RET); self.assertEqual(desp, 4)
                self.assertEqual(m.u.reg_read(UC_X86_REG_EAX), 0xF0001234)
                self.assertEqual(before[1:], after[1:])
                self.assertEqual(m.counters(20), (0, 1) if off('Y') else (1, 0))
                self.assertEqual(m.counters(7), (0, 1) if off('J') else (1, 0))


class MinimapBlock(unittest.TestCase):
    """M on the real bytes: 901604 -> M wrapper -> fixed / native block copy -> 901617. Result byte [esp+0C]:
    native = visible && !forced_hidden, fixed = visible (tunnel1341_minimap_proxy_adapter)."""
    def test_block_every_combination(self):
        import tunnel1341_minimap_proxy_adapter as tm
        _, _, xc, _, rc, _ = images()
        pe = PE32(xc)
        for env in (None, 'M', 'm', 'ABZYWX'):
            m_off = env is not None and 'M' in env.upper()
            for visible in (0, 1):
                for forced in (0, 1):
                    with self.subTest(env=env, visible=visible, forced=forced):
                        m = Machine(xc, '.expsw', '.expswd', env, [tm.BLOCK_END])
                        m.u.mem_write(0x901000, pe.read(0x901000, 0x1000))
                        m.u.mem_map(0x61000000, 0x1000); m.u.mem_write(0x61000000, bytes([forced]))
                        def setup(u):
                            u.reg_write(UC_X86_REG_ECX, 0x01010100 | visible); u.reg_write(UC_X86_REG_ESI, 0x61000000)
                            u.mem_write(STACK + 0x8000 + 0xC, b'\x77')
                        stopped, before, after, desp, _ = m.run(tm.BLOCK, setup=setup)
                        self.assertEqual(stopped, tm.BLOCK_END); self.assertEqual(desp, 0); self.assertEqual(before[:7], after[:7])
                        result = m.u.mem_read(STACK + 0x8000 + 0xC, 1)[0]
                        self.assertEqual(result, int(bool(visible and (not forced or not m_off))))
                        self.assertEqual(m.counters(23), (0, 1) if m_off else (1, 0))


class InputLockSite(unittest.TestCase):
    """I on the real bytes: 1356831 -> I wrapper -> .ipl stub (fix) or the relocated native compare (letter I) ->
    1356836 (specific player) / 1356870 (all players). Outside a story context both must agree with the native je."""
    def test_site_every_combination(self):
        import atlas_tp_inputlock_adapter as ipl
        _, _, _, xs, _, rs = images()
        for env in (None, 'I', 'i', 'HVNO'):
            i_off = env is not None and 'I' in env.upper()
            for flag in (0, 1):
                with self.subTest(env=env, flag=flag):
                    m = Machine(xs, '.expsv', '.expsvd', env, [ipl.SPECIFIC, ipl.ALL], extra=('.ipl', '.ipld'))
                    m.u.mem_write(0x1356000, PE32(xs).read(0x1356000, 0x1000))
                    m.u.mem_map(0x28E5000, 0x1000); m.u.mem_map(0x62000000, 0x1000)
                    m.u.mem_write(0x62000000 + 0x60, bytes([flag]))
                    def setup(u): u.reg_write(UC_X86_REG_EDX, 0x62000000); u.reg_write(UC_X86_REG_ECX, 0)   # xor ecx,ecx before
                    stopped, before, after, desp, _ = m.run(ipl.SITE, setup=setup)
                    self.assertEqual(stopped, ipl.SPECIFIC if flag else ipl.ALL)
                    self.assertEqual(desp, 0); self.assertEqual(before[:7], after[:7])
                    self.assertEqual(m.counters(2), (0, 1) if i_off else (1, 0))
                    calls = struct.unpack('<I', m.u.mem_read(section(m.pe, '.ipld')[0] + ipl.CALLS, 4))[0]
                    self.assertEqual(calls, 0 if i_off or flag else 1)            # flag set: the stub goes native first


class CarSelectSite(unittest.TestCase):
    """26.11. C on the real bytes: 13E7116 -> C wrapper -> .csg stub (fix) or the relocated native 7 bytes -> 13E711D."""
    def test_site_every_combination(self):
        import carselect_all_humans_gate as csg
        _, _, _, xs, _, rs = images()
        stub = int(rs['carselect']['code'], 16)
        for env in (None, 'C', 'c', 'HVINOL', 'QEHO', 'QEHOC'):
            c_off = env is not None and 'C' in env.upper()
            with self.subTest(env=env):
                m = Machine(xs, '.expsv', '.expsvd', env, [stub, csg.RESUME], extra=('.csg', '.csgd'))
                m.u.mem_write(0x13E7000, PE32(xs).read(0x13E7000, 0x1000))
                m.u.mem_map(0x62000000, 0x1000); m.u.mem_write(0x62000100 - 0x0C, struct.pack('<I', 0x0BADF00D))
                def setup(u): u.reg_write(UC_X86_REG_EBX, 0x62000100)
                stopped, before, after, desp, _ = m.run(csg.SITE, setup=setup)
                self.assertEqual(stopped, csg.RESUME if c_off else stub); self.assertEqual(desp, 0)
                self.assertEqual(m.counters(5), (0, 1) if c_off else (1, 0))
                flag = bytes(m.u.mem_read(0x62000100 + 0x0E, 1))
                if c_off:                                               # native: ecx = [ebx-0C], byte [ebx+0E] = 1
                    self.assertEqual((after[2], flag), (0x0BADF00D, b'\x01'))
                    self.assertEqual(before[:2] + before[3:7], after[:2] + after[3:7])
                else:
                    self.assertEqual((before, flag), (after, b'\x00'))


class TeamFinishSite(unittest.TestCase):
    """26.11. L on the real bytes: CALL 13CC31E -> L wrapper -> .teamfin (1.2 / 11.4 + human racer in state 7 + race
    still racing -> ForceEndRace 13CA160; anything else -> the shipped .racefin) or, letter L, straight to .racefin."""
    CTX, ASSET, RACER, MGR, RACE = 0x63000000, 0x63000110, 0x63000200, 0x63000400, 0x63001000

    def machine(self, env, guid, story=True):
        import race_first_human_finish as rf, uuid
        _, _, _, xs, _, rs = images()
        racefin = int(rs['racefin'], 16)
        m = Machine(xs, '.expsv', '.expsvd', env, [racefin, rf.FORCE_END_RACE], extra=('.teamfin', '.teamfst', '.cpfin', '.cpfind'))
        m.u.mem_map(0x13CC000, 0x1000); m.u.mem_write(0x13CC000, PE32(xs).read(0x13CC000, 0x1000))
        m.u.mem_map(0x28E5000, 0x1000); m.u.mem_map(self.CTX, 0x2000)
        if story: m.u.mem_write(0x28E5C80, struct.pack('<I', self.CTX))
        m.u.mem_write(self.CTX, struct.pack('<I', 0x25B6D50)); m.u.mem_write(self.CTX + 0x10, struct.pack('<I', self.ASSET))
        m.u.mem_write(self.ASSET - 0x10, uuid.UUID(guid).bytes_le)
        m.u.mem_write(self.RACER + 0x14, struct.pack('<II', 0, 7))                     # human, PostRace confirmed
        m.u.mem_write(self.MGR + 0x5AC, struct.pack('<I', self.RACE))
        m.u.mem_write(self.RACE + 0xB8, struct.pack('<II', 6, 0))                      # racing, PostRace not requested
        return m, racefin, section(m.pe, '.teamfst')[0]

    def run_site(self, m):
        import race_first_human_finish as rf
        def setup(u): u.reg_write(UC_X86_REG_ECX, self.MGR); u.reg_write(UC_X86_REG_EDI, self.RACER)
        return m.run(rf.SITE, setup=setup)

    def test_site_every_combination(self):
        """26.11. early: CALL 13CC31E -> 1 wrapper -> .cpfin (checkpoint GUIDs) -> L wrapper -> .teamfin -> .racefin;
        code 1 off skips .cpfin, letter L off skips .teamfin; both switch independently."""
        import race_first_human_finish as rf, race_team_finish_scope as scope, checkpoint_coop_finish as cpf
        guids = dict(scope.L_SCOPE, **scope.SCOPE_1_51, other='6e4465d5-0000-0000-0000-000000000000',
                     **{'cp ' + k: v for k, v in cpf.GUIDS.items() if k in ('2.1', '12.32')})
        for env in (None, 'L', 'l', 'HVINOC', 'QEHOL', '1', 'L1', 'qeho1'):
            l_off = env is not None and 'L' in env.upper()
            one_off = env is not None and '1' in env
            for title, guid in guids.items():
                with self.subTest(env=env, title=title):
                    m, racefin, stats = self.machine(env, guid)
                    cp_stats = section(m.pe, '.cpfind')[0]
                    stopped, before, after, desp, _ = self.run_site(m)
                    cp_forced = not one_off and title.startswith('cp ')
                    forced = cp_forced or (not l_off and title in ('1.2', '11.4', '13.41'))
                    self.assertEqual(stopped, rf.FORCE_END_RACE if forced else racefin)
                    self.assertEqual(desp, -4); self.assertEqual(before[:7], after[:7])   # CALL pushed its return
                    self.assertEqual(m.counters(7), (0, 1) if one_off else (1, 0))        # 1 wrapper (outermost)
                    self.assertEqual(m.counters(6), (0, 0) if cp_forced else (0, 1) if l_off else (1, 0))
                    cp_counts = struct.unpack('<II', m.u.mem_read(cp_stats, 8))             # .cpfind FORCED, NATIVE
                    self.assertEqual(cp_counts, (0, 0) if one_off else (1, 0) if cp_forced else (0, 1))
                    counts = struct.unpack('<II', m.u.mem_read(stats, 8))                    # .teamfst FORCED, NATIVE
                    self.assertEqual(counts, (0, 0) if l_off or cp_forced else (1, 0) if forced else (0, 1))

    def test_outside_story_goes_to_racefin(self):
        import race_team_finish_scope as scope
        m, racefin, stats = self.machine(None, scope.SCOPE_CONVERT['1.2'], story=False)
        self.assertEqual(self.run_site(m)[0], racefin)
        self.assertEqual(struct.unpack('<II', m.u.mem_read(stats, 8)), (0, 1))


class CheckpointBankSite(unittest.TestCase):
    """26.11. early, code 1 on the real bytes: 13E835A -> 1 wrapper -> .cpfin bank stub (fix) or the relocated
    'movss xmm1,[esi+4]' -> 13E835F (code 1 off). The bank stub itself is emulated in test_checkpoint_coop_finish."""
    def test_site_every_combination(self):
        import checkpoint_coop_finish as cpf
        _, _, _, xs, _, rs = images()
        bank = int(rs['checkpoint']['bank'], 16)
        for env in (None, '1', 'L', 'QEHO', 'qeho1', 'HVINOCL'):
            one_off = env is not None and '1' in env
            with self.subTest(env=env):
                m = Machine(xs, '.expsv', '.expsvd', env, [bank, cpf.BANK_RESUME], extra=('.cpfin', '.cpfind'))
                m.u.mem_write(0x13E8000, PE32(xs).read(0x13E8000, 0x1000))
                m.u.mem_map(0x62000000, 0x1000); m.u.mem_write(0x62000104, struct.pack('<f', 12.5))
                def setup(u): u.reg_write(UC_X86_REG_ESI, 0x62000100)
                stopped, before, after, desp, _ = m.run(cpf.BANK_SITE, setup=setup)
                self.assertEqual(stopped, cpf.BANK_RESUME if one_off else bank); self.assertEqual(desp, 0)
                self.assertEqual(before, after)
                self.assertEqual(m.counters(8), (0, 1) if one_off else (1, 0))
                if one_off:                                           # native movss xmm1,[esi+4] ran
                    self.assertEqual(struct.unpack('<f', m.u.reg_read(UC_X86_REG_XMM1).to_bytes(16, 'little')[:4])[0], 12.5)


def _section_of(pe, va):
    return [v['name'] for v in pe.sections if pe.base + v['rva'] <= va < pe.base + v['rva'] + max(v['size'], v['virtual_size'])][0]


class CooptmrSite(unittest.TestCase):
    """26.11. day, client code 2 on the real bytes: 98CF9C (flags of 'cmp [esi],eax', eax = local ID, ebx = entity) ->
    2 wrapper -> .ac26tm or, code 2 off, Codex' .cooptmr. Own record: 98CFA2 on both. Foreign record ID 0 while an own
    record exists: .ac26tm takes the native skip 98D08E, .cooptmr sends it to the HUD (the finding). No own record:
    both go to the HUD path of .cooptmr (old behaviour)."""
    ENT, RECS = 0x62000000, 0x62000100

    def test_site_every_combination(self):
        import altcode26_cooptmr_own_record as ac26
        _, _, xc, _, rc, _ = images()
        pe = PE32(xc); old = int(rc['cooptmr']['off'], 16); hud = old + 15          # after Codex' 15-byte head
        stats = int(rc['cooptmr']['stats'], 16)
        for env in (None, '2', 'QEHO', 'x23', 'QEHO2'):
            off = env is not None and '2' in env
            for case, ids, current in (('foreign, own exists', (1, 0), 1), ('own', (1, 0), 0), ('no own record', (0,), 0)):
                with self.subTest(env=env, case=case):
                    m = Machine(xc, '.expsw', '.expswd', env, [ac26.CONTINUE, ac26.SKIP, hud],
                                extra=('.ac26tm', '.ac26td', _section_of(pe, old)))
                    m.u.mem_write(0x98C000, pe.read(0x98C000, 0x1000))
                    m.u.mem_map(self.ENT, 0x1000)
                    for i, rid in enumerate(ids): m.u.mem_write(self.RECS + 0x18 * i, struct.pack('<If', rid, 30.0 + i))
                    m.u.mem_write(self.ENT + ac26.LIST_BEGIN, struct.pack('<II', self.RECS, self.RECS + 0x18 * len(ids)))
                    esi = self.RECS + 0x18 * current
                    own = ids[current] == 1
                    def setup(u): u.reg_write(UC_X86_REG_EAX, 1); u.reg_write(UC_X86_REG_EBX, self.ENT); u.reg_write(UC_X86_REG_ESI, esi)
                    stopped, before, after, desp, _ = m.run(ac26.SITE, eflags=0x202 | (ZF if own else 0), setup=setup)
                    want = ac26.CONTINUE if own else hud if off or len(ids) == 1 else ac26.SKIP
                    self.assertEqual(stopped, want); self.assertEqual(desp, 0); self.assertEqual(before[:7], after[:7])
                    self.assertEqual(m.counters(28), (0, 1) if off else (1, 0))
                    skips, no_own = struct.unpack('<II', m.u.mem_read(stats, 8))
                    self.assertEqual((skips, no_own), (0, 0) if off or own else (1, 0) if len(ids) == 2 else (0, 1))


class BattleSite(unittest.TestCase):
    """26.11. day, client code 3 (bit 10000) on the real bytes: 990A50 -> 3 wrapper -> .btlrg (inactive battle: the
    relocated native 6 bytes 'push ecx; push esi; mov esi,ecx; xor edx,edx' -> 990A56) or Codex' .btlphg (code 3 off).
    The filter decision itself is emulated in test_altcode26b_battle_guard."""
    def test_site_every_combination(self):
        import altcode26b_battle_rival_guard as rg
        _, _, xc, _, rc, _ = images()
        pe = PE32(xc); old = int(rc['battle']['off'], 16); stats = int(rc['battle']['stats'], 16)
        for env in (None, '3', 'x23', 'QEHO', '2'):
            off = env is not None and '3' in env
            with self.subTest(env=env):
                m = Machine(xc, '.expsw', '.expswd', env, [rg.RESUME, old], extra=('.btlrg', '.btlrgd'))
                m.u.mem_write(0x990000, pe.read(0x990000, 0x1000))
                m.u.mem_map(0x62000000, 0x1000)                                 # battle component, [+98] = 0 inactive
                def setup(u): u.reg_write(UC_X86_REG_ECX, 0x62000100)
                stopped, before, after, desp, stack = m.run(rg.SITE, setup=setup)
                self.assertEqual(stopped, old if off else rg.RESUME)
                self.assertEqual(m.counters(29), (0, 1) if off else (1, 0))
                self.assertEqual(struct.unpack('<I', m.u.mem_read(stats + rg.CALLS, 4))[0], 0 if off else 1)
                if off: self.assertEqual((desp, before, after[:len(before)]), (0, before, before))
                else:                                                            # native: push ecx; push esi; esi = ecx; edx = 0
                    self.assertEqual(desp, -8)
                    self.assertEqual((after[4], after[3]), (0x62000100, 0))
                    self.assertEqual(struct.unpack('<II', m.u.mem_read(STACK + 0x8000 - 8, 8)), (before[4], 0x62000100))


class DeadlineSite(unittest.TestCase):
    """26.11. day, server code 4 on the real bytes: 1404300 (GameMode::update) -> 4 wrapper -> .csdl (MASK 0: only CALLS,
    then the original 9 bytes) or the relocated 9 bytes (code 4 off), both -> 1404309 with esp - 3C and xmm0 = dt.
    The deadline itself through the real gate C: test_carselect_deadline_adapter.PackageSwitch."""
    def test_site_every_combination(self):
        """29.11.: the code-0 head link (.v352t tick wrapper, 3.52 traffic timeout) runs first; with no waiting round its
        tick stub only counts T_CALLS, then the 4 wrapper as before (0 on or off)."""
        import carselect_deadline_adapter as dl, vegas352_traffic_hold_adapter as vh
        _, _, _, xs, _, rs = images()
        stats = int(rs['deadline']['stats'], 16)
        hold = int(rs['traffic_hold']['stats'], 16)
        for env in (None, '4', 'C', 'C4', 'QEHO', 'c45', '0', '04', 'QEHO680'):
            off, off0 = env is not None and '4' in env, env is not None and '0' in env
            with self.subTest(env=env):
                m = Machine(xs, '.expsv', '.expsvd', env, [dl.RESUME], extra=('.csdl', '.csdld', '.csgd', '.v352t', '.v352td'))
                m.u.mem_write(0x1404000, PE32(xs).read(0x1404000, 0x1000))
                stopped, before, after, desp, _ = m.run(dl.SITE)
                self.assertEqual(stopped, dl.RESUME); self.assertEqual(desp, -0x3C); self.assertEqual(before[:7], after[:7])
                self.assertEqual(m.u.reg_read(UC_X86_REG_XMM0) & 0xFFFFFFFF, 0x2468ACE0)       # movss xmm0,[esp+40] = dt
                self.assertEqual(m.counters(9), (0, 1) if off else (1, 0))
                self.assertEqual(struct.unpack('<II', m.u.mem_read(stats, 8)), (0, 0) if off else (1, 0))   # CALLS, ARMED
                d = vh.decode(bytes(m.u.mem_read(hold, vh.DATA_SIZE)))
                self.assertEqual((d['tsw_on'], d['tsw_off'], d['t_calls'], d['t_armed']), (0, 1, 0, 0) if off0 else (1, 0, 1, 0))


class SpawnBox:
    """The whole built server mapped (real 13DAD50, real wrappers and stubs), a 12-slot start grid, one THERUN_FIX_OFF."""
    HEAP, STK, GT, COUNT = 0x5000000, 0x7000000, 0x401000, 12
    SELECT_RET = 0x13D644B

    def __init__(self, raw, env):
        from test_altcode26c_spawn_retry import map_pe
        import convoy_spawn_adapter as cv
        u = self.u = Uc(UC_ARCH_X86, UC_MODE_32); map_pe(u, raw)
        u.mem_map(self.HEAP, 0x20000); u.mem_map(self.STK, 0x10000)
        self.w = w = lambda at, v: u.mem_write(at, struct.pack('<I', v))
        getenv = self.HEAP + 0x1F000; u.mem_write(getenv, bytes.fromhex('c20c00')); w(x.GETENV_IAT, getenv)
        self.getenv = 0

        def env_hook(uc, pc, size, d):
            self.getenv += 1
            sp = uc.reg_read(UC_X86_REG_ESP); _, _, buf, _ = struct.unpack('<4I', uc.mem_read(sp, 16))
            if env is None: uc.reg_write(UC_X86_REG_EAX, 0)
            else: uc.mem_write(buf, env.encode() + b'\0'); uc.reg_write(UC_X86_REG_EAX, len(env))
        u.hook_add(UC_HOOK_CODE, env_hook, begin=getenv, end=getenv)
        ctx, self.chal = self.HEAP + 0x100, self.HEAP + 0x300
        w(0x28E5C80, ctx); w(ctx, 0x25B6D50); w(ctx + 0x10, self.chal)
        self.mgr = self.HEAP + 0x1000; w(0x28E5C90, self.mgr); w(0x28A3228, self.HEAP + 0x3000)   # +1A03 = 0: LAN
        st = self.settings = self.HEAP + 0x5000; lst = self.HEAP + 0x5100
        w(st + 0x24, lst); w(st + 0x28, lst + 4 * self.COUNT); w(st + 0x48, self.HEAP + 0x5200)
        vt = self.HEAP + 0x400; w(vt + 0x4C, self.GT)
        self.grid = []
        for i in range(self.COUNT):
            e = self.HEAP + 0x6000 + 0x1000 * i; w(e, vt); w(lst + 4 * i, e); self.grid.append(e)
            u.mem_write(e + 0x40, struct.pack('<4f', 0.0, 0.0, 1.0, 0.0))                 # forward +z
            u.mem_write(e + 0x50, struct.pack('<4f', 10.0 * i, 0.0, 100.0 + i, 1.0))       # own position per slot
        u.mem_write(self.GT, bytes.fromhex('8b4424040f1041400f1140200f1041500f114030c20400'))   # getTransform(out) RET 4
        self.hit = None

        def stop(uc, at, size, d): self.hit = at; uc.emu_stop()
        for at in (self.SELECT_RET, cv.MATRIX_CONTINUE, cv.MATRIX_OVERRIDE): u.hook_add(UC_HOOK_CODE, stop, begin=at, end=at)

    def race(self, guid, P, M):
        self.u.mem_write(self.chal - 0x10, guid.bytes_le); self.w(self.mgr + 0x5C8, M); self.w(self.mgr + 0x5CC, P)

    def select(self, ordinal, bitmap):
        import convoy_spawn_adapter as cv
        u, sp = self.u, self.STK + 0x8000
        self.w(self.HEAP + 0x5200, bitmap); self.w(sp, 0); self.w(sp + 0x20, ordinal)    # LAN pref 0, caller local +1C
        for r, v in ((UC_X86_REG_ESP, sp), (UC_X86_REG_EBX, self.mgr), (UC_X86_REG_ECX, self.settings), (UC_X86_REG_EBP, self.settings)):
            u.reg_write(r, v)
        self.hit = None; u.emu_start(cv.SELECT_SITE, 0, count=200000)
        assert self.hit == self.SELECT_RET and u.reg_read(UC_X86_REG_ESP) == sp + 4, hex(self.hit or 0)
        return u.reg_read(UC_X86_REG_EAX)

    def spawn(self, slot):
        import convoy_spawn_adapter as cv
        u, e, sp = self.u, self.grid[slot], self.STK + 0x4000
        out = sp + 0x30; u.mem_write(out, bytes(0x40))
        u.mem_write(out + 0x20, bytes(u.mem_read(e + 0x40, 16))); u.mem_write(out + 0x30, bytes(u.mem_read(e + 0x50, 16)))
        regs = {UC_X86_REG_ESP: sp, UC_X86_REG_EBX: e, UC_X86_REG_ESI: 0x1111, UC_X86_REG_EDI: 0x2222, UC_X86_REG_EBP: 0x3333}
        for r, v in regs.items(): u.reg_write(r, v)
        self.hit = None; u.emu_start(cv.MATRIX_SITE, 0, count=200000)
        assert self.hit in (cv.MATRIX_CONTINUE, cv.MATRIX_OVERRIDE) and all(u.reg_read(r) == v for r, v in regs.items())
        return struct.unpack('<3f', u.mem_read(out + 0x30, 12))

    def humans(self, n, bitmap=0):
        """n humans in loop order from `bitmap` (taken slots); [(slot, pose)]."""
        slots = []
        for k in range(n):
            s = self.select(k, bitmap); slots.append(s); bitmap |= 1 << s
        return [(s, self.spawn(s)) for s in slots]


class ConvoySpawn(unittest.TestCase):
    """26.11. day, server code 5 on the BUILT bytes: CALL 13D6446 and 127EAA1 through the same 5 flag, real 13DAD50.
    5 on = convoy (.cvgrid/.cvstat), THERUN_FIX_OFF=5 = the shipped S2 (.spngrid/.spnstat/.spnpose, 0.7.14 bytes).
    Two humans: identical slots AND poses in every one of the 39 races, from an empty grid and from the authored NPC
    roster; for EVERY occupancy in which slot M (= total) is free when human 2 is chosen. The only divergent states are
    fully characterised: slot M already taken by something else while a slot in [min(P,M)-1, M-1] is free; S2 then puts
    human 2 on that authored slot, convoy behind it. A 2-human session cannot produce that state (human 1 takes the
    first free slot >= min(P,M)-1, never M while one below is free; authored NPCs own slots < M)."""
    CASES = ((11, 11), (7, 7), (9, 9), (2, 2), (1, 4), (3, 3), (4, 4), (1, 1), (8, 8), (1, 5), (2, 3))

    @classmethod
    def setUpClass(cls):
        import uuid
        xs = images()[3]
        cls.on, cls.off = SpawnBox(xs, None), SpawnBox(xs, '5')
        cls.guids = x.convoy_guids()
        cls.guid35 = [g for g in cls.guids if str(g).startswith('6be7deda')][0]
        cls.other = uuid.UUID('6f244028-7f50-4db1-b7c1-4ce150b0b77d')                   # 1.51, not in the S2 list

    def both(self, fn):
        return fn(self.on), fn(self.off)

    def test_all_39_races_two_humans_identical(self):
        import players34_grid_slots as g
        races = [(P, M) for _r, P, M, _riv in g.races()] if g.CATALOG.exists() else list(self.CASES)
        pairs = sorted(set(races) | set(self.CASES))
        for guid in self.guids:
            for P, M in ((2, 2), (11, 11)):
                with self.subTest(guid=str(guid)[:8], P=P, M=M):
                    for box in (self.on, self.off): box.race(guid, P, M)
                    a, b = self.both(lambda box: box.humans(2))
                    self.assertEqual(a, b)
                    self.assertEqual([s for s, _ in a], [s for s, _ in g.place(P, M, 2, 's2')])
        for P, M in pairs:
            for name, start in (('empty', 0), ('roster', sum(1 << i for i in range(min(M, 12)) if i != P - 1))):
                with self.subTest(P=P, M=M, grid=name):
                    for box in (self.on, self.off): box.race(self.guid35, P, M)
                    a, b = self.both(lambda box: box.humans(2, start))
                    self.assertEqual(a, b)
                    if name == 'empty':
                        anchor = (10.0 * (min(P, M) - 1), 0.0, 100.0 + min(P, M) - 1)
                        self.assertEqual(a[0], (min(P, M) - 1, anchor))                       # human 1 on the solo slot
                        if M < 12: self.assertEqual(a[1], (M, (anchor[0], 0.0, anchor[2] - 8.0)))   # human 2: S2 slot M, 8 m back

    def test_every_occupancy_with_slot_m_free(self):
        same = diverged = 0
        for P, M in ((11, 11), (2, 2), (1, 4), (7, 7), (1, 1)):
            base = min(P, M) - 1
            for box in (self.on, self.off): box.race(self.guid35, P, M)
            for bitmap in range(1 << 12):
                if not bitmap >> base & 1: continue                               # human 1 already on its slot
                with self.subTest(P=P, M=M, bitmap=bin(bitmap)):
                    a, b = self.both(lambda box: box.select(1, bitmap))
                    m_taken = M < 12 and bitmap >> M & 1
                    if not m_taken:
                        self.assertEqual(a, b); same += 1
                    elif any(not bitmap >> i & 1 for i in range(base, M)):           # the characterised divergence
                        self.assertLess(b, M); self.assertGreater(a, M) if any(not bitmap >> i & 1 for i in range(M + 1, 12)) else None
                        diverged += 1
                    else:
                        self.assertEqual(a, b); same += 1
        self.assertGreater(same, 4000); self.assertGreater(diverged, 0)

    def test_humans_3_and_4_behind_the_roster(self):
        import players34_grid_slots as g
        for P, M in self.CASES:
            with self.subTest(P=P, M=M):
                for box in (self.on, self.off): box.race(self.guid35, P, M)
                a, b = self.both(lambda box: box.humans(4))
                self.assertEqual([s for s, _ in a], [s for s, _ in g.place(P, M, 4, 'convoy')])
                self.assertEqual([s for s, _ in b], [s for s, _ in g.place(P, M, 4, 's2')])
                self.assertEqual(a[:2], b[:2])                                            # humans 1/2 unchanged
                if M <= 9:
                    anchor = (10.0 * (min(P, M) - 1), 0.0, 100.0 + min(P, M) - 1)
                    self.assertEqual([p for _, p in a[2:]], [(anchor[0], 0.0, anchor[2] - 16.0), (anchor[0], 0.0, anchor[2] - 24.0)])

    def test_not_listed_race_native_on_both(self):
        for box in (self.on, self.off): box.race(self.other, 2, 2)
        a, b = self.both(lambda box: box.humans(2))
        self.assertEqual(a, b); self.assertEqual([s for s, _ in a], [0, 1])               # native LAN pref 0
        self.assertEqual((self.on.getenv, self.off.getenv), (1, 1))                       # flag read once per process


class QteShmHead(unittest.TestCase):
    """29.11. (QTE-SHM-VERDRAHTUNG-2026-11-29.md): code 8 = HEAD link at the HUD mask CALL 8D2FF5 in front of the shipped
    .qtehud, applied after 6 with the module's exact bytes. On Unicorn (real wrapper + own switch routine): without 8 the
    wrapper reaches the mirror stub (.qteshm+40), with 8 (also in the preset QEHO68) exactly the shipped stub; registers,
    EFLAGS and the stack unchanged, THERUN_FIX_OFF read once. Frames through mirror, page and .qtehud: test_qte_shm_adapter."""
    @classmethod
    def setUpClass(cls):
        cls.c, cls.s, cls.xc, cls.xs, cls.rc, cls.rs = images()
        cls.pc = PE32(cls.xc)

    def test_stub_site_and_report(self):
        import qte_shm_adapter as qs
        pe, rd = self.pc, self.pc.read
        code, data = section(pe, '.qteshm')[0], section(pe, '.qteshmd')[0]
        (old, osec), (static, ssec) = section(pe, '.qtehud'), section(pe, '.qtehudr')
        self.assertEqual([s['name'] for s in pe.sections][-9:-4], ['.gunlk', '.gunlkd', '.gunlkm', '.qteshm', '.qteshmd'])   # 8 after 6 (+ menu link); 03.12.: then .jkrbc/.jkrbd; 05.12.: .p0512c/.p0512d
        blob = qs.make_code(code, data, old, static); self.assertEqual(rd(code, len(blob)), blob)
        self.assertEqual(rd(data, qs.DATA_SIZE), qs.data_init())
        self.assertEqual(rd(qs.SITE, 5), x.rel('e8', qs.SITE, code + qs.ENTRY_SWITCH))
        before = PE32(self.c)                                                            # 0.7.14: the same shipped stub
        self.assertEqual(before.read(qs.SITE, 5), x.rel('e8', qs.SITE, old))
        for va, sec in ((old, osec), (static, ssec)): self.assertEqual(rd(va, sec['size']), before.read(va, sec['size']))
        self.assertEqual(qs.check(self.xc), 'patched'); self.assertEqual(qs.check(self.c), 'native')
        r = self.rc['qte_shm']
        self.assertEqual((r['previous'], r['static'], r['own_codes'], r['wired'], r['env']), (hex(old), hex(static), {'8': 1}, True, 'THERUN_COOP_SHM'))
        self.assertEqual(self.rc['modes']['8'], 'QTE mirror over the named page THERUN_COOP_SHM (own code 8 off -> static block, qte_mirror_net.ps1 as before)')
        # the own routine knows exactly 8 (bit 1 in .qteshmd); no other routine of the build knows 8
        self.assertEqual(rd(code + qs.INIT_OFFSET, len(fs.init_code(0, 0, bits=qs.BITS, ready_last=True))),
                         fs.init_code(code + qs.INIT_OFFSET, data, bits=qs.BITS, ready_last=True))
        self.assertNotIn(qs.SITE, {h[2] for h in x.CLIENT_HOOKS})

    def test_wrapper_8_on_mirror_8_off_shipped_stub(self):
        import qte_shm_adapter as qs
        pe = self.pc
        code, old = section(pe, '.qteshm')[0], section(pe, '.qtehud')[0]
        for env, off in ((None, False), ('', False), ('QEHO6', False), ('6', False), ('79', False), ('QEHO68', True), ('8', True),
                         ('qeho68', True), ('a8', True), ('8' * 32, False)):          # 32 characters: ignored, 8 stays on
            with self.subTest(env=env):
                m = Machine(self.xc, '.qteshm', '.qteshmd', env, [old, code + qs.ENTRY_MIRROR])
                stopped, before, after, desp, stack = m.run(code + qs.ENTRY_SWITCH)
                self.assertEqual(stopped, old if off else code + qs.ENTRY_MIRROR)
                self.assertEqual((before, desp, stack), (after, 0, struct.pack('<II', 0x13572468, 0x2468ACE0)))
                rd = lambda o: struct.unpack('<I', m.u.mem_read(m.data + o, 4))[0]
                self.assertEqual((rd(qs.SW_ON), rd(qs.SW_OFF), rd(fs.FLAGS)), ((0, 1, 1) if off else (1, 0, 0)))
                self.assertEqual((m.getenv, rd(fs.READY)), (1, 1))
                stopped, *_ = m.run(code + qs.ENTRY_SWITCH)                                # second frame: no second read
                self.assertEqual((m.getenv, rd(qs.SW_ON) + rd(qs.SW_OFF)), (1, 2))


class JackRebindLink(unittest.TestCase):
    """03.12. (JACK-REBIND-VERDRAHTUNG-2026-12-03.md): jack_mesh_rebind_adapter = HEAD link at 8D5DF9 under Y (no code of its
    own), the LAST client link, after the header move, with the module's exact bytes, shipped in JACK_REBIND_MODE 0. On
    Unicorn (real wrapper + the real .expsw routine): Y on -> the stub (.jkrbc+40), Y off -> exactly 1187FF0; registers,
    EFLAGS and the stack unchanged, THERUN_FIX_OFF read once. Behaviour of the stub (mode 0 = unlinked, Y off = native,
    mode 1/3 = one dword): test_jack_mesh_rebind_adapter.Wired."""
    @classmethod
    def setUpClass(cls):
        cls.c, cls.s, cls.xc, cls.xs, cls.rc, cls.rs = images()
        cls.pc = PE32(cls.xc)

    def test_stub_site_and_report(self):
        import jack_mesh_rebind_adapter as jr, pe_header_room as hroom
        pe, rd = self.pc, self.pc.read
        code, data = section(pe, '.jkrbc')[0], section(pe, '.jkrbd')[0]
        expsw, expswd = section(pe, '.expsw')[0], section(pe, '.expswd')[0]
        self.assertEqual([s['name'] for s in pe.sections][-4:-2], ['.jkrbc', '.jkrbd'])   # 05.12.: then .p0512c/.p0512d
        self.assertEqual(self.rc['sections'][-4:-2], ['.jkrbc', '.jkrbd'])
        y_show = expsw + x.ENTRY * 21                                                    # Y wrapper at 8D5E1D
        self.assertEqual((x.CLIENT_HOOKS[21], self.rc['wrappers'][21]['wrapper']), (('Y', 'call', jr.SHOW_SITE), hex(y_show)))
        blob = jr.make_wired(code, data, y_show, expsw + x.INIT_OFFSET, expswd + fs.FLAGS, fs.EXPERIMENT_CLIENT_BITS['Y'])
        self.assertEqual(rd(code, len(blob)), blob)
        self.assertEqual(rd(data, jr.DATA_SIZE), jr.data_init(x.JACK_REBIND_MODE))
        self.assertEqual((x.JACK_REBIND_MODE, jr.decode(rd(data, jr.DATA_SIZE))['mode']), (jr.OBSERVE, 0))   # shipped: count only
        self.assertEqual(rd(jr.SITE, 5), x.rel('e8', jr.SITE, code + jr.ENTRY_SWITCH))
        self.assertEqual(PE32(self.c).read(jr.SITE, 5), jr.SITE_CALL)                    # 0.7.14: the native base call
        self.assertEqual((jr.check(self.xc), jr.check(self.c)), ('wired', 'native'))
        with self.assertRaises(ValueError): jr.expsw_switch(self.c)                       # plain 0.7.14: no .expsw
        self.assertNotIn(jr.SITE, {h[2] for h in x.CLIENT_HOOKS})
        r = self.rc['jack_rebind']
        self.assertEqual((r['code'], r['data'], r['wrapper'], r['stub'], r['previous'], r['show_target']),
                         (hex(code), hex(data), hex(code), hex(code + jr.ENTRY_STUB), hex(jr.BASE_EVENT), hex(y_show)))
        self.assertEqual((r['init'], r['flags'], r['bit'], r['letter'], r['mode'], r['wired'], r['slots_left']),
                         (self.rc['routine'], self.rc['flags'], hex(fs.EXPERIMENT_CLIENT_BITS['Y']), 'Y', x.JACK_REBIND_MODE, True, 3))
        self.assertEqual(self.rc['modes']['Y+'], 'Jack mesh rebind 8D5DF9 under Y, mode 0 (0 = count only)')
        # after the header move nothing moves again: e_lfanew 0x80, make_header_room is a no-op; 3 header slots were left
        # after the rebind link (slots_left above), 05.12.: the shared pair takes 2 of them, 1 stays free
        self.assertEqual((hroom.layout(self.xc)['lfanew'], hroom.room(self.xc)['slots']), (0x80, 1))
        again, info = hroom.make_header_room(self.xc)
        self.assertEqual((again, info['moved']), (self.xc, False))

    def test_wrapper_y_on_stub_y_off_native_call(self):
        import jack_mesh_rebind_adapter as jr
        code = section(self.pc, '.jkrbc')[0]
        for env, off in ((None, False), ('', False), ('QEHO680F', False), ('QEHO6', False), ('J', False), ('7', False),
                         ('Y', True), ('y', True), ('QEHOY', True), ('QEHO680FY', True), ('Y' * 32, False)):   # 32: ignored
            with self.subTest(env=env):
                # 1187FF0 sits 16 bytes before its page end: the next page is mapped too (Unicorn decodes past the stop)
                m = Machine(self.xc, '.jkrbc', '.jkrbd', env, [jr.BASE_EVENT, code + jr.ENTRY_STUB, jr.BASE_EVENT + 0x10],
                            extra=('.expsw', '.expswd'))
                stopped, before, after, desp, stack = m.run(code + jr.ENTRY_SWITCH)
                self.assertEqual(stopped, jr.BASE_EVENT if off else code + jr.ENTRY_STUB)
                self.assertEqual((before, desp, stack), (after, 0, struct.pack('<II', 0x13572468, 0x2468ACE0)))
                rd = lambda va: struct.unpack('<I', m.u.mem_read(va, 4))[0]
                expswd = section(m.pe, '.expswd')[0]
                self.assertEqual((rd(m.data + jr.SW_ON), rd(m.data + jr.SW_OFF)), (0, 1) if off else (1, 0))
                self.assertEqual(bool(rd(expswd + fs.FLAGS) & fs.EXPERIMENT_CLIENT_BITS['Y']), off)
                self.assertEqual((m.getenv, rd(expswd + fs.READY)), (1, 1))
                m.run(code + jr.ENTRY_SWITCH)                                            # second event: no second read
                self.assertEqual((m.getenv, rd(m.data + jr.SW_ON) + rd(m.data + jr.SW_OFF)), (1, 2))


class ClientPair0512(unittest.TestCase):
    """05.12. (client_pair_0512, JACK-SICHTBAR / QUIT-SELECT / S1-NEU-2026-12-05.md): ONE shared pair .p0512c/.p0512d, the
    LAST client link after the Jack rebind. On Unicorn (real wrappers + the real .expsw routine): Y on -> Jack show stub
    (.p0512c+60), Y off -> the relocated native instructions (+40); A on -> scene swap stub (+840), A off -> EE1FD0;
    registers, EFLAGS and the stack unchanged, THERUN_FIX_OFF read once. Quit/Select has no letter (MODE words).
    Behaviour on the built bytes: test_client_pair_0512; the stubs themselves: the three module tests."""
    @classmethod
    def setUpClass(cls):
        cls.c, cls.s, cls.xc, cls.xs, cls.rc, cls.rs = images()
        cls.pc = PE32(cls.xc)

    def test_report_and_layout(self):
        import client_pair_0512 as p5
        code, data = section(self.pc, '.p0512c')[0], section(self.pc, '.p0512d')[0]
        self.assertEqual(self.rc['sections'][-2:], ['.p0512c', '.p0512d'])
        r = self.rc['client_pair_0512']
        self.assertEqual((r['code'], r['data'], r['init'], r['flags'], r['slots_left'], r['wired']),
                         (hex(code), hex(data), self.rc['routine'], self.rc['flags'], 1, True))
        self.assertEqual((r['jack']['mode'], r['quit_select']['quit_mode'], r['quit_select']['select_mode'], r['scene_swap']['mode']),
                         (x.JACK_SHOW_MODE,) + tuple(x.QUIT_SELECT_MODES) + (x.SCENE_SWAP_MODE,))
        self.assertEqual((r['jack']['bit'], r['scene_swap']['bit']), (hex(fs.EXPERIMENT_CLIENT_BITS['Y']), hex(fs.EXPERIMENT_CLIENT_BITS['A'])))
        self.assertEqual(self.pc.read(code, len(p5.make_code(code, data, *p5.expsw(self.xc)))), p5.make_code(code, data, *p5.expsw(self.xc)))
        self.assertEqual(self.pc.read(data, p5.DATA_SIZE), p5.data_init(x.JACK_SHOW_MODE, *x.QUIT_SELECT_MODES, x.SCENE_SWAP_MODE,
                                                                    x.PARENTING_GUARD_MODE, x.PARENTING_LOOP_MODE,
                                                                    x.CHECKPOINT_MUSIC_MODE))
        self.assertEqual((p5.check(self.xc), p5.check(self.c)), ('wired', 'native'))     # 0.7.14: the seven places are native
        self.assertEqual(set(self.rc['modes']) >= {'Y++', 'A+', 'QS', 'PG', 'PL', 'CM'}, True)
        # 05.12. night / 06.12.: the MODE words without a letter (guard, loop, music) are reported like Quit/Select
        self.assertEqual((r['parenting_guard']['mode'], r['parenting_guard']['loop_mode'], r['checkpoint_music']['mode']),
                         (x.PARENTING_GUARD_MODE, x.PARENTING_LOOP_MODE, x.CHECKPOINT_MUSIC_MODE))
        self.assertEqual((r['quit_select']['letter'], r['parenting_guard']['letter'], r['checkpoint_music']['letter']), (None, None, None))
        import checkpoint_music_stage_adapter as cm
        self.assertEqual((x.CHECKPOINT_MUSIC_MODE, r['checkpoint_music']['site'], r['checkpoint_music']['stub'],
                          r['checkpoint_music']['stats']),
                         (cm.ON, hex(cm.SITE), hex(code + p5.CPMUS_CODE), hex(data + p5.CPMUS_DATA)))
        self.assertEqual(self.rc['modes']['CM'], 'checkpoint race music 5D7127, mode 1 (no letter, 1 = a stage only moves up '
                                                 'in a LAN client, 2 = observe, 0 = native)')
        self.assertEqual(self.pc.read(cm.SITE, cm.SITE_SIZE), cm.site_patch(code + p5.CPMUS_CODE))

    def test_wrappers_follow_y_and_a(self):
        import client_pair_0512 as p5, jack_scene_show_adapter as jk, scene_swap_151_candidate as sw
        code = section(self.pc, '.p0512c')[0]
        for letter, start, on, off, counter in (('Y', code, code + jk.ENTRY_STUB, code + jk.ENTRY_NATIVE, p5.JACK_DATA + jk.SW_ON),
                                                ('A', code + p5.SWAP_CODE, code + p5.SWAP_CODE + sw.ENTRY_STUB, sw.NATIVE,
                                                 p5.SWAP_DATA + sw.SW_ON)):
            other = 'A' if letter == 'Y' else 'Y'
            for env, is_off in ((None, False), ('', False), ('QEHO680F', False), (other, False), ('QEHO680F' + other, False),
                                (letter, True), (letter.lower(), True), ('QEHO680F' + letter, True), (letter * 32, False)):
                with self.subTest(letter=letter, env=env):
                    m = Machine(self.xc, '.p0512c', '.p0512d', env, [on, off, sw.NATIVE + 0x30], extra=('.expsw', '.expswd'))
                    stopped, before, after, desp, stack = m.run(start)
                    self.assertEqual(stopped, off if is_off else on)
                    self.assertEqual((before, desp, stack), (after, 0, struct.pack('<II', 0x13572468, 0x2468ACE0)))
                    rd = lambda va: struct.unpack('<I', m.u.mem_read(va, 4))[0]
                    self.assertEqual((rd(m.data + counter), rd(m.data + counter + 4)), (0, 1) if is_off else (1, 0))
                    self.assertEqual(m.getenv, 1)
                    m.run(start)                                                         # second pass: no second read
                    self.assertEqual((m.getenv, rd(m.data + counter) + rd(m.data + counter + 4)), (1, 2))


class DigitCodes(unittest.TestCase):
    """26.11. schema extension: the switch routine with digit codes (none is assigned yet) on Unicorn. Digits are
    compared on the RAW byte, letters after 'and al,0DF'; without digits the routine keeps its old bytes."""
    CODE, DATA = 0x60000000, 0x60010000
    BITS = {'A': 1, '3': 2, 'Z': 0x100, '0': 0x200, 'C': 0x20, '9': 0x8000}

    def run_env(self, env, bits=None):
        bits = bits or self.BITS
        u = Uc(UC_ARCH_X86, UC_MODE_32)
        code = fs.init_code(self.CODE, self.DATA, x.GETENV_IAT, bits, ready_last=True)
        for page in (self.CODE, self.DATA, x.GETENV_IAT & ~0xFFF, GETENV, RET): u.mem_map(page, 0x1000)
        u.mem_map(STACK, 0x10000)
        u.mem_write(self.CODE, code); u.mem_write(x.GETENV_IAT, struct.pack('<I', GETENV)); u.mem_write(GETENV, b'\xc3')
        u.mem_write(self.DATA + fs.NAME, fs.ENV_NAME)
        def hook(emu, pc, size, d):
            if pc != GETENV: return
            sp = emu.reg_read(UC_X86_REG_ESP); back, name, buf, n = struct.unpack('<4I', emu.mem_read(sp, 16))
            if env is None: emu.reg_write(UC_X86_REG_EAX, 0)
            else: emu.mem_write(buf, env + b'\0'); emu.reg_write(UC_X86_REG_EAX, len(env))
            emu.reg_write(UC_X86_REG_ESP, sp + 16); emu.reg_write(UC_X86_REG_EIP, back)
        u.hook_add(UC_HOOK_CODE, hook)
        esp = STACK + 0x8000; u.mem_write(esp, struct.pack('<I', RET)); u.reg_write(UC_X86_REG_ESP, esp)
        u.emu_start(self.CODE, RET, count=20000)
        flags, ready = struct.unpack('<II', u.mem_read(self.DATA + fs.FLAGS, 8))
        return flags, ready

    def test_digits_and_letters(self):
        b = self.BITS
        for env, want in ((None, 0), (b'', 0), (b'3', b['3']), (b'a3', b['A'] | b['3']), (b'0Z9', b['0'] | b['Z'] | b['9']),
                          (b'z0c', b['Z'] | b['0'] | b['C']), (b'12', 0), (b'C3C3', b['C'] | b['3']),
                          (bytes([0x13, 0x10, 0x19]), 0),          # control bytes 13/10/19 would equal '3'/'0'/'9' & DF
                          (b'S' + bytes([0xB3]), 0),              # B3 & DF = 93, not a code either
                          (b'3' * 31, b['3']), (b'3' * 32, 0)):   # 32 characters: ignored like every value >= 32
            with self.subTest(env=env):
                self.assertEqual(self.run_env(env), (want, 1))

    def test_routine_without_digits_keeps_its_bytes(self):
        letters = {k: v for k, v in self.BITS.items() if not k.isdigit()}
        code = fs.init_code(self.CODE, self.DATA, x.GETENV_IAT, letters, ready_last=True)
        self.assertIn(bytes.fromhex('8a0624df3c41'), code)                       # mov al,[esi]; and al,DF; cmp al,'A'
        digits = fs.init_code(self.CODE, self.DATA, x.GETENV_IAT, self.BITS, ready_last=True)
        self.assertIn(bytes.fromhex('8a063c33'), digits)                         # raw byte first: cmp al,'3'
        self.assertEqual(self.run_env(b'az', letters), (letters['A'] | letters['Z'], 1))
        with self.assertRaises(ValueError): fs.init_code(0, 0, bits={'a': 1})
        with self.assertRaises(ValueError): fs.init_code(0, 0, bits={'-': 1})


if __name__ == '__main__':
    unittest.main()
