"""SERVER: story input locks (InputRestriction) only for the player who triggered them (Claude 25.11.2026, offline).

Atlas finding 7 (MISSIONS-ATLAS-KAMPAGNE.md, report ATLAS-TELEPORTS-SPERREN-2026-11-25.md section 3).

Data [D] (mrally2 XML, every InputRestrictionEntityData of the story levels): the mid-race scene locks lock throttle,
brake and steering (Throttle/Strafe/Brake/Yaw = False) and all have ApplyRestrictionsToSpecificPlayer = False:
  3.3  a5776657  sm_3_3_sec1 police chase start   Activate <- SimpleAreaTrigger 0195d44e OnEnter (Server, RunOnce)
  3.3  c24a062b  sm_3_3_sec4 supercar pulled over  Activate <- SimpleAreaTrigger f5b5bc25 OnEnter (Server, RunOnce)
  12.2 62e5ff26  sm_12_2_sec1 init cop chase      Activate <- SimpleAreaTrigger 02edb621 OnEnter (Server, RunOnce)
  12.32 9184c499 sm_12_32 cop chase init          Activate <- SimpleAreaTrigger 06ba7276 OnEnter (Server, every entry)
  2.5  ec3a0a2b  sm_2_5 rival knockout 2          Activate <- Delay 4e865d95 (Server) <- trigger d286f56d
  Release: Deactivate <- EventSync Out (Server; the EventSync fires a plain event per client report).
  Not covered: 13.4 b43299c8 (Activate from an EventSync = plain event, no player to pick) and the non-driving locks
  (Throttle/Yaw = True: sm_14 pursuit, 3.51, 10.3, 11.4, 13.41) which keep the car drivable.
The same triggers send the AI takeover and the scene as NetworkedClient to every client (atlas finding 1). The
per-player client gate for those is takeover_gate_table_adapter (rows for 2.5, 3.3, 12.2, 12.32). Without this server
fix a partner far behind would keep his own control there but still lose throttle, brake and steering.

Code [C] (ServerInputRestrictionEntity, VT 259D728, onEvent slot +0C = 1356810; client and server images identical
at these bytes: R2 d4568513 / dbf5aa0b, 0.7.14 d6c61db3 / 56dfa7c9):
  1356829 ebx = this, edx = data [ebx+14], ecx = 0
  1356831 cmp byte [edx+60], cl   ; ApplyRestrictionsToSpecificPlayer
  1356834 je 1356870              ; 0 -> ecx stays 0
  1356836 ...                     ; 1 -> ecx = player of a player event ([[esi+18]]-8), else 0
  1356870 event switch: Activate 0xDEAA09DC: ecx ? 1354C20(ecx) (lock that player) : 13564C0(1) (lock every player
          of the player list [[28A3220]+78..7C] with [p+260] == 0); Deactivate 0x72F6CC1D: ecx ? 1353070(ecx) :
          13564C0(0) (unlock all; 1353070 only removes players that are in the entity's own list [+24..+28]).
Fix: the 5 bytes at 1356831 become `jmp stub` (own sections .ipl/.ipld). Stub (registers, flags of the native
continuation not needed: both targets recompute them):
  flag set                                   -> jmp 1356836 (native specific path, untouched)
  flag clear, MODE bit 1, ServerStoryModeContext [28E5C80] with VT 25B6D50, current challenge C = [ctx+10] != 0,
  entity data GUID ([data-10h]) is a row of ROWS and C's GUID ([C-10h]) the row's challenge
                                             -> jmp 1356836 (as if ApplyRestrictionsToSpecificPlayer were True)
  otherwise                                  -> jmp 1356870 with ecx = 0 (native)
Effect: Activate from the trigger locks only the entering human. A Deactivate from the EventSync is no player event,
so the specific path yields ecx = 0 and unlocks everyone (same release time as native). An Activate without a
player (2.5 if its server Delay forwards a plain event) also yields ecx = 0: native, everyone. Fail safe both ways.
Counters (.ipld): MODE, CALLS (flag clear), SWITCHED, WRONG_CHAL, NO_CTX, per row HITS.
Not live-tested, not in the package. Experiment letter proposal: I (MODE = 0 -> native).
"""
import struct
import uuid
from checkpoint_humans_adapter import Code, story_guard
from pe_image_readonly import PE32

SITE = 0x1356831
SITE_BYTES = bytes.fromhex('384a60743a')          # cmp byte [edx+60],cl ; je 1356870
BEFORE = bytes.fromhex('8b531433c9')               # 1356829: mov edx,[ebx+14] ; 135682E: xor ecx,ecx (5 bytes)
AFTER = bytes.fromhex('85f67434')                  # 1356836: test esi,esi ; je 135686E
SPECIFIC, ALL = 0x1356836, 0x1356870
ONEVENT, VTABLE_SLOT = 0x1356810, 0x259D734        # VT 259D728 +0C
ACTIVATE_ONE, ACTIVATE_ALL, DEACTIVATE_ONE = 0x1354C20, 0x13564C0, 0x1353070
EV_ACTIVATE, EV_DEACTIVATE = 0xDEAA09DC, 0x72F6CC1D
CODE_SECTION, DATA_SECTION = b'.ipl', b'.ipld'
U = uuid.UUID
CHALLENGES = {
    '2.5': U('a50adedb-c5ac-4489-9917-087d9e8ceb69'),
    '3.3': U('9a6fd91f-70cd-4876-8d03-413064286eb4'),
    '12.2': U('5a5439cf-6b96-44fb-b3e8-a703279d60b4'),
    '12.32': U('08db30ef-5035-44a7-89ec-d0207d2e5fcd'),
}
# (label, InputRestriction entity data GUID, activating trigger, partition)
ROWS = (
    ('3.3', U('a5776657-8b0f-4925-b3f7-0740d453700b'), '0195d44e', 'sm_3_3_sec1/layer1_sm_3_3_sec1_logic_schematic'),
    ('3.3', U('c24a062b-21fe-49fa-9de2-718366d5da4f'), 'f5b5bc25',
     'sm_3_3_sec4/layer3_sm_3_3_sec4_supercarpulledover_schematic'),
    ('12.2', U('62e5ff26-76f1-4894-84d8-69f7b00c4a93'), '02edb621',
     'sm_12_2_sec1/layer1_sm_12_2_sec1_initcopchase_schematic'),
    ('12.32', U('9184c499-e2f3-4d0f-8310-d0ccce595500'), '06ba7276', 'sm_12_32/layer13_sm_12_32_copchaseinit_schematic'),
    ('2.5', U('ec3a0a2b-4909-4b2c-8b08-9dd89d10376e'), 'd286f56d (via server Delay 4e865d95)',
     'sm_2_5_rivalknockout2/layer1_sm_2_5_rivalknockoutlogic_schematic'),
)
# stats layout (RW)
MODE, CALLS, SWITCHED, WRONG_CHAL, NO_CTX = 0, 4, 8, 0xC, 0x10
HITS = 0x20                                        # 4 bytes per row
STATS_SIZE = 0x40
MODE_ON = 1


def stats_init(mode=MODE_ON):
    return struct.pack('<I', mode) + bytes(STATS_SIZE - 4)


def make_code(base, stats, rows=None):
    rows = ROWS if rows is None else rows
    c = Code(base)

    def absolute(op, value):
        c.emit(op)
        c.data += struct.pack('<I', value)

    c.emit('807a6000'); c.branch('0f85', SPECIFIC)            # native flag set -> native specific path
    c.emit('9c60')                                             # pushfd; pushad
    absolute('ff05', stats + CALLS)
    absolute('f605', stats + MODE); c.emit('01'); c.branch('0f84', 'all')   # test byte [MODE],1
    story_guard(c, 'no_ctx')                                   # eax = ServerStoryModeContext (VT 25B6D50)
    c.emit('8b481085c9'); c.branch('0f84', 'no_ctx')           # ecx = current challenge
    for i, (_label, guid, _trig, _part) in enumerate(rows):
        nxt = 'next%d' % i
        for k, word in enumerate(struct.unpack('<4I', guid.bytes_le)):
            c.emit('817a%02x' % (0xF0 + 4 * k)); c.data += struct.pack('<I', word)   # cmp [edx-10+4k], data GUID
            c.branch('0f85', nxt)
        chal = CHALLENGES[_label]
        for k, word in enumerate(struct.unpack('<4I', chal.bytes_le)):
            c.emit('8179%02x' % (0xF0 + 4 * k)); c.data += struct.pack('<I', word)   # cmp [ecx-10+4k], challenge
            c.branch('0f85', 'wrong')
        absolute('ff05', stats + HITS + 4 * i)
        absolute('ff05', stats + SWITCHED)
        c.emit('619d'); c.branch('e9', SPECIFIC)               # per player: ecx = event player
        c.label(nxt)
    c.branch('e9', 'all')
    c.label('wrong')
    absolute('ff05', stats + WRONG_CHAL)
    c.branch('e9', 'all')
    c.label('no_ctx')
    absolute('ff05', stats + NO_CTX)
    c.label('all')
    c.emit('619d'); c.branch('e9', ALL)                        # popad restores ecx = 0 -> native 'every player'
    return c.finish()


def jmp_bytes(site, target):
    return b'\xe9' + struct.pack('<i', target - site - 5)


def check(raw):
    """'native' | 'patched' (jmp into .ipl) | raises on unknown bytes."""
    pe = PE32(raw)
    if pe.read(SITE - len(BEFORE), len(BEFORE)) != BEFORE or pe.read(SITE + 5, len(AFTER)) != AFTER:
        raise ValueError('1356831 is not inside ServerInputRestrictionEntity::onEvent')
    if struct.unpack('<I', pe.read(VTABLE_SLOT, 4))[0] != ONEVENT:
        raise ValueError('VT 259D728 +0C is not 1356810')
    code = pe.read(SITE, 5)
    if code == SITE_BYTES:
        return 'native'
    if code[0] == 0xE9:
        target = SITE + 5 + struct.unpack('<i', code[1:])[0]
        names = [s['name'] for s in pe.sections
                 if pe.base + s['rva'] <= target < pe.base + s['rva'] + max(s['size'], s['virtual_size'])]
        if names == [CODE_SECTION.decode()]:
            return 'patched'
    raise ValueError('unexpected bytes at 1356831: ' + code.hex())


def patch_server(raw, mode=MODE_ON):
    """raw (bytes) -> (new image, info). Only on the native bytes (R2, 0.7.14, LAN original)."""
    from patch_cutscene_ai import append_sections
    if check(raw) != 'native':
        raise ValueError('1356831 already patched')

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode), CODE_SECTION, DATA_SECTION)
    out = bytearray(out)
    at = PE32(bytes(out)).offset(SITE, 5)
    out[at:at + 5] = jmp_bytes(SITE, code_va)
    return bytes(out), {'site': hex(SITE), 'code': hex(code_va), 'stats': hex(data_va),
                        'rows': [(r[0], str(r[1])) for r in ROWS]}
