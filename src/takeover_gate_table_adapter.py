"""CLIENT: per-player AI takeover gate for EVERY story challenge of atlas finding 1 (Claude 25.11.2026, offline).

Generalises takeover_151_gate_adapter (U, 1.51 only) to the generated table takeover_gate_table.py
(takeover_gate_table_gen.py, from outputs/campaign-atlas.json + the level data). See ATLAS-FIXES-TORE-2026-11-25.md.

Problem: in 1.2, 1.51, 2.5, 3.3, 5.1, 10.5, 12.2, 12.32 a server trigger (ATPlayers, mostly RunOnce) sends an AI
takeover (AIControlSetter EnableAIControl 0xF5CD8ECB / 0x65663E92 = with control lock / EnableAIControlStop) and the
scene parts (Sequence Start, Cinebot Begin, 1.51 CompareFloat/EventGate In) as NetworkedClient to EVERY client. The
first human decides for everybody: a partner far behind loses control and gets the cinematic camera.

Fix: the onEvent vtable slots (VT+0C, thiscall(Event*), `ret 4`) of the hooked classes point to one entry stub per
class. Every class is hooked only if the table has rows for it, and the previous slot value (native or another
adapter's stub: U, K1 scene_camera_gate, hill151_gate) is kept and called on every pass path (chain).
  class            vtable    slot      native    data
  AIControlSetter  2487290   248729C   990540    [ecx+14]   (data getter EDB8C0)
  Sequence         23E2880   23E288C   447720    [ecx+10]   (second user 259C9BC = synced server sequence, untouched)
  Cinebot          2581C20   2581C2C   11540A0   [ecx+14]
  CompareFloat     23E3208   23E3214   44B8B0    [ecx+10]
  EventGate        23E22E0   23E22EC   42B710    [ecx+10]
Entry stub: pushfd/pushad, edx = event id [[esp+28]+4], eax = data, ebx = class id, call gate; gate returns 1 ->
popad/popfd/`ret 4` (swallowed), else popad/popfd/jmp [PREV+4*class]. Registers, flags, XMM0/XMM1 preserved.
Gate (table of 64-byte rows in the read-only code section):
  row = event, class, entity data GUID, challenge GUID, zone center (3 floats), R^2, kind bit, index.
  first row with the same event, class and entity data GUID ([data-10h]) -> MATCHED[row]+1, then
  MODE & kind bit, connected LAN client ([2888F7C] +8 == 0, +A4 == 3), current challenge C = [[28824E8]+10] != 0 and
  C's GUID ([C-10h]) == row challenge (else native, WRONG_CHAL+1),
  own car V = [[[[2888F78]+BC]+318]+E4] (entity VT 254D220, vehicle VT 2400150), pos V+10A0:
     |pos - center|^2 <= R^2 -> native (PASSED[row]+1);  farther -> swallowed (DEFERRED[row]+1);
     no car / unknown vehicle / NaN -> native (fail open, NO_CAR+1).
Solo / offline / other challenges / rows not in the table: always the previous slot target (byte-identical
behaviour; the only cost is the row scan on the hooked classes).
MODE bits (stats+0): 1 SETTER rows (AI takeover + lock), 2 SCENE rows (sequence/camera), 4 OPTIN rows (1.2 outro,
native by default, see DECISIONS). Default 3. DisableAIControl, Stop and End always stay native (control return and
no-ops on a client that never started the scene).
No re-dispatch: a swallowed client never gets the event again (RunOnce). Not live-tested, not in the package.
Live: takeover_gate_table_live.py.
"""
import struct
from checkpoint_humans_adapter import Code
import takeover_gate_table as table

ONLINE, LOCAL, CHALLENGE = 0x2888F7C, 0x2888F78, 0x28824E8
ENTITY_VT, VEHICLE_VT = 0x254D220, 0x2400150
POSITION = 0x10A0
# class id -> (name, vtable, slot, native onEvent, data offset in the entity, getType at VT+0, native head)
CLASSES = (
    ('AIControlSetter', 0x2487290, 0x248729C, 0x990540, 0x14, 0x988900, bytes.fromhex('5657 8b7c240c 57 8bf1'.replace(' ', ''))),
    ('Sequence', 0x23E2880, 0x23E288C, 0x447720, 0x10, 0x423930, bytes.fromhex('5156578b7c2410578bf1e8')),
    ('Cinebot', 0x2581C20, 0x2581C2C, 0x11540A0, 0x14, None, bytes.fromhex('8b4424048b400483ec4c568bf1')),
    ('CompareFloat', 0x23E3208, 0x23E3214, 0x44B8B0, 0x10, 0x447F70, bytes.fromhex('83ec10568bf1')),
    ('EventGate', 0x23E22E0, 0x23E22EC, 0x42B710, 0x10, 0x4216E0, bytes.fromhex('8b5424048b42043d02735900')),
)
CLASS_ID = {c[0]: i for i, c in enumerate(CLASSES)}
KIND_BIT = dict(SETTER=1, SCENE=2, OPTIN=4)
DEFAULT_MODE = KIND_BIT['SETTER'] | KIND_BIT['SCENE']
# row layout (read-only, in the code section)
R_EVENT, R_CLASS, R_ENTITY, R_CHAL, R_CENTER, R_R2, R_KIND, R_INDEX, ROW = 0, 4, 8, 0x18, 0x28, 0x34, 0x38, 0x3C, 0x40
# stats layout (RW)
MODE, CALLS, NO_CAR, WRONG_CHAL, LAST, LAST_ROW, LAST_TICKLESS = 0, 4, 8, 0xC, 0x10, 0x20, 0x24
PREV = 0x40                                    # previous slot target per class id (5 dwords)
ROW_STATS = 0x60                               # per row: MATCHED, PASSED, DEFERRED (12 bytes)
R_MATCHED, R_PASSED, R_DEFERRED = 0, 4, 8


def rows_bytes(rows):
    out = bytearray()
    for index, (_race, chal, _trig, ent, cls, ev, center, radius, kind, _delay) in enumerate(rows):
        out += struct.pack('<II', ev, CLASS_ID[cls]) + ent.bytes_le + chal.bytes_le
        out += struct.pack('<3ff', *center, radius * radius) + struct.pack('<II', KIND_BIT[kind], index)
    return bytes(out)


def used_classes(rows):
    return sorted({CLASS_ID[r[4]] for r in rows})


def stats_size(rows):
    return (ROW_STATS + 12 * len(rows) + 15) & ~15


def make_code(base, stats, rows=None):
    """Returns (code bytes, {class id: entry VA}). The row table follows the code (read-only)."""
    rows = list(table.ROWS if rows is None else rows)
    c = Code(base)

    def absolute(op, value):
        c.emit(op); c.data += struct.pack('<I', value)

    entries = {}
    for k in used_classes(rows):
        _name, _vt, _slot, _native, data_off, _gt, _head = CLASSES[k]
        while len(c.data) % 16: c.emit('cc')
        entries[k] = base + len(c.data)
        c.emit('9c60')                                    # pushfd; pushad ([esp+28] = Event*, ECX = entity)
        c.emit('8b442428' '8b5004')                       # mov eax,[esp+28]; mov edx,[eax+4] (event id)
        c.emit('8b41%02x' % data_off)                     # mov eax,[ecx+data]
        absolute('bb', k)                                 # mov ebx,class
        c.branch('e8', 'gate')
        c.emit('85c0'); c.branch('0f85', 'swallow%d' % k)
        c.emit('619d'); absolute('ff25', stats + PREV + 4 * k)    # popad; popfd; jmp [PREV+4k]
        c.label('swallow%d' % k)
        c.emit('619dc20400')                              # popad; popfd; ret 4
    while len(c.data) % 16: c.emit('cc')
    c.label('gate')                                       # eax = data, edx = event id, ebx = class -> eax 0/1
    absolute('ff05', stats + CALLS)
    c.emit('85c0'); c.branch('0f84', 'native')
    c.branch('be', 'rows')                                # mov esi, rows (patched below to an absolute address)
    absolute('b9', len(rows))
    c.emit('85c9'); c.branch('0f84', 'native')
    c.label('scan')
    c.emit('3956%02x' % R_EVENT); c.branch('0f85', 'next')        # cmp [esi+ev],edx
    c.emit('395e%02x' % R_CLASS); c.branch('0f85', 'next')        # cmp [esi+class],ebx
    for i in range(4):
        c.emit('8b78%02x' % (0xF0 + 4 * i))                         # mov edi,[eax-10h+4i]
        c.emit('3b7e%02x' % (R_ENTITY + 4 * i)); c.branch('0f85', 'next')
    c.branch('e9', 'match')
    c.label('next')
    c.emit('83c6%02x' % ROW)                              # add esi,ROW
    c.emit('49'); c.branch('0f85', 'scan')                # dec ecx; jnz scan
    c.branch('e9', 'native')
    c.label('match')
    c.emit('8b7e%02x' % R_INDEX)                          # mov edi,[esi+index]
    absolute('893d', stats + LAST_ROW)                    # mov [LAST_ROW],edi
    c.emit('6bff0c'); absolute('81c7', stats + ROW_STATS) # edi = &row stats
    c.emit('ff07')                                        # MATCHED+1
    c.emit('8b4e%02x' % R_KIND); absolute('850d', stats + MODE); c.branch('0f84', 'native')
    absolute('8b0d', ONLINE); c.emit('85c9'); c.branch('0f84', 'native')
    c.emit('80790800'); c.branch('0f85', 'native')
    c.emit('83b9a400000003'); c.branch('0f85', 'native')
    absolute('8b0d', CHALLENGE); c.emit('85c9'); c.branch('0f84', 'wrong_chal')
    c.emit('8b491085c9'); c.branch('0f84', 'wrong_chal')
    for i in range(4):
        c.emit('8b51%02x' % (0xF0 + 4 * i))                         # mov edx,[ecx-10h+4i]
        c.emit('3b56%02x' % (R_CHAL + 4 * i)); c.branch('0f85', 'wrong_chal')
    absolute('8b0d', LOCAL); c.emit('85c9'); c.branch('0f84', 'no_car')
    c.emit('8b89bc00000085c9'); c.branch('0f84', 'no_car')
    c.emit('8b891803000085c9'); c.branch('0f84', 'no_car')        # E
    c.emit('8139'); c.data += struct.pack('<I', ENTITY_VT); c.branch('0f85', 'no_car')
    c.emit('8b89e400000085c9'); c.branch('0f84', 'no_car')        # V
    c.emit('8139'); c.data += struct.pack('<I', VEHICLE_VT); c.branch('0f85', 'no_car')
    c.emit('83ec20f30f7f0424f30f7f4c2410')                          # save xmm0/xmm1
    for axis in range(3):
        c.emit('f30f1089'); c.data += struct.pack('<I', POSITION + 4 * axis)   # movss xmm1,[ecx+pos]
        c.emit('f30f5c4e%02x' % (R_CENTER + 4 * axis))                        # subss xmm1,[esi+center]
        absolute('f30f110d', stats + LAST + 4 * axis)
        c.emit('f30f59c9')
        c.emit('f30f10c1' if axis == 0 else 'f30f58c1')
    absolute('f30f1105', stats + LAST + 12)
    c.emit('0f2f46%02x' % R_R2)                                     # comiss xmm0,[esi+R2]
    c.emit('f30f6f0424f30f6f4c24108d642420')                        # restore (lea keeps flags)
    c.branch('0f87', 'far')                                         # d^2 > R^2 (NaN -> near, fail open)
    c.emit('ff4704'); c.branch('e9', 'native')                      # PASSED+1
    c.label('far')
    c.emit('ff4708')                                                # DEFERRED+1
    c.emit('b801000000c3')                                          # mov eax,1; ret
    c.label('wrong_chal')
    absolute('ff05', stats + WRONG_CHAL); c.branch('e9', 'native')
    c.label('no_car')
    absolute('ff05', stats + NO_CAR)
    c.label('native')
    c.emit('31c0c3')                                                # xor eax,eax; ret
    while len(c.data) % 16: c.emit('cc')
    c.label('rows')
    rows_va = c.labels['rows']
    code = bytearray(c.finish())
    # 'be' was emitted as a branch (relative); turn it into the absolute rows address
    for offset, target in c.fixups:
        if target == 'rows':
            struct.pack_into('<I', code, offset, rows_va)
    return bytes(code) + rows_bytes(rows), entries


def stats_init(prev, rows=None, mode=DEFAULT_MODE):
    rows = list(table.ROWS if rows is None else rows)
    d = bytearray(stats_size(rows))
    struct.pack_into('<I', d, MODE, mode)
    for k, target in prev.items():
        struct.pack_into('<I', d, PREV + 4 * k, target)
    return bytes(d)


def _section_of(pe, va):
    for s in pe.sections:
        if pe.base + s['rva'] <= va < pe.base + s['rva'] + max(s['size'], s['virtual_size']):
            return s
    return None


def check_slot(pe, k):
    """Previous target of class k's slot: the native onEvent (anchors checked) or another adapter's stub in an
    appended executable section (chain)."""
    name, vt, slot, native, data_off, gettype, head = CLASSES[k]
    if gettype is not None and struct.unpack('<I', pe.read(vt, 4))[0] != gettype:
        raise ValueError('%s vtable moved' % name)
    if pe.read(native, len(head)) != head: raise ValueError('%s native %x changed' % (name, native))
    prev = struct.unpack('<I', pe.read(slot, 4))[0]
    if prev != native:
        sec = _section_of(pe, prev)
        if not sec or sec['name'] in ('.text', '.rdata', '.data') or not sec['flags'] & 0x20000000:
            raise ValueError('%s slot %x holds %x (neither native nor an appended stub)' % (name, slot, prev))
    return prev


def patch_client(raw, mode=DEFAULT_MODE, rows=None):
    """Appends .tkgtab/.tkgtas, points the onEvent slot of every class with rows at its entry stub (chained)."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    rows = list(table.ROWS if rows is None else rows)
    pe = PE32(bytes(raw))
    if pe.read(0x9905EF, 7) != bytes.fromhex('3d923e66657550'): raise ValueError('990540 lock compare moved')
    if pe.read(0xEDB8C0, 4) != bytes.fromhex('8b4114c3'): raise ValueError('AIControlSetter data getter changed')
    prev = {k: check_slot(pe, k) for k in used_classes(rows)}
    layout = {}

    def factory(code_va, data_va):
        code, entries = make_code(code_va, data_va or code_va + 0x10000, rows)
        layout.update(entries=entries)
        return code
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(prev, rows, mode), b'.tkgtab', b'.tkgtas')
    view = PE32(bytes(out))
    for k, entry in layout['entries'].items():
        off = view.offset(CLASSES[k][2], 4); out[off:off + 4] = struct.pack('<I', entry)
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), mode=mode, rows=len(rows),
                            slots={CLASSES[k][0]: (hex(CLASSES[k][2]), hex(prev[k]), hex(e))
                                   for k, e in layout['entries'].items()}, gameplay_verified=False)
