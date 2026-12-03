"""SERVER code 'D': crash guard for the native 'ready' timeout of GameMode::update (Claude 02.12.2026, offline; candidate
of the same day, wired in experiment_switches.server on 02.12.2026 late as the LAST link, VERDRAHTUNG-2026-12-02.md;
NOT live-tested). Analysis: SERVER-ABSTURZ-CHECKPOINT-2026-12-02.md (crash 1A4A5A3, live twice on 02.12.: 17:27:06 dump
outputs/local-checkpoint-20261202-170448/crash/NFSTR_Server.exe.32884.dmp, 18:39:14 dump
outputs/local-checkpoint-20261202-181752/crash/NFSTR_Server.exe.5764.dmp, same EIP/read address/edi 617A696C).

Native [C][D][Emu] (server 0c394aa6):
  GameMode::update 1404300 has a native 'ready' timeout. Server_LevelUnloaded (D3318581) sets state [GM+18] = 1, timer
  [GM+1C] = 0 and clears the player list [GM+20..24] (VT slot 3 13F8C30). Only when every listed human reported 'ready'
  (92A94A96 -> 13F5700/13F5730/13F5760 -> 14027C0) the state becomes 2. With state 1 for more than 60 s (constant
  23E9448) the block 14043AE..1404403 runs: for every human not ready yet backend = 13EAB90() ([28E62E8]);
  session = backend->vt[0x34](); 13CAF90(session, id). 13CAF90 is a NON-virtual method of the Blaze session (VT 25B7140,
  +14 = Blaze game) and reads [session+14] -> 1A4F680 -> 1A4A580 (roster [+20C..+210]).
  The LAN server runs LocalServerBackend (VT 25BCC80, slot 14 names it 'LanServerBackend'). Its vt[0x34] (13EFD10, 'mov
  eax,[ecx+54]; ret', a pure getter like the Blaze 13C7FA0 'mov eax,[ecx+70]' and the historic 13EFDC0) returns a
  4-byte null object (VT 25B6BC8, new(4), every method 0/false). 13CAF90 then reads 16 bytes behind the 4-byte block ->
  any pointer -> crash in 1A4A5A3. It happens after every level change (back to the menu at 17:27, 'Continue The Run'
  after 13.41 at 18:39) once no human reports 'ready' within 60 s.

Callers of 13CAF90 [C] (static search over call/jmp rel32, jcc, short jumps, absolute and RVA references):
  14043F9  the first kick loop of the 60 s block (the crash path)                -> guarded at 14043AE (loop skipped)
  14044BE  the second loop of the same block, only for count = session->vt[0x1C]() > 0; the null session answers 0
           (virtual, so LAN never gets there; the loop also reads [session+14] at 1404440 only inside that loop)
  13CC774  13CC750 = BlazeServerBackend VT 25B7034 slot 6 (only with the Blaze backend, checks [[this+70]+14] first)
  13F2305  inside 13F22D0 ('kick player by index': [[28A3220]+A4][idx]+20 -> 13EAB90 (call at 13F22E6) -> vt[0x34]
           -> 13CAF90): the SAME session path and the same weakness as the crash. 13F22D0 itself has NO static reference
           in 0c394aa6 (no call/jmp/jcc/short jump, no absolute pointer, no RVA), so it is unreachable unless through a
           pointer computed at run time. Guarded anyway (preventive, 5 bytes): CALL site 13F2305.

Fix (code 'D' of its own: own copy of fs.init_code like 0/F, bit 1 of the own flags word .lankicd+1C0; new sections
.lankick/.lankicd, appended LAST, after .h151s1d):
  L  14043AE 'mov edi,[ebx+20]; push ebp; mov ebp,[ebx+24]' (7 bytes, pass-through only, the loop's only jump target is
     14043C0) -> 'jmp .lankick+000; nop; nop'. +000 is the experiment_switches.wrapper form: 'D' in THERUN_FIX_OFF ->
     the native replay +140 (the 7 original bytes, jmp 14043B5), else the loop guard +080: it fetches the session the
     native way (13EAB90, vt[0x34]); with a session whose VT is NOT 25B7140 (Blaze) only the first kick loop is skipped
     (edi = ebp -> 'cmp edi,ebp; je 1404405'); with a Blaze session, no backend or no session: native. Everything else
     stays native: the second loop and 1404516 ask the session virtually (null session: count 0), then 1403A90.
  C  13F2305 'call 13CAF90' -> 'call .lankick+040' (wrapper form, same flag): 'D' -> jmp 13CAF90 (native), else the call
     guard +100: session VT 25B7140 -> jmp 13CAF90 (unchanged stack, return address 13F230A), otherwise 'ret 8' without
     the call (callee-cleaned like 13CAF90; the caller ignores EAX/flags: 'pop esi; ret 4').
  Afterwards the server stays in state 1 and kicks nobody (a LAN server cannot kick through Blaze anyway); a client that
  reports 'ready' later lets it go on natively. Whether the clients carry on is a live question [S].
Counters (.lankicd): +00 ENTERED (60 s block reached with D on), +04 NATIVE (Blaze session: native kick), +08 SKIPPED
  (kick loop skipped), +0C LAST_VT (last foreign session VT, 25B6BC8 = the LAN null session), +10 C_CALLS, +14 C_NATIVE,
  +18 C_SKIPPED (13F2305), +20/+24 wrapper L on/off, +28/+2C wrapper C on/off (off = D in THERUN_FIX_OFF). With D off the
  block entries show up as 'sw_off' (the native crash path is reached).
Preselection: D is ON in the launcher preset QEHO680F (decision VERDRAHTUNG-2026-12-02.md: with D off the native crash
stays; the guard only acts on that path). Nothing here installs, starts or writes anything outside the returned bytes.
"""
import hashlib
import struct

from checkpoint_humans_adapter import Code
from pe_image_readonly import PE32
import fix_switches as fs

SITE = 0x14043AE
ORIGINAL = bytes.fromhex('8b7b20558b6b24')        # mov edi,[ebx+20]; push ebp; mov ebp,[ebx+24]
RESUME = 0x14043B5                                 # cmp edi,ebp; je 1404405
LOOP_HEAD = 0x14043C0                              # the loop's only jump target (behind the site)
BACKEND_GETTER = 0x13EAB90                         # mov eax,[28E62E8]; ret
BLAZE_SESSION_VT = 0x25B7140                       # session of the BlazeServerBackend (13D6A90), +14 = Blaze game
LAN_BACKEND_VT = 0x25BCC80                         # LocalServerBackend ('LanServerBackend'), vt[0x34] = 13EFD10
BLAZE_BACKEND_VT = 0x25B7034                       # BlazeServerBackend, vt[0x34] = 13C7FA0 ('mov eax,[ecx+70]')
LAN_NULL_SESSION_VT = 0x25B6BC8                    # 4-byte null session of the LAN/historic backends
KICK_BY_ID = 0x13CAF90                             # non-virtual, reads [session+14]
GAMEMODE_UPDATE = 0x1404300
# second caller (13F22D0, statically unreferenced): call 13CAF90 at 13F2305, returns to 13F230A
CALL_FUNC, CALL_SITE, CALL_RETURN = 0x13F22D0, 0x13F2305, 0x13F230A
CALL_FUNC_BYTES = bytes.fromhex('a120328a028b88a40000008b542404568b349183c620e8a588ffff85c0741b8b108bc88b4234ffd0'
                                '85c0740e8b4e048b1651528bc8e8868cfdff5ec20400')
CODE_SECTION, DATA_SECTION = b'.lankick', b'.lankicd'
CODE_OFF = 'D'                                     # 02.12.: freed (was reserved for the client .teamcp getter)
BITS = {CODE_OFF: 1}
ENTRY_LOOP, ENTRY_CALL, GUARD_OFFSET, CALL_GUARD_OFFSET, REPLAY_OFFSET, INIT_OFFSET = 0x000, 0x040, 0x080, 0x100, 0x140, 0x200
# .lankicd
ENTERED, NATIVE, SKIPPED, LAST_VT = 0, 4, 8, 0xC
C_CALLS, C_NATIVE, C_SKIPPED = 0x10, 0x14, 0x18
SW_ON, SW_OFF, CSW_ON, CSW_OFF = 0x20, 0x24, 0x28, 0x2C
DATA_SIZE = 0x200
COUNTERS = (('entered', ENTERED), ('native', NATIVE), ('skipped', SKIPPED), ('last_vt', LAST_VT),
            ('c_calls', C_CALLS), ('c_native', C_NATIVE), ('c_skipped', C_SKIPPED),
            ('sw_on', SW_ON), ('sw_off', SW_OFF), ('csw_on', CSW_ON), ('csw_off', CSW_OFF))
assert CSW_OFF + 4 <= fs.FLAGS and fs.NAME + len(fs.ENV_NAME) <= DATA_SIZE
_fs_codes = {k for n, v in vars(fs).items() if n.endswith('BITS') and isinstance(v, dict) for k in v}
if set(BITS) & (_fs_codes | set(fs.RESERVED)) or any(len(k) != 1 or k not in fs.CODES for k in BITS):
    raise ValueError('code D collides with a fix_switches code or is still reserved')


def _abs(c, op, value):
    c.emit(op)
    c.data += struct.pack('<I', value)


def guard_code(base, stats):
    """Loop guard (+080), entered by 'jmp' from the L wrapper with the registers of 14043AE (the candidate's stub)."""
    c = Code(base)
    c.emit('9c60')                                              # pushfd; pushad
    _abs(c, 'ff05', stats + ENTERED)
    c.branch('e8', BACKEND_GETTER)                              # eax = backend (as 14043DA)
    c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('8b108bc8ff5234')                                    # mov edx,[eax]; mov ecx,eax; call [edx+34]
    c.emit('85c0'); c.branch('0f84', 'native')
    _abs(c, '8138', BLAZE_SESSION_VT); c.branch('0f84', 'native')   # cmp dword [eax], 25B7140
    _abs(c, 'ff05', stats + SKIPPED)
    c.emit('8b08'); _abs(c, '890d', stats + LAST_VT)            # mov ecx,[eax]; mov [LAST_VT],ecx
    c.emit('619d')                                              # popad; popfd
    c.emit(ORIGINAL.hex())
    c.emit('89ef')                                              # mov edi,ebp -> empty loop
    c.branch('e9', RESUME)
    c.label('native')
    _abs(c, 'ff05', stats + NATIVE)
    c.emit('619d')
    c.emit(ORIGINAL.hex())
    c.branch('e9', RESUME)
    return c.finish()


def call_guard_code(base, stats):
    """Call guard (+100), entered by 'jmp' from the C wrapper: [esp] = 13F230A, [esp+4/8] = id, ECX = session."""
    c = Code(base)
    _abs(c, 'ff05', stats + C_CALLS)
    _abs(c, '8139', BLAZE_SESSION_VT); c.branch('0f85', 'skip')     # cmp dword [ecx], 25B7140
    _abs(c, 'ff05', stats + C_NATIVE)
    c.branch('e9', KICK_BY_ID)
    c.label('skip')
    _abs(c, 'ff05', stats + C_SKIPPED)
    c.emit('50'); c.emit('8b01'); _abs(c, 'a3', stats + LAST_VT); c.emit('58')   # push eax; mov eax,[ecx]; mov [LAST_VT],eax; pop eax
    c.emit('c20800')                                            # ret 8 (thiscall with two dwords, as 13CAF90)
    return c.finish()


def replay_code(base):
    """D off at 14043AE: the 7 original bytes, then jmp 14043B5 (position independent)."""
    c = Code(base)
    c.emit(ORIGINAL.hex())
    c.branch('e9', RESUME)
    return c.finish()


def make_code(code, data):
    """Whole .lankick: +000 L wrapper, +040 C wrapper, +080 loop guard, +100 call guard, +140 replay, +200 routine."""
    import experiment_switches as xs                           # read-only use of the usual wrapper form
    init, flags = code + INIT_OFFSET, data + fs.FLAGS
    parts = ((ENTRY_LOOP, xs.wrapper(code + ENTRY_LOOP, init, flags, BITS[CODE_OFF], data + SW_ON,
                                     code + GUARD_OFFSET, code + REPLAY_OFFSET)),
             (ENTRY_CALL, xs.wrapper(code + ENTRY_CALL, init, flags, BITS[CODE_OFF], data + CSW_ON,
                                     code + CALL_GUARD_OFFSET, KICK_BY_ID)),
             (GUARD_OFFSET, guard_code(code + GUARD_OFFSET, data)),
             (CALL_GUARD_OFFSET, call_guard_code(code + CALL_GUARD_OFFSET, data)),
             (REPLAY_OFFSET, replay_code(code + REPLAY_OFFSET)),
             (INIT_OFFSET, fs.init_code(code + INIT_OFFSET, data, bits=BITS, ready_last=True)))
    out = bytearray()
    for offset, blob in parts:
        if len(out) > offset: raise ValueError('.lankick part at +%X overlaps' % offset)
        out += b'\xcc' * (offset - len(out)) + blob
    return bytes(out + b'\xcc' * (-len(out) % 16))


def data_init():
    d = bytearray(DATA_SIZE)
    at, name = fs.data_patch(); d[at:at + len(name)] = name
    return bytes(d)


def _rel(op, site, target): return bytes.fromhex(op) + struct.pack('<i', target - site - len(op) // 2 - 4)


def _sections(pe):
    return {s['name']: pe.base + s['rva'] for s in pe.sections}


def anchors(pe):
    """Raises ValueError unless the native context of both sites is there (before or after the patch)."""
    if pe.read(0x14043A0, 14) != bytes.fromhex('660f2f0548943e020f863a010000'):
        raise ValueError('60 s compare before 14043AE changed')
    if pe.read(RESUME, 4) != bytes.fromhex('3bfd744c') or pe.read(LOOP_HEAD, 3) != bytes.fromhex('833f01'):
        raise ValueError('loop at 14043B5/14043C0 changed')
    if pe.read(0x14043F9, 5) != _rel('e8', 0x14043F9, KICK_BY_ID):
        raise ValueError('14043F9 is not CALL 13CAF90')
    func = pe.read(CALL_FUNC, len(CALL_FUNC_BYTES))
    at = CALL_SITE - CALL_FUNC
    if func[:at] + func[at + 5:] != CALL_FUNC_BYTES[:at] + CALL_FUNC_BYTES[at + 5:]:
        raise ValueError('13F22D0 (kick by index) changed')
    if pe.read(KICK_BY_ID, 9) != bytes.fromhex('83ec18568bf18b4e14'):
        raise ValueError('13CAF90 changed')
    if pe.read(BACKEND_GETTER, 6) != bytes.fromhex('a1e8628e02c3'):
        raise ValueError('13EAB90 is not the backend getter')
    for vt, getter in ((LAN_BACKEND_VT, 0x13EFD10), (BLAZE_BACKEND_VT, 0x13C7FA0)):    # both pure getters
        if struct.unpack('<I', pe.read(vt + 0x34, 4))[0] != getter:
            raise ValueError('backend VT %X slot 0x34 is not %X' % (vt, getter))


def check(raw):
    """'native' (14043AE original, 13F2305 calls 13CAF90) | 'patched' (both into .lankick) | raises."""
    pe = PE32(bytes(raw))
    anchors(pe)
    loop, call = pe.read(SITE, 7), pe.read(CALL_SITE, 5)
    own = _sections(pe).get(CODE_SECTION.decode())
    if own is None:
        if loop != ORIGINAL: raise ValueError('unexpected bytes at 14043AE: ' + loop.hex())
        if call != _rel('e8', CALL_SITE, KICK_BY_ID): raise ValueError('13F2305 does not call 13CAF90: ' + call.hex())
        return 'native'
    if loop != _rel('e9', SITE, own + ENTRY_LOOP) + b'\x90\x90' or call != _rel('e8', CALL_SITE, own + ENTRY_CALL):
        raise ValueError('.lankick present but 14043AE/13F2305 not hooked')
    return 'patched'


def patch_server(raw):
    """Server with native 14043AE/13F2305 (0c394aa6 or the experiment build after F and S1) -> (bytes, info).
    Changes 7 bytes at 14043AE and the rel32 of 13F2305, appends .lankick/.lankicd. Writes nothing."""
    from patch_cutscene_ai import append_sections
    import experiment_switches as xs
    raw = bytes(raw)
    if check(raw) != 'native': raise ValueError('kick guard already installed')
    if xs.import_name(raw, fs.GETENV_IAT) != xs.GETENV_NAME: raise ValueError('server IAT 2A8B850 is not GetEnvironmentVariableA')
    registered = getattr(xs, 'LAN_KICK_BITS', None)              # 02.12. (wired): code D is registered for THIS module only
    own = [getattr(xs, n, {}) for n in ('QTE_SHM_BITS', 'VEGAS_TRAFFIC_BITS', 'GARAGE_SERVER_BITS')]
    if any(set(BITS) & set(o) for o in own) or (registered is not None and registered != BITS) or \
            (CODE_OFF in xs.LETTERS and xs.LETTERS[CODE_OFF][1] != __name__):
        raise ValueError('code D already used')

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000)
    out, code_va, data_va = append_sections(raw, factory, data_init(), CODE_SECTION, DATA_SECTION)
    out = bytearray(out); view = PE32(bytes(out))
    at = view.offset(SITE, 7); out[at:at + 7] = _rel('e9', SITE, code_va + ENTRY_LOOP) + b'\x90\x90'
    at = view.offset(CALL_SITE, 5); out[at:at + 5] = _rel('e8', CALL_SITE, code_va + ENTRY_CALL)
    out = bytes(out)
    return out, dict(code=hex(code_va), stats=hex(data_va), loop_wrapper=hex(code_va + ENTRY_LOOP),
                     call_wrapper=hex(code_va + ENTRY_CALL), guard=hex(code_va + GUARD_OFFSET),
                     call_guard=hex(code_va + CALL_GUARD_OFFSET), replay=hex(code_va + REPLAY_OFFSET),
                     routine=hex(code_va + INIT_OFFSET), flags=hex(data_va + fs.FLAGS), site=hex(SITE),
                     call_site=hex(CALL_SITE), resume=hex(RESUME), kick=hex(KICK_BY_ID), off_code=CODE_OFF,
                     base_sha256=hashlib.sha256(raw).hexdigest(), sha256=hashlib.sha256(out).hexdigest(),
                     installed=False, wired=True, gameplay_verified=False)


def decode(data):
    """.lankicd bytes -> counters (for a live reader); flags/ready of the own routine."""
    d = {name: struct.unpack_from('<I', data, off)[0] for name, off in COUNTERS}
    d['flags'], d['ready'] = struct.unpack_from('<II', data, fs.FLAGS)
    return d
