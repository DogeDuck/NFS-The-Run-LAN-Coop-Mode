"""Unicorn-Tests fuer race_first_human_finish gegen die ECHTEN Serverbytes (R2 7738be35, nur gelesen).

Emuliert wird natives RaceManager.onRacerStateChanged 13CC2D0 mit echtem 13CA2F0/13C7300/13CA160/1028700.. aus
der Datei. Gestubbt (nur aufgezeichnet) werden die Seiteneffekte: RuleSet-Zwangsende je Racer (13C7530 Mensch/KI,
13C74C0 KI mit Zeitschaetzung), RaceEntity.requestState 13E46E0 und die HurryTimer-Nachrichten.

Belegt am Original: zwei Menschen, der erste meldet PostRace -> KEIN ForceEndRace, nur HurryTimer gesetzt
(V2 aus SPRUNG-1-51-PFAD.md). Prueft den Fix: der erste Mensch beendet fuer 2..4 Menschen das Rennen,
ein Mensch / kein Story-Kontext / andere Challenge / Rennen nicht Racing / PostRace schon angefordert = nativ.
"""
from pathlib import Path
import struct
import sys
import unittest
import uuid
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'outputs/test-libs'))
try:
    from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
    from unicorn.x86_const import (UC_X86_REG_EAX, UC_X86_REG_ECX, UC_X86_REG_ESP, UC_X86_REG_EIP, UC_X86_REG_EBX,
                                   UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP, UC_X86_REG_EFLAGS)
    AVAILABLE = True
except ImportError:
    AVAILABLE = False
import race_first_human_finish as fix
from orphan_spawn_release_adapter import GUID
from pe_image_readonly import PE32
import frozen_builds

# 26.11. nachts: der Vertrag gilt fuer den exakten R2-Server 7738be35 (bis 26.11. 22:19 installiert). Er kommt jetzt aus
# frozen_builds (headless-Original + R2-Paketdelta, End-Hash geprueft), nicht aus dem Spielordner. SERVER bleibt der
# installierte Server; seit 26.11. ist das 0.7.15-EXPERIMENT 7ff97db8, das .racefin schon traegt (ExperimentServer).
SERVER = Path(r'X:\EA Games\Need for Speed The Run\Need for Speed The Run\NFSTR_Server.exe')
R2_SERVER = frozen_builds.R2_MEME['server']


def server_raw():
    """Exact R2 server bytes (unittest.SkipTest if backups/ or the R2 package delta are missing)."""
    return frozen_builds.image(R2_SERVER)
ON_RACER_STATE = 0x13CC2D0
HEAP, STACK, MAGIC = 0x60000000, 0x61000000, 0x62000000
HURRY = 30.0
OTHER = uuid.UUID('00000000-0000-0000-0000-000000000001')
# Stubs: Adresse -> (Name, Stack-Argumente in Bytes fuer ret N)
STUBS = {0x13C7530: ('force', 4), 0x13C74C0: ('force_ai_estimate', 4), 0x13E46E0: ('race_request', 4),
         0x2267930: ('hurry_message', 0), 0x1311E90: ('net_send', 4), 0x2264600: ('local_message', 0),
         0x4F1D80: ('bus_send', 4), 0x4DC790: ('message_dtor', 0), 0x18507E0: ('message_dtor', 0),
         0x13F8710: ('entity_notify', 4), 0x13E25A0: ('objective', 0)}
_IMAGES = {}


def image(patched, only_1_51=True):
    key = (patched, only_1_51)
    if key not in _IMAGES:
        raw = server_raw()
        _IMAGES[key] = fix.patch_server(raw, only_1_51)[0] if patched else raw
    return _IMAGES[key]


class World:
    def __init__(self, raw):
        self.u = u = Uc(UC_ARCH_X86, UC_MODE_32)
        pe = PE32(raw)
        for s in pe.sections:
            if s['name'] in ('.rsrc', 'typeinfo', 'fieldinf', '.tls'):
                continue
            start = pe.base + s['rva']
            size = (max(s['virtual_size'], s['size']) + 0xFFF) & ~0xFFF
            u.mem_map(start, size)
            u.mem_write(start, raw[s['raw']:s['raw'] + min(s['size'], size)])
        for address, size in ((HEAP, 0x100000), (STACK - 0x10000, 0x20000), (MAGIC, 0x1000)):
            u.mem_map(address, size)
        self.pe, self.next, self.calls = pe, HEAP, []
        self.stats = next((pe.base + s['rva'] for s in pe.sections if s['name'] == fix.DATA_SECTION.decode()), None)
        self.mgr = self.alloc(0x600)
        self.race = self.alloc(0x100)
        self.put(self.mgr + 0x5AC, self.race)
        self.put(self.mgr + 0x59C, 0x7FFFFFFF)          # kein ausgeschlossener Spieler
        self.put(0x28E5C90, self.mgr)
        self.net = self.alloc(0x2000); self.put(0x28A3228, self.net)
        settings = self.alloc(0x40); self.u.mem_write(settings + 0x1C, struct.pack('<f', HURRY))
        self.put(0x2880420, settings)                    # NfsGameSettings, +1C HurryTimer
        self.race_state(6)
        self.story()

    def alloc(self, n):
        a = self.next; self.next += (n + 0x3F) & ~0x3F; return a

    def put(self, a, v): self.u.mem_write(a, struct.pack('<I', v))

    def get(self, a): return struct.unpack('<I', bytes(self.u.mem_read(a, 4)))[0]

    def race_state(self, state, desired=None):
        self.put(self.race + 0xB8, state); self.put(self.race + 0xBC, state if desired is None else desired)

    def story(self, guid=GUID, vtable=0x25B6D50):
        if vtable is None:
            self.put(0x28E5C80, 0); return
        ctx = self.alloc(0x40); entity = self.alloc(0x40) + 0x10
        self.put(0x28E5C80, ctx); self.put(ctx, vtable); self.put(ctx + 0x10, entity)
        self.u.mem_write(entity - 16, guid.bytes_le)

    def racers(self, rows, ai_flag=0):
        """rows: (id, kind, state, desired)"""
        self.u.mem_write(self.net + 0x1A03, bytes([ai_flag]))
        ptrs = []
        for pid, kind, state, desired in rows:
            r = self.alloc(0x40)
            for off, v in ((0x10, pid), (0x14, kind), (0x18, state), (0x1C, desired)): self.put(r + off, v)
            ptrs.append(r)
        vec = self.alloc(4 * max(1, len(ptrs)))
        for i, r in enumerate(ptrs): self.put(vec + 4 * i, r)
        self.put(self.mgr + 0x56C, vec); self.put(self.mgr + 0x570, vec + 4 * len(ptrs))
        return ptrs

    def on_racer_state(self, pid):
        u = self.u
        u.mem_write(STACK, struct.pack('<2I', MAGIC, pid))
        regs = {UC_X86_REG_ESP: STACK, UC_X86_REG_ECX: self.mgr, UC_X86_REG_EBX: 0x1B1B1B1B, UC_X86_REG_ESI: 0x1E1E1E1E,
                UC_X86_REG_EDI: 0x1D1D1D1D, UC_X86_REG_EBP: 0x1F1F1F1F, UC_X86_REG_EFLAGS: 0x202}
        for r, v in regs.items(): u.reg_write(r, v)

        def hook(uc, address, size, data):
            if address in STUBS:
                name, pop = STUBS[address]
                esp = uc.reg_read(UC_X86_REG_ESP)
                arg = self.get(esp + 4) if pop else None
                self.calls.append((name, uc.reg_read(UC_X86_REG_ECX), arg))
                uc.reg_write(UC_X86_REG_EAX, uc.reg_read(UC_X86_REG_ECX) if name != 'objective' else 0)
                uc.reg_write(UC_X86_REG_ESP, esp + 4 + pop)
                uc.reg_write(UC_X86_REG_EIP, self.get(esp))
        h = u.hook_add(UC_HOOK_CODE, hook)
        u.emu_start(ON_RACER_STATE, MAGIC, count=200000)
        u.hook_del(h)
        self.esp_after = u.reg_read(UC_X86_REG_ESP)
        self.saved = tuple(u.reg_read(r) for r in (UC_X86_REG_EBX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP))
        return self.result()

    def result(self):
        ended = ('race_request', self.race, 7) in self.calls
        forced = sorted(a for n, _, a in self.calls if n in ('force', 'force_ai_estimate'))
        return ended, forced

    def counters(self):
        return struct.unpack('<2I', bytes(self.u.mem_read(self.stats, 8)))


def humans(*rows):
    return [(pid, 0, state, state) for pid, state in rows]


@unittest.skipUnless(AVAILABLE, 'Unicorn 2.1.4 is required (the R2 server comes from frozen_builds)')
class FirstHumanEndsRace(unittest.TestCase):
    def run_case(self, patched, rows, finisher, ai_flag=0, setup=None, only_1_51=True):
        w = World(image(patched, only_1_51)); w.racers(rows, ai_flag)
        if setup: setup(w)
        result = w.on_racer_state(finisher)
        self.assertEqual(w.esp_after, STACK + 8)                     # ret 4, Stack ausgeglichen
        self.assertEqual(w.saved, (0x1B1B1B1B, 0x1E1E1E1E, 0x1D1D1D1D, 0x1F1F1F1F))
        return w, result

    def test_finding_original_waits_for_every_human(self):
        w, (ended, forced) = self.run_case(False, humans((0, 7), (1, 6)), 0)
        self.assertEqual((ended, forced), (False, []))
        self.assertIn('hurry_message', [n for n, _, _ in w.calls])  # nur HurryTimer gesetzt ...
        self.assertEqual(struct.unpack('<f', bytes(w.u.mem_read(w.mgr + 0x5D0, 4)))[0], HURRY)
        # ... den 13D6820 nur in GameMode CareerMode (1) herunterzaehlt; Story-Server laeuft mit 2.
        self.assertEqual(w.pe.read(0x13D68E5, 6), bytes.fromhex('83780401756c'))

    def test_original_ends_when_last_human_finishes_or_solo(self):
        self.assertEqual(self.run_case(False, humans((0, 7)), 0)[1], (True, []))
        self.assertEqual(self.run_case(False, humans((0, 7), (1, 7)), 1)[1], (True, []))

    def test_fix_first_human_ends_race_for_two_to_four(self):
        for n in (2, 3, 4):
            with self.subTest(n=n):
                rows = humans((0, 7), *[(i, 6) for i in range(1, n)])
                w, result = self.run_case(True, rows, 0)
                self.assertEqual(result, (True, list(range(1, n))))
                self.assertEqual(w.counters(), (1, 0))

    def test_fix_any_human_can_be_first_and_ids_are_free(self):
        self.assertEqual(self.run_case(True, humans((3, 6), (9, 7)), 9)[1], (True, [3]))

    def test_fix_ai_racers_follow_native_force_end(self):
        rows = humans((0, 7), (1, 6)) + [(5, 1, 6, 6), (6, 1, 7, 7)]
        self.assertEqual(self.run_case(True, rows, 0)[1], (True, [1, 5]))
        w, _ = self.run_case(True, rows, 0, ai_flag=1)
        self.assertEqual([(n, a) for n, _, a in w.calls if n.startswith('force')], [('force', 1), ('force_ai_estimate', 5)])

    def test_fix_solo_same_as_original(self):
        for rows in (humans((0, 7)), humans((0, 7)) + [(4, 1, 6, 6)]):
            with self.subTest(rows=rows):
                self.assertEqual(self.run_case(True, rows, 0)[1], self.run_case(False, rows, 0)[1])

    def test_fix_stays_native_outside_its_window(self):
        rows = humans((0, 7), (1, 6))
        cases = {'no story context': lambda w: w.story(vtable=None),
                 'other context': lambda w: w.story(vtable=0x25B6D54),
                 'other challenge': lambda w: w.story(guid=OTHER),
                 'race not racing': lambda w: w.race_state(5),
                 'postrace already requested': lambda w: w.race_state(6, 7)}
        for name, setup in cases.items():
            with self.subTest(name):
                w, result = self.run_case(True, rows, 0, setup=setup)
                self.assertEqual(result, self.run_case(False, rows, 0, setup=setup)[1])
                self.assertEqual(result[1], [])
                self.assertEqual(w.counters(), (0, 1))

    def test_ai_or_unfinished_racer_never_triggers(self):
        # 13CC2D0 ruft den Check nur fuer Menschen in PostRace; KI in PostRace -> weder Fix noch Check.
        w, result = self.run_case(True, humans((0, 6), (1, 6)) + [(5, 1, 7, 7)], 5)
        self.assertEqual(result, (False, [])); self.assertEqual(w.counters(), (0, 0))

    def test_all_story_variant_accepts_other_challenge(self):
        setup = lambda w: w.story(guid=OTHER)
        _, result = self.run_case(True, humans((0, 7), (1, 6)), 0, setup=setup, only_1_51=False)
        self.assertEqual(result, (True, [1]))


class PatchShape(unittest.TestCase):
    def test_only_site_header_and_new_sections_change(self):
        raw = server_raw(); patched, info = fix.patch_server(raw)
        old, new = PE32(raw), PE32(patched)
        code = next(s for s in new.sections if s['name'] == '.racefin')
        self.assertEqual(new.base + code['rva'], info['code'])
        self.assertEqual(new.read(info['code'], code['virtual_size']), fix.make_code(info['code'], info['stats']))
        self.assertEqual(new.read(fix.SITE, 5), fix.call_bytes(fix.SITE, info['code']))
        site = old.offset(fix.SITE)
        diff = [i for block in range(0, len(raw), 0x1000) if raw[block:block + 0x1000] != patched[block:block + 0x1000]
                for i in range(block, min(block + 0x1000, len(raw))) if raw[i] != patched[i]]
        self.assertTrue(diff and all(i < 0x1000 or site <= i < site + 5 for i in diff))
        self.assertTrue(len(patched) > len(raw))
        with self.assertRaises(ValueError):
            fix.patch_server(patched)


class ExperimentServer(unittest.TestCase):
    """0.7.15-EXPERIMENT 7ff97db8 (installiert seit 26.11. 22:19) traegt .racefin schon: kein zweites Patchen."""
    def test_experiment_already_carries_racefin(self):
        x = frozen_builds.image(frozen_builds.EXPERIMENT_0715['server'])
        pe = PE32(x)
        self.assertIn('.racefin', [s['name'] for s in pe.sections])
        self.assertEqual(pe.read(fix.SITE, 1), b'\xe8')
        with self.assertRaisesRegex(ValueError, 'already carries .racefin'):
            fix.patch_server(x)


if __name__ == '__main__':
    unittest.main()
