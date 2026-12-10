"""Unicorn tests for scene_ai_relay_adapter (SZENEN-KI-FUER-ALLE-2026-12-08.md). Offline, read only.

Runs on the REAL installed client bytes (0.7.17-TEST, read only, never written): the relay is placed in extra emulator
memory, the two vtable slots of ClientVehicleInteractionEntity are pointed at it in emulator memory only, and every
call goes through the slot like the engine does. The chained native onEvent 8D3EB0 and destructor 8CA8C0 run for real
(their callees 1187FF0, F26530, F2DF30, 11836D0 are stubbed), so 'never swallowed' is checked on the native code itself.
F29820 (AI request) and 691C70 (timed ghost, hooked in the installed client) are recorded stubs; 691CC0 runs for real.
  T0   installed client: both slots native, context bytes native, no free pair (patch_client refuses).
  T1   guest in 3.1 (role GUEST, own slot #2): NIS on -> F29820(E,1,0,0), ghost V+AE3 = 1, owner = (E, entity);
       native called with the same entity/event, ebx/esi/edi/ebp and esp as before.
  T2   NIS off from the owner -> F29820(E,0,0,0), AE3 0, 691C70(V,1); owner cleared.
  T3   host in 3.1 (HERO row, env HOST): nothing, role read once.  T3b HOST_HERO off: the host gets AI as well.
  T4   own slot is a scene slot (#9..#11 in 3.1, #1 in 4.1): nothing.
  T5   single player / not connected / no online object: nothing.  T6 other challenge / other VI: nothing.
  T7   native AI already active: nothing, and NIS off then does not disable it.
  T8   V externally / animation controlled: nothing.  T9 MODE 0: native only.  T10 OBSERVE: counted only.
  T11  OUTRO row with DEFAULT_MODE: nothing (kind off); with OUTRO on: AI.
  T12  destructor of the owning entity: release, then the native destructor (VT written back).
  T13  stale owner (another scene's ON while owned): release first, then enable.  T14 repeated ON: one request.
  T15  disabled entity: nothing.  T16 car replaced before NIS off: no request on the old car.  T17 LOCK: (1,0,1).
  T18  other event ids: native only.  T19 baked DEFAULT_ROWS == rows_from_inventory(outputs/szenen-ki-inventar.json).
Run: PYTHONPATH="outputs/test-libs;." python -m unittest test_scene_ai_relay_adapter
"""
import hashlib
import struct
import unittest
import uuid
from pathlib import Path

from unicorn import UC_HOOK_CODE
from unicorn.x86_const import *
import scene_ai_relay_adapter as r
import start_grid_alias_adapter as f1
import start_grid_slots as sgs
from heli_native_flow_test import World, STACK
from pe_image_readonly import PE32

INSTALLED = Path(r'X:/EA Games/Need for Speed The Run/Need for Speed The Run/Need For Speed The Run.exe')
INSTALLED_SHA = '5507e4f99cd14338'
STUB, STATS, GETENV_FAKE = 0x2E00000, 0x2E10000, 0x2E20000
_RAW = []


def raw():
    if not _RAW:                                   # 08.12.: v0.7.18-TEST is installed now; these tests keep the 0.7.17-TEST client 5507e4f9 (frozen_builds)
        import frozen_builds
        _RAW.append(frozen_builds.image('5507e4f9'))
    return _RAW[0]


def row(debug, scene):
    return [x for x in r.DEFAULT_ROWS if x[0] == debug and x[1] == scene][0]


R31 = row('3.1', 'sm_3_1_nis_vegastop50')
R41 = row('4.1', 'sm_4_1_nis_rivalheadlights')
R341_OUT = row('3.41', 'sm_3_41_nis_chicagotop50')
R341_GAS = row('3.41', 'sm_3_41_nis_gasstation')
SENTINEL = {UC_X86_REG_EBX: 0xB0B0B0B0, UC_X86_REG_ESI: 0x51515151, UC_X86_REG_EDI: 0xD1D1D1D1,
            UC_X86_REG_EBP: 0xBEBEBEBE}


class World2:
    """Installed client + relay; a LAN world with one local car and one VI scene entity."""

    def __init__(self, mode=r.DEFAULT_MODE, role=None, single=0, state=3, online=True, slot=2, chal=R31, vi=R31,
                 ai_active=0, ext=0, anim=0, enabled=True, role_cached=None, image=None, stats=None, fix_off=None):
        """image/stats: an already wired client (the built experiment client) and the address of its relay data;
        fix_off: THERUN_FIX_OFF for the .expsw routine of its A wrappers (None = unset)."""
        self.w = w = World(image or raw())
        w.u.mem_map(GETENV_FAKE, 0x1000)
        if image is None:
            self.stats_va = STATS
            w.u.mem_map(STUB, 0x1000); w.u.mem_map(STATS, 0x1000)
            w.u.mem_write(STUB, r.make_code(STUB, STATS))
            w.u.mem_write(STATS, r.stats_init(mode, role=f1.ROLE_UNREAD if role_cached is None else role_cached))
            for va, patch in r.slot_patches(STUB): w.u.mem_write(va, patch)
        else:
            self.stats_va = stats
            w.put(stats + r.MODE, mode)
            if role_cached is not None: w.put(stats + r.ROLE, role_cached)
        # env THERUN_COOP_ROLE (relay role gate) / THERUN_FIX_OFF (.expsw routine) through the shared IAT slot
        w.u.mem_write(GETENV_FAKE, b'\xf4'); w.put(f1.GETENV_IAT, GETENV_FAKE)
        self.getenv_calls, self.fix_off_reads = [], 0

        def getenv(u, address, size, _):
            sp = u.reg_read(UC_X86_REG_ESP); back, name, out, n = struct.unpack('<4I', u.mem_read(sp, 16))
            text = bytes(u.mem_read(name, 17))
            if text.startswith(b'THERUN_FIX_OFF\0'):
                self.fix_off_reads += 1; env = fix_off
            else:
                self.getenv_calls.append(text); env = role
            value = (env or '').encode()
            if env is not None and len(value) < n: u.mem_write(out, value + b'\0')
            u.reg_write(UC_X86_REG_EAX, len(value) if env is not None else 0)
            u.reg_write(UC_X86_REG_ECX, 0xC1C1C1C1); u.reg_write(UC_X86_REG_EDX, 0xD2D2D2D2)
            u.reg_write(UC_X86_REG_ESP, sp + 16); u.reg_write(UC_X86_REG_EIP, back)
        w.u.hook_add(UC_HOOK_CODE, getenv, begin=GETENV_FAKE, end=GETENV_FAKE)
        self.ghost_calls = []
        w.u.hook_add(UC_HOOK_CODE, lambda u, a, s, _: self.ghost_calls.append(
            (u.reg_read(UC_X86_REG_ECX), w.get(u.reg_read(UC_X86_REG_ESP) + 4))), begin=r.SET_GHOST, end=r.SET_GHOST)
        w.stub(0x1187FF0, '1187FF0', 4, nargs=1)          # entity base event dispatch
        w.stub(0xF26530, 'F26530', 0)
        w.stub(0xF2DF30, 'F2DF30', 0)                     # no local figure: native onEvent leaves through 8D40D1
        w.stub(0x11836D0, '11836D0', 0)                   # base destructor
        w.stub(r.SET_AI, 'F29820', 0xC, nargs=3)
        w.stub(r.SET_TIMED_GHOST, '691C70', 4, nargs=1)
        # online object
        obj = w.alloc(0x100); w.u.mem_write(obj + 8, bytes([single])); w.put(obj + 0xA4, state)
        w.put(r.ONLINE, obj if online else 0)
        # challenge
        ch = w.alloc(0x40); c = w.alloc(0x40) + 0x10; w.u.mem_write(c - 0x10, uuid.UUID(chal[2]).bytes_le)
        w.put(ch + 0x10, c); w.put(r.CHALLENGE, ch); self.chal = c
        # local car
        self.E, self.V = self.car(slot, ai_active, ext, anim)
        # scene entity + events
        self.ent = self.entity(vi, enabled)
        self.ev_on, self.ev_off = self.event(r.NIS_ON), self.event(r.NIS_OFF)

    def car(self, slot, ai_active=0, ext=0, anim=0):
        w = self.w
        p, q, E, V = w.alloc(0x200), w.alloc(0x400), w.alloc(0x200), w.alloc(0x1100)
        w.put(r.LOCAL, p); w.put(p + 0xBC, q); w.put(q + 0x318, E)
        w.put(E, r.ENTITY_VT); w.put(E + 0xE4, V); w.put(V, r.VEHICLE_VT)
        w.u.mem_write(V + r.EXT_CTRL, bytes([ext, anim]))
        if slot:
            x, xd = w.alloc(0x40), w.alloc(0x40) + 0x10
            w.put(x, r.SPAWNER_VT); w.put(x + 0x14, xd)
            w.u.mem_write(xd - 0x10, sgs.STARTGRID_ORDER[slot - 1].bytes_le); w.put(E + 0xA0, x)
        pa, aip = w.alloc(0x40), w.alloc(0x40)
        w.put(E + 0x7C, pa); w.put(pa + 8, aip); w.put(aip, r.AIPLAYER_VT); w.u.mem_write(aip + 0x20, bytes([ai_active]))
        return E, V

    def entity(self, vi, enabled=True):
        w = self.w
        ent, data = w.alloc(0x40), w.alloc(0x40) + 0x10
        w.put(ent, r.VI_VT); w.put(ent + 8, 0x8000 if enabled else 0); w.put(ent + 0x14, data)
        w.u.mem_write(data - 0x10, uuid.UUID(vi[3]).bytes_le)
        return ent

    def event(self, eid):
        ev = self.w.alloc(0x20); self.w.put(ev + 4, eid); return ev

    def call(self, slot, ent, arg):
        """Call through the patched vtable slot like the engine; returns the calls made during this call."""
        w = self.w; n0 = len(w.calls)
        for reg, v in SENTINEL.items(): w.u.reg_write(reg, v)
        target = w.get(slot)
        w.thiscall(target, ent, arg)
        self.esp_after = w.u.reg_read(UC_X86_REG_ESP)
        self.regs_after = {reg: w.u.reg_read(reg) for reg in SENTINEL}
        return w.calls[n0:]

    def on(self, ent=None): return self.call(r.EVENT_SLOT, ent or self.ent, self.ev_on)
    def off(self, ent=None): return self.call(r.EVENT_SLOT, ent or self.ent, self.ev_off)
    def dtor(self, ent=None, flags=0): return self.call(r.DTOR_SLOT, ent or self.ent, flags)

    def stats(self): return r.decode(bytes(self.w.u.mem_read(self.stats_va, r.STATS_SIZE)))
    def ghost(self): return self.w.u.mem_read(self.V + r.GHOST_FLAG, 1)[0]


def ai(calls): return [(c[1], c[2]) for c in calls if c[0] == 'F29820']
def native(calls): return [(c[1], c[2]) for c in calls if c[0] == '1187FF0']


@unittest.skipUnless(INSTALLED.exists(), 'installed client missing')
class InstalledClient(unittest.TestCase):
    def test_t0_slots_and_context_native(self):
        data = raw()
        self.assertEqual(hashlib.sha256(data).hexdigest()[:16], INSTALLED_SHA)
        pe = PE32(data)
        r.check_native_context(pe)
        self.assertEqual(struct.unpack('<I', pe.read(r.VI_VT + 0x0C, 4))[0], r.NATIVE_EVENT)
        self.assertEqual(struct.unpack('<I', pe.read(r.VI_VT + 0x1C, 4))[0], r.NATIVE_DTOR)
        self.assertEqual(r.EVENT_SLOT, r.VI_VT + 0x0C); self.assertEqual(r.DTOR_SLOT, r.VI_VT + 0x1C)

    def test_t0_installed_client_has_no_room_for_an_own_pair(self):
        with self.assertRaisesRegex(ValueError, 'No free section-header space'):
            r.patch_client(raw())

    def test_t0_code_fits_and_layout(self):
        code = r.make_code(STUB, STATS)
        self.assertLessEqual(len(code), 0x600)
        self.assertEqual(code[r.DTOR_ENTRY:r.DTOR_ENTRY + 2], b'\x9c\x60')
        self.assertEqual(r.data_size(), r.TABLE + r.ROW_SIZE * (len(r.DEFAULT_ROWS) + 1))
        self.assertLess(r.NAME + len(f1.ENV_NAME), 0x80)


@unittest.skipUnless(INSTALLED.exists(), 'installed client missing')
class Guest31(unittest.TestCase):
    def test_t1_t2_guest_gets_ai_for_the_scene_and_loses_it_at_the_end(self):
        x = World2(role='GUEST', slot=2)
        calls = x.on()
        self.assertEqual(ai(calls), [(x.E, [1, 0, 0])])
        self.assertEqual(native(calls), [(x.ent, [x.ev_on])])            # chained, same entity and event
        self.assertEqual(x.regs_after, SENTINEL)
        self.assertEqual(x.esp_after, STACK - 0x100)                     # native ret 4: return address and arg popped
        self.assertEqual(x.ghost(), 1); self.assertEqual(x.ghost_calls, [(x.V, 1)])
        s = x.stats()
        self.assertEqual((s['ai_on'], s['owner_e'], s['owner_ent'], s['owner_chal'], s['last_slot'], s['ghost_v'],
                          s['last_row']), (1, x.E, x.ent, x.chal, 2, x.V, r.DEFAULT_ROWS.index(R31)))
        calls = x.off()
        self.assertEqual(ai(calls), [(x.E, [0, 0, 0])])
        self.assertEqual(native(calls), [(x.ent, [x.ev_off])])
        self.assertEqual(x.regs_after, SENTINEL)
        self.assertEqual(x.ghost(), 0)
        self.assertEqual([(c[1], c[2]) for c in calls if c[0] == '691C70'], [(x.V, [1])])
        s = x.stats()
        self.assertEqual((s['ai_off'], s['owner_e'], s['owner_ent'], s['ghost_v']), (1, 0, 0, 0))
        self.assertEqual(x.getenv_calls, [f1.ENV_NAME])                    # HERO row: role read once (guest)

    def test_t3_host_is_the_f1_hero_and_is_left_alone(self):
        x = World2(role='HOST', slot=1)
        self.assertEqual(ai(x.on()), []); self.assertEqual(ai(x.on()), [])
        s = x.stats()
        self.assertEqual((s['skip_hero'], s['ai_on'], s['owner_e'], s['role']), (2, 0, 0, f1.ROLE_HOST))
        self.assertEqual(x.getenv_calls, [f1.ENV_NAME])
        self.assertEqual(ai(x.off()), []); self.assertEqual(x.ghost(), 0)

    def test_t3b_without_host_hero_the_host_gets_ai_too(self):
        x = World2(mode=r.DEFAULT_MODE & ~r.HOST_HERO, role='HOST', slot=1)
        self.assertEqual(ai(x.on()), [(x.E, [1, 0, 0])])
        self.assertEqual(x.getenv_calls, [])

    def test_t4_own_slot_is_a_scene_slot(self):
        for slot in (9, 10, 11):
            x = World2(role='GUEST', slot=slot)
            self.assertEqual(ai(x.on()), [], slot)
            self.assertEqual((x.stats()['skip_scene'], x.stats()['last_slot']), (1, slot))
        x = World2(role='GUEST', slot=1, chal=R41, vi=R41)               # 4.1: VI car on #1, no F1 hero
        self.assertEqual(ai(x.on()), []); self.assertEqual(x.stats()['skip_scene'], 1)
        self.assertEqual(x.getenv_calls, [])
        x = World2(role='HOST', slot=2, chal=R41, vi=R41)                # the human on #2 gets AI (host or guest)
        self.assertEqual(ai(x.on()), [(x.E, [1, 0, 0])])
        x = World2(role='GUEST', slot=0)                                 # car not from the start grid: not a scene car
        self.assertEqual(ai(x.on()), [(x.E, [1, 0, 0])]); self.assertEqual(x.stats()['last_slot'], 0)

    def test_t4b_gas_station_both_humans_animated_natively(self):
        for slot in (1, 2):
            x = World2(role='GUEST', slot=slot, chal=R341_GAS, vi=R341_GAS)
            self.assertEqual(ai(x.on()), []); self.assertEqual(x.stats()['skip_scene'], 1)

    def test_t5_not_a_connected_lan_client(self):
        for kw in (dict(single=1), dict(state=2), dict(online=False)):
            x = World2(role='GUEST', **kw)
            calls = x.on()
            self.assertEqual(ai(calls), [], kw); self.assertEqual(len(native(calls)), 1)
            self.assertEqual(x.stats()['not_lan'], 1); self.assertEqual(x.ghost(), 0)

    def test_t6_other_challenge_or_other_vi(self):
        for kw in (dict(chal=R41), dict(vi=R41)):
            x = World2(role='GUEST', **kw)
            self.assertEqual(ai(x.on()), [], kw); self.assertEqual(x.stats()['no_row'], 1)

    def test_t7_native_ai_already_active(self):
        x = World2(role='GUEST', ai_active=1)
        self.assertEqual(ai(x.on()), []); self.assertEqual(x.stats()['skip_ai'], 1)
        self.assertEqual(ai(x.off()), []); self.assertEqual(x.stats()['ai_off'], 0)

    def test_t8_vehicle_externally_or_animation_controlled(self):
        for kw in (dict(ext=1), dict(anim=1)):
            x = World2(role='GUEST', **kw)
            self.assertEqual(ai(x.on()), [], kw); self.assertEqual(x.stats()['skip_ext'], 1)

    def test_t9_mode_0_is_native(self):
        x = World2(mode=0, role='GUEST')
        calls = x.on() + x.off()
        self.assertEqual(ai(calls), []); self.assertEqual(len(native(calls)), 2)
        s = x.stats()
        self.assertEqual((s['calls'], s['on_seen'], s['off_seen'], s['cur_ent']), (2, 0, 0, 0))
        self.assertEqual(x.regs_after, SENTINEL)

    def test_t10_observe_counts_only(self):
        x = World2(mode=r.DEFAULT_MODE | r.OBSERVE, role='GUEST')
        self.assertEqual(ai(x.on()), []); self.assertEqual(x.ghost(), 0)
        s = x.stats(); self.assertEqual((s['observed'], s['owner_e']), (1, 0))

    def test_t11_outro_rows_follow_the_outro_bit(self):
        x = World2(role='GUEST', slot=2, chal=R341_OUT, vi=R341_OUT)
        self.assertEqual(ai(x.on()), []); self.assertEqual(x.stats()['kind_off'], 1)
        x = World2(mode=r.DEFAULT_MODE | r.OUTRO, role='GUEST', slot=2, chal=R341_OUT, vi=R341_OUT)
        self.assertEqual(ai(x.on()), [(x.E, [1, 0, 0])])

    def test_t12_destructor_of_the_owner_releases(self):
        x = World2(role='GUEST')
        x.on()
        x.w.put(x.ent, 0x11111111)                       # the native destructor writes its own VT back
        calls = x.dtor()
        self.assertEqual(ai(calls), [(x.E, [0, 0, 0])])
        self.assertEqual(x.w.get(x.ent), r.VI_VT)
        self.assertEqual([c[0] for c in calls if c[0] == '11836D0'], ['11836D0'])
        self.assertEqual(x.regs_after, SENTINEL)
        s = x.stats(); self.assertEqual((s['dtor_rel'], s['dtor_seen'], s['owner_e']), (1, 1, 0))
        other = x.entity(R31)
        self.assertEqual(ai(x.dtor(other)), [])          # any other entity: native only
        self.assertEqual(x.stats()['dtor_seen'], 2)

    def test_t13_stale_owner_is_released_first(self):
        x = World2(role='GUEST')
        x.on()
        second = x.entity(R31)                           # a second instance of the scene (e.g. after a retry)
        calls = x.on(second)
        self.assertEqual(ai(calls), [(x.E, [0, 0, 0]), (x.E, [1, 0, 0])])
        s = x.stats(); self.assertEqual((s['stale'], s['owner_ent'], s['ai_on'], s['ai_off']), (1, second, 2, 1))
        self.assertEqual(ai(x.off()), [])                # the old entity's off: not the owner any more
        self.assertEqual(ai(x.off(second)), [(x.E, [0, 0, 0])])

    def test_t14_repeated_on_is_one_request(self):
        x = World2(role='GUEST')
        self.assertEqual(len(ai(x.on())), 1); self.assertEqual(ai(x.on()), [])
        self.assertEqual(x.stats()['repeat'], 1)

    def test_t15_disabled_entity(self):
        x = World2(role='GUEST', enabled=False)
        calls = x.on()
        self.assertEqual(ai(calls), []); self.assertEqual(len(native(calls)), 1)
        self.assertEqual(x.stats()['disabled'], 1)

    def test_t16_car_replaced_before_the_end(self):
        x = World2(role='GUEST')
        x.on()
        x.car(2)                                         # new local car (respawn/retry)
        calls = x.off()
        self.assertEqual(ai(calls), []); self.assertEqual([c for c in calls if c[0] == '691C70'], [])
        s = x.stats(); self.assertEqual((s['gone'], s['owner_e'], s['ghost_v']), (1, 0, 0))

    def test_t16b_owner_entity_no_longer_a_vehicle_entity(self):
        """08.12. night: level teardown leaves [player+318] dangling at a freed block -> no F29820 on it, counted gone."""
        x = World2(role='GUEST')
        x.on()
        x.w.u.mem_write(x.E, struct.pack('<I', 0xDEADBEEF))               # VT overwritten (freed / reused)
        calls = x.off()
        self.assertEqual(ai(calls), []); self.assertEqual([c for c in calls if c[0] in ('691CC0', '691C70')], [])
        self.assertEqual(x.regs_after, SENTINEL)
        s = x.stats(); self.assertEqual((s['gone'], s['ai_off'], s['owner_e'], s['ghost_v']), (1, 0, 0, 0))

    def test_t17_lock_bit(self):
        x = World2(mode=r.DEFAULT_MODE | r.LOCK, role='GUEST')
        self.assertEqual(ai(x.on()), [(x.E, [1, 0, 1])])

    def test_t17b_ghost_bit_off_and_foreign_ghost(self):
        x = World2(mode=r.DEFAULT_MODE & ~r.GHOST, role='GUEST')
        x.on(); self.assertEqual((x.ghost(), x.ghost_calls), (0, []))
        x = World2(role='GUEST')
        x.w.u.mem_write(x.V + r.GHOST_FLAG, b'\x01')    # already ghost (someone else's): not touched
        x.on(); x.off()
        self.assertEqual((x.ghost(), x.ghost_calls), (1, []))

    def test_t18_other_events_are_native_only(self):
        x = World2(role='GUEST')
        for eid in (0x81A1EC04 ^ 1, 0x12345678, 0):
            calls = x.call(r.EVENT_SLOT, x.ent, x.event(eid))
            self.assertEqual(ai(calls), []); self.assertEqual(len(native(calls)), 1)
        s = x.stats(); self.assertEqual((s['calls'], s['on_seen'], s['off_seen']), (3, 0, 0))


class Table(unittest.TestCase):
    @unittest.skipUnless(Path('outputs/szenen-ki-inventar.json').exists(), 'inventory missing')
    def test_t19_baked_rows_equal_the_inventory(self):
        self.assertEqual(r.rows_from_inventory(), r.DEFAULT_ROWS)

    def test_t19b_rows(self):
        kinds = {x[1]: x[4] for x in r.DEFAULT_ROWS}
        self.assertEqual(kinds['sm_3_1_nis_vegastop50'], r.INTRO)
        self.assertEqual(kinds['sm_11_4_nis_postheli'], r.MID)
        self.assertEqual(kinds['sm_13_41_nis_swordfish'], r.OUTRO)
        self.assertNotIn('sm_1_5_nis_gettonobhill', kinds); self.assertNotIn('sm_3_3_nis_policechase', kinds)
        self.assertNotIn('sm_13_41_nis_nysam', kinds)
        heroes = {x[1] for x in r.DEFAULT_ROWS if x[6]}
        self.assertEqual(heroes, {'sm_1_2a_nis_gettovegas', 'sm_3_1_nis_vegastop50', 'sm_3_41_nis_chicagotop50',
                                  'sm_3_41_nis_gasstation'})
        blob = r.stats_init()
        self.assertEqual(blob[r.GRID:r.GRID + 16], sgs.STARTGRID_ORDER[0].bytes_le)
        self.assertEqual(struct.unpack_from('<I', blob, r.TABLE + r.ROW_SIZE * len(r.DEFAULT_ROWS) + 0x20)[0], 0)


if __name__ == '__main__':
    unittest.main()
