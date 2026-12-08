"""client_pair_0512 (Claude 05.12.2026): the three client fixes of 05.12. in ONE shared section pair of the experiment
client (JACK-SICHTBAR / QUIT-SELECT / S1-NEU-2026-12-05.md). Offline, nothing is written.

L  Layout and wiring on the BUILT experiment client (experiment_switches.client): the pair is the last pair, one section
   header stays free, e_lfanew stays 0x80 (DOS stub kept); the seven places point into the pair; the Y and A wrappers
   inside the pair use the .expsw routine, flags word and bit of every other Y / A wrapper; build modes as configured;
   06.12.: the music part fits the gap +4D3..+800, its data lies behind the guard.
P  On the frozen predecessor 5ae8b683 (0.7.16-TEST): patch_experiment changes only the seven places (plus header and the
   appended pair); every MODE is one dword; refuses a second pass and the stand-alone variants on the same places.
B  Behaviour on the built bytes (Unicorn, the module tests' harnesses):
     Jack (Y): scene timeline of test_jack_scene_show_adapter = the fix column, Y off = the native column.
     Quit/Select (MODE words): the real-client flows of test_quit_select_lan_adapter run on the built client.
     Scene swap (A): host and guest see the host car as #7 and the Camaro as #2; A off = native; MODE 2 observes.
     Parenting guard (05.12. night, MODE word): the real camera loop 814A34 of the built client skips the camera
     without pose that crashed the guest (native: fault at 58115B), MODE 0 faults as native.
     Loop skip (05.12. night, LOOP_MODE word): 8149AB of the built client jumps to 814C6C in a connected LAN client,
     runs the loop in single player and with LOOP_MODE 0.
     Checkpoint music (06.12., MODE word, CHECKPOINT-MUSIK-2026-12-06.md): the real SoundEntity::event 5D7100 of the
     built client forwards each stage of a 2.1 run once with 2 and 4 players (= checkpoint_music_stage_adapter.model),
     a dropped repeat returns through the native epilogue; single player, MODE 0 native; MODE 2 observes.
     Scene AI relay (08.12., under A, SZENEN-KI-FUER-ALLE-2026-12-08.md): the built client's VI slots 247E9C4/247E9D4
     run the A wrappers with the real .expsw routine; A on: the 3.1 guest gets the AI at NIS on and loses it at NIS off /
     at the destructor, the host (F1 hero) not; A off (THERUN_FIX_OFF=A): straight to 8D3EB0 / 8CA8C0, relay untouched.
Run: PYTHONPATH="outputs/test-libs;." python -m unittest test_client_pair_0512
"""
import struct
import unittest

import client_pair_0512 as p5
import jack_scene_show_adapter as jk
import quit_select_lan_adapter as qs
import scene_swap_151_candidate as sw
import parenting_child_guard as pg
import checkpoint_music_stage_adapter as cm
import scene_ai_relay_adapter as sr
from pe_image_readonly import PE32

PREDECESSOR = '5ae8b683'
BUILT_CLIENT = 'eb6bbf64'   # experiment client of the last package build (= patches/client.json); updated with each build
_CACHE = {}


def built():
    """(experiment client bytes, report) as experiment_switches.client builds it from the 0.7.14 package client."""
    if 'built' not in _CACHE:
        import build_handback_package as pkg, build_cutscene_night_candidate as cand, experiment_switches as x
        raw, report = x.client(pkg.client_image(cand.build_client(cand.base('client'))[0])[0])
        _CACHE['built'] = pkg.fixes_151_on_switch_images(raw, None)[0], report   # 06.12. evening: as final_images
    return _CACHE['built']


def frozen():
    if 'frozen' not in _CACHE:
        import frozen_builds
        _CACHE['frozen'] = frozen_builds.image(PREDECESSOR)              # SkipTest without backup/package
    return _CACHE['frozen']


def names(raw):
    pe = PE32(raw)
    return {s['name']: pe.base + s['rva'] for s in pe.sections}


def diff_offsets(a, b):
    """File offsets where two images of the same length differ (4 KiB blocks first)."""
    assert len(a) == len(b)
    out = []
    for block in range(0, len(a), 0x1000):
        if a[block:block + 0x1000] != b[block:block + 0x1000]:
            out += [i for i in range(block, min(block + 0x1000, len(a))) if a[i] != b[i]]
    return out


def pair_of(raw):
    n = names(raw)
    return n[p5.CODE_SECTION.decode()], n[p5.DATA_SECTION.decode()]


class Layout(unittest.TestCase):
    def test_pair_is_last_one_header_slot_left_dos_stub_kept(self):
        import pe_header_room as hroom, experiment_switches as x
        raw, report = built()
        self.assertEqual(report['sections'][-4:], ['.jkrbc', '.jkrbd', '.p0512c', '.p0512d'])
        self.assertEqual((hroom.room(raw)['slots'], report['client_pair_0512']['slots_left']), (1, 1))
        self.assertEqual(hroom.layout(raw)['lfanew'], 0x80)
        self.assertEqual(raw[0x4E:0x4E + 19], b'This program cannot')                    # DOS stub text still there
        self.assertEqual(x.CLIENT_PAIR_0512_SECTIONS, p5.SECTIONS)
        flags = {s['name']: s['flags'] for s in PE32(raw).sections}               # RX code, RW data, no RWX
        self.assertEqual((flags['.p0512c'] & 0xE0000000, flags['.p0512d'] & 0xE0000000), (0x60000000, 0xC0000000))
        self.assertEqual(p5.check(raw), 'wired')

    def test_seven_places_point_into_the_pair(self):
        raw, report = built()
        code, data = pair_of(raw)
        pe = PE32(raw)
        info = report['client_pair_0512']
        self.assertEqual((info['code'], info['data']), (hex(code), hex(data)))
        self.assertEqual(pe.read(jk.SITE, jk.SITE_SIZE), b'\xe9' + struct.pack('<i', code - jk.SITE - 5) + b'\x90' * 4)
        self.assertEqual(pe.read(qs.SITE_A, 5), b'\xe9' + struct.pack('<i', code + p5.QSEL_CODE - qs.SITE_A - 5))
        off_b = qs.make_code(0, 0)[1]
        self.assertEqual(pe.read(qs.SITE_B, 9), b'\xe9' + struct.pack('<i', code + p5.QSEL_CODE + off_b - qs.SITE_B - 5) + b'\x90' * 4)
        self.assertEqual(struct.unpack('<I', pe.read(sw.SLOT, 4))[0], code + p5.SWAP_CODE)
        self.assertEqual((info['quit_select']['stub_b'], info['scene_swap']['stub']),
                         (hex(code + p5.QSEL_CODE + off_b), hex(code + p5.SWAP_CODE + sw.ENTRY_STUB)))
        self.assertEqual(pe.read(pg.SITE, pg.SITE_SIZE), b'\xe9' + struct.pack('<i', code + p5.GUARD_CODE - pg.SITE - 5) + b'\x90' * 6)
        self.assertEqual((info['parenting_guard']['stub'], info['parenting_guard']['stats']),
                         (hex(code + p5.GUARD_CODE), hex(data + p5.GUARD_DATA)))
        self.assertEqual(pe.read(pg.LOOP_SITE, pg.LOOP_SITE_SIZE),
                         b'\xe9' + struct.pack('<i', code + p5.GUARD_CODE + pg.LOOP_ENTRY - pg.LOOP_SITE - 5) + b'\x90')
        self.assertEqual(info['parenting_guard']['loop_stub'], hex(code + p5.GUARD_CODE + pg.LOOP_ENTRY))
        # 06.12.: the checkpoint music filter at +500 / data +380
        self.assertEqual(pe.read(cm.SITE, cm.SITE_SIZE), b'\xe9' + struct.pack('<i', code + p5.CPMUS_CODE - cm.SITE - 5) + b'\x90')
        self.assertEqual(pe.read(code + p5.CPMUS_CODE, cm.SITE_SIZE), cm.ORIGINAL)       # the two relocated instructions
        self.assertEqual((info['checkpoint_music']['stub'], info['checkpoint_music']['stats'], info['checkpoint_music']['site'],
                          info['checkpoint_music']['letter']),
                         (hex(code + p5.CPMUS_CODE), hex(data + p5.CPMUS_DATA), hex(cm.SITE), None))
        self.assertEqual(len(p5.site_patches(code)), 7)

    def test_music_part_fits_the_gaps(self):
        """06.12.: the music code sits in the gap after Quit/Select and before the swap, its data behind the guard; every
        other part keeps its offset. 08.12.: the relay follows the guard at +1000 (the code section grows to 0x2000), its
        data follows the music at +400."""
        args = (0x3000000, 0x3010000, 0x2F00800, 0x2F101C0, 0x40, 0x1)
        spans = sorted((off, off + len(blob)) for off, blob in p5.parts(*args))
        self.assertEqual([s[0] for s in spans], [p5.JACK_CODE, p5.QSEL_CODE, p5.CPMUS_CODE, p5.SWAP_CODE, p5.GUARD_CODE,
                                                 p5.RELAY_CODE])
        self.assertTrue(all(a[1] <= b[0] for a, b in zip(spans, spans[1:])), [tuple(map(hex, s)) for s in spans])
        qsel_end = dict(spans)[p5.QSEL_CODE]
        self.assertEqual((qsel_end <= p5.CPMUS_CODE, p5.CPMUS_CODE + len(cm.make_code(0, 0)) <= p5.SWAP_CODE), (True, True))
        self.assertLessEqual(dict(spans)[p5.GUARD_CODE], p5.RELAY_CODE)                  # the guard still ends before +1000
        self.assertEqual(len(p5.make_code(*args)), dict(spans)[p5.RELAY_CODE])           # 08.12.: ends with the relay
        self.assertEqual(p5.make_code(*args)[p5.CPMUS_CODE:p5.CPMUS_CODE + len(cm.make_code(0, 0))],
                         cm.make_code(args[0] + p5.CPMUS_CODE, args[1] + p5.CPMUS_DATA))
        self.assertEqual(p5.CPMUS_DATA >= p5.GUARD_DATA + pg.STATS_SIZE, True)
        self.assertEqual((p5.CPMUS_DATA + cm.STATS_SIZE <= p5.RELAY_DATA, p5.DATA_SIZE), (True, p5.ORPHAN_DATA + 0x10))
        self.assertEqual((p5.ORPHAN_DATA >= p5.RELAY_DATA + sr.data_size(), p5.ORPHAN_DATA % 16), (True, 0))   # 08.12. night
        self.assertEqual(p5.data_init()[p5.CPMUS_DATA:p5.CPMUS_DATA + cm.STATS_SIZE], cm.stats_init(cm.ON))
        self.assertEqual(p5.data_init()[p5.CPMUS_DATA + cm.STATS_SIZE:p5.RELAY_DATA], bytes(p5.RELAY_DATA - p5.CPMUS_DATA - cm.STATS_SIZE))
        self.assertEqual(p5.data_init(cpmus_mode=cm.OBSERVE)[p5.CPMUS_DATA:p5.CPMUS_DATA + 4], b'\x02\0\0\0')
        self.assertEqual(p5.NATIVE_BYTES[cm.SITE], cm.ORIGINAL)

    def test_y_and_a_wrappers_use_the_letter_switch(self):
        import review26b_images as rv, experiment_switches as x, fix_switches as fs
        raw, report = built()
        code, data = pair_of(raw)
        pe = PE32(raw)
        relay = code + p5.RELAY_CODE
        for letter, at, on, off, counter in (('Y', code + p5.JACK_CODE, code + jk.ENTRY_STUB, code + jk.ENTRY_NATIVE, data + jk.SW_ON),
                                             ('A', code + p5.SWAP_CODE, code + p5.SWAP_CODE + sw.ENTRY_STUB, sw.NATIVE,
                                              data + p5.SWAP_DATA + sw.SW_ON),
                                             # 08.12.: the two A wrappers of the scene AI relay
                                             ('A', relay + sr.ENTRY_SWITCH, relay + sr.ENTRY_STUB, sr.NATIVE_EVENT,
                                              data + p5.RELAY_DATA + sr.SW_ON),
                                             ('A', relay + sr.ENTRY_DTOR_SWITCH, relay + sr.ENTRY_STUB + sr.DTOR_ENTRY, sr.NATIVE_DTOR,
                                              data + p5.RELAY_DATA + sr.DSW_ON)):
            with self.subTest(letter=letter, at=hex(at)):
                w = rv.wrapper_at(pe, at)
                bit = fs.EXPERIMENT_CLIENT_BITS[letter]; k = (bit.bit_length() - 1) // 8
                self.assertEqual((w['init'], w['flags'], w['bit'], w['on'], w['off'], w['counter_on'], w['counter_off']),
                                 (int(report['routine'], 16), int(report['flags'], 16) + k, bit >> 8 * k, on, off, counter, counter + 4))
                same = {(v['init'], v['flags'], v['bit']) for v in (rv.wrapper_at(pe, int(e['wrapper'], 16))
                                                                    for e in report['wrappers'] if e['letter'] == letter)}
                self.assertEqual(same, {(w['init'], w['flags'], w['bit'])})
        # none of the nine places (08.12.: with the relay slots) carries an .expsw wrapper or the Jack rebind link
        places = {va for va, _p in p5.all_patches(code)}
        self.assertFalse(places & {h[2] for h in x.CLIENT_HOOKS})

    def test_relay_slots_point_into_the_pair_and_no_tool_or_place_overlaps(self):
        """08.12.: the two relay slots hold the A wrappers of the pair; native in the 0.7.14 package client; listed once in
        patch_manifest under A; no other package place, digit site, chain and no leased live tool overlaps them (the same
        checks test_live_tool_sites.test_client_pair_0512_places makes for the seven places)."""
        import build_handback_package as pkg, build_cutscene_night_candidate as night, patch_manifest as pm
        import test_live_tool_sites as lts, experiment_switches as x
        raw, report = built()
        code, data = pair_of(raw)
        pe, pe0 = PE32(raw), PE32(pkg.client_image(night.build_client(night.base('client'))[0])[0])
        info = report['client_pair_0512']['scene_ai_relay']
        self.assertEqual(p5.relay_patches(code), [(sr.EVENT_SLOT, struct.pack('<I', code + p5.RELAY_CODE + sr.ENTRY_SWITCH)),
                                                  (sr.DTOR_SLOT, struct.pack('<I', code + p5.RELAY_CODE + sr.ENTRY_DTOR_SWITCH))])
        self.assertEqual((info['letter'], info['bit'], info['stats'], info['mode'], info['rows']),
                         ('A', report['client_pair_0512']['scene_swap']['bit'], hex(data + p5.RELAY_DATA), hex(x.SCENE_AI_RELAY_MODE),
                          len(sr.DEFAULT_ROWS)))
        self.assertFalse(set(p5.RELAY_NATIVE_BYTES) & set(p5.NATIVE_BYTES))
        for va, patch in p5.relay_patches(code):
            with self.subTest(slot=hex(va)):
                self.assertEqual(pe.read(va, 4), patch)
                self.assertEqual(pe0.read(va, 4), p5.RELAY_NATIVE_BYTES[va])                 # native in the 0.7.14 package
                self.assertEqual([(l, k) for s, k, _p, _m, _t, l in pm.EXPERIMENT_CLIENT if s == va], [('A', 4)])
                others = [(s, k) for s, k, *_ in pm.CLIENT + [r for r in pm.EXPERIMENT_CLIENT if r[0] != va] if isinstance(s, int)]
                others += [(s, k) for s, (_l, k) in lts.EXPERIMENT_CLIENT_DIGIT_SITES.items()] + [(s, 5) for s, _c in lts.CLIENT_CHAINS]
                self.assertFalse([s for s, k in others if s < va + 4 and va < s + k])          # no other package place
                self.assertFalse([e[0] for e in lts.entries() if e[1] < va + 4 and va < e[1] + e[2]])   # no leased tool
        self.assertFalse(set(p5.RELAY_NATIVE_BYTES) & ({h[2] for h in x.CLIENT_HOOKS} | set(lts.CLIENT_LETTER_HEAD_LINKS)
                                                       | set(lts.CLIENT_HEAD_LINKS) | set(lts.CLIENT_NATIVE_HEAD_LINKS)))

    def test_build_modes(self):
        import experiment_switches as x
        raw, report = built()
        code, data = pair_of(raw)
        pe = PE32(raw)
        self.assertEqual((x.JACK_SHOW_MODE, x.QUIT_SELECT_MODES, x.SCENE_SWAP_MODE, x.PARENTING_GUARD_MODE,
                          x.PARENTING_LOOP_MODE, x.CHECKPOINT_MUSIC_MODE), (jk.ON, (1, 1), sw.ON, pg.ON, pg.LOOP_HOST_ONLY, cm.ON))
        self.assertEqual((x.SCENE_AI_RELAY_MODE, sr.DEFAULT_MODE), (0x3B, 0x3B))       # 08.12.: INTRO|MID|GHOST|HOST_HERO|DTOR
        self.assertEqual(pe.read(data, p5.DATA_SIZE), p5.data_init(x.JACK_SHOW_MODE, *x.QUIT_SELECT_MODES, x.SCENE_SWAP_MODE,
                                                                   x.PARENTING_GUARD_MODE, x.PARENTING_LOOP_MODE,
                                                                   x.CHECKPOINT_MUSIC_MODE, x.SCENE_AI_RELAY_MODE))
        d = p5.decode(pe.read(data, p5.DATA_SIZE))
        self.assertEqual((d['jkshow']['mode'], d['qsel']['mode_quit'], d['qsel']['mode_select'], d['scswap']['mode'],
                          d['pcguard']['mode'], d['pcguard']['loop_mode'], d['cpmusic']['mode'], d['scairelay']['mode']),
                         (3, 1, 1, 1, 1, 2, 1, 0x3B))
        self.assertEqual(report['client_pair_0512']['checkpoint_music']['mode'], x.CHECKPOINT_MUSIC_MODE)
        self.assertIn('5D7127, mode 1', report['modes']['CM'])
        self.assertIn('247E9C4/247E9D4 under A, mode 0x3B', report['modes']['A++'])
        self.assertEqual(pe.read(data + p5.RELAY_DATA, sr.data_size()), sr.stats_init(x.SCENE_AI_RELAY_MODE))
        self.assertEqual(pe.read(code, len(p5.make_code(code, data, *p5.expsw(raw)))), p5.make_code(code, data, *p5.expsw(raw)))


class LiveStats(unittest.TestCase):
    """experiment_live_stats shows the pair rows jkshow / qsel / scswap / pcguard / cpmusic / scairelay on the built
    client (BUILT_CLIENT)."""
    def test_built_client_is_the_package_client(self):
        import hashlib
        raw, _report = built()
        self.assertEqual(hashlib.sha256(raw).hexdigest()[:8], BUILT_CLIENT)     # = patches/client.json of the package

    def test_rows_on_the_built_client(self):
        import experiment_live_stats as live
        raw, _report = built()
        pe = PE32(raw)
        at = live.sections(raw, live.CLIENT_SECTIONS)
        self.assertIn('.p0512d', at)
        row = live.client_row(pe.read, at)
        self.assertEqual({k: row['jkshow'][k] for k in ('mode', 'calls', 'shown', 'hidden', 'sw_on', 'sw_off', 'last_shown')},
                         dict(mode=jk.ON, calls=0, shown=0, hidden=0, sw_on=0, sw_off=0, last_shown='0x0'))
        self.assertEqual(row['qsel'], dict(mode_quit=1, mode_select=1, quit_redirected=0, quit_native=0, select_local=0,
                                           select_native=0))
        self.assertEqual({k: row['scswap'][k] for k in ('mode', 'swap7', 'swap2', 'no_partner', 'sw_on', 'sw_off', 'cache7')},
                         dict(mode=sw.ON, swap7=0, swap2=0, no_partner=0, sw_on=0, sw_off=0, cache7='0x0'))
        self.assertEqual(row['pcguard'], dict(mode=pg.ON, checked=0, skipped=0, pose_invalid=0, last_anim='0x0',
                                              last_comp='0x0', loop_mode=pg.LOOP_HOST_ONLY, loops_skipped=0,
                                              loops_native=0, last_entity='0x0', role=0, role_reads=0))
        self.assertEqual(row['cpmusic'], dict(mode=cm.ON, seen=0, passed=0, dropped=0, native=0, stage=0, resume=0,
                                              last_entity='0x0', last_passed='0x0', last_dropped='0x0', deaths=0, entities=0))
        sa = row['scairelay']                                                   # 08.12.: scene AI relay (A)
        self.assertEqual(sa['mode'], '0x3b')
        self.assertEqual({k: sa[k] for k in ('calls', 'on_seen', 'off_seen', 'ai_on', 'ai_off', 'dtor_rel', 'skip_hero',
                                             'sw_on', 'sw_off', 'dsw_on', 'dsw_off', 'role_reads')},
                         dict.fromkeys(('calls', 'on_seen', 'off_seen', 'ai_on', 'ai_off', 'dtor_rel', 'skip_hero',
                                        'sw_on', 'sw_off', 'dsw_on', 'dsw_off', 'role_reads'), 0))
        self.assertEqual({k: sa[k] for k in ('owner_e', 'owner_ent', 'owner_chal', 'ghost_v', 'cur_ent')},
                         dict.fromkeys(('owner_e', 'owner_ent', 'owner_chal', 'ghost_v', 'cur_ent'), '0x0'))
        self.assertEqual(live.pair0512_rows(pe.read, {}), {})                   # optional: older builds have no rows
        self.assertNotIn('.p0512d', live.sections(frozen(), live.CLIENT_SECTIONS))

    def test_pair_without_the_music_filter_shows_no_row(self):
        """06.12.: a pair built before the music filter (3998cb1e and older) reads zeros at +380: no 'cpmusic' row; counts
        and ids of a running filter come out as numbers / hex."""
        import experiment_live_stats as live
        old = bytearray(p5.data_init(cpmus_mode=cm.ON)); old[p5.CPMUS_DATA:] = bytes(cm.STATS_SIZE)
        rows = live.pair0512_rows(lambda va, n: bytes(old[va - 0x1000:va - 0x1000 + n]), {'.p0512d': 0x1000})
        self.assertNotIn('cpmusic', rows); self.assertIn('pcguard', rows)
        run = bytearray(p5.data_init())
        for off, value in ((cm.SEEN, 9), (cm.PASSED, 4), (cm.DROPPED, 5), (cm.STAGE, 4), (cm.LAST_DROPPED, cm.STAGE_4),
                           (cm.LAST_ENTITY, 0x1234560)):
            struct.pack_into('<I', run, p5.CPMUS_DATA + off, value)
        row = live.pair0512_rows(lambda va, n: bytes(run[va - 0x1000:va - 0x1000 + n]), {'.p0512d': 0x1000})['cpmusic']
        self.assertEqual((row['seen'], row['passed'], row['dropped'], row['stage'], row['last_dropped'], row['last_entity']),
                         (9, 4, 5, 4, '0x861cabd5', '0x1234560'))


class Predecessor(unittest.TestCase):
    def test_only_the_seven_places_change(self):
        raw = frozen()
        self.assertEqual(p5.check(raw), 'native')
        out, info = p5.patch_experiment(raw)
        pe = PE32(raw)
        allowed = set()
        for va, patch in p5.all_patches(int(info['code'], 16)):                  # seven places + two relay slots (08.12.)
            off = pe.offset(va, len(patch)); allowed |= set(range(off, off + len(patch)))
        import orphan_relay_guard_adapter as og                                 # 08.12. night: + orphan guard jump
        off = pe.offset(int(info['orphan_guard']['site'], 16), og.PATCH_LEN); allowed |= set(range(off, off + og.PATCH_LEN))
        diff = [i for i in diff_offsets(raw, out[:len(raw)]) if i >= 0x1000]
        self.assertTrue(diff)
        self.assertEqual([hex(i) for i in diff if i not in allowed], [])
        self.assertEqual(len(PE32(out).sections), len(pe.sections) + 2)
        self.assertEqual(p5.check(out), 'wired')
        self.assertEqual((info['wired'], info['gameplay_verified']), (True, False))

    def test_modes_are_one_dword_each(self):
        raw = frozen()
        base, info = p5.patch_experiment(raw)
        data_off = PE32(base).offset(int(info['data'], 16), p5.DATA_SIZE)
        for kw, offsets in ((dict(jack_mode=0), {p5.JACK_DATA}), (dict(quit_mode=0), {p5.QSEL_DATA + qs.MODE_QUIT}),
                            (dict(select_mode=0), {p5.QSEL_DATA + qs.MODE_SELECT}), (dict(swap_mode=sw.OBSERVE), {p5.SWAP_DATA}),
                            (dict(guard_mode=pg.OFF), {p5.GUARD_DATA + pg.MODE}),
                            (dict(loop_mode=pg.LOOP_NATIVE), {p5.GUARD_DATA + pg.LOOP_MODE}),
                            (dict(cpmus_mode=cm.OFF), {p5.CPMUS_DATA + cm.MODE}),          # 06.12.: music filter
                            (dict(cpmus_mode=cm.OBSERVE), {p5.CPMUS_DATA + cm.MODE}),
                            (dict(relay_mode=0), {p5.RELAY_DATA + sr.MODE}),               # 08.12.: scene AI relay
                            (dict(relay_mode=sr.DEFAULT_MODE | sr.OBSERVE), {p5.RELAY_DATA + sr.MODE})):
            with self.subTest(**kw):
                out = p5.patch_experiment(raw, **kw)[0]
                self.assertEqual({(i - data_off) & ~3 for i in diff_offsets(base, out)}, offsets)
        with self.assertRaises(ValueError): p5.data_init(jack_mode=4)
        with self.assertRaises(ValueError): p5.data_init(quit_mode=2)
        with self.assertRaises(ValueError): p5.data_init(guard_mode=2)
        with self.assertRaises(ValueError): p5.data_init(loop_mode=3)
        with self.assertRaises(ValueError): p5.data_init(cpmus_mode=3)
        with self.assertRaises(ValueError): p5.data_init(relay_mode=0x100)

    def test_refuses_second_pass_and_the_stand_alone_variants(self):
        raw = frozen()
        out = p5.patch_experiment(raw)[0]
        with self.assertRaises(ValueError): p5.patch_experiment(out)
        for other in (jk.patch_experiment(raw)[0], qs.patch_client(raw)[0], sw.patch_client(raw)[0], pg.patch_client(raw)[0],
                      cm.patch_client(raw)[0], sr.patch_client(raw)[0]):
            with self.assertRaises(ValueError): p5.patch_experiment(other)          # each holds one of the places
        import scene_hero_car_151_candidate as c1                                    # C1 holds the slot: never together
        with self.assertRaises(ValueError): p5.patch_experiment(c1.patch_client(raw)[0])


# ---------------------------------------------------------------- B: behaviour on the built client
class JackOnBuilt(unittest.TestCase):
    def client(self, **kw):
        import test_jack_scene_show_adapter as tj
        raw = built()[0]
        c = tj.Client(raw, **kw)
        c.data = pair_of(raw)[1] + p5.JACK_DATA
        return c

    def test_timeline_y_on_is_the_fix_and_y_off_native(self):
        import test_jack_scene_show_adapter as tj
        c = self.client()
        self.assertEqual(tj.run_timeline(c), [t[3] for t in tj.TIMELINE])
        k = c.counters()
        self.assertEqual((k['mode'], k['sw_on'], k['sw_off'], k['shown'], k['kept'], k['hidden']), (3, 60, 0, 3, 1, 6))
        c = self.client(y_off=True)
        self.assertEqual(tj.run_timeline(c), [t[2] for t in tj.TIMELINE])
        k = c.counters()
        self.assertEqual((k['sw_on'], k['sw_off'], k['calls']), (0, 60, 0))


try:
    import test_quit_select_lan_adapter as _tq
    _RealClient = _tq.RealClient
except ImportError:                                                          # pragma: no cover
    _RealClient = None


if _RealClient is not None:
    class QuitSelectOnBuilt(_RealClient):
        """The real Quit MP / Select flows of test_quit_select_lan_adapter, with the BUILT client as 'patched'."""
        @classmethod
        def setUpClass(cls):
            raw = built()[0]
            cls.img = dict(test=frozen(), patched=raw, info=dict(stats=hex(pair_of(raw)[1] + p5.QSEL_DATA)))

        def test_quit_mode_0_is_native(self):
            out = p5.patch_experiment(frozen(), quit_mode=0)[0]
            names_, _w = self.quit(out)
            self.assertEqual((self.sent, names_.count('post_local')), ([], 2))


class GuardOnBuilt(unittest.TestCase):
    """The real camera loop 814A34 of the BUILT client (test_parenting_child_guard.Loop on the built bytes)."""
    def loop(self, mode=None, **kw):
        import test_parenting_child_guard as tg
        raw = built()[0]
        return tg.Loop(guard=mode, raw=raw, stats=pair_of(raw)[1] + p5.GUARD_DATA, **kw)

    def test_camera_without_pose_is_skipped_mode_0_faults(self):
        import test_parenting_child_guard as tg
        lp = self.loop(real_repose=True)
        bad = lp.anim(pose=False)
        stops, calls = lp.run([bad])
        self.assertEqual((lp.faults, stops, calls), ([], [(tg.LOOP_END, lp.esp0)], []))
        st = lp.stats()
        self.assertEqual((st['mode'], st['checked'], st['skipped'], st['last_anim']), (1, 1, 1, bad))
        lp = self.loop(mode=pg.OFF, real_repose=True)
        lp.run([lp.anim(pose=False)])
        self.assertEqual(lp.faults, [(0x58115B, 0x50)])

    def test_loop_skipped_on_the_lan_host_only(self):
        """06.12.: the built client has LOOP_MODE 2: skipped on the LAN host, native on the guest and in single player."""
        raw = built()[0]
        stats = pair_of(raw)[1] + p5.GUARD_DATA
        stops, ent, esp, st = self.run_built(raw, stats, role='HOST')
        self.assertEqual(stops[0][:3], (pg.LOOP_EXIT, esp, ent))
        self.assertEqual((st['loops_skipped'], st['loops_native'], st['role'], st['role_reads']), (1, 0, 2, 1))
        stops, ent, esp, st = self.run_built(raw, stats, role='GUEST')
        self.assertEqual(stops[0][:4], (pg.LOOP_NEXT, esp, ent, 0x14141414))
        self.assertEqual((st['loops_skipped'], st['role'], st['role_reads']), (0, 1, 1))
        stops, ent, esp, st = self.run_built(raw, stats, single=1, role='HOST')
        self.assertEqual(stops[0][:4], (pg.LOOP_NEXT, esp, ent, 0x14141414))
        self.assertEqual((st['role_reads'], self.getenv_calls), (0, []))       # single player never reads the role

    def run_built(self, raw, stats, single=0, role=None):
        import struct
        import start_grid_alias_adapter as f1
        from unicorn import UC_HOOK_CODE
        from unicorn.x86_const import UC_X86_REG_EBX, UC_X86_REG_ESP, UC_X86_REG_EDX, UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_EIP
        from heli_native_flow_test import World, STACK
        from test_parenting_child_guard import GETENV_FAKE
        w = World(raw)
        w.u.mem_map(GETENV_FAKE, 0x1000); w.u.mem_write(GETENV_FAKE, b'\xf4'); w.put(f1.GETENV_IAT, GETENV_FAKE)
        self.getenv_calls = []

        def getenv(u, address, size, _):           # stdcall GetEnvironmentVariableA(name, buffer, size)
            sp = u.reg_read(UC_X86_REG_ESP); back, name, out, n = struct.unpack('<4I', u.mem_read(sp, 16))
            self.getenv_calls.append(bytes(u.mem_read(name, 17)))
            value = (role or '').encode()
            if role is not None and len(value) < n: u.mem_write(out, value + b'\0')
            u.reg_write(UC_X86_REG_EAX, len(value) if role is not None else 0)
            u.reg_write(UC_X86_REG_ECX, 0xC1C1C1C1); u.reg_write(UC_X86_REG_EDX, 0xD1D1D1D1)
            u.reg_write(UC_X86_REG_ESP, sp + 16); u.reg_write(UC_X86_REG_EIP, back)
        w.u.hook_add(UC_HOOK_CODE, getenv, begin=GETENV_FAKE, end=GETENV_FAKE)
        obj = w.alloc(0x100); w.u.mem_write(obj + 8, bytes([single])); w.put(obj + 0xA4, 3); w.put(pg.ONLINE, obj)
        ent = w.alloc(0x100); w.put(ent + 0x14, 0x14141414); w.put(ent + 0x10, 0x10101010)
        esp = STACK - 0x2000
        w.u.reg_write(UC_X86_REG_EBX, ent); w.u.reg_write(UC_X86_REG_ESP, esp)
        stops = []

        def stop(u, address, size, _):
            stops.append((address, u.reg_read(UC_X86_REG_ESP), u.reg_read(UC_X86_REG_EBX), u.reg_read(UC_X86_REG_EDX)))
            u.emu_stop()
        for at in (pg.LOOP_EXIT, pg.LOOP_NEXT): w.u.hook_add(UC_HOOK_CODE, stop, begin=at, end=at)
        w.u.emu_start(pg.LOOP_SITE, 0, count=1000)
        return stops, ent, esp, pg.decode(bytes(w.u.mem_read(stats, pg.STATS_SIZE)))

    def test_valid_camera_takes_the_native_path(self):
        import test_parenting_child_guard as tg
        lp = self.loop()
        a = lp.anim()
        stops, calls = lp.run([a])
        self.assertEqual(stops, [(tg.AFTER_CHILD, lp.esp0)])
        self.assertEqual([(n, ecx, args) for n, ecx, args in calls],
                         [('57D9D0', a, [pg.BONE_NAME]), ('5810F0', a, [lp.esp0 + 0x230, 2])])


class MusicOnBuilt(unittest.TestCase):
    """06.12.: the real SoundEntity::event 5D7100 of the BUILT client with its own stub (.p0512c+500) and data
    (.p0512d+380) (test_checkpoint_music_stage_adapter.Sound on the built bytes; real function + stub == model)."""
    def sound(self, mode=None, **kw):
        import test_checkpoint_music_stage_adapter as tc
        raw = built()[0]
        return tc.Sound(mode, raw=raw, stats=pair_of(raw)[1] + p5.CPMUS_DATA, **kw)

    def run_lan(self, events, mode=cm.ON, **kw):
        import test_checkpoint_music_stage_adapter as tc
        raw = built()[0]
        return tc.lan_run(self, events, mode, raw=raw, stats=pair_of(raw)[1] + p5.CPMUS_DATA, **kw)

    def test_race_2_1_two_and_four_players_each_stage_once(self):
        S1, S2, S3, S4 = cm.STAGES
        cps = (S2, S3, S4, S4)
        two = [S1, cps[0], cps[1], cps[0], cps[2], cps[1], cps[3], cps[2], cps[3]]
        out, st = self.run_lan([(None, e) for e in two])
        self.assertEqual(out, [S1, S2, S3, S4])
        self.assertEqual((st['mode'], st['seen'], st['passed'], st['dropped'], st['stage'], st['native']), (1, 9, 4, 5, 4, 0))
        out, st = self.run_lan([(None, e) for e in [S1] + [cp for cp in cps for _ in range(4)]])
        self.assertEqual((out, st['passed'], st['dropped']), ([S1, S2, S3, S4], 4, 13))

    def test_built_mode_drops_the_second_player_with_a_clean_return(self):
        from heli_native_flow_test import STACK, MAGIC
        S1, S2 = cm.STAGES[:2]
        s = self.sound()                                                    # the MODE word as built (1)
        a = s.entity()
        s.run([(a, S1), (a, S2)])
        before = len(s.w.calls)
        regs = s.send(a, S2)                                                # second player, same checkpoint
        self.assertEqual([c[0] for c in s.w.calls[before:]], ['playing'])   # nothing forwarded, nothing fired
        self.assertEqual((regs['esp'], regs['eip']), (STACK - 0x100, MAGIC))
        self.assertEqual((regs['ebx'], regs['ebp'], regs['esi'], regs['edi']), (0xB0B0B0B0, 0xE0E0E0E0, 0x5151, 0xD1D1))
        st = s.stats()
        self.assertEqual((st['mode'], st['seen'], st['passed'], st['dropped'], st['last_dropped'], st['last_entity']),
                         (1, 3, 2, 1, S2, a))
        self.assertEqual(s.faults, [])

    def test_single_player_mode_0_native_and_observe(self):
        S1, S2, S3 = cm.STAGES[:3]
        seq = [(None, e) for e in (S1, S2, S2, S3, S2)]
        for kw in (dict(single=1), dict(state=2), dict(online=False)):
            with self.subTest(**kw):
                out, st = self.run_lan(seq, **kw)
                self.assertEqual((out, st['native'], st['seen']), ([S1, S2, S2, S3, S2], 5, 0))
        out, st = self.run_lan(seq, mode=cm.OFF)
        self.assertEqual((out, st['native']), ([S1, S2, S2, S3, S2], 5))
        out, st = self.run_lan(seq, mode=cm.OBSERVE)
        self.assertEqual((out, st['dropped'], st['passed']), ([S1, S2, S2, S3, S2], 2, 3))

    def test_other_events_take_the_native_path(self):
        import test_checkpoint_music_stage_adapter as tc
        raw = built()[0]
        for ev in (cm.EV_START, cm.EV_STOP, tc.WIN, cm.DEATH_START):
            with self.subTest(ev=hex(ev)):
                n, f = tc.Sound(None, raw=frozen()), self.sound()
                rn, rf = n.send(n.entity(), ev), f.send(f.entity(), ev)
                self.assertEqual(rn, rf)
                self.assertEqual([(c[0], c[2]) for c in n.w.calls], [(c[0], c[2]) for c in f.w.calls])
        self.assertEqual(PE32(frozen()).read(cm.SITE, cm.SITE_SIZE), cm.ORIGINAL)  # the predecessor runs the native bytes
        self.assertNotEqual(PE32(raw).read(cm.SITE, cm.SITE_SIZE), cm.ORIGINAL)


class SwapOnBuilt(unittest.TestCase):
    def world(self, who='host', a_off=False, mode=None, **kw):
        import test_scene_swap_151_candidate as ts, fix_switches as fs
        raw = built()[0]
        w = ts.World(raw)
        n = names(raw)
        w.stats_va = n[p5.DATA_SECTION.decode()] + p5.SWAP_DATA
        w.w32(n['.expswd'] + fs.READY, 1)                                    # switch routine already ran
        if a_off:
            bit = fs.EXPERIMENT_CLIENT_BITS[sw.LETTER]; k = (bit.bit_length() - 1) // 8
            flags = n['.expswd'] + fs.FLAGS + k
            w.u.mem_write(flags, bytes([w.u.mem_read(flags, 1)[0] | bit >> 8 * k]))
        if mode is not None: w.w32(w.stats_va + sw.MODE, mode)
        return w.setup(who, **kw)

    def stats(self, w):
        return sw.read_wired_stats(bytes(w.u.mem_read(w.stats_va, sw.WIRED_STATS_SIZE)))

    def test_host_and_guest_see_the_host_car_as_hero(self):
        import test_scene_swap_151_candidate as ts
        for who in ('host', 'guest'):
            with self.subTest(who=who):
                w = self.world(who)
                eax, out, kept, desp = w.vt28(ts.S7, sw.RUNTIME_VEHICLE)
                self.assertEqual((eax, out, kept, desp), (ts.HOSTCAR + 0x14, ts.HOSTCAR, True, 12))
                self.assertEqual((w.car_of(ts.S2), w.car_of(ts.S1), w.car_of(ts.S7, sw.RUNTIME_ANT)),
                                 (ts.CAM, ts.GUESTCAR, ts.HOSTCAR + 0x800))
                st = self.stats(w)
                self.assertEqual((st['swap7'], st['swap2'], st['sw_on'], st['sw_off']), (2, 1, 4, 0))

    def test_a_off_is_native(self):
        import test_scene_swap_151_candidate as ts
        w = self.world('host', a_off=True)
        native = ts.World(frozen()).setup('host')
        for spawner in (ts.S7, ts.S2, ts.S1):
            for field in (sw.RUNTIME_VEHICLE, sw.RUNTIME_ANT):
                self.assertEqual(w.vt28(spawner, field), native.vt28(spawner, field))
                self.assertEqual(w.after, native.after)
        st = self.stats(w)
        self.assertEqual((st['calls'], st['sw_on'], st['sw_off']), (0, 0, 6))

    def test_observe_and_old_s1_stay_native(self):
        import test_scene_swap_151_candidate as ts
        w = self.world('host', mode=sw.OBSERVE)
        self.assertEqual((w.car_of(ts.S7), w.car_of(ts.S2)), (ts.CAM, ts.HOSTCAR))
        self.assertEqual((self.stats(w)['observed'], self.stats(w)['swap7']), (2, 0))
        w = self.world('host', old_s1=True)
        self.assertEqual((w.car_of(ts.S7), w.car_of(ts.S2)), (ts.HOSTCAR, ts.CAM))
        self.assertEqual(self.stats(w)['not_human2'], 2)


class RelayOnBuilt(unittest.TestCase):
    """08.12.: scene AI relay (letter A) on the BUILT client: test_scene_ai_relay_adapter.World2 on the built bytes,
    the engine calls go through the real vtable slots 247E9C4/247E9D4 into the A wrappers of .p0512c+1000/+1040."""
    def world(self, a_off=False, **kw):
        import test_scene_ai_relay_adapter as tr, fix_switches as fs
        raw = built()[0]
        n = names(raw)
        x = tr.World2(image=raw, stats=n[p5.DATA_SECTION.decode()] + p5.RELAY_DATA, **kw)
        x.w.put(n['.expswd'] + fs.READY, 1)                                  # switch routine already ran
        if a_off:
            bit = fs.EXPERIMENT_CLIENT_BITS[sr.LETTER]; k = (bit.bit_length() - 1) // 8
            flags = n['.expswd'] + fs.FLAGS + k
            x.w.u.mem_write(flags, bytes([x.w.u.mem_read(flags, 1)[0] | bit >> 8 * k]))
        return x

    def test_slots_point_at_the_a_wrappers(self):
        raw = built()[0]
        code = pair_of(raw)[0]
        pe = PE32(raw)
        self.assertEqual([struct.unpack('<I', pe.read(va, 4))[0] for va in (sr.EVENT_SLOT, sr.DTOR_SLOT)],
                         [code + p5.RELAY_CODE + sr.ENTRY_SWITCH, code + p5.RELAY_CODE + sr.ENTRY_DTOR_SWITCH])

    def test_guest_gets_ai_in_the_scene_with_a_on(self):
        import test_scene_ai_relay_adapter as tr
        x = self.world(role='GUEST', slot=2)
        calls = x.on()
        self.assertEqual(tr.ai(calls), [(x.E, [1, 0, 0])])
        self.assertEqual(tr.native(calls), [(x.ent, [x.ev_on])])
        self.assertEqual(x.regs_after, tr.SENTINEL)
        self.assertEqual(x.ghost(), 1)
        calls = x.off()
        self.assertEqual(tr.ai(calls), [(x.E, [0, 0, 0])])
        self.assertEqual(tr.native(calls), [(x.ent, [x.ev_off])])
        self.assertEqual(x.ghost(), 0)
        s = x.stats()
        self.assertEqual((s['mode'], s['ai_on'], s['ai_off'], s['sw_on'], s['sw_off'], s['owner_e']),
                         (sr.DEFAULT_MODE, 1, 1, 2, 0, 0))

    def test_host_is_the_hero_and_the_destructor_releases(self):
        import test_scene_ai_relay_adapter as tr
        x = self.world(role='HOST', slot=1)
        self.assertEqual(tr.ai(x.on()), [])
        self.assertEqual((x.stats()['skip_hero'], x.stats()['sw_on']), (1, 1))
        x = self.world(role='GUEST', slot=2)
        x.on()
        calls = x.dtor()
        self.assertEqual(tr.ai(calls), [(x.E, [0, 0, 0])])
        self.assertIn('11836D0', [c[0] for c in calls])                       # native destructor still ran
        s = x.stats()
        self.assertEqual((s['dtor_rel'], s['owner_e'], s['dsw_on'], s['dsw_off']), (1, 0, 1, 0))

    def test_a_off_passes_through_to_the_native_code(self):
        import test_scene_ai_relay_adapter as tr
        x = self.world(a_off=True, role='GUEST', slot=2)
        on, off, dt = x.on(), x.off(), x.dtor()
        self.assertEqual(tr.ai(on + off + dt), [])
        self.assertEqual((tr.native(on), tr.native(off)), ([(x.ent, [x.ev_on])], [(x.ent, [x.ev_off])]))
        self.assertIn('11836D0', [c[0] for c in dt])
        self.assertEqual((x.regs_after, x.ghost(), x.getenv_calls), (tr.SENTINEL, 0, []))
        s = x.stats()
        self.assertEqual((s['calls'], s['on_seen'], s['sw_on'], s['sw_off'], s['dsw_on'], s['dsw_off']), (0, 0, 0, 2, 0, 1))


if __name__ == '__main__':
    unittest.main()
