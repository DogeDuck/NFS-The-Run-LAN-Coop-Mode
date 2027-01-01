"""CLIENT code '8' (Claude 27.11.2026, offline; wired in experiment_switches on 29.11.2026, formerly qte_shm_candidate.py,
which stays as an import alias; not live-tested): QTE mirror transport over named shared memory (plan step 2a).

SPEICHERZUGRIFFE-INS-SPIEL-PLAN-2026-11-27.md step 2. Without this module Start-SessionTools.ps1 starts qte_mirror_net.ps1 on
host and guest: a process handle (access 0x38) + read of SEND_MASK/SEND_SEQ (data +40/+44, host, every 10 ms) or a write
of RECV_MASK/RECV_TICK (data +48/+4C, guest, per UDP packet) in the static block .qtehudr 2B9C000 of the shipped stub
qte_host_mirror_adapter (.qtehud 2B9B000, called at 8D2FF5 'call 57B5B0').

Wiring (29.11.2026, QTE-SHM-VERDRAHTUNG-2026-11-29.md): experiment_switches.client applies this module LAST (after 7 and 6),
as a HEAD link at 8D2FF5 in front of the shipped .qtehud (no .expsw wrapper there). Code '8' (own routine copy, bit 1 of
the .qteshmd flags word, experiment_switches.QTE_SHM_BITS) is OFF in the launcher preset QEHO680. With 8 on, Start-Coop.ps1
gives the game THERUN_COOP_SHM=Local\\TheRunCoop-<GUID> (Coop-FixSwitch.ps1 Set-CoopQteShmStartInfo) and
Start-SessionTools.ps1 starts qte_mirror_shm.ps1 (MemoryMappedFile only) instead of qte_mirror_net.ps1; if the page does not
come (or that script ends early), qte_mirror_net.ps1 starts once as before (launcher.log 'qte-mirror ... mode=fallback').
Without the variable, or after any open failure, the stub stays on the static block, so qte_mirror_net.ps1 keeps working.

This module leaves .qtehud/.qtehudr byte-identical and puts a link IN FRONT of it at 8D2FF5:
  8D2FF5 call -> .qteshm +000 switch wrapper (code '8' = bit 1 of the own flags word, own fix_switches.init_code copy)
     on : +040 mirror stub   off: the shipped stub 2B9B000 directly (exactly 8e4fd973)
  mirror stub = PRE (pushfd/pushad): once per process open the page; then copy page RECV -> static +48/+4C
                CALL the shipped stub with the caller's mask argument (it merges, publishes, tail-jumps to 57B5B0,
                57B5B0 'ret 4' comes back here)
                POST (pushfd/pushad): copy static SEND +40/+44 -> page; 'ret 4' to 8D2FFA.
So the shipped stub sees exactly the static fields the old guest script wrote (WPM), and the page carries exactly the
static SEND fields the old host script read (RPM), in the same frame (no extra latency on SEND; RECV that arrives
DURING a frame is seen one frame later instead of maybe in that frame).

Open (once, lock cmpxchg STATE 0 -> 1, so a second thread or a re-entrant call never opens twice; it uses the static
block until STATE = 2):
  GetEnvironmentVariableA('THERUN_COOP_SHM', buf, 0x40): 17..63 chars, prefix exactly 'Local\\TheRunCoop', then only
  [0-9A-Za-z-] (no 'Global\\', no backslash, no path)          else REASON 1 (absent) / 2 (bad name)
  CreateFileMappingA(-1, NULL, PAGE_READWRITE, 0, 0x1000, buf)   0 -> 3 (LAST_ERROR kept)
  GetLastError() == ERROR_ALREADY_EXISTS (183) -> 4: someone else created it (second client with the same name,
  squatter): close, use the static block
  MapViewOfFile(h, FILE_MAP_READ|FILE_MAP_WRITE, 0, 0, 0x1000)  0 -> 5 / not page aligned -> 6 / magic or PID word not
  zero -> 7 (unmap + close on every failure after the handle)
  header: +04 VERSION 1, +08 PID (GetCurrentProcessId), +0C static block VA, then +00 MAGIC 'TRQS' last; VIEW, STATE 2.
A failed open is never retried (STATE 3): the stub stays the shipped stub with two extra 'cmp' per frame.
Page (0x1000): +00 'TRQS', +04 version, +08 client PID, +0C static VA, +10 heartbeat (stub calls), +40 SEND_MASK,
+44 SEND_SEQ, +48 RECV_MASK, +4C RECV_TICK (same offsets as the static block). The page RECV pair is read tick, mask,
tick again (the script writes both as one aligned 8-byte store); a changed tick counts TORN and is copied next frame.
SEND is written mask first, then seq (x86 store order: a reader that sees the new seq sees the new mask).
Registers, EFLAGS (also those 57B5B0 returns with), EAX/EDX of 57B5B0, the stack, x87/SSE state (fxsave around the
kernel32 calls) are kept. Nothing here installs, starts or writes anything outside the returned bytes.
"""
import struct

import fix_switches as fs
import qte_host_mirror_adapter as q
from checkpoint_humans_adapter import Code
from patch_cutscene_ai import append_sections
from pe_image_readonly import PE32

CODE_SECTION, DATA_SECTION = b'.qteshm', b'.qteshmd'
OLD_CODE_SECTION, OLD_DATA_SECTION = '.qtehud', '.qtehudr'
SITE, NATIVE = q.SITE, q.TARGET                       # 8D2FF5 'call ...', 57B5B0 (thiscall, ret 4)
SITE_BEFORE = bytes.fromhex('8d4c2418518b8e50010000')   # lea ecx,[esp+18]; push ecx; mov ecx,[esi+150]; then the call
GETENV_IAT = fs.GETENV_IAT                            # 2A8B850
CFM_IAT, MVF_IAT, UNMAP_IAT = 0x2A8B7FC, 0x2A8B800, 0x2A8B804
CLOSE_IAT, LASTERR_IAT, PID_IAT, TICK_IAT = 0x2A8B924, 0x2A8B76C, 0x2A8B6E0, q.GETTICK_IAT
IAT_NAMES = {GETENV_IAT: 'GetEnvironmentVariableA', CFM_IAT: 'CreateFileMappingA', MVF_IAT: 'MapViewOfFile',
             UNMAP_IAT: 'UnmapViewOfFile', CLOSE_IAT: 'CloseHandle', LASTERR_IAT: 'GetLastError',
             PID_IAT: 'GetCurrentProcessId', TICK_IAT: 'GetTickCount'}
ENV_SHM = b'THERUN_COOP_SHM\0'
PREFIX = b'Local\\TheRunCoop'
NAME_MAX = 0x40                                       # buffer incl. NUL: at most 63 characters
PAGE = 0x1000
PAGE_READWRITE, FILE_MAP_RW, ERROR_ALREADY_EXISTS = 4, 6, 183
MAGIC, VERSION = b'TRQS', 1
P_MAGIC, P_VERSION, P_PID, P_STATIC, P_HEARTBEAT = 0x00, 0x04, 0x08, 0x0C, 0x10
FIELDS = (q.SEND_MASK, q.SEND_SEQ, q.RECV_MASK, q.RECV_TICK)     # 40 44 48 4C on the page and in the static block
CODE_OFF = '8'
BITS = {CODE_OFF: 1}
ENTRY_SWITCH, ENTRY_MIRROR, ENTRY_OPEN, INIT_OFFSET = 0x000, 0x040, 0x200, 0x500
# data .qteshmd
(CALLS, STATE, REASON, VIEW, HANDLE, OPEN_TRIES, RECV_COPIES, SEND_COPIES, LAST_RM, LAST_RT, BUSY, TORN, SW_ON, SW_OFF,
 LAST_ERROR) = range(0, 0x3C, 4)
NAME_BUF, ENV_NAME_AT = 0x40, 0x80
DATA_SIZE = 0x200
ST_NEW, ST_OPENING, ST_OPEN, ST_FAILED = 0, 1, 2, 3
R_NONE, R_NO_ENV, R_BAD_NAME, R_CREATE, R_EXISTED, R_MAP, R_BAD_VIEW, R_NOT_FRESH = range(8)
assert NAME_BUF + NAME_MAX <= ENV_NAME_AT and ENV_NAME_AT + len(ENV_SHM) <= fs.FLAGS
assert fs.NAME + len(fs.ENV_NAME) <= DATA_SIZE
COUNTERS = (('calls', CALLS), ('state', STATE), ('reason', REASON), ('view', VIEW), ('handle', HANDLE),
            ('open_tries', OPEN_TRIES), ('recv_copies', RECV_COPIES), ('send_copies', SEND_COPIES),
            ('last_recv_mask', LAST_RM), ('last_recv_tick', LAST_RT), ('busy', BUSY), ('torn', TORN),
            ('sw_on', SW_ON), ('sw_off', SW_OFF), ('last_error', LAST_ERROR))


def data_init():
    raw = bytearray(DATA_SIZE)
    raw[ENV_NAME_AT:ENV_NAME_AT + len(ENV_SHM)] = ENV_SHM
    at, name = fs.data_patch(); raw[at:at + len(name)] = name
    return bytes(raw)


def _a(c, op, value):
    c.emit(op); c.data += struct.pack('<I', value & 0xFFFFFFFF)


def _mirror(c, code, data, old, static):
    d = lambda off: data + off
    c.emit('9c60')                                                   # pushfd; pushad
    _a(c, 'ff05', d(CALLS))
    _a(c, '833d', d(STATE)); c.emit('00'); c.branch('0f85', 'have_state')
    c.emit('31c0' 'b901000000' 'f00fb10d'); c.data += struct.pack('<I', d(STATE))   # lock cmpxchg [STATE],ecx (0 -> 1)
    c.branch('0f85', 'have_state')                                   # another thread / outer call is opening
    c.branch('e8', code + ENTRY_OPEN)
    c.label('have_state')
    _a(c, '833d', d(STATE)); c.emit('02'); c.branch('0f84', 'ready')
    _a(c, '833d', d(STATE)); c.emit('01'); c.branch('0f85', 'pre_done')
    _a(c, 'ff05', d(BUSY)); c.branch('e9', 'pre_done')
    c.label('ready')
    _a(c, '8b35', d(VIEW))                                           # esi = page
    _a(c, 'a1', d(CALLS)); c.emit('8946' + bytes([P_HEARTBEAT]).hex())
    c.emit('8b56%02x' % q.RECV_TICK); c.emit('8b46%02x' % q.RECV_MASK)
    c.emit('3b56%02x' % q.RECV_TICK); c.branch('0f85', 'torn')      # tick, mask, tick: one consistent pair
    _a(c, '3b05', d(LAST_RM)); c.branch('0f85', 'copy')
    _a(c, '3b15', d(LAST_RT)); c.branch('0f84', 'pre_done')
    c.label('copy')
    _a(c, 'a3', d(LAST_RM)); _a(c, '8915', d(LAST_RT))
    _a(c, 'a3', static + q.RECV_MASK); _a(c, '8915', static + q.RECV_TICK)   # what the old guest script wrote (WPM)
    _a(c, 'ff05', d(RECV_COPIES)); c.branch('e9', 'pre_done')
    c.label('torn'); _a(c, 'ff05', d(TORN))
    c.label('pre_done')
    c.emit('619d')                                                   # popad; popfd
    c.emit('ff742404')                                               # push [esp+4] (the caller's mask pointer)
    c.branch('e8', old)                                              # shipped stub -> 57B5B0 -> ret 4 back here
    c.emit('9c60')
    _a(c, '833d', d(STATE)); c.emit('02'); c.branch('0f85', 'post_done')
    _a(c, '8b35', d(VIEW))
    _a(c, 'a1', static + q.SEND_MASK); _a(c, '8b15', static + q.SEND_SEQ)
    c.emit('3b56%02x' % q.SEND_SEQ); c.branch('0f85', 'send')
    c.emit('3b46%02x' % q.SEND_MASK); c.branch('0f84', 'post_done')
    c.label('send')
    c.emit('8946%02x' % q.SEND_MASK); c.emit('8956%02x' % q.SEND_SEQ)   # mask first, then seq
    _a(c, 'ff05', d(SEND_COPIES))
    c.label('post_done')
    c.emit('619d' 'c20400')                                          # popad; popfd; ret 4


def _open(c, data, static):
    """Called once from the PRE part (inside its pushad): may clobber every GPR but ESP/EBP (restored)."""
    d = lambda off: data + off
    c.emit('5589e5' '81ec20020000' '83e4f0' '0fae0424')             # push ebp; mov ebp,esp; aligned fxsave
    _a(c, 'ff05', d(OPEN_TRIES))
    c.emit('6a%02x' % NAME_MAX); _a(c, '68', d(NAME_BUF)); _a(c, '68', d(ENV_NAME_AT)); _a(c, 'ff15', GETENV_IAT)
    c.emit('85c0'); c.branch('0f84', 'no_env')
    c.emit('83f8%02x' % NAME_MAX); c.branch('0f83', 'bad_name')     # too long (returns the needed size)
    c.emit('83f8%02x' % (len(PREFIX) + 1)); c.branch('0f82', 'bad_name')
    for i in range(0, len(PREFIX), 4):
        _a(c, '813d', d(NAME_BUF + i)); c.data += PREFIX[i:i + 4]; c.branch('0f85', 'bad_name')
    c.emit('89c1' '83e9%02x' % len(PREFIX)); _a(c, 'be', d(NAME_BUF + len(PREFIX)))
    c.label('chars')
    c.emit('8a06' '3c2d'); c.branch('0f84', 'ch_ok')                # '-'
    c.emit('88c2' '80ea30' '80fa09'); c.branch('0f86', 'ch_ok')     # '0'..'9'
    c.emit('88c2' '80e2df' '80ea41' '80fa19'); c.branch('0f87', 'bad_name')   # 'A'..'Z' / 'a'..'z'
    c.label('ch_ok'); c.emit('4649'); c.branch('0f85', 'chars')
    c.emit('c60600')                                                 # NUL after the checked characters
    _a(c, '68', d(NAME_BUF)); _a(c, '68', PAGE); c.emit('6a00' '6a%02x' % PAGE_READWRITE + '6a00' '6aff')
    _a(c, 'ff15', CFM_IAT)
    c.emit('85c0'); c.branch('0f84', 'create_failed')
    _a(c, 'a3', d(HANDLE)); c.emit('89c3')                           # ebx = handle (kept by the imports)
    _a(c, 'ff15', LASTERR_IAT); _a(c, '3d', ERROR_ALREADY_EXISTS); c.branch('0f84', 'existed')
    _a(c, '68', PAGE); c.emit('6a00' '6a00' '6a%02x' % FILE_MAP_RW + '53'); _a(c, 'ff15', MVF_IAT)
    c.emit('85c0'); c.branch('0f84', 'map_failed')
    c.emit('89c6'); _a(c, 'f7c6', PAGE - 1); c.branch('0f85', 'bad_view')
    c.emit('833e00'); c.branch('0f85', 'not_fresh')
    c.emit('837e%02x00' % P_PID); c.branch('0f85', 'not_fresh')
    c.emit('c746%02x' % P_VERSION); c.data += struct.pack('<I', VERSION)
    _a(c, 'ff15', PID_IAT); c.emit('8946%02x' % P_PID)
    c.emit('c746%02x' % P_STATIC); c.data += struct.pack('<I', static)
    c.emit('c706'); c.data += MAGIC                                  # magic last: the header is complete
    _a(c, '8935', d(VIEW))
    _a(c, 'c705', d(STATE)); c.data += struct.pack('<I', ST_OPEN)
    c.branch('e9', 'out')
    def reason(r): _a(c, 'c705', d(REASON)); c.data += struct.pack('<I', r)
    c.label('no_env'); reason(R_NO_ENV); c.branch('e9', 'failed')
    c.label('bad_name'); reason(R_BAD_NAME); c.branch('e9', 'failed')
    c.label('create_failed'); _a(c, 'ff15', LASTERR_IAT); _a(c, 'a3', d(LAST_ERROR)); reason(R_CREATE); c.branch('e9', 'failed')
    c.label('existed'); _a(c, 'a3', d(LAST_ERROR)); reason(R_EXISTED); c.branch('e9', 'close')
    c.label('map_failed'); _a(c, 'ff15', LASTERR_IAT); _a(c, 'a3', d(LAST_ERROR)); reason(R_MAP); c.branch('e9', 'close')
    c.label('bad_view'); reason(R_BAD_VIEW); c.branch('e9', 'unmap')
    c.label('not_fresh'); reason(R_NOT_FRESH)
    c.label('unmap'); c.emit('56'); _a(c, 'ff15', UNMAP_IAT)
    c.label('close'); c.emit('53'); _a(c, 'ff15', CLOSE_IAT)
    _a(c, 'c705', d(HANDLE)); c.data += struct.pack('<I', 0)
    c.label('failed'); _a(c, 'c705', d(STATE)); c.data += struct.pack('<I', ST_FAILED)
    c.label('out'); c.emit('0fae0c24' '89ec5d' 'c3')                 # fxrstor; mov esp,ebp; pop ebp; ret


def make_code(code, data, old, static):
    """Whole .qteshm section: code VA `code`, data VA `data`, `old` = shipped stub (previous target of 8D2FF5),
    `static` = its data block (.qtehudr)."""
    import experiment_switches as xs                                 # the usual wrapper form (read-only use)
    w = xs.wrapper(code + ENTRY_SWITCH, code + INIT_OFFSET, data + fs.FLAGS, BITS[CODE_OFF], data + SW_ON,
                   code + ENTRY_MIRROR, old)
    out = bytearray(w + b'\xcc' * (ENTRY_MIRROR - len(w)))
    for entry, make in ((ENTRY_MIRROR, lambda c: _mirror(c, code, data, old, static)),
                        (ENTRY_OPEN, lambda c: _open(c, data, static))):
        if len(out) > entry: raise ValueError('entry %X overlaps' % entry)
        out += b'\xcc' * (entry - len(out))
        c = Code(code + entry); make(c); out += c.finish()
    if len(out) > INIT_OFFSET: raise ValueError('stub overlaps the switch routine')
    out += b'\xcc' * (INIT_OFFSET - len(out))
    return bytes(out + fs.init_code(code + INIT_OFFSET, data, bits=BITS, ready_last=True))


def _target(read):
    b = read(SITE, 5)
    if b[0] != 0xE8: raise ValueError('8D2FF5 is not a CALL rel32')
    return SITE + 5 + struct.unpack('<i', b[1:])[0]


def shipped(raw):
    """(stub VA, static data VA) of the shipped QTE mirror (.qtehud/.qtehudr), checked byte for byte."""
    pe = PE32(bytes(raw))
    names = {s['name']: pe.base + s['rva'] for s in pe.sections}
    if OLD_CODE_SECTION not in names or OLD_DATA_SECTION not in names: raise ValueError('no shipped QTE mirror')
    old, static = names[OLD_CODE_SECTION], names[OLD_DATA_SECTION]
    blob = q.make_code(old, static)
    if pe.read(old, len(blob)) != blob: raise ValueError('.qtehud is not qte_host_mirror_adapter.make_code')
    if pe.read(static + q.NAME, len(q.ENV_NAME)) != q.ENV_NAME: raise ValueError('.qtehudr has no THERUN_COOP_ROLE')
    return old, static


def check(raw):
    """'native' (8D2FF5 -> shipped stub) or 'patched' (-> .qteshm wrapper); raises on any other state.
    29.11. (wired): 'patched' also needs .qteshmd and both sections exactly as make_code / data_init generate them for
    this image's addresses (an EXE file image; the data section changes only at run time)."""
    import scene_load_hold_adapter as slh
    pe = PE32(bytes(raw))
    if pe.read(SITE - len(SITE_BEFORE), len(SITE_BEFORE)) != SITE_BEFORE: raise ValueError('8D2FF5 context changed')
    for iat, name in IAT_NAMES.items():
        if slh.iat_name(bytes(raw), iat) != name: raise ValueError('IAT %X is not %s' % (iat, name))
    old, static = shipped(raw)
    own = [s for s in pe.sections if s['name'] == CODE_SECTION.decode()]
    target = _target(pe.read)
    if not own:
        if [s for s in pe.sections if s['name'] == DATA_SECTION.decode()]: raise ValueError('.qteshmd without .qteshm')
        if target != old: raise ValueError('8D2FF5 calls %X, not the shipped stub' % target)
        return 'native'
    code = pe.base + own[0]['rva']
    if target != code + ENTRY_SWITCH: raise ValueError('.qteshm present but 8D2FF5 does not call it')
    data = [pe.base + s['rva'] for s in pe.sections if s['name'] == DATA_SECTION.decode()]
    if len(own) != 1 or len(data) != 1: raise ValueError('.qteshm/.qteshmd not exactly once')
    blob = make_code(code, data[0], old, static)
    if pe.read(code, len(blob)) != blob:
        # R11 uses two previously empty CC runs. Validate the entire alternate
        # section plus both call sites, without skipping any bytes.
        from r11_lights import exact_variant
        if not (exact_variant(pe, code, blob) or exact_variant(pe, code, blob, unique=True)):
            raise ValueError('.qteshm is not qte_shm_adapter.make_code for this image')
    if pe.read(data[0], DATA_SIZE) != data_init(): raise ValueError('.qteshmd is not the initial data')
    return 'patched'


def patch_client(raw):
    """(patched image, info). Only the rel32 at 8D2FF5 changes in the old sections; .qtehud stays the fallback."""
    if check(raw) != 'native': raise ValueError('QTE shm adapter already applied')
    old, static = shipped(raw)
    out, code, data = append_sections(bytes(raw), lambda c, d: make_code(c, d or c + 0x10000, old, static),
                                      data_init(), CODE_SECTION, DATA_SECTION)
    out = bytearray(out)
    off = PE32(bytes(out)).offset(SITE, 5)
    out[off:off + 5] = b'\xe8' + struct.pack('<i', code + ENTRY_SWITCH - SITE - 5)
    return bytes(out), dict(code=hex(code), data=hex(data), wrapper=hex(code + ENTRY_SWITCH),
                            mirror=hex(code + ENTRY_MIRROR), open=hex(code + ENTRY_OPEN),
                            routine=hex(code + INIT_OFFSET), flags=hex(data + fs.FLAGS), previous=hex(old),
                            static=hex(static), off_code=CODE_OFF, site=hex(SITE), env=ENV_SHM[:-1].decode(),
                            chain='head link in front of the shipped .qtehud', installed=False, wired=True,
                            gameplay_verified=False)


def decode(raw):
    d = {name: struct.unpack_from('<I', raw, off)[0] for name, off in COUNTERS}
    d['flags'] = struct.unpack_from('<I', raw, fs.FLAGS)[0]
    d['ready'] = struct.unpack_from('<I', raw, fs.READY)[0]
    return d


def page_header(pid, static):
    """The 0x10 header bytes the client writes (for the script side and tests)."""
    return MAGIC + struct.pack('<3I', VERSION, pid, static)
