"""TRY AGAIN im Checkpoint-Rennen nach Code 1 (Claude 08.12.2026 nachts, offline). Unicorn auf ECHTEN Bytes.

Server (Original 198c0d47, an diesen Stellen gleich mit dem installierten 57479c86):
- RaceEntity 13E34C0 mit echtem 13CA330 / 13C75D0 / 1028700 / 4FE260: der Wechsel nach PostRace (setState 13E3390,
  feuert OnRaceStateChanged -> Gate -> OnPostRace -> Challenge GameplayComplete) kommt erst, wenn JEDER Client den
  Race-State bestaetigt hat UND jeder aktive Racer State 7 hat. Stub nur 13E3390 (Protokoll).
- finishRacer 13E8300(id, forced=1) echt: Zielzeit +10 und als einziger Weg zum Client das Ghost-Bit 0x10.
Client (R2 dbf5aa0b, 0.7.14 56dfa7c9, installiert 0.7.17 5507e4f9):
- Challenge-Dispatcher ab 99371C (GameplayComplete) + 991150 + 98D300 + 98CD60 und der Ghost-Empfang Bit 0x10
  999F40 echt. Stubs: Regeltyp 8D2140 (=1), RuleSet 8D20C0, lokaler Spieler F26530, Rennmodus 84ABA0, Ereignis
  44BEF0, UI E79CA0, 863210, Sortierung 998010.
- Reihenfolge: GameplayComplete vor Bit 0x10 -> TRY AGAIN, danach -> Sieg (nativ). Mit checkpoint_tryagain_fix an 991237
  gewinnt jeder, dessen Team-Konto > 0 ist; echte Niederlagen bleiben nativ.

PYTHONPATH="outputs/test-libs;." python -m unittest test_checkpoint_tryagain_fix
"""
import hashlib
import struct
import unittest
import uuid
from pathlib import Path

from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_MEM_UNMAPPED
from unicorn.x86_const import *

import checkpoint_tryagain_fix as m
from pe_image_readonly import PE32
from team_finish_dynamic_adapter import PLAYER_VTABLE

ROOT = Path(__file__).resolve().parent
GAME = Path(r'X:\EA Games\Need for Speed The Run\Need for Speed The Run')
CLIENT_INSTALLED, SERVER_INSTALLED = GAME / 'Need For Speed The Run.exe', GAME / 'NFSTR_Server.exe'
SERVER_ORIGINAL = ROOT / 'backups/NFSTR_Server.exe.headless-original'
HEAP, STACK, RET, FIX = 0x5000000, 0x7000000, 0x6000000, 0x7100000
LOG = RET + 0x800
EV_WIN, EV_FAIL = 0x0CED00B4, 0xAA84CDC6
HOST, GAST, BOT = 1, 0, 2                  # live: Gaeste verbinden zuerst, HOST hat ID 1
_CLIENTS, _SERVERS = {}, {}


def clients():
    if not _CLIENTS:
        try:
            from test_dnf151_client_result import images
            _CLIENTS.update(images())
        except Exception:  # noqa: BLE001 - Bauweg fehlt: dann nur der installierte Client
            pass
        try:                                       # 08.12.: v0.7.18-TEST is installed now; these tests keep the 0.7.17-TEST client 5507e4f9 (frozen_builds)
            import frozen_builds
            _CLIENTS['inst'] = frozen_builds.image('5507e4f9')
        except unittest.SkipTest:
            pass
        if not _CLIENTS:
            raise unittest.SkipTest('kein Client-Image')
    return _CLIENTS


def servers():
    if not _SERVERS:
        if SERVER_ORIGINAL.is_file():
            _SERVERS['orig'] = SERVER_ORIGINAL.read_bytes()
        if SERVER_INSTALLED.is_file():
            _SERVERS['inst'] = SERVER_INSTALLED.read_bytes()
        if 'orig' not in _SERVERS:
            raise unittest.SkipTest('Original-Server fehlt')
    return _SERVERS


def f(x): return struct.pack('<f', x)


class Emu:
    def __init__(self, raw, code_pages):
        pe = self.pe = PE32(bytes(raw))
        u = self.u = Uc(UC_ARCH_X86, UC_MODE_32)
        for page, size in code_pages:
            u.mem_map(page, size)
            for s in pe.sections:
                lo = pe.base + s['rva']; hi = lo + s['size']
                a, b = max(lo, page), min(hi, page + size)
                if a < b:
                    u.mem_write(a, pe.read(a, b - a))
        for base, size in ((HEAP, 0x20000), (STACK, 0x10000), (RET, 0x1000)):
            u.mem_map(base, size)
        u.mem_write(RET, b'\xf4')
        self.bad = []
        u.hook_add(UC_HOOK_MEM_UNMAPPED, lambda uc, acc, addr, size, val, ud: self.bad.append(hex(addr)) and False)

    def map(self, page, size=0x1000):
        self.u.mem_map(page, size)

    def w(self, at, fmt, *v): self.u.mem_write(at, struct.pack(fmt, *v))
    def r(self, at, fmt): return struct.unpack(fmt, bytes(self.u.mem_read(at, struct.calcsize(fmt))))

    def call(self, at, args=b'', ecx=0, pop=0, count=200000):
        u = self.u; sp = STACK + 0x8000
        u.mem_write(sp, struct.pack('<I', RET) + args)
        u.reg_write(UC_X86_REG_ESP, sp); u.reg_write(UC_X86_REG_ECX, ecx)
        u.emu_start(at, 0, count=count)
        assert u.reg_read(UC_X86_REG_EIP) == RET + 1, (hex(u.reg_read(UC_X86_REG_EIP)), self.bad)
        assert u.reg_read(UC_X86_REG_ESP) == sp + 4 + pop, hex(u.reg_read(UC_X86_REG_ESP))
        return u.reg_read(UC_X86_REG_EAX)


# ================================================================ Server
class ServerPoll:
    """RaceEntity 13E34C0: Wunsch +BC, aktuell +B8. Clients als Knoten im Baum [mgr+30] (+C ID, +10 bestaetigter
    Race-State), Racer in [mgr+56C..570] (+18 State, +1C Wunsch)."""
    def __init__(self, raw, acked, racers, desired=7, current=6):
        e = self.e = Emu(raw, [(0x13E3000, 0x1000), (0x13CA000, 0x1000), (0x13C7000, 0x1000), (0x1028000, 0x1000),
                               (0x4FE000, 0x1000)])
        e.map(0x28E5000)
        e.u.mem_write(0x13E3390, b'\x8b\x44\x24\x04\xa3' + struct.pack('<I', LOG) +
                      b'\xff\x05' + struct.pack('<I', LOG + 4) + b'\xc2\x04\x00')        # setState: Protokoll
        mgr = HEAP + 0x1000; e.w(0x28E5C90, '<I', mgr)
        head = mgr + 0x30; nodes = [HEAP + 0x2000 + 0x40 * i for i in range(len(acked))]
        for n, (pid, state) in zip(nodes, acked):
            e.w(n + 0xC, '<II', pid, state)
        if not 1 <= len(nodes) <= 4:
            raise ValueError('1 bis 4 Clients')

        def link(lo, hi, parent):
            if lo >= hi:
                return 0
            mid = (lo + hi - 1) // 2
            node = nodes[mid]
            right = link(mid + 1, hi, node)
            left = link(lo, mid, node)
            e.w(node, '<III', right, left, parent)
            return node

        root = link(0, len(nodes), head)
        e.w(head, '<III', nodes[-1], nodes[0], root)
        e.w(mgr + 0x58C, '<II', HEAP + 0x3000, HEAP + 0x3000)                          # niemand ausgenommen
        ptrs = []
        for i, (state, want) in enumerate(racers):
            ri = HEAP + 0x4000 + 0x40 * i; e.w(ri + 0x18, '<II', state, want); ptrs.append(ri)
        e.u.mem_write(HEAP + 0x5000, b''.join(struct.pack('<I', p) for p in ptrs))
        e.w(mgr + 0x56C, '<II', HEAP + 0x5000, HEAP + 0x5000 + 4 * len(ptrs))
        self.this = HEAP + 0x6000; e.w(self.this + 0xB8, '<II', current, desired)

    def run(self):
        self.e.call(0x13E34C0, ecx=self.this)
        state, calls = self.e.r(LOG, '<II')
        return state if calls else None


def server_forced_finish(raw, records, pid, forced=1, race_time=141.101):
    """13E8300 echt (Sortierung 998010 echt). Protokolliert Ghost-Bits (1845A00), Ereignisse (448C60), Nachrichten."""
    stubs = {0x13C73A0: b'\xb8' + struct.pack('<I', HEAP + 0xA000) + b'\xc2\x04\x00',
             0x134D810: b'\xc2\x20\x00', 0x448B20: b'\xc3', 0x4DC790: b'\xc3', 0x461E70: b'\xc3',
             0x448C60: b'\xff\x05' + struct.pack('<I', LOG + 0x10) + b'\xc2\x04\x00',
             0x22646D0: b'\xc3', 0x4F1D80: b'\xff\x05' + struct.pack('<I', LOG + 0x14) + b'\xc2\x04\x00',
             0x1845A00: b'\x8b\x44\x24\x04\x09\x05' + struct.pack('<I', LOG + 0x18) + b'\xc2\x04\x00'}
    e = Emu(raw, [(0x7F0000, 0x40000), (0x989000, 0x11000), (0x13E8000, 0x1000)])
    for page in sorted({a & ~0xFFF for a in stubs}):
        e.map(page)
    for at, code in stubs.items():
        e.u.mem_write(at, code)
    e.map(0x28E5000); e.map(0x28A3000)
    mgr, race, players = HEAP + 0x6000, HEAP + 0xB000, HEAP + 0x6400
    e.w(0x28E5C90, '<I', mgr); e.w(mgr + 0x5AC, '<I', race); e.w(race + 0xC0, '<f', race_time)
    e.w(0x28A3220, '<I', players); e.w(players + 0xA4, '<I', HEAP + 0x6800)
    e.w(HEAP + 0x6800, '<4I', HEAP + 0x7000, HEAP + 0x7100, HEAP + 0x7200, HEAP + 0x7300)
    e.w(0x28A31FC, '<I', HEAP + 0x7400)
    this, arr = HEAP + 0x200, HEAP + 0x1000
    e.u.mem_write(arr, b''.join(struct.pack('<IfIIff', *r) for r in records))
    e.w(this + 0xB8, '<II', arr, arr + 24 * len(records))
    e.call(0x13E8300, struct.pack('<II', pid, forced), ecx=this, pop=8)
    rows = {r[0]: (round(r[1], 3), r[2], round(r[4], 3)) for r in
            (struct.unpack_from('<IfIIff', bytes(e.u.mem_read(arr, 24 * len(records))), 24 * i)
             for i in range(len(records)))}
    events, messages, dirty = e.r(LOG + 0x10, '<III')
    return rows, events, messages, dirty


# ================================================================ Client
class ClientEnd:
    """Ein Client am Rennende. records: (id, bank, cps, finish) wie in der Client-Liste [ent+8C..90]."""
    def __init__(self, raw, local, records, humans=(GAST, HOST), story=True, fix=False, placed=None):
        pages = [(0x98C000, 0x2000), (0x991000, 0x1000), (0x993000, 0x1000), (0x998000, 0x3000)]
        if placed:                                  # schon gepatchtes Image: Ersatz und Zaehler aus dem Image selbst
            pages += [(placed['getter'] & ~0xFFF, 0x1000), (placed['stats'] & ~0xFFF, 0x1000)]
        e = self.e = Emu(raw, pages)
        u = e.u
        for page in (0x84A000, 0x44B000, 0x8D2000, 0xF26000, 0xE79000, 0x863000, 0x2882000, 0x2888000):
            e.map(page)
        self.ent, self.lp, ui, mode = HEAP + 0x8000, HEAP + 0x3000, HEAP + 0xC000, HEAP + 0x800
        stub = RET + 0x200
        u.mem_write(stub, b'\xb8' + struct.pack('<I', local) + b'\xc3')                      # vt+10: lokale ID
        e.w(self.lp, '<I', HEAP + 0x3100); e.w(HEAP + 0x3100 + 0x10, '<I', stub)
        u.mem_write(self.lp + 0x260, b'\0'); e.w(self.lp + 0x334, '<I', local)
        u.mem_write(0x8D2140, b'\xb8\x01\x00\x00\x00\xc3')                                    # Regeltyp 1 Checkpoint
        u.mem_write(0x8D20C0, b'\xb8' + struct.pack('<I', self.ent) + b'\xc3')
        u.mem_write(0xF26530, b'\xb8' + struct.pack('<I', self.lp) + b'\xc3')
        u.mem_write(0x84ABA0, b'\xb8' + struct.pack('<I', mode) + b'\xc3')
        u.mem_write(0x44BEF0, b'\x8b\x44\x24\x04\xa3' + struct.pack('<I', LOG + 4) + b'\xc2\x04\x00')
        u.mem_write(0xE79CA0, b'\xb8' + struct.pack('<I', ui) + b'\xc3')
        u.mem_write(0x863210, b'\xc3'); u.mem_write(0x998010, b'\xc3')
        e.w(ui, '<I', ui + 0x100)                                                             # UI: +54/+58/+60
        for off, ret in ((0x54, 0x10), (0x58, 0x0C), (0x60, 0x08)):
            at = RET + 0x300 + off; u.mem_write(at, b'\xc2' + struct.pack('<H', ret)); e.w(ui + 0x100 + off, '<I', at)
        succ, fail = RET + 0x100, RET + 0x140                                                 # Rennmodus VT+28/+2C
        u.mem_write(succ, b'\xc7\x05' + struct.pack('<II', LOG, 1) + b'\xc3')
        u.mem_write(fail, b'\xc7\x05' + struct.pack('<II', LOG, 2) + b'\xc3')
        e.w(mode, '<I', mode + 0x40); e.w(mode + 0x40 + 0x28, '<II', succ, fail)
        e.w(0x288239C, '<I', HEAP + 0x700)
        e.w(0x28824F8, '<I', HEAP + 0x900); e.w(HEAP + 0x900 + 0x30, '<I', HEAP + 0x980)     # Rennkomponente
        lvl = HEAP + 0xA00; e.w(0x28824E8, '<I', lvl)                                          # Story-Challenge
        e.w(lvl + 0x10, '<I', HEAP + 0xB10); u.mem_write(HEAP + 0xB00, uuid.UUID(int=0x82005267).bytes)
        net = HEAP + 0xC00; e.w(0x2888F7C, '<I', net)
        u.mem_write(net + 8, bytes([0 if story else 1])); e.w(net + 0xA4, '<I', 3)
        players, table = HEAP + 0xD000, HEAP + 0xD800
        e.w(0x2888F78, '<I', players); e.w(players + 8, '<I', 4); e.w(players + 0xC0, '<I', table)
        for i in range(4):
            kind = 0 if i in humans else (1 if i == BOT else None)
            if kind is None:
                continue
            p = HEAP + 0xE000 + 0x400 * i
            e.w(table + 4 * i, '<I', p); e.w(p, '<I', PLAYER_VTABLE); e.w(p + 0x334, '<I', i)
            u.mem_write(p + 0x260, bytes([kind]))
        self.this = HEAP + 0x100; data, asset = HEAP + 0x300, HEAP + 0x500                   # Challenge 2.1
        e.w(self.this + 0x14, '<I', data); e.w(self.this + 0x4C, '<I', 0)
        e.w(data + 0x60, '<I', asset); u.mem_write(data + 0x6F, b'\0')
        e.w(asset + 0x28, '<I', 0); e.w(asset + 0x88, '<I', 1)                                 # GameplayType Race
        self.arr = HEAP + 0x9000; self.n = len(records)
        u.mem_write(self.arr, b''.join(struct.pack('<IfIIff', pid, bank, cps, 0, fin, 35.0)
                                       for pid, bank, cps, fin in records))
        e.w(self.ent + 0x8C, '<II', self.arr, self.arr + 24 * len(records))
        self.stats = placed['stats'] if placed else None
        if fix:                                     # checkpoint_tryagain_fix im Emulator an 991237 einhaengen
            e.map(FIX, 0x2000)
            if fix == 'v2':                         # Vergleich: .teamcp v2 aus checkpoint_coop_finish (Buchstabe D)
                from checkpoint_coop_finish import make_checkpoint_team_getter_v2
                u.mem_write(FIX, make_checkpoint_team_getter_v2(FIX, FIX + 0x1000))
            else:
                u.mem_write(FIX, m.make_code(FIX, FIX + 0x1000))
            self.stats = FIX + 0x1000
            u.mem_write(m.SITE, m.call_bytes(m.SITE, FIX))

    def ghost_finish(self, pid, bank, cps, finish, index=1):
        """Ghost-Bit 0x10 kommt an: 999F40(id, Index, Checkpoints, Konto, Zielzeit), wie 99B266 es ruft."""
        self.e.call(0x999F40, struct.pack('<IIIff', pid, index, cps, bank, finish), ecx=self.ent, pop=0x14)
        return self

    def rows(self):
        raw = bytes(self.e.u.mem_read(self.arr, 24 * self.n))
        return {r[0]: (round(r[1], 3), r[2], round(r[4], 3)) for r in
                (struct.unpack_from('<IfIIff', raw, 24 * i) for i in range(self.n))}

    def gameplay_complete(self):
        """Server-Ereignis GameplayComplete: 9933F0 ab dem Fall 99371C, mit dessen Rahmen (edi, esi, 0xA0, ret, arg)."""
        u = self.e.u; sp = STACK + 0x8000
        u.mem_write(sp, struct.pack('<II', 0xEDEDEDED, 0x5E5E5E5E))
        u.mem_write(sp + 8 + 0xA0, struct.pack('<II', RET, 0x12345678))
        u.reg_write(UC_X86_REG_ESP, sp); u.reg_write(UC_X86_REG_ESI, self.this)
        for reg in (UC_X86_REG_EBX, UC_X86_REG_EBP):
            u.reg_write(reg, 0x0B0B0B0B)
        u.emu_start(0x99371C, 0, count=20000)
        assert u.reg_read(UC_X86_REG_EIP) == RET + 1, (hex(u.reg_read(UC_X86_REG_EIP)), self.e.bad)
        assert u.reg_read(UC_X86_REG_ESP) == sp + 8 + 0xA0 + 8
        assert u.reg_read(UC_X86_REG_EBX) == 0x0B0B0B0B and u.reg_read(UC_X86_REG_EBP) == 0x0B0B0B0B
        result = self.e.r(self.this + 0x4C, '<I')[0]
        mode_call, event = self.e.r(LOG, '<II')
        return dict(result=result, mode={1: 'success', 2: 'fail'}.get(mode_call), event=event)

    def counters(self):
        return dict(zip(('presumed', 'had_data', 'native'), self.e.r(self.stats, '<III')))


WIN = dict(result=1, mode='success', event=EV_WIN)
TRY_AGAIN = dict(result=3, mode='fail', event=EV_FAIL)


def before_ghost():
    """Live 02.12. Lauf 1 kurz vor dem Ziel (beide 4 Checkpoints): Client-Liste ohne Zielzeiten."""
    return [(HOST, 63.802, 4, 0.0), (GAST, 64.202, 4, 0.0)]


# ================================================================ Tests
class Code(unittest.TestCase):
    def test_native_code_identical_in_all_clients(self):
        imgs = clients(); ref = PE32(next(iter(imgs.values())))
        for name, raw in imgs.items():
            pe = m.check_anchors(raw)
            for va, n in ((0x991150, 0x168), (0x98D300, 0x46), (0x98CD60, 0x53), (0x9936CD, 0x6E),
                          (0x999F40, 0x140), (0x98D100, 0x5B)):
                self.assertEqual(pe.read(va, n), ref.read(va, n), (name, hex(va)))

    def test_single_paths(self):
        """991150 hat nur den Aufrufer 99371E (GameplayComplete); +10 schreibt am Client nur 999F40 (Bit 0x10, einziger
        Aufrufer 99B266 im Ghost-Empfang) und der Listen-Neubau von Bit 4 (mit 0)."""
        if 'inst' not in clients():
            self.skipTest('installierter Client fehlt')
        import sys
        sys.path.insert(0, str(ROOT / 'outputs/night-20261208'))
        try:
            import cdis_tool as t
        except ImportError:
            self.skipTest('cdis_tool fehlt')
        self.assertEqual(t.xrefs('c', 0x991150), [('call', 0x99371E)])
        self.assertEqual(t.xrefs('c', 0x999F40), [('call', 0x99B266)])
        pe = PE32(clients()['inst'])
        self.assertEqual(pe.read(0x999F72, 5), bytes.fromhex('f30f114010'))          # movss [eax+10], xmm0
        self.assertEqual(pe.read(0x99B166, 10), bytes.fromhex('f30f7e44242c660fd640'))  # Bit 4: +10/+14 aus Nullen


class ServerGate(unittest.TestCase):
    """GameplayComplete feuert der Server erst nach PostRace; PostRace kommt erst nach einer vollen Runde zu den Clients."""
    def each(self):
        for name, raw in servers().items():
            yield name, raw

    def test_waits_for_race_state_ack_of_every_client(self):
        for name, raw in self.each():
            p = ServerPoll(raw, acked=[(GAST, 6), (HOST, 7)], racers=[(7, 7), (7, 7)])
            self.assertIsNone(p.run(), name)

    def test_waits_for_forced_racer_confirmation(self):
        for name, raw in self.each():
            p = ServerPoll(raw, acked=[(GAST, 7), (HOST, 7)], racers=[(7, 7), (6, 7)])   # GAST: Wunsch 7, noch 6
            self.assertIsNone(p.run(), name)

    def test_postrace_when_everybody_confirmed(self):
        for name, raw in self.each():
            p = ServerPoll(raw, acked=[(GAST, 7), (HOST, 7)], racers=[(7, 7), (7, 7)])
            self.assertEqual(p.run(), 7, name)
            p = ServerPoll(raw, acked=[(HOST, 7)], racers=[(7, 7), (0, 0)])               # inaktiver Racer zaehlt nicht
            self.assertEqual(p.run(), 7, name)


class ServerForcedFinish(unittest.TestCase):
    def test_forced_finish_reaches_client_only_as_ghost_bit_0x10(self):
        raw = servers()['orig']
        recs = [(HOST, 63.669, 4, 0, 141.035, 35.0), (GAST, 63.669, 4, 0, 0.0, 35.0)]
        rows, events, messages, dirty = server_forced_finish(raw, recs, GAST, forced=1)
        self.assertEqual(rows[GAST], (63.669, 4, 141.101))
        self.assertEqual(rows[HOST], (63.669, 4, 141.035))
        self.assertEqual(dirty, 0x10)                 # nur Bit 0x10 (ID, Konto, Checkpoints, Zielzeit je Satz)
        self.assertEqual(events, 1)                   # OnPlayerFinished (Server: PlayerFinish -> State 7 fuer GAST)

    def test_forced_finish_without_bank_gives_zero(self):
        raw = servers()['orig']
        recs = [(HOST, 12.0, 5, 0, 95.0, 0.0), (GAST, -3.0, 2, 0, 0.0, 0.0)]
        rows, _, _, dirty = server_forced_finish(raw, recs, GAST, forced=1, race_time=95.5)
        self.assertEqual(rows[GAST], (-3.0, 2, 0.0))   # nativ (ohne Code 1): Verlust ist dort richtig
        self.assertEqual(dirty, 0x10)


class ClientOrderNative(unittest.TestCase):
    """Ohne Fix: das Ergebnis haengt nur davon ab, ob Bit 0x10 vor GameplayComplete angewendet wurde."""
    def each(self):
        for name, raw in clients().items():
            yield name, raw

    def test_run1_both_try_again(self):
        """02.12./07.12. Lauf 1: GameplayComplete vor Bit 0x10 -> TRY AGAIN bei HOST und GAST."""
        for name, raw in self.each():
            self.assertEqual(ClientEnd(raw, HOST, before_ghost()).gameplay_complete(), TRY_AGAIN, name)
            self.assertEqual(ClientEnd(raw, GAST, before_ghost()).gameplay_complete(), TRY_AGAIN, name)

    def test_run2_host_ghost_landed_gast_not(self):
        """07.12. Lauf 2: ein Ghost-Update fiel zwischen HOST-Ziel und Zwangsende (traegt nur die HOST-Zeit)."""
        for name, raw in self.each():
            for local, want in ((HOST, WIN), (GAST, TRY_AGAIN)):
                c = ClientEnd(raw, local, before_ghost()).ghost_finish(HOST, 63.669, 4, 141.035)
                self.assertEqual(c.gameplay_complete(), want, (name, local))

    def test_ghost_before_event_wins(self):
        """02.12. Lauf 2 und Solo: Bit 0x10 mit beiden Zielzeiten vor GameplayComplete -> Sieg bei beiden."""
        for name, raw in self.each():
            for local in (HOST, GAST):
                c = ClientEnd(raw, local, before_ghost())
                c.ghost_finish(HOST, 63.669, 4, 141.035, 1).ghost_finish(GAST, 63.669, 4, 141.101, 2)
                self.assertEqual(c.rows()[local][2] > 0, True)
                self.assertEqual(c.gameplay_complete(), WIN, (name, local))

    def test_same_records_read_two_seconds_later(self):
        """resultorder 17:21:49 zeigte genau diese Werte - zu spaet: das Urteil fiel schon beim Ereignis."""
        for name, raw in self.each():
            c = ClientEnd(raw, GAST, before_ghost())
            self.assertEqual(c.gameplay_complete(), TRY_AGAIN, name)
            c.ghost_finish(HOST, 63.669, 4, 141.035, 1).ghost_finish(GAST, 63.669, 4, 141.101, 2)
            self.assertEqual(c.rows(), {HOST: (63.669, 4, 141.035), GAST: (63.669, 4, 141.101)})
            self.assertEqual(c.gameplay_complete(), TRY_AGAIN, name)   # [this+4C] = 3 bleibt, kein zweites Urteil


class ClientFix(unittest.TestCase):
    def each(self):
        for name, raw in clients().items():
            yield name, raw

    def test_event_before_ghost_now_wins(self):
        for name, raw in self.each():
            for local in (HOST, GAST):
                c = ClientEnd(raw, local, before_ghost(), fix=True)
                self.assertEqual(c.gameplay_complete(), WIN, (name, local))
                self.assertEqual(c.counters(), dict(presumed=1, had_data=0, native=0), (name, local))
                self.assertEqual(c.rows()[local][2], 0.0)        # die Liste selbst bleibt unberuehrt

    def test_data_present_is_native(self):
        for name, raw in self.each():
            c = ClientEnd(raw, GAST, before_ghost(), fix=True).ghost_finish(GAST, 56.202, 2, 148.403, 2)
            self.assertEqual(c.gameplay_complete(), WIN, name)
            self.assertEqual(c.counters(), dict(presumed=0, had_data=1, native=0), name)

    def test_real_losses_stay_losses(self):
        for name, raw in self.each():
            # Zwangsende ohne Konto und ohne Mitspieler mit Zeit: Server sendet (-3, 0)
            c = ClientEnd(raw, GAST, before_ghost(), fix=True).ghost_finish(GAST, -3.0, 2, 0.0, 2)
            self.assertEqual(c.gameplay_complete(), TRY_AGAIN, name)
            self.assertEqual(c.counters()['native'], 1, name)
            # selbst ins Ziel mit abgelaufenem Konto: Server sendet (-2, Zeit)
            c = ClientEnd(raw, HOST, before_ghost(), fix=True).ghost_finish(HOST, -2.0, 4, 141.0, 1)
            self.assertEqual(c.gameplay_complete(), TRY_AGAIN, name)
            self.assertEqual(c.counters()['had_data'], 1, name)
            # Team-Zeit am Client abgelaufen (lokal auf 0 geklemmt), Zielzeit noch nicht da
            c = ClientEnd(raw, GAST, [(HOST, 0.0, 4, 0.0), (GAST, 0.0, 4, 0.0)], fix=True)
            self.assertEqual(c.gameplay_complete(), TRY_AGAIN, name)
            c = ClientEnd(raw, GAST, [(HOST, float('inf'), 4, 0.0), (GAST, float('inf'), 4, 0.0)], fix=True)
            self.assertEqual(c.gameplay_complete(), TRY_AGAIN, name)

    def test_no_own_record_stays_native(self):
        for name, raw in self.each():
            c = ClientEnd(raw, GAST, [(HOST, 63.8, 4, 141.035)], fix=True)
            self.assertEqual(c.gameplay_complete(), TRY_AGAIN, name)
            self.assertEqual(c.counters()['native'], 1, name)

    def test_guards(self):
        for name, raw in self.each():
            for kw in (dict(story=False), dict(humans=(GAST,)), dict(humans=(HOST,))):   # kein Story / ein Mensch
                c = ClientEnd(raw, GAST, before_ghost(), fix=True, **kw)
                self.assertEqual(c.gameplay_complete(), TRY_AGAIN, (name, kw))
                self.assertEqual(c.counters(), dict(presumed=0, had_data=0, native=1), (name, kw))
            c = ClientEnd(raw, BOT, [(BOT, 30.0, 4, 0.0)], fix=True)                      # Aufrufer ist Bot
            self.assertEqual(c.gameplay_complete(), TRY_AGAIN, name)
            c = ClientEnd(raw, 3, [(3, 30.0, 4, 0.0), (GAST, 30.0, 4, 0.0)], humans=(GAST, HOST, 3), fix=True)
            self.assertEqual(c.gameplay_complete(), WIN, name)                              # drei Menschen

    def test_earlier_decision_is_kept(self):
        for name, raw in self.each():
            c = ClientEnd(raw, GAST, before_ghost(), fix=True)
            c.e.w(c.this + 0x4C, '<I', 3)
            self.assertEqual(c.gameplay_complete(), dict(result=3, mode=None, event=0), name)
            self.assertEqual(c.counters(), dict(presumed=0, had_data=0, native=0), name)  # 991150 kehrt vorher zurueck


class TeamGetterV2(unittest.TestCase):
    """Reicht .teamcp v2 (make_checkpoint_team_getter_v2)? Nein: er nimmt nur einen Menschen-Satz mit +10 > 0. Ist noch
    KEIN Ziel-Update da (Lauf 1), gibt es keinen solchen Satz -> nativ -> TRY AGAIN bei beiden."""
    def test_run1_still_try_again(self):
        for name, raw in clients().items():
            for local in (HOST, GAST):
                c = ClientEnd(raw, local, before_ghost(), fix='v2')
                self.assertEqual(c.gameplay_complete(), TRY_AGAIN, (name, local))
                self.assertEqual(c.e.r(c.stats, '<I')[0], 0, (name, local))         # v2 hat nichts ersetzt

    def test_run2_helps_only_the_forced_one(self):
        for name, raw in clients().items():
            c = ClientEnd(raw, GAST, before_ghost(), fix='v2').ghost_finish(HOST, 63.669, 4, 141.035)
            self.assertEqual(c.gameplay_complete(), WIN, name)                       # nimmt den HOST-Satz
            self.assertEqual(c.e.r(c.stats, '<I')[0], 1, name)


def installed():
    raw = clients().get('inst')
    if raw is None:
        raise unittest.SkipTest('installierter Client fehlt')
    return raw


class PatchInAc26(unittest.TestCase):
    """Experiment-Bau: 0.7.17 (5507e4f9) hat nur noch einen freien Abschnittskopf -> Ersatz im Leerraum von .ac26tm."""
    def test_only_expected_bytes_change(self):
        raw = installed()
        patched, info = m.patch_in_ac26(raw)
        self.assertEqual(len(patched), len(raw))
        sec = m._section_headers(raw)
        tm, td = sec[b'.ac26tm'], sec[b'.ac26td']
        self.assertEqual((info['getter'], info['stats']), (tm['va'] + 0x80, td['va'] + 0x10))
        body = m.make_code(info['getter'], info['stats'])
        site = PE32(raw).offset(m.SITE, 5)
        allowed = set(range(tm['rp'] + 0x80, tm['rp'] + 0x80 + len(body))) | set(range(site, site + 5))
        allowed |= set(range(tm['header'] + 8, tm['header'] + 12)) | set(range(td['header'] + 8, td['header'] + 12))
        changed = {i for i in range(len(raw)) if raw[i] != patched[i]}
        self.assertTrue(changed <= allowed, sorted(hex(i) for i in changed - allowed)[:8])
        new = m._section_headers(patched)
        self.assertEqual(new[b'.ac26tm']['vs'], 0x80 + len(body))
        self.assertEqual(new[b'.ac26td']['vs'], 0x20)
        self.assertLessEqual(new[b'.ac26tm']['vs'], tm['rs'])
        self.assertEqual({k: (v['va'], v['rp'], v['rs']) for k, v in new.items()},
                         {k: (v['va'], v['rp'], v['rs']) for k, v in sec.items()})        # keine VA/Rohzeiger bewegt
        self.assertEqual(PE32(patched).read(m.SITE, 5), m.call_bytes(m.SITE, info['getter']))
        self.assertEqual(PE32(patched).read(tm['va'], 0x48), PE32(raw).read(tm['va'], 0x48))  # Code 2 unberuehrt
        with self.assertRaises(ValueError):
            m.patch_in_ac26(patched)                     # 991237 ist dann kein nativer CALL mehr

    def test_refuses_without_room_or_pair(self):
        raw = installed()
        sec = m._section_headers(raw)
        tm = sec[b'.ac26tm']
        busy = bytearray(raw); busy[tm['rp'] + 0x100] = 0x90
        with self.assertRaises(ValueError):
            m.patch_in_ac26(bytes(busy))
        grown = bytearray(raw); struct.pack_into('<I', grown, tm['header'] + 8, 0x90)
        with self.assertRaises(ValueError):
            m.patch_in_ac26(bytes(grown))
        for name, other in clients().items():
            if name != 'inst':
                with self.assertRaises(ValueError):      # R2/0.7.14 ohne Code-2-Paar
                    m.patch_in_ac26(other)

    def test_wiring_room(self):
        """Verdrahtung (08.12. nachts, echt): Wrapper-Eintrag 30 = ('2', 'call', 991237), Platz bis 0x800 / 0x40 = 32."""
        import experiment_switches as x
        hooks = x.CLIENT_HOOKS
        self.assertEqual(len(hooks), 31)
        self.assertLessEqual(len(hooks), x.INIT_OFFSET // x.ENTRY)
        self.assertEqual(hooks[30], ('2', 'call', m.SITE))
        self.assertEqual([h[2] for h in hooks].count(m.SITE), 1)
        self.assertEqual(hooks[28], ('2', 'jmp', 0x98CF9C))
        import altcode26_cooptmr_own_record as ac26
        self.assertEqual(ac26.SECTION_NAMES, m.HOST_SECTIONS)

    def test_patched_installed_client_end_to_end(self):
        """Emulation auf dem gepatchten 0.7.17-Image: CALL 991237 im Image, Ersatz und Zaehler in .ac26tm/.ac26td."""
        patched, info = m.patch_in_ac26(installed())
        for local in (HOST, GAST):
            c = ClientEnd(patched, local, before_ghost(), placed=info)
            self.assertEqual(c.gameplay_complete(), WIN, local)
            self.assertEqual(c.counters(), dict(presumed=1, had_data=0, native=0), local)
        c = ClientEnd(patched, GAST, before_ghost(), placed=info).ghost_finish(GAST, -3.0, 2, 0.0, 2)
        self.assertEqual(c.gameplay_complete(), TRY_AGAIN)
        self.assertEqual(c.counters(), dict(presumed=0, had_data=0, native=1))
        c = ClientEnd(patched, GAST, before_ghost(), story=False, placed=info)
        self.assertEqual(c.gameplay_complete(), TRY_AGAIN)
        self.assertEqual(ClientEnd(installed(), GAST, before_ghost()).gameplay_complete(), TRY_AGAIN)   # ohne Patch


_BUILDS = {}


def wired_build():
    """experiment_switches.client(0.7.14) im Speicher. Seit 08.12. nachts ist die Verdrahtung echt (client() nach dem
    '3'-Block: patch_in_ac26, CALL 991237 -> Wrapper-Eintrag 30); keine Datei wird geaendert."""
    if not _BUILDS:
        import experiment_switches as x
        base = clients().get('c0714')
        if base is None or hashlib.sha256(base).hexdigest() != x.CLIENT_0714:
            raise unittest.SkipTest('0.7.14-Client fehlt')
        out, rep = x.client(base)
        _BUILDS['base'] = base
        _BUILDS['wired'] = (out, rep, rep['tryagain'])
    return _BUILDS


class ExperimentBuildWiring(unittest.TestCase):
    """Gesamter Experiment-Bau mit simulierter Verdrahtung: alle spaeteren Schritte (Kopf-Umzug, spaetere Paare) laufen
    durch, kein zusaetzlicher Abschnitt, Wrapper '2' schaltet zwischen Ersatz und 98D300."""
    def test_build_composes_without_new_section(self):
        import experiment_switches as x
        b = wired_build()
        out, rep, placed = b['wired']
        self.assertNotIn('.cptry', [s['name'] for s in PE32(out).sections])
        self.assertEqual(len(rep['wrappers']), 31)
        w = rep['wrappers'][30]
        self.assertEqual((w['letter'], w['kind'], w['site'], w['fix'], w['off']),
                         ('2', 'call', hex(m.SITE), hex(placed['getter']), hex(m.NATIVE_GETTER)))
        pe = PE32(out)
        self.assertEqual(pe.read(m.SITE, 5), m.call_bytes(m.SITE, int(w['wrapper'], 16)))
        self.assertEqual(pe.read(placed['getter'], len(m.make_code(placed['getter'], placed['stats']))),
                         m.make_code(placed['getter'], placed['stats']))
        sec = m._section_headers(out)
        self.assertEqual(placed['getter'], sec[b'.ac26tm']['va'] + m.HOST_CODE_OFFSET)
        self.assertEqual([int(v['site'], 16) for v in rep['wrappers'][:30]], [h[2] for h in x.CLIENT_HOOKS[:30]])
        self.assertEqual(PE32(b['base']).read(m.SITE, 5), m.call_bytes(m.SITE, m.NATIVE_GETTER))

    def test_wrapper_2_switches(self):
        try:
            from test_experiment_switches import Machine
        except Exception as exc:  # noqa: BLE001
            self.skipTest('Machine fehlt: %s' % exc)
        out, rep, placed = wired_build()['wired']
        w = rep['wrappers'][30]
        for env, want in ((None, placed['getter']), ('', placed['getter']), ('3X', placed['getter']),
                          ('2', m.NATIVE_GETTER), ('x23', m.NATIVE_GETTER)):
            mach = Machine(out, '.expsw', '.expswd', env, [placed['getter'], m.NATIVE_GETTER])
            stopped, before, after, desp, stack = mach.run(int(w['wrapper'], 16))
            self.assertEqual(stopped, want, env)
            self.assertEqual((before, desp), (after, 0), env)

    def test_built_image_end_to_end(self):
        out, rep, placed = wired_build()['wired']
        for local in (HOST, GAST):
            c = ClientEnd(out, local, before_ghost(), placed=placed)
            c.e.u.mem_write(m.SITE, m.call_bytes(m.SITE, placed['getter']))   # Wrapper '2' an (oben getrennt geprueft)
            self.assertEqual(c.gameplay_complete(), WIN, local)
            self.assertEqual(c.counters(), dict(presumed=1, had_data=0, native=0), local)
        self.assertEqual(ClientEnd(installed(), GAST, before_ghost()).gameplay_complete(), TRY_AGAIN)   # ohne Patch


class Patch(unittest.TestCase):
    def test_patch_layout(self):
        done = 0
        for name, raw in clients().items():
            try:
                patched, info = m.patch_client(raw)
            except ValueError as exc:
                if 'section-header' in str(exc) and name == 'inst':   # 0.7.17: nur ein Kopf frei -> patch_in_ac26
                    continue
                raise
            done += 1
            pe = PE32(patched)
            self.assertEqual(pe.read(m.SITE, 5), m.call_bytes(m.SITE, info['getter']), name)
            self.assertEqual(pe.read(info['getter'], len(m.make_code(info['getter'], info['stats']))),
                             m.make_code(info['getter'], info['stats']), name)
            self.assertEqual(info['off'], m.NATIVE_GETTER)
            sec = {s['name']: s for s in pe.sections}
            self.assertEqual(sec['.cptryd']['virtual_size'], m.STATS_SIZE, name)
            old = PE32(raw)
            for va, n in ((0x991150, 0xE7), (0x99123C, 0x7C)):
                self.assertEqual(pe.read(va, n), old.read(va, n), name)                # sonst nichts geaendert
            with self.assertRaises(ValueError):
                m.patch_client(patched)
            self.assertFalse(info['gameplay_verified'])
        self.assertGreater(done, 0)

    def test_code_is_small_and_position_bound(self):
        a, b = m.make_code(0x2C00000, 0x2C01000), m.make_code(0x2D00000, 0x2D01000)
        self.assertLess(len(a), 0x200)
        self.assertEqual(len(a), len(b))
        self.assertNotIn(bytes.fromhex('0f28'), a)          # keine SSE-Bewegung (movaps)
        self.assertNotIn(bytes.fromhex('f30f'), a)          # keine skalaren SSE-Befehle (movss/comiss-Praefix)


if __name__ == '__main__':
    unittest.main()
