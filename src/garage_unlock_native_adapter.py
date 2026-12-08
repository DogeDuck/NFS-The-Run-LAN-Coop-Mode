"""CLIENT code '6' (Claude 27.11.2026, offline; wired in experiment_switches since the 0.7.15 rebuild of 27.11. abends, formerly
garage_unlock_inproc_candidate.py, not live-tested): the garage unlock of Unlock-Coop-Garage.ps1 inside the client.

SPEICHERZUGRIFFE-INS-SPIEL-PLAN-2026-11-27.md step 1. Today Start-Coop.ps1 starts Unlock-Coop-Garage.ps1 on every PC as a
hidden Start-Job: a process handle (access 0x438) + RPM/WPM every 2 s. This module does the same work in
the game's own frame, at the per-frame CALL E11B70 at E60AF7 (Experiment 8e4fd973: 'call 2BA8580' = Y wrapper, then
Y frame -> Z wrapper -> Z frame -> E11B70; 0.7.14 56dfa7c9: 'call E11B70' directly).

Same places, same values, same conditions as Unlock-Coop-Garage.ps1 (Tick, 2 s cadence):
  online  = [2888F7C] != 0, byte [online+8] == 0, dword [online+A4] == 3            (else OFFLINE)
  chain   = [2880420] -> +14 -> +34 -> +18 = array (each != 0), array >= 4,
            count = [array-4] in 1..1024                                            (else NOT_READY)
  same array and count as the last COMPLETE pass -> nothing (SAME)
  per car = [array+4i]: getter [[car]] must be exactly B8 90 6E AD 02 C3 (mov eax,2AD6E90; ret) and both flag bytes
            car+18 (IsRunTimeUnlocked) / car+19 (IsUnlocked) <= 1; where word [car+18] != 0101 -> write 01 01.
  last array/count are kept only after a complete pass (the script sets lastArray/lastCount at the end of Tick, too).
Deliberate differences (all stricter, none writes more):
  * ALL OR NOTHING: pass 1 only reads and checks every car; a foreign getter (BAD_TYPE) or a flag byte > 1 (BAD_FLAGS)
    sets DISABLED for the rest of the process and writes NOTHING. The script throws at the same car (and its job ends,
    InvalidOperationException is not caught), but has already written every car before it.
  * Every pointer is checked with VirtualQuery before it is read (own copy of scene_load_hold_adapter.readable_code,
    IAT 2A8B8E8). Where the script gets a Win32Exception (unreadable) and retries in 2 s, the stub counts NOT_READY,
    writes nothing and retries in 2 s. The car bytes [car, car+1A) must also be WRITABLE (PAGE_READWRITE etc., mask
    CC); WPM (the script) would have forced a write into a read-only page, the stub never does (NOT_READY).
  * Cadence: 'at least 2000 ms since the last check' with an unsigned difference and an ARMED flag (the plan's signed
    'now - NEXT_TICK < 0' with NEXT_TICK = 0 would wait up to 24.8 days once GetTickCount >= 2^31).
  * VT cache: a car with the same VT as the last checked car skips the VT/getter VirtualQuery (same bytes, checked once).
Switch: own copy of fix_switches.init_code (like tunnel1341_catchup_adapter 7/9), code '6' = bit 1 of the own flags word
in .gunlkd. With '6' in THERUN_FIX_OFF the wrapper jumps straight to the previous target (no tick, no read, no write);
Start-Coop.ps1 then starts Unlock-Coop-Garage.ps1 as before (fallback); without '6' the launcher starts no garage job
(package-manifest.json garage_unlock_native, Coop-FixSwitch.ps1 Test-CoopFixSwitchGarageScript, GARAGE-INPROC-2026-11-27.md).

Layout .gunlk: +000 switch wrapper (experiment_switches.wrapper form, own routine/flags), +040 unlock stub,
+300 readable routine (mask EE), +400 writable routine (mask CC), +500 own switch routine, +600 status publisher,
+700 page open. Data .gunlkd 0x200.

08.12.2026 (LAUFZEIT-PRUEFUNG-2026-12-08.md Nr. 4, offline, not live-tested): region cache of the two routines. Pass 1
called VirtualQuery (+ FXSAVE/FXRSTOR) up to 3 times per car in ONE frame. +300 and +400 now each keep the last region
that passed (RD_BASE/RD_END for mask EE, WR_BASE/WR_END for mask CC, spare .gunlkd bytes +64..+73 BEHIND the published
0x48 counter bytes; data_init is unchanged, all zero). [p, p+n) inside the cached range -> ZF = 1 without a system call;
else VirtualQuery as before and, only when the range passed, BASE = mbi.BaseAddress (the page of p), END = BaseAddress +
RegionSize (the end of the run of pages with the same state/protection). A hit therefore lies in exactly the range the
last successful VirtualQuery of the SAME mask described; the two caches are separate, a readable region never answers a
writable question. p + n with a carry never hits (and fails in the query path as before). Both ENDs are set to 0 at
every due 2-s check ('due') and again at the start of pass 1 ('new'), so a cached region is used only inside one stub
call (one frame of the game thread, both links E60AF7/E6073A run in Client::update); nothing survives to the next check.
garage_server_shm_adapter keeps the uncached query_code on purpose (query_code without cache = the old bytes): at most
18 queries per getter/report call there, its pointers are other players' objects across calls, .garsrv stays unchanged.

27.11.2026 spaet (REVIEW-2026-11-27-ABEND.md G1, PAKET-EXPERIMENT-2026-11-18.md section 17): status page for the launcher fallback,
without any process access from outside. Every stub call (6 on) ends in the publisher: once per process it opens a
named page (pattern of qte_shm_candidate: lock cmpxchg STATE 0 -> 1, GetEnvironmentVariableA('THERUN_COOP_GARAGE_SHM')
17..63 chars, prefix exactly 'Local\\TheRunCoop', then only [0-9A-Za-z-]; CreateFileMappingA(-1, NULL, PAGE_READWRITE,
0, 0x1000); ERROR_ALREADY_EXISTS -> not used; MapViewOfFile READ|WRITE; page aligned, magic and PID word 0; header
VERSION, PID, data VA, magic 'TRGU' last). Then every call copies the counters CALLS..BAD_INDEX (0x48 bytes) to page +40
and CALLS to page +10 (heartbeat). Any open failure: STATE 3 + REASON, unmap/close, never retried; the unlock itself is
unchanged on every path. Start-Coop.ps1 / start_local_checkpoint_test.ps1 read the page with
MemoryMappedFile.OpenExisting (Coop-FixSwitch.ps1 Read-CoopGarageStatus) and start Unlock-Coop-Garage.ps1 as the
fallback (Invoke-CoopGarageWatch).
Registers, EFLAGS and the stack are unchanged on every path (pushfd/pushad ... popad/popfd, then jmp previous).
Nothing here installs, starts or writes anything outside the returned bytes. Not live-tested.
"""
import struct

import fix_switches as fs
from checkpoint_humans_adapter import Code
from patch_cutscene_ai import append_sections
from pe_image_readonly import PE32

CODE_SECTION, DATA_SECTION = b'.gunlk', b'.gunlkd'
FRAME_SITE, FRAME_NATIVE = 0xE60AF7, 0xE11B70
# 'mov ecx,[esi+30]; test ecx,ecx; je +0C; fld [ebx+4]; push ecx; fstp [esp]' | call | 'cmp dword [ebx+8],0'
ANCHOR_BEFORE = bytes.fromhex('8b4e3085c9740cd9430451d91c24')
ANCHOR_AFTER = bytes.fromhex('837b0800')
Y_WRAPPER = 0x2BA8580                     # Experiment 8e4fd973: .expsw entry 22 (Y frame, chains the Z wrapper)
ONLINE = 0x2888F7C
ROOT = 0x2880420
ROOT_DATA, DATA_CATALOG, CATALOG_ARRAY = 0x14, 0x34, 0x18
FLAG_OFF = 0x18                            # car+18 IsRunTimeUnlocked, car+19 IsUnlocked
CAR_SPAN = FLAG_OFF + 2                    # bytes of a car the stub touches (VT .. +19)
GETTER_BYTES = bytes.fromhex('b8906ead02c3')   # mov eax,2AD6E90; ret  (GarageCar type info, as the script)
GARAGE_CAR_VT = 0x25A6CC4                  # .rdata VT whose slot 0 is 231FE60 = GETTER_BYTES (8e4fd973, tests only)
MAX_COUNT = 1024
PERIOD_MS = 2000
TICK_IAT = 0x2A8B8E4                       # KERNEL32!GetTickCount
VQUERY_IAT = 0x2A8B8E8                     # KERNEL32!VirtualQuery
CFM_IAT, MVF_IAT, UNMAP_IAT = 0x2A8B7FC, 0x2A8B800, 0x2A8B804                   # same slots as qte_shm_candidate
CLOSE_IAT, LASTERR_IAT, PID_IAT = 0x2A8B924, 0x2A8B76C, 0x2A8B6E0
IAT_NAMES = {TICK_IAT: 'GetTickCount', VQUERY_IAT: 'VirtualQuery', fs.GETENV_IAT: 'GetEnvironmentVariableA',
             CFM_IAT: 'CreateFileMappingA', MVF_IAT: 'MapViewOfFile', UNMAP_IAT: 'UnmapViewOfFile',
             CLOSE_IAT: 'CloseHandle', LASTERR_IAT: 'GetLastError', PID_IAT: 'GetCurrentProcessId'}
CODE_OFF = '6'
BITS = {CODE_OFF: 1}
READABLE_MASK, WRITABLE_MASK = 0xEE, 0xCC  # PAGE_READONLY|RW|WC|X_R|X_RW|X_WC  /  RW|WC|X_RW|X_WC
ENTRY_SWITCH, ENTRY_UNLOCK, ENTRY_READABLE, ENTRY_WRITABLE, INIT_OFFSET = 0x000, 0x040, 0x300, 0x400, 0x500
ENTRY_PUBLISH, ENTRY_OPEN = 0x600, 0x700
# data .gunlkd
(CALLS, PASSES, UNLOCKED, LAST_ARRAY, LAST_COUNT, LAST_TICK, OFFLINE, NOT_READY, DISABLED, BAD_TYPE, BAD_FLAGS,
 LAST_WRITTEN, SW_ON, SW_OFF, SAME, ARMED, CHECKS, BAD_INDEX) = range(0, 0x48, 4)
COUNTER_BYTES = BAD_INDEX + 4                      # 0x48: what the page carries at P_COUNTERS
# 27.11. spaet: status page (open state, like qte_shm_candidate)
STATE, REASON, VIEW, HANDLE, OPEN_TRIES, LAST_ERROR, BUSY = range(0x48, 0x64, 4)
# 08.12.: region caches of the routines +300 / +400 (not on the status page, not in COUNTERS; END 0 = empty)
RD_BASE, RD_END, WR_BASE, WR_END = range(0x64, 0x74, 4)
NAME_BUF, ENV_NAME_AT = 0x80, 0xC0
ENV_SHM = b'THERUN_COOP_GARAGE_SHM\0'
PREFIX = b'Local\\TheRunCoop'
NAME_MAX = 0x40                                    # buffer incl. NUL: at most 63 characters
PAGE = 0x1000
PAGE_READWRITE, FILE_MAP_RW, ERROR_ALREADY_EXISTS = 4, 6, 183
MAGIC, VERSION = b'TRGU', 1
P_MAGIC, P_VERSION, P_PID, P_DATA, P_HEARTBEAT, P_COUNTERS = 0x00, 0x04, 0x08, 0x0C, 0x10, 0x40
ST_NEW, ST_OPENING, ST_OPEN, ST_FAILED = 0, 1, 2, 3
R_NONE, R_NO_ENV, R_BAD_NAME, R_CREATE, R_EXISTED, R_MAP, R_BAD_VIEW, R_NOT_FRESH = range(8)
DATA_SIZE = 0x200
assert BAD_INDEX + 4 <= fs.FLAGS and fs.NAME + len(fs.ENV_NAME) <= DATA_SIZE
assert BUSY + 4 <= RD_BASE and COUNTER_BYTES <= RD_BASE and WR_END + 4 <= NAME_BUF
assert BUSY + 4 <= NAME_BUF and NAME_BUF + NAME_MAX <= ENV_NAME_AT and ENV_NAME_AT + len(ENV_SHM) <= fs.FLAGS
assert P_COUNTERS + COUNTER_BYTES <= PAGE
COUNTERS = (('calls', CALLS), ('passes', PASSES), ('unlocked', UNLOCKED), ('last_array', LAST_ARRAY),
            ('last_count', LAST_COUNT), ('last_tick', LAST_TICK), ('offline', OFFLINE), ('not_ready', NOT_READY),
            ('disabled', DISABLED), ('bad_type', BAD_TYPE), ('bad_flags', BAD_FLAGS), ('last_written', LAST_WRITTEN),
            ('sw_on', SW_ON), ('sw_off', SW_OFF), ('same', SAME), ('armed', ARMED), ('checks', CHECKS),
            ('bad_index', BAD_INDEX), ('shm_state', STATE), ('shm_reason', REASON), ('shm_open_tries', OPEN_TRIES),
            ('shm_last_error', LAST_ERROR), ('shm_busy', BUSY))


def data_init():
    raw = bytearray(DATA_SIZE)
    struct.pack_into('<i', raw, BAD_INDEX, -1)
    raw[ENV_NAME_AT:ENV_NAME_AT + len(ENV_SHM)] = ENV_SHM
    at, name = fs.data_patch(); raw[at:at + len(name)] = name
    return bytes(raw)


def _a(c, op, value):
    c.emit(op); c.data += struct.pack('<I', value & 0xFFFFFFFF)


def query_code(c, mask, p, cache=None):
    """scene_load_hold_adapter.readable_code with the protection mask as a parameter and label prefix p (mask EE gives
    exactly its bytes, test_garage_unlock_native_adapter). eax = first byte, ecx = count; ZF = 1 when the range lies
    in one committed region whose protection has a bit of mask and is neither NOACCESS nor GUARD. Keeps all registers.
    cache = (VA of BASE, VA of END) (08.12., code 6 only): a range inside [BASE, END) returns ZF = 1 at once; a range
    that passes VirtualQuery stores BASE = mbi.BaseAddress, END = BaseAddress + RegionSize. Without cache: the old bytes."""
    if cache:
        c.emit('52' '89c2' '01ca'); c.branch('0f82', p + 'slow')     # push edx; edx = p + n; carry -> query path (bad)
        _a(c, '3b05', cache[0]); c.branch('0f82', p + 'slow')        # p < BASE
        _a(c, '3b15', cache[1]); c.branch('0f87', p + 'slow')        # p + n > END (END 0 = empty: always)
        c.emit('5a' '39c0' 'c3')                                     # pop edx; ZF = 1; ret
        c.label(p + 'slow'); c.emit('5a')
    c.emit('50515257')
    c.emit('81ec300200008d7c241f83e7f00fae07')
    c.emit('83ec1c')
    c.emit('6a1c8d54240452' '50')
    _a(c, 'ff15', VQUERY_IAT)
    c.emit('85c0'); c.branch('0f84', p + 'bad')
    c.emit('817c241000100000'); c.branch('0f85', p + 'bad')          # State == MEM_COMMIT
    c.emit('f744241401010000'); c.branch('0f85', p + 'bad')          # not PAGE_NOACCESS / PAGE_GUARD
    _a(c, 'f7442414', mask); c.branch('0f84', p + 'bad')            # readable (EE) / writable (CC)
    c.emit('8b04240344240c')
    c.emit('8b942458020000' '03942454020000'); c.branch('0f82', p + 'bad')
    c.emit('39d0'); c.branch('0f82', p + 'bad')
    if cache:                                                        # passed: eax = region end, [esp] = BaseAddress
        c.emit('8b1424'); _a(c, '8915', cache[0]); _a(c, 'a3', cache[1])
    c.emit('39c0'); c.branch('e9', p + 'done')
    c.label(p + 'bad'); c.emit('85e4')
    c.label(p + 'done')
    c.emit('8d64241c' '0fae0f' '8da42430020000')
    c.emit('5f5a5958c3')


def _check(c, base, count, fail, entry=ENTRY_READABLE):
    """eax = pointer: jump to fail unless count bytes from eax pass the routine at entry. Clobbers ecx."""
    _a(c, 'b9', count); c.branch('e8', base + entry); c.branch('0f85', fail)


def _unlock(c, code, data, previous):
    """The unlock stub at code + ENTRY_UNLOCK (one Tick of the script). Ends with 'jmp previous' on every path."""
    d = lambda off: data + off
    c.emit('9c60')                                                   # pushfd; pushad
    _a(c, 'ff05', d(CALLS))
    _a(c, '833d', d(DISABLED)); c.emit('00'); c.branch('0f85', 'done')
    _a(c, 'ff15', TICK_IAT)                                          # eax = GetTickCount()
    _a(c, '833d', d(ARMED)); c.emit('00'); c.branch('0f84', 'due')
    c.emit('89c1'); _a(c, '2b0d', d(LAST_TICK))                      # ecx = now - last (unsigned)
    _a(c, '81f9', PERIOD_MS); c.branch('0f82', 'done')
    c.label('due')
    _a(c, 'a3', d(LAST_TICK)); _a(c, 'c705', d(ARMED)); c.data += struct.pack('<I', 1)
    _a(c, 'ff05', d(CHECKS))
    _a(c, '8325', d(RD_END)); c.emit('00'); _a(c, '8325', d(WR_END)); c.emit('00')   # 08.12.: region caches empty
    # online: [2888F7C] != 0, byte +8 == 0, dword +A4 == 3
    _a(c, 'a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'offline')
    c.emit('83c008'); _check(c, code, 0xA0, 'not_ready')            # [online+8, online+A8)
    c.emit('803800'); c.branch('0f85', 'offline')
    c.emit('83b89c00000003'); c.branch('0f85', 'offline')
    # chain [2880420] -> +14 -> +34 -> +18
    _a(c, 'a1', ROOT); c.emit('85c0'); c.branch('0f84', 'not_ready')
    for off in (ROOT_DATA, DATA_CATALOG, CATALOG_ARRAY):
        c.emit('83c0' + bytes([off]).hex()); _check(c, code, 4, 'not_ready')
        c.emit('8b00')
        if off != CATALOG_ARRAY: c.emit('85c0'); c.branch('0f84', 'not_ready')
    c.emit('83f804'); c.branch('0f82', 'not_ready')                  # array >= 4
    c.emit('89c6')                                                   # esi = array
    c.emit('83e804'); _check(c, code, 4, 'not_ready'); c.emit('8b00')   # eax = count
    c.emit('85c0'); c.branch('0f84', 'not_ready')
    _a(c, '3d', MAX_COUNT); c.branch('0f87', 'not_ready')
    c.emit('89c7')                                                   # edi = count
    c.emit('89f0' '8d0cbd00000000'); c.branch('e8', code + ENTRY_READABLE); c.branch('0f85', 'not_ready')
    _a(c, '3b35', d(LAST_ARRAY)); c.branch('0f85', 'new')
    _a(c, '3b3d', d(LAST_COUNT)); c.branch('0f85', 'new')
    _a(c, 'ff05', d(SAME)); c.branch('e9', 'done')
    # pass 1: read and check every car, write nothing
    c.label('new')
    _a(c, '8325', d(RD_END)); c.emit('00'); _a(c, '8325', d(WR_END)); c.emit('00')   # 08.12.: caches empty per pass
    c.emit('31db' '83caff')                                          # ebx = i = 0; edx = last checked VT = -1
    c.label('p1')
    c.emit('39fb'); c.branch('0f83', 'p2_start')
    c.emit('8b049e')                                                 # eax = car
    _check(c, code, CAR_SPAN, 'not_ready', ENTRY_WRITABLE)           # [car, car+1A) committed and writable
    c.emit('8b28')                                                   # ebp = VT
    c.emit('39d5'); c.branch('0f84', 'vt_ok')
    c.emit('89e8'); _check(c, code, 4, 'not_ready')
    c.emit('8b4500'); _check(c, code, len(GETTER_BYTES), 'not_ready')   # eax = getter
    c.emit('8138'); c.data += GETTER_BYTES[:4]; c.branch('0f85', 'bad_type')
    c.emit('66817804'); c.data += GETTER_BYTES[4:]; c.branch('0f85', 'bad_type')
    c.emit('89ea')                                                   # edx = checked VT
    c.label('vt_ok')
    c.emit('8b049e')
    c.emit('8078' + bytes([FLAG_OFF]).hex() + '01'); c.branch('0f87', 'bad_flags')
    c.emit('8078' + bytes([FLAG_OFF + 1]).hex() + '01'); c.branch('0f87', 'bad_flags')
    c.emit('43'); c.branch('e9', 'p1')
    # pass 2: every car checked -> write 01 01 where the word differs
    c.label('p2_start')
    c.emit('31db'); _a(c, 'c705', d(LAST_WRITTEN)); c.data += struct.pack('<I', 0)
    c.label('p2')
    c.emit('39fb'); c.branch('0f83', 'p2_done')
    c.emit('8b049e')
    c.emit('668178' + bytes([FLAG_OFF]).hex() + '0101'); c.branch('0f84', 'p2_next')
    c.emit('66c740' + bytes([FLAG_OFF]).hex() + '0101')
    _a(c, 'ff05', d(LAST_WRITTEN))
    c.label('p2_next'); c.emit('43'); c.branch('e9', 'p2')
    c.label('p2_done')
    _a(c, '8935', d(LAST_ARRAY)); _a(c, '893d', d(LAST_COUNT))
    _a(c, 'ff05', d(PASSES))
    _a(c, 'a1', d(LAST_WRITTEN)); _a(c, '0105', d(UNLOCKED))
    c.branch('e9', 'done')
    c.label('bad_type'); _a(c, 'ff05', d(BAD_TYPE)); c.branch('e9', 'disable')
    c.label('bad_flags'); _a(c, 'ff05', d(BAD_FLAGS))
    c.label('disable')
    _a(c, '891d', d(BAD_INDEX)); _a(c, 'c705', d(DISABLED)); c.data += struct.pack('<I', 1)
    c.branch('e9', 'done')
    c.label('offline'); _a(c, 'ff05', d(OFFLINE)); c.branch('e9', 'done')
    c.label('not_ready'); _a(c, 'ff05', d(NOT_READY))
    c.label('done'); c.branch('e8', code + ENTRY_PUBLISH)           # 27.11. spaet: status page for the launcher
    c.emit('619d'); c.branch('e9', previous)


def _publish(c, code, data):
    """Called from the unlock stub inside its pushad (may clobber every GPR but ESP/EBP; EFLAGS via its popfd).
    Once per process: open the page. Then (page open): counters -> page +40, CALLS -> page +10."""
    d = lambda off: data + off
    _a(c, '833d', d(STATE)); c.emit('00'); c.branch('0f85', 'have_state')
    c.emit('31c0' 'b901000000' 'f00fb10d'); c.data += struct.pack('<I', d(STATE))   # lock cmpxchg [STATE],ecx (0 -> 1)
    c.branch('0f85', 'have_state')
    c.branch('e8', code + ENTRY_OPEN)
    c.label('have_state')
    _a(c, '833d', d(STATE)); c.emit('02'); c.branch('0f84', 'ready')
    _a(c, '833d', d(STATE)); c.emit('01'); c.branch('0f85', 'out')
    _a(c, 'ff05', d(BUSY)); c.branch('e9', 'out')
    c.label('ready')
    c.emit('fc')                                                     # cld (the caller's popfd restores DF)
    _a(c, 'be', data); _a(c, '8b3d', d(VIEW)); c.emit('83c7%02x' % P_COUNTERS)
    _a(c, 'b9', COUNTER_BYTES // 4); c.emit('f3a5')                  # rep movsd: counters -> page
    _a(c, '8b3d', d(VIEW)); _a(c, 'a1', d(CALLS)); c.emit('8947%02x' % P_HEARTBEAT)
    c.label('out'); c.emit('c3')


def _open(c, data):
    """qte_shm_candidate._open with this module's data offsets, env name and magic (+0C = .gunlkd VA)."""
    d = lambda off: data + off
    c.emit('5589e5' '81ec20020000' '83e4f0' '0fae0424')             # push ebp; mov ebp,esp; aligned fxsave
    _a(c, 'ff05', d(OPEN_TRIES))
    c.emit('6a%02x' % NAME_MAX); _a(c, '68', d(NAME_BUF)); _a(c, '68', d(ENV_NAME_AT)); _a(c, 'ff15', fs.GETENV_IAT)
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
    c.emit('c746%02x' % P_DATA); c.data += struct.pack('<I', data)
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


def make_code(code, data, previous):
    """Whole .gunlk section for code VA `code`, data VA `data`; `previous` = the old target of CALL E60AF7."""
    import experiment_switches as xs                                 # the usual wrapper form (read-only use)
    w = xs.wrapper(code + ENTRY_SWITCH, code + INIT_OFFSET, data + fs.FLAGS, BITS[CODE_OFF], data + SW_ON,
                   code + ENTRY_UNLOCK, previous)
    out = bytearray(w + b'\xcc' * (ENTRY_UNLOCK - len(w)))
    for entry, make in ((ENTRY_UNLOCK, lambda c: _unlock(c, code, data, previous)),
                        (ENTRY_READABLE, lambda c: query_code(c, READABLE_MASK, 'rd_', (data + RD_BASE, data + RD_END))),
                        (ENTRY_WRITABLE, lambda c: query_code(c, WRITABLE_MASK, 'wr_', (data + WR_BASE, data + WR_END)))):
        if len(out) > entry: raise ValueError('entry %X overlaps' % entry)
        out += b'\xcc' * (entry - len(out))
        c = Code(code + entry); make(c); out += c.finish()
    if len(out) > INIT_OFFSET: raise ValueError('stub overlaps the switch routine')
    out += b'\xcc' * (INIT_OFFSET - len(out))
    out += fs.init_code(code + INIT_OFFSET, data, bits=BITS, ready_last=True)
    for entry, make in ((ENTRY_PUBLISH, lambda c: _publish(c, code, data)), (ENTRY_OPEN, lambda c: _open(c, data))):
        if len(out) > entry: raise ValueError('entry %X overlaps' % entry)
        out += b'\xcc' * (entry - len(out))
        c = Code(code + entry); make(c); out += c.finish()
    return bytes(out)


def _target(read):
    b = read(FRAME_SITE, 5)
    if b[0] != 0xE8: raise ValueError('E60AF7 is not a CALL rel32')
    return FRAME_SITE + 5 + struct.unpack('<i', b[1:])[0]


def check(raw):
    """'native' (E60AF7 not into .gunlk) or 'patched'; raises when the frame site or an IAT slot changed."""
    import scene_load_hold_adapter as slh
    pe = PE32(bytes(raw))
    if pe.read(FRAME_SITE - len(ANCHOR_BEFORE), len(ANCHOR_BEFORE)) != ANCHOR_BEFORE or \
            pe.read(FRAME_SITE + 5, len(ANCHOR_AFTER)) != ANCHOR_AFTER:
        raise ValueError('E60AF7 frame call context changed')
    for iat, name in IAT_NAMES.items():
        if slh.iat_name(bytes(raw), iat) != name: raise ValueError('IAT %X is not %s' % (iat, name))
    own = [s for s in pe.sections if s['name'] == CODE_SECTION.decode()]
    if not own: return 'native'
    code = pe.base + own[0]['rva']
    if _target(pe.read) != code + ENTRY_SWITCH: raise ValueError('.gunlk present but E60AF7 does not call it')
    return 'patched'


def patch_client(raw):
    """(patched image, info). Input: 0.7.14 client (E60AF7 -> E11B70) or Experiment client (E60AF7 -> Y wrapper).
    The previous target stays the fallback of both paths, so Y and Z (and their codes) keep working unchanged."""
    if check(raw) != 'native': raise ValueError('garage unlock candidate already applied')
    pe = PE32(bytes(raw))
    previous = _target(pe.read)
    names = {s['name']: pe.base + s['rva'] for s in pe.sections}
    if previous == FRAME_NATIVE: chain = 'native E11B70'
    elif previous == Y_WRAPPER and names.get('.expsw') == Y_WRAPPER - 22 * 0x40: chain = 'Y wrapper (.expsw entry 22)'
    else: raise ValueError('E60AF7 calls %X: neither E11B70 nor the Experiment Y wrapper' % previous)
    out, code, data = append_sections(bytes(raw), lambda c, d: make_code(c, d or c + 0x10000, previous),
                                      data_init(), CODE_SECTION, DATA_SECTION)
    out = bytearray(out)
    view = PE32(bytes(out))
    off = view.offset(FRAME_SITE, 5)
    out[off:off + 5] = b'\xe8' + struct.pack('<i', code + ENTRY_SWITCH - FRAME_SITE - 5)
    return bytes(out), dict(code=hex(code), data=hex(data), wrapper=hex(code + ENTRY_SWITCH),
                            unlock=hex(code + ENTRY_UNLOCK), routine=hex(code + INIT_OFFSET),
                            flags=hex(data + fs.FLAGS), previous=hex(previous), chain=chain, off_code=CODE_OFF,
                            site=hex(FRAME_SITE), installed=False, wired=True, gameplay_verified=False)


def decode(raw):
    d = {name: struct.unpack_from('<I', raw, off)[0] for name, off in COUNTERS}
    d['bad_index'] = struct.unpack_from('<i', raw, BAD_INDEX)[0]
    d['flags'] = struct.unpack_from('<I', raw, fs.FLAGS)[0]
    d['ready'] = struct.unpack_from('<I', raw, fs.READY)[0]
    return d


def page_header(pid, data):
    """The 0x10 header bytes the client writes on its status page (for the launcher side and tests)."""
    return MAGIC + struct.pack('<3I', VERSION, pid, data)
