"""SERVER: real deadline for the car-select gate C (carselect_all_humans_gate, Claude 26.11.2026). Offline candidate.

Report: AUTOWAHL-FRIST-2026-11-26.md. Not live-tested, not wired, not in a package.

Periodic path [C] (experiment server 49787837, bytes equal in LAN 198c0d47 / 0.7.14):
  1404300 = GameMode::update(float dt), thiscall, `ret 4`; vtable 25BDA00 slot 4 (25BDA10). The object is built by
  1402620 ([esi] = 25BDA00) and stored in the GameMode singleton [28E6884] (13CEA07/13CEA0D, 13C4E79/13C4E7E);
  [this+4] = game mode (1 Career, 2 Story; 13D68E1 reads the same field), [this+1C] += dt (140430C..1404329).
  Only caller: 13C7B26 in 13C7B00 (vtable 25B6F70 slot 0x30, the server component that creates the GameMode at
  13CEA07): `mov ecx,[28E6884]; ...; call [edx+10]` with dt = [UpdateInfo+4]. In Story mode 1404300 always reaches
  RaceManager.update 13D6820 (140459A, [28E5C90]) and [28E6894]->vt[1](dt). That it runs every frame during IntroNIS
  is a conclusion [S]; the counter CALLS (+0) proves it live.
  `this` has no field that leads to the challenge entity. The entity comes from the gate C itself: .csgd+28 ENTITY is
  the entity (edi at 13E7116) of the waiting round, +2C CHAL the challenge asset ([ServerStoryModeContext+10]).

Hook: the 9 bytes at 1404300 (`sub esp,3C; movss xmm0,[esp+40]`) -> `jmp stub; nop x4`. At entry only ecx (this) and
[esp+4] (dt) are live; xmm0/xmm1 are loaded fresh by the original bytes, so the stub may clobber xmm (13E1110 does).
  fast path: MASK (.csgd+24) == 0 -> original bytes, jmp 1404309 (no pointer is read; C off or C v1 never arms)
  MODE bit 0 clear or BUSY            -> fast path
  round no longer valid -> STALE, clear the round (MASK, 4 slots, ENTITY = 0, so the next report starts a new epoch
     with a new START_TICK): ENTITY 0, [ENTITY] != 25B8428 (ServerChallenge vtable; the destructor 13DB880 hands over
     to the base dtor 11836D0), [ENTITY+24] != 3 (IntroNIS left), [ENTITY+14] == 0, no story context (VT 25B6D50),
     [ctx+10] != CHAL
  ARMED++, ELAPSED = GetTickCount() - START_TICK (unsigned, wraps); ELAPSED < DEADLINE_MS -> fast path
  deadline: BUSY = 1, TIMEOUT++, clear the round, then exactly the native tail of 13E711D with ecx = entity:
     byte [e+2E] = 1; if byte [[e+14]+6A]: 13D8BA0(e) (pure read of [data+69], [e+2D]; ecx untouched) == 0 -> GATED++
     (native hold, the round stays cleared exactly as after the gate's own release); if [e+24] != 4: 13E1110(4) with
     ecx = e (13E1110 reads only ecx and the argument, never the message). BUSY = 0.
  Fires at most once per round: the round is cleared before 13E1110, any re-entry sees MASK == 0.
Off switch: none of its own. Only the gate C fills MASK, so with C off (THERUN_FIX_OFF=C, .csg not entered) or
MODE 0 the deadline never arms. 1 human: the gate releases natively (SINGLE) and clears MASK.
Counters (.csdld): CALLS, ARMED, STALE, TIMEOUT, GATED, ELAPSED, BUSY, DEADLINE (copy of the constant).
"""
import struct

import carselect_all_humans_gate as g
from checkpoint_humans_adapter import Code, story_guard
from pe_image_readonly import PE32

SITE = 0x1404300                                    # GameMode::update(float dt)
SITE_BYTES = bytes.fromhex('83ec3c' 'f30f10442440')  # sub esp,3C ; movss xmm0,[esp+40]
AFTER = bytes.fromhex('538bd9')                     # 1404309: push ebx ; mov ebx,ecx
RESUME = SITE + len(SITE_BYTES)
VTABLE, VT_SLOT = 0x25BDA00, 0x25BDA10              # slot 4
GAMEMODE = 0x28E6884                                # GameMode singleton (this of 1404300)
CALLER = 0x13C7B26                                  # only caller (13C7B00, vtable 25B6F70 slot 0x30)
CALLER_BYTES = bytes.fromhex('8b0d84688e02' 'd9442404' '8b11' '8b4210' '51' 'd91c24' 'ffd0')
ENTITY_VT = 0x25B8428                               # ServerChallenge entity (primary vtable)
INTRO, ACTIVE = 3, 4
SET_STATE, NATIVE_GATE = 0x13E1110, 0x13D8BA0
DEADLINE_MS = 90000                                 # proposal: 90 s after the first report of the round
CODE_SECTION, DATA_SECTION = b'.csdl', b'.csdld'
CALLS, ARMED, STALE, TIMEOUT, GATED, ELAPSED, BUSY, DEADLINE = range(0, 32, 4)
STATS_SIZE = 0x20


def stats_init(deadline_ms=DEADLINE_MS):
    return bytes(DEADLINE) + struct.pack('<I', deadline_ms) + bytes(STATS_SIZE - DEADLINE - 4)


def make_code(base, stats, gate, deadline_ms=DEADLINE_MS):
    """stats = .csdld, gate = .csgd of the departure variant of carselect_all_humans_gate (START_TICK at +60)."""
    c = Code(base)

    def absolute(op, value, imm=None):
        c.emit(op); c.data += struct.pack('<I', value)
        if imm is not None: c.data += struct.pack('<I', imm)

    def clear_round():
        absolute('c705', gate + g.MASK, 0)
        for k in range(g.SLOTS): absolute('c705', gate + g.REPORTED + 4 * k, 0)
        absolute('c705', gate + g.ENTITY, 0)           # next report = new epoch = new START_TICK

    c.emit('9c60')                                     # pushfd; pushad
    absolute('ff05', stats + CALLS)
    absolute('a1', gate + g.MASK); c.emit('85c0'); c.branch('0f84', 'out')     # no waiting round: nothing is read
    absolute('f605', gate + g.MODE); c.emit('01'); c.branch('0f84', 'out')
    absolute('803d', stats + BUSY); c.emit('00'); c.branch('0f85', 'out')
    absolute('8b3d', gate + g.ENTITY); c.emit('85ff'); c.branch('0f84', 'stale')
    c.emit('813f'); c.data += struct.pack('<I', ENTITY_VT); c.branch('0f85', 'stale')
    c.emit('837f24%02x' % INTRO); c.branch('0f85', 'stale')
    c.emit('8b4f1485c9'); c.branch('0f84', 'stale')   # data [e+14]
    story_guard(c, 'stale')                            # eax = ServerStoryModeContext
    c.emit('8b4010'); absolute('3b05', gate + g.CHAL); c.branch('0f85', 'stale')
    absolute('ff05', stats + ARMED)
    absolute('ff15', g.GETTICK_IAT)
    absolute('2b05', gate + g.START_TICK); absolute('a3', stats + ELAPSED)
    c.emit('3d'); c.data += struct.pack('<I', deadline_ms); c.branch('0f82', 'out')
    absolute('c605', stats + BUSY); c.emit('01')
    absolute('ff05', stats + TIMEOUT)
    clear_round()
    c.emit('8b4f14' 'c6472e01')                        # ecx = [e+14]; byte [e+2E] = 1 (native 13E7116/13E7119)
    c.emit('80796a00'); c.branch('0f84', 'set_state')  # native 13E711D
    c.emit('89f9'); c.branch('e8', NATIVE_GATE)
    c.emit('84c0'); c.branch('0f85', 'set_state')
    absolute('ff05', stats + GATED); c.branch('e9', 'done')
    c.label('set_state')
    c.emit('837f24%02x' % ACTIVE); c.branch('0f84', 'done')
    c.emit('6a%02x' % ACTIVE + '89f9'); c.branch('e8', SET_STATE)
    c.label('done')
    absolute('c605', stats + BUSY); c.emit('00')
    c.branch('e9', 'out')
    c.label('stale')
    absolute('ff05', stats + STALE)
    clear_round()
    c.label('out')
    c.emit('619d')
    c.data += SITE_BYTES
    c.branch('e9', RESUME)
    return c.finish()


def site_patch(stub):
    return b'\xe9' + struct.pack('<i', stub - SITE - 5) + b'\x90' * 4


def _sections(pe):
    return {s['name']: (pe.base + s['rva'], max(s['size'], s['virtual_size'])) for s in pe.sections}


def check(raw):
    """'native' | 'patched' (jmp into .csdl) | raises on unknown bytes."""
    pe = PE32(raw)
    if struct.unpack('<I', pe.read(VT_SLOT, 4))[0] != SITE:
        raise ValueError('25BDA10 is not GameMode::update 1404300')
    if pe.read(RESUME, len(AFTER)) != AFTER or pe.read(CALLER, len(CALLER_BYTES)) != CALLER_BYTES:
        raise ValueError('1404300 / caller 13C7B26 not as expected')
    code = pe.read(SITE, len(SITE_BYTES))
    if code == SITE_BYTES:
        return 'native'
    if code[0] == 0xE9 and code[5:] == b'\x90' * 4:
        target = SITE + 5 + struct.unpack('<i', code[1:5])[0]
        names = [n for n, (va, size) in _sections(pe).items() if va <= target < va + size]
        if names == [CODE_SECTION.decode()]:
            return 'patched'
    raise ValueError('unexpected bytes at 1404300: ' + code.hex())


def gate_stats(raw):
    """VA of .csgd of an image that carries the DEPARTURE variant of the gate C (.csgd >= 0x70, START_TICK used)."""
    pe = PE32(raw); sec = _sections(pe)
    if '.csg' not in sec or '.csgd' not in sec:
        raise ValueError('gate C (.csg/.csgd) is not in this server')
    csgd = sec['.csgd'][0]
    if [x for x in pe.sections if x['name'] == '.csgd'][0]['virtual_size'] < g.STATS_SIZE:
        raise ValueError('gate C is the v1 stub (.csgd 0x60, no START_TICK): no deadline possible')
    s = [s for s in pe.sections if s['name'] == '.csg'][0]
    code = pe.read(sec['.csg'][0], min(s['size'], s['virtual_size']))
    if struct.pack('<I', csgd + g.START_TICK) not in code or struct.pack('<I', csgd + g.ENTITY) not in code:
        raise ValueError('.csg does not write START_TICK/ENTITY of .csgd')
    return csgd


def patch_server(raw, deadline_ms=DEADLINE_MS):
    """raw (bytes, with gate C departure variant) -> (new image, info). Changes 9 bytes of .text at 1404300."""
    from patch_cutscene_ai import append_sections
    if check(raw) != 'native':
        raise ValueError('1404300 already patched')
    gate = gate_stats(raw)

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000, gate, deadline_ms)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(deadline_ms), CODE_SECTION, DATA_SECTION)
    out = bytearray(out)
    at = PE32(bytes(out)).offset(SITE, len(SITE_BYTES))
    out[at:at + len(SITE_BYTES)] = site_patch(code_va)
    return bytes(out), {'site': hex(SITE), 'code': hex(code_va), 'stats': hex(data_va), 'gate': hex(gate),
                        'deadline_ms': deadline_ms}
