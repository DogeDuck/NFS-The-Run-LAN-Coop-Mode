"""CLIENT code '6', menu link (Claude 29.11.2026, offline; formerly garage_unlock_menu_candidate.py, which stays as an import
alias; wired in experiment_switches on 29.11.2026, VERDRAHTUNG-2026-11-29.md; not live-tested): code 6 also in the
frontend/menu before the first level.

Wiring: experiment_switches.client applies it right AFTER garage_unlock_native_adapter (code 6 at E60AF7) and before
qte_shm_adapter (code 8), so the section order is .gunlk .gunlkd .gunlkm .qteshm .qteshmd. Code 6 stays off in the
launcher preset (QEHO680); with 6 off both links jump straight on (E60AF7 -> Y wrapper, E6073A -> E5C950).

GARAGE-MENU-2026-11-29.md. garage_unlock_native_adapter (code 6, .gunlk) hooks the level-frame CALL E60AF7, which
Client::update E606D0 only reaches with a linked level ([esi+30] != 0). This candidate adds a SECOND head link at a call
that E606D0 makes on EVERY update, in every ClientState (FrontEnd 0xE included), before E60AF7 in the same function:

  E60733  8b5c2448     mov ebx,[esp+48]        (update info, E606D0 argument)
  E60737  53           push ebx
  E60738  8bce         mov ecx,esi             (esi = the Client since E606DC)
  E6073A  e8 ....      call E5C950             <- MENU_SITE: rel32 -> .gunlkm+000
  E6073F  8b0d38c48802 mov ecx,[288C438]

Evidence [C] (test_garage_unlock_menu_candidate.Evidence, on the real f9c78023 bytes): every branch in E606D0 before
E6073A lands at or before E60733 and nothing returns, so the call runs on every Client::update; E606D0 drives the
ClientState machine (E5F870 at E608C5/E6090E, enum from fieldinf 2B08C08: 0xB Ingame, 0xE FrontEnd) and tests
'state == 0xE' at E60979, so it runs in the frontend; E60AF7 sits behind 'mov ecx,[esi+30]; test; je' and [esi+30] is the
ClientLevel linked by E525F0 (from [esi+64]). Nothing else patches E6073A (patch_manifest, test_live_tool_sites, ps1).

Reuse, no second unlock logic:
  * switch: the wrapper at .gunlkm+000 has the experiment_switches.wrapper form and calls the .gunlk switch routine
    (.gunlk+500, fix_switches.init_code copy) and tests the SAME .gunlkd flags word and bit as the E60AF7 link, so
    THERUN_FIX_OFF '6' turns both links off (off path: M_SW_OFF++, jmp E5C950, nothing else);
  * unlock: .gunlkm+100 is garage_unlock_native_adapter._unlock emitted once more with the SAME code/data bases. It calls
    the .gunlk routines (+300 readable, +400 writable, +600 status page, +700 open) and counts in the SAME .gunlkd
    counters (CALLS, CHECKS, LAST_TICK/ARMED cadence, LAST_ARRAY/LAST_COUNT, DISABLED, PASSES, page state). Only its tail
    differs: 'jmp .gunlkm+080' instead of 'jmp Y wrapper' (test: instruction-equal to .gunlk+040 but the last jmp).
    So both links share one 2 s cadence, one 'same catalog -> SAME', one all-or-nothing DISABLED and one status page.
  * check() regenerates garage_unlock_native_adapter.make_code for the .gunlk in the image and refuses unless the bytes
    are identical (f9c78023: identical), so the reused entry points are exactly those of the adapter.
Own diagnostics (menu link only, 6 on) in SPARE bytes of .gunlkd (+100..+11F, zero in f9c78023, outside every adapter
field and outside the 0x48 bytes the status page copies): M_SW_ON/M_SW_OFF (wrapper), M_PASSES/M_UNLOCKED (passes
completed inside a menu-link call), M_FE_CALLS (calls in ClientState_FrontEnd), M_NOLEVEL_CALLS (calls with
[client+30] == 0, i.e. frames in which E60AF7 is skipped), M_FIRST_STATE (client state + 1 when the first menu pass
completed, 0 = none) and M_FIRST_LEVEL (1 = no level linked then, 2 = level linked). The pre stub reads [esi+A8] and
[esi+30], the same fields E606D0 itself reads at E6076A/E60727.
Layout .gunlkm: +000 wrapper, +040 pre stub (push PASSES snapshot, M_FE/M_NOLEVEL), +080 post stub (compare PASSES with
the snapshot, M_PASSES/M_UNLOCKED/M_FIRST_*, drop the snapshot, jmp E5C950), +100 unlock body. ONE new section header
(code only; f9c78023 has room for 4 more headers, .qteshm/.qteshmd would take 2).
Registers, EFLAGS and the stack are unchanged on every path (E5C950 sees ecx = Client, [esp] = E6073F, [esp+4] = arg).
The E60AF7 link stays byte-identical; in a level both links run, the menu link first (E6073A < E60AF7), so the level
link mostly finds 'not due' or SAME. Nothing here installs, starts or writes anything outside the returned bytes.
"""
import struct

import fix_switches as fs
import garage_unlock_native_adapter as g
from checkpoint_humans_adapter import Code
from pe_image_readonly import PE32

CODE_SECTION = b'.gunlkm'
MENU_SITE, MENU_NATIVE = 0xE6073A, 0xE5C950
MENU_RETURN = MENU_SITE + 5
ANCHOR_BEFORE = bytes.fromhex('8b5c2448538bce')        # E60733: mov ebx,[esp+48]; push ebx; mov ecx,esi
ANCHOR_AFTER = bytes.fromhex('8b0d38c488026a01')       # E6073F: mov ecx,[288C438]; push 1
ANCHOR_START = MENU_SITE - len(ANCHOR_BEFORE)          # E60733 (tests start the menu frame here)
CLIENT_UPDATE = 0xE606D0                               # Client::update (callers 41126E main loop, 4053FA)
CLIENT_LEVEL, CLIENT_STATE = 0x30, 0xA8                # [client+30] ClientLevel, [client+A8] ClientState
STATE_INGAME, STATE_FRONTEND = 0xB, 0xE
ENTRY_SWITCH, ENTRY_PRE, ENTRY_POST, ENTRY_BODY = 0x000, 0x040, 0x080, 0x100
CODE_LIMIT = 0x400
# menu-link counters in spare .gunlkd bytes
M_BASE = 0x100
(M_SW_ON, M_SW_OFF, M_PASSES, M_UNLOCKED, M_FE_CALLS, M_NOLEVEL_CALLS, M_FIRST_STATE, M_FIRST_LEVEL) = \
    range(M_BASE, M_BASE + 0x20, 4)
M_END = M_FIRST_LEVEL + 4
assert g.ENV_NAME_AT + len(g.ENV_SHM) <= M_BASE and M_END <= fs.FLAGS          # between the adapter's fields
assert g.P_COUNTERS + g.COUNTER_BYTES <= g.PAGE and g.COUNTER_BYTES <= M_BASE  # not on the status page
assert M_SW_OFF == M_SW_ON + 4                                                 # experiment_switches.wrapper
MENU_COUNTERS = (('m_sw_on', M_SW_ON), ('m_sw_off', M_SW_OFF), ('m_passes', M_PASSES), ('m_unlocked', M_UNLOCKED),
                 ('m_fe_calls', M_FE_CALLS), ('m_nolevel_calls', M_NOLEVEL_CALLS), ('m_first_state', M_FIRST_STATE),
                 ('m_first_level', M_FIRST_LEVEL))


def _a(c, op, value):
    c.emit(op); c.data += struct.pack('<I', value & 0xFFFFFFFF)


def _pre(c, data, body):
    """6 on: snapshot PASSES under the caller's frame, count frontend/no-level calls, then the shared unlock body."""
    d = lambda off: data + off
    _a(c, 'ff35', d(g.PASSES))                                       # push dword [PASSES] (snapshot, no flags)
    c.emit('9c' '50')                                                # pushfd; push eax
    c.emit('8b86' + struct.pack('<I', CLIENT_STATE).hex())           # mov eax,[esi+A8]   (as E606D0 at E6076A)
    c.emit('83f8%02x' % STATE_FRONTEND); c.branch('0f85', 'not_fe')
    _a(c, 'ff05', d(M_FE_CALLS))
    c.label('not_fe')
    c.emit('837e%02x00' % CLIENT_LEVEL); c.branch('0f85', 'has_level')   # cmp dword [esi+30],0 (as E60727)
    _a(c, 'ff05', d(M_NOLEVEL_CALLS))
    c.label('has_level')
    c.emit('58' '9d')                                                # pop eax; popfd
    c.branch('e9', body)


def _post(c, data):
    """End of the menu unlock body: pass completed in this call? Then drop the snapshot and continue to E5C950."""
    d = lambda off: data + off
    c.emit('9c' '50' '51')                                           # pushfd; push eax; push ecx
    _a(c, 'a1', d(g.PASSES)); c.emit('3b44240c')                     # cmp eax,[esp+0C] (snapshot)
    c.branch('0f84', 'out')
    _a(c, 'ff05', d(M_PASSES))
    _a(c, '8b0d', d(g.LAST_WRITTEN)); _a(c, '010d', d(M_UNLOCKED))
    _a(c, '833d', d(M_FIRST_STATE)); c.emit('00'); c.branch('0f85', 'out')
    c.emit('8b8e' + struct.pack('<I', CLIENT_STATE).hex() + '41')    # ecx = state + 1
    _a(c, '890d', d(M_FIRST_STATE))
    c.emit('31c9' '837e%02x00' % CLIENT_LEVEL + '0f95c1' '41')       # ecx = ([esi+30] != 0) + 1
    _a(c, '890d', d(M_FIRST_LEVEL))
    c.label('out')
    c.emit('59' '58' '9d')                                           # pop ecx; pop eax; popfd
    c.emit('8d642404')                                               # lea esp,[esp+4] (snapshot, flags kept)
    c.branch('e9', MENU_NATIVE)


def make_code(base, gunlk, gunlkd):
    """The .gunlkm section for code VA `base`; `gunlk`/`gunlkd` = VAs of the adapter's sections in the same image."""
    import experiment_switches as xs                                 # the usual wrapper form (read-only use)
    out = bytearray(xs.wrapper(base + ENTRY_SWITCH, gunlk + g.INIT_OFFSET, gunlkd + fs.FLAGS, g.BITS[g.CODE_OFF],
                               gunlkd + M_SW_ON, base + ENTRY_PRE, MENU_NATIVE))
    for entry, make in ((ENTRY_PRE, lambda c: _pre(c, gunlkd, base + ENTRY_BODY)),
                        (ENTRY_POST, lambda c: _post(c, gunlkd)),
                        (ENTRY_BODY, lambda c: g._unlock(c, gunlk, gunlkd, base + ENTRY_POST))):
        if len(out) > entry: raise ValueError('entry %X overlaps' % entry)
        out += b'\xcc' * (entry - len(out))
        c = Code(base + entry); make(c); out += c.finish()
    if len(out) > CODE_LIMIT: raise ValueError('menu link code too long')
    return bytes(out)


def _rel_target(read, at):
    b = read(at, 5)
    if b[0] != 0xE8: raise ValueError('%X is not a CALL rel32' % at)
    return at + 5 + struct.unpack('<i', b[1:])[0]


def gunlk_layout(raw):
    """(.gunlk VA, .gunlkd VA, previous) of an image whose E60AF7 carries garage_unlock_native_adapter; raises unless the
    .gunlk bytes are exactly garage_unlock_native_adapter.make_code(...) and the menu-counter bytes are still zero."""
    if g.check(raw) != 'patched': raise ValueError('no garage_unlock_native_adapter (.gunlk) at E60AF7')
    pe = PE32(bytes(raw))
    names = {s['name']: pe.base + s['rva'] for s in pe.sections}
    code, data = names[g.CODE_SECTION.decode()], names[g.DATA_SECTION.decode()]
    w = pe.read(code + g.ENTRY_SWITCH, 43)
    previous = code + g.ENTRY_SWITCH + 43 + struct.unpack_from('<i', w, 39)[0]        # off target of the 6 wrapper
    expected = g.make_code(code, data, previous)
    if pe.read(code, len(expected)) != expected: raise ValueError('.gunlk is not the garage_unlock_native_adapter layout')
    if pe.read(data + M_BASE, M_END - M_BASE) != bytes(M_END - M_BASE): raise ValueError('.gunlkd menu counters not zero')
    return code, data, previous


def check(raw):
    """'native' (E6073A -> E5C950, no .gunlkm) or 'patched'; raises when the site context changed."""
    pe = PE32(bytes(raw))
    if pe.read(MENU_SITE - len(ANCHOR_BEFORE), len(ANCHOR_BEFORE)) != ANCHOR_BEFORE or \
            pe.read(MENU_RETURN, len(ANCHOR_AFTER)) != ANCHOR_AFTER:
        raise ValueError('E6073A call context changed')
    target = _rel_target(pe.read, MENU_SITE)
    own = [s for s in pe.sections if s['name'] == CODE_SECTION.decode()]
    if not own:
        if target != MENU_NATIVE: raise ValueError('E6073A calls %X, not E5C950' % target)
        return 'native'
    if target != pe.base + own[0]['rva'] + ENTRY_SWITCH: raise ValueError('.gunlkm present but E6073A does not call it')
    return 'patched'


def _align(value, step):
    return (value + step - 1) // step * step


def append_code_section(base, code_factory, name):
    """patch_cutscene_ai.append_sections for ONE executable section (no data section): returns (image, code VA)."""
    data = bytearray(base)
    pe = struct.unpack_from('<I', data, 0x3C)[0]; opt = pe + 24
    count = struct.unpack_from('<H', data, pe + 6)[0]; opt_size = struct.unpack_from('<H', data, pe + 20)[0]
    if data[:2] != b'MZ' or data[pe:pe + 4] != b'PE\0\0' or struct.unpack_from('<H', data, opt)[0] != 0x10B:
        raise ValueError('Expected PE32 image')
    image_base = struct.unpack_from('<I', data, opt + 28)[0]
    section_align, file_align = struct.unpack_from('<II', data, opt + 32)
    if image_base != 0x400000 or section_align != 0x1000 or file_align not in (0x200, 0x1000):
        raise ValueError('Unsupported PE layout')
    table = opt + opt_size; sections = []
    for i in range(count):
        if bytes(data[table + i * 40:table + i * 40 + 8]).rstrip(b'\0') == name: raise ValueError('section already present')
        sections.append(struct.unpack_from('<4I', data, table + i * 40 + 8))         # vs, rva, size, raw
    headers = table + count * 40
    first_raw = min(raw for vs, rva, size, raw in sections if size)
    if headers + 40 > first_raw or any(data[headers:headers + 40]): raise ValueError('No free section-header space')
    code_rva = _align(max(rva + max(vs, size) for vs, rva, size, raw in sections), section_align)
    code = code_factory(image_base + code_rva)
    code_size = _align(len(code), file_align); raw_code = _align(len(data), file_align)
    data.extend(b'\0' * (raw_code - len(data)))
    data.extend(code + b'\xcc' * (code_size - len(code)))
    struct.pack_into('<8sIIIIIIHHI', data, headers, name.ljust(8, b'\0'), len(code), code_rva, code_size, raw_code,
                     0, 0, 0, 0, 0x60000020)
    struct.pack_into('<H', data, pe + 6, count + 1)
    struct.pack_into('<I', data, opt + 4, struct.unpack_from('<I', data, opt + 4)[0] + code_size)     # SizeOfCode
    struct.pack_into('<I', data, opt + 56, code_rva + _align(len(code), section_align))               # SizeOfImage
    struct.pack_into('<I', data, opt + 64, 0)                                                         # checksum
    return bytes(data), image_base + code_rva


def patch_client(raw):
    """(patched image, info). Input: an Experiment client with code 6 at E60AF7 (f9c78023). Only the rel32 of E6073A
    changes, plus one appended section; .gunlk/.gunlkd and E60AF7 stay byte-identical."""
    if check(raw) != 'native': raise ValueError('menu garage candidate already applied')
    gunlk, gunlkd, previous = gunlk_layout(raw)
    out, code = append_code_section(bytes(raw), lambda base: make_code(base, gunlk, gunlkd), CODE_SECTION)
    out = bytearray(out)
    off = PE32(bytes(out)).offset(MENU_SITE, 5)
    out[off:off + 5] = b'\xe8' + struct.pack('<i', code + ENTRY_SWITCH - MENU_SITE - 5)
    return bytes(out), dict(code=hex(code), wrapper=hex(code + ENTRY_SWITCH), pre=hex(code + ENTRY_PRE),
                            post=hex(code + ENTRY_POST), body=hex(code + ENTRY_BODY), gunlk=hex(gunlk),
                            gunlkd=hex(gunlkd), level_link_previous=hex(previous), site=hex(MENU_SITE),
                            native=hex(MENU_NATIVE), off_code=g.CODE_OFF, counters=hex(gunlkd + M_BASE),
                            installed=False, wired=True, gameplay_verified=False)


def decode(raw):
    """Menu-link counters from the 0x200 bytes of .gunlkd (garage_unlock_native_adapter.decode covers the rest)."""
    return {name: struct.unpack_from('<I', raw, off)[0] for name, off in MENU_COUNTERS}
