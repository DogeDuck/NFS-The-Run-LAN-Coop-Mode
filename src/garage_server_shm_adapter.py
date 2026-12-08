"""SERVER code 'F': garage car keys per human from a named page instead of process writes (WPM) (Claude 29.11.2026, offline;
wired in experiment_switches on 29.11.2026 late, formerly garage_server_shm_candidate.py, which stays as an import alias;
NOT live-tested). Reports: GARAGE-SERVER-SHM-2026-11-29.md (prototype), GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md (wiring).
Plan: SPEICHERZUGRIFFE-INS-SPIEL-PLAN-2026-11-27.md section 2 point 3.

Wiring (GARAGE-SERVER-VERDRAHTUNG-2026-11-29.md): experiment_switches.server applies this module LAST (after the garage cars
hold and code 0); the four call sites have no .expsv wrapper, no chain and no live tool. Code 'F' (own routine copy, bit 1
of the .garsrvd flags word, experiment_switches.GARAGE_SERVER_BITS) is OFF in the launcher preset QEHO680F. With F on,
Start-Coop.ps1 gives the host's server THERUN_COOP_SERVER_GARAGE_SHM=Local\\TheRunCoopServerGarage-<GUID> (Coop-FixSwitch.ps1
Get-CoopServerGarageShmPlan, only for a package with package-manifest.json garage_server_shm) and passes the same name to
the host's garage window, which then writes the wishes onto the page (Garage-ServerWrite.ps1 Set-GarageServerWish) instead
of process writes; WPM stays the fallback (F off, no page, or the server does not open it).

Today the host's garage window (package_tools/Garage-Core.ps1, server mode) opens NFSTR_Server.exe every second with
0x438, checks the 31 getter bytes at 13EAF90, reads [2731FE4], [[28A3220]+A4][0..7], +260 (human) and writes the
4-byte car key [player + [2731FE4] + E0] per human, again after every retry ("Halten", Sync-GarageServerDesired).

Native [C] (server e3e77294 = 0.7.14 = original at these bytes):
  13EAF90 getter (thiscall, ecx = player component = player + [2731FE4]):
      mov eax,[28E6330]; mov edx,[eax+4]; sub edx,[eax]; je 13EAFA8      debug list (ForceServerPlayersCarHash names)
      mov eax,[eax]; push eax; call DAC8F0 (string hash); add esp,4; ret    -> one key for EVERY player
      13EAFA8: mov eax,[ecx+E0]; ret                                        -> the per-player spawn field
  exactly three callers, all 'call 13EAF90' rel32 (no vtable or other absolute reference to 13EAF90):
      S1 13CDC0F in 13CDBB0 spawn request per RacerInfo (player = roster[[req+10]], key -> [req+2C] -> 13CC3D0 +18)
         <- 13CFCB0 (all entries [mgr+56C..570]) <- 13D1410 <- race manager state handler 13F4C80 state 4
         <- 13D57D0 (late list [mgr+57C..580]) <- 13D6820 <- GameMode::update 1404300
      S2 13D6432 in 13D6320 grid build, humans only (+260 == 0) <- 13D6EF0 <- 13F4C80 state 2 (next: 13D6446, code 5)
      S3 13D671D in 13D66E0 late racer for one player <- 13FB970 career confirm <- 1402522
  the field is written by 13EBE80 (client SelectVehicle 0x849766F5, sender only) and by the setter 13EAF50
  (+ dirty mark 1845A00(2)), whose only caller 13CDFA0 runs at spawn completion with the spawned key ([req+28]).
  Nobody validates the key (getter, callers, 13EBE80): an unknown key goes straight into the spawn request.

Fix (own copy of fs.init_code, code 'F' = bit 1 of the own flags word .garsrvd+1C0; new sections .garsrv/.garsrvd):
  The three call sites S1/S2/S3 'call 13EAF90' -> 'call .garsrv+000' (getter wrapper, experiment_switches.wrapper form):
  F in THERUN_FIX_OFF -> jmp 13EAF90 (registers, EFLAGS, stack untouched), else the getter stub +100:
      1. debug list [28E6330] not empty (or the pointer 0) -> native 13EAF90 (the debug list keeps priority)
      2. 13EAFA8..AE not 'mov eax,[ecx+E0]; ret' (helper ForceServerPlayersCarHash NOP active) -> native
      3. page not open (opened ONCE per process at the first stub call, see below) -> native
      4. offset [2731FE4] outside 4..10000 (the script's bound), player not in roster [[28A3220]+A4][0..7]
         (VirtualQuery-checked, every slot), or not human ([player+260] != 0) -> native
      5. wish entry of that slot: FLAG 'HOLD', KEY, CHECK == ~KEY, FLAG read again, KEY not 0/FFFFFFFF -> return KEY
         (tail +0C0 replays 'mov eax,[28E6330]; mov edx,[eax+4]; sub edx,[eax]': EDX and EFLAGS exactly as the native
         non-debug path, only EAX differs); otherwise native (the field +E0, so WPM/13EBE80 keep working).
      The getter stub never writes game memory; it only reads, and writes the page and its own data.
  13CDFA0 'call 13EAF50' (spawn completion) -> 'call .garsrv+040' (report wrapper, same flag): the report stub +400
      records the spawned key of that slot on the page, then jumps to 13EAF50 with registers, flags and stack untouched.
  "Halten" is automatic: every (re)spawn (state 2 grid, state 4 respawn, late racer) asks the getter, the getter
  answers the wish as long as the window keeps FLAG = 'HOLD'; a field reset by retry, story or 13EBE80 does not matter.
  After the spawn 13CDFA0 writes the wish into the field natively (with dirty mark), so the field follows by itself.

Page (create-or-open, the window may create it first; 0x1000 bytes, little endian dwords):
  name: GetEnvironmentVariableA('THERUN_COOP_SERVER_GARAGE_SHM') = 'Local\\TheRunCoopServerGarage' + [0-9A-Za-z-]{1,34}
        (the launcher's form: 'Local\\TheRunCoopServerGarage-' + 32 hex digits = 61 characters). Other prefix than the
        client page of code 6 ('Local\\TheRunCoopGarage-', THERUN_COOP_GARAGE_SHM), so the two never meet.
  +000 MAGIC 'TRGS' (written last)   +004 VERSION 1   +008 SERVER_PID   +00C .garsrvd VA   +010 HEARTBEAT (stub calls)
  +014 SERVER_TICK (GetTickCount of the last call while open)   +018 OPENS (+1 per server process that attached)
  +01C WINDOW_PID, +020 WINDOW_TICK (window side, never read by the server)
  +040 server counters (COUNTER_BYTES, same order as .garsrvd +000)
  +100 WISH[8] x 0x10, written by the window:  +0 FLAG ('HOLD' = 0x444C4F48, 0 = no wish)  +4 KEY  +8 CHECK = KEY ^ FFFFFFFF
       +C SEQ (window counter, info). Window order: FLAG = 0, KEY, CHECK, SEQ, then FLAG = 'HOLD'; release: FLAG = 0.
  +200 SLOT[8] x 0x20, written by the server:  +00 PRESENT (0 none, 1 player, 2 not readable)  +04 HUMAN (1/0)
       +08 FIELD (native [comp+E0] at the last snapshot / spawn)  +0C EFFECTIVE (key the getter returned last)
       +10 GETS (getter calls)  +14 SPAWNED (key of the last spawn completion)  +18 SPAWNS  +1C TICK (last update)
  Open (lock cmpxchg STATE 0 -> 1, never retried): env 29..63 characters, prefix and characters as above, else
  REASON 1/2; CreateFileMappingA(-1, NULL, PAGE_READWRITE, 0, 0x1000, name) 0 -> 3; ERROR_ALREADY_EXISTS is ALLOWED
  (EXISTED = 1, the window created it); MapViewOfFile READ|WRITE 0x1000: 0 -> 5, not page aligned -> 6; header:
  MAGIC 0 with VERSION 0/1, or MAGIC 'TRGS' with VERSION 1, else 7 (foreign page). Any failure: unmap/close, STATE 3,
  every later call native with two compares more.
Registers, EFLAGS, the stack, x87/SSE (fxsave around the kernel32 calls of the open; VirtualQuery routine = the code 6
copy garage_unlock_native_adapter.query_code, deliberately WITHOUT the 08.12. region cache: at most 18 queries per call,
no pass start to invalidate it, and the pointers are foreign player objects across calls) are kept. Nothing here installs, starts or writes anything outside the
returned bytes.
"""
import struct

import fix_switches as fs
import garage_unlock_native_adapter as gu
from checkpoint_humans_adapter import Code
from patch_cutscene_ai import append_sections
from pe_image_readonly import PE32

CODE_SECTION, DATA_SECTION = b'.garsrv', b'.garsrvd'
CODE_OFF = 'F'                          # the last free code (D reserved; 0 1 2 3 4 5 6 7 8 9 taken), experiment_switches.GARAGE_SERVER_BITS
BITS = {CODE_OFF: 1}
GETTER, SETTER = 0x13EAF90, 0x13EAF50
GETTER_BYTES = bytes.fromhex('a130638e028b50042b10740c8b0050e84c199cff83c404c38b81e0000000c3')   # Garage-Core.ps1
SETTER_BYTES = bytes.fromhex('8b4424048981e0000000c744240402000000' '83c108e996aa4500')
GETTER_NATIVE_TAIL = 0x13EAFA8          # 'mov eax,[ecx+E0]; ret' (the helper NOPs these 6 bytes)
TAIL_DWORDS = ((0x13EAFA8, 0x00E0818B), (0x13EAFAB, 0xC3000000))
DEBUG_LIST = 0x28E6330
ROSTER_MGR, ROSTER_ARRAY = 0x28A3220, 0xA4
OFFSET_VAR = 0x2731FE4
OFFSET_MIN, OFFSET_MAX = 4, 0x10000     # Open-GarageServer: 'Unerwarteter Spieler-Offset'
HUMAN_FLAG, KEY_FIELD = 0x260, 0xE0
SLOTS = 8                               # Get-GarageServerPlayers reads 8 slots
# (site, bytes before the call, bytes after it); the return address is site + 5
GET_SITES = ((0x13CDC0F, bytes.fromhex('8b15e41f73028d0c02'), bytes.fromhex('89452c')),            # S1 13CDBB0
             (0x13D6432, bytes.fromhex('8b0de41f730203cf'), bytes.fromhex('8b542414')),            # S2 13D6320
             (0x13D671D, bytes.fromhex('a1e41f730256578d0c28'), bytes.fromhex('8b8bb0050000')))    # S3 13D66E0
REPORT_SITE = (0x13CDFA0, bytes.fromhex('8b5628a1e41f7302528d0c18'), bytes.fromhex('c6462001'))   # spawn completion
SITE_NAMES = {0x13CDC0F: 'S1 13CDBB0 spawn request', 0x13D6432: 'S2 13D6320 grid build',
              0x13D671D: 'S3 13D66E0 late racer', 0x13CDFA0: 'R 13CDFA0 spawn completion'}
TICK_IAT, VQUERY_IAT = gu.TICK_IAT, gu.VQUERY_IAT
CFM_IAT, MVF_IAT, UNMAP_IAT = gu.CFM_IAT, gu.MVF_IAT, gu.UNMAP_IAT
CLOSE_IAT, LASTERR_IAT, PID_IAT = gu.CLOSE_IAT, gu.LASTERR_IAT, gu.PID_IAT
IAT_NAMES = dict(gu.IAT_NAMES)          # the same nine kernel32 slots in the server (checked by name)
ENV_SHM = b'THERUN_COOP_SERVER_GARAGE_SHM\0'
PREFIX = b'Local\\TheRunCoopServerGarage'          # 28 bytes = 7 dwords
NAME_MAX = 0x40
PAGE = 0x1000
PAGE_READWRITE, FILE_MAP_RW, ERROR_ALREADY_EXISTS = 4, 6, 183
MAGIC, VERSION, HOLD = b'TRGS', 1, 0x444C4F48       # 'HOLD' little endian
(P_MAGIC, P_VERSION, P_PID, P_DATA, P_HEARTBEAT, P_TICK, P_OPENS, P_WINDOW_PID, P_WINDOW_TICK) = range(0, 0x24, 4)
P_COUNTERS, P_WISH, P_SLOT = 0x40, 0x100, 0x200
WISH_SIZE, SLOT_SIZE = 0x10, 0x20
W_FLAG, W_KEY, W_CHECK, W_SEQ = 0, 4, 8, 0xC
(S_PRESENT, S_HUMAN, S_FIELD, S_EFFECTIVE, S_GETS, S_SPAWNED, S_SPAWNS, S_TICK) = range(0, 0x20, 4)
ENTRY_GET_SWITCH, ENTRY_REPORT_SWITCH, ENTRY_TAIL, ENTRY_GET = 0x000, 0x040, 0x0C0, 0x100
ENTRY_ENSURE, ENTRY_REPORT, ENTRY_SLOTS, INIT_OFFSET, ENTRY_READABLE, ENTRY_OPEN = 0x380, 0x400, 0x500, 0x600, 0x800, 0x900
# data .garsrvd: counters (copied to page +040) ...
(CALLS, OVERRIDES, DEBUG, HELPER, NO_PAGE, BAD_OFFSET, NO_SLOT, AI, NOT_SET, INVALID, TORN, LAST_SLOT, LAST_KEY,
 LAST_SITE, R_CALLS, R_REPORTED, SITE_S1, SITE_S2, SITE_S3, SITE_OTHER, SW_GET_ON, SW_GET_OFF, SW_REP_ON, SW_REP_OFF,
 STATE, REASON, VIEW, HANDLE, OPEN_TRIES, LAST_ERROR, BUSY, EXISTED, CUR_TICK) = range(0, 0x84, 4)
COUNTER_BYTES = CUR_TICK + 4
NAME_BUF, ENV_NAME_AT = 0x90, 0xD0
DATA_SIZE = 0x200
ST_NEW, ST_OPENING, ST_OPEN, ST_FAILED = 0, 1, 2, 3
R_NONE, R_NO_ENV, R_BAD_NAME, R_CREATE, R_UNUSED, R_MAP, R_BAD_VIEW, R_BAD_HEADER = range(8)
assert NAME_BUF + NAME_MAX <= ENV_NAME_AT and ENV_NAME_AT + len(ENV_SHM) <= fs.FLAGS and COUNTER_BYTES <= NAME_BUF
assert P_COUNTERS + COUNTER_BYTES <= P_WISH and P_WISH + SLOTS * WISH_SIZE <= P_SLOT and P_SLOT + SLOTS * SLOT_SIZE <= PAGE
assert len(PREFIX) % 4 == 0 and len(PREFIX) + 1 + 32 < NAME_MAX
COUNTERS = (('calls', CALLS), ('overrides', OVERRIDES), ('debug', DEBUG), ('helper', HELPER), ('no_page', NO_PAGE),
            ('bad_offset', BAD_OFFSET), ('no_slot', NO_SLOT), ('ai', AI), ('not_set', NOT_SET), ('invalid', INVALID),
            ('torn', TORN), ('last_slot', LAST_SLOT), ('last_key', LAST_KEY), ('last_site', LAST_SITE),
            ('report_calls', R_CALLS), ('reported', R_REPORTED), ('site_s1', SITE_S1), ('site_s2', SITE_S2),
            ('site_s3', SITE_S3), ('site_other', SITE_OTHER), ('sw_get_on', SW_GET_ON), ('sw_get_off', SW_GET_OFF),
            ('sw_report_on', SW_REP_ON), ('sw_report_off', SW_REP_OFF), ('state', STATE), ('reason', REASON),
            ('view', VIEW), ('handle', HANDLE), ('open_tries', OPEN_TRIES), ('last_error', LAST_ERROR),
            ('busy', BUSY), ('existed', EXISTED), ('cur_tick', CUR_TICK))


def data_init():
    raw = bytearray(DATA_SIZE)
    struct.pack_into('<i', raw, LAST_SLOT, -1)
    raw[ENV_NAME_AT:ENV_NAME_AT + len(ENV_SHM)] = ENV_SHM
    at, name = fs.data_patch(); raw[at:at + len(name)] = name
    return bytes(raw)


def _a(c, op, value):
    c.emit(op); c.data += struct.pack('<I', value & 0xFFFFFFFF)


def _imm(c, value): c.data += struct.pack('<I', value & 0xFFFFFFFF)


def _getter(c, code, data):
    """Getter stub (+100), entered by 'jmp' from the getter wrapper: [esp] = caller's return, ecx = component.
    'push eax' makes a dispatch slot; the final 'ret' jumps to it (13EAF90 or the tail) with the caller's stack."""
    d = lambda off: data + off
    c.emit('50' '9c' '60')                                           # push eax (slot); pushfd; pushad
    c.emit('c7442424'); _imm(c, GETTER)                              # slot = native getter
    _a(c, 'ff05', d(CALLS))
    c.emit('8b442428'); _a(c, 'a3', d(LAST_SITE))                    # return address of the call site
    for (site, _b, _f), counter in zip(GET_SITES, (SITE_S1, SITE_S2, SITE_S3)):
        _a(c, '3d', site + 5); c.branch('0f85', 'n%x' % site); _a(c, 'ff05', d(counter)); c.branch('e9', 'sites_done')
        c.label('n%x' % site)
    _a(c, 'ff05', d(SITE_OTHER))
    c.label('sites_done')
    # 1. debug list priority: the same reads as 13EAF90 (a 0 pointer faults in the native code, not here)
    _a(c, 'a1', DEBUG_LIST); c.emit('85c0'); c.branch('0f84', 'out')
    c.emit('8b5004' '2b10'); c.branch('0f85', 'debug')
    # 2. helper priority: ForceServerPlayersCarHash NOPs 13EAFA8 and hooks it
    for va, value in TAIL_DWORDS:
        _a(c, '813d', va); _imm(c, value); c.branch('0f85', 'helper')
    # 3. page (opened once)
    c.branch('e8', code + ENTRY_ENSURE)
    _a(c, '833d', d(STATE)); c.emit('%02x' % ST_OPEN); c.branch('0f85', 'no_page')
    _heartbeat(c, data)
    # 4. slot of this player, human
    _a(c, 'a1', OFFSET_VAR)
    c.emit('83f8%02x' % OFFSET_MIN); c.branch('0f82', 'bad_offset')
    _a(c, '3d', OFFSET_MAX); c.branch('0f87', 'bad_offset')
    c.emit('89c5' '8b742418' '29ee')                                 # ebp = offset; esi = component - offset = player
    c.branch('e8', code + ENTRY_SLOTS)                               # ebx = slot or -1 (snapshot of all 8 slots)
    c.emit('83fbff'); c.branch('0f84', 'no_slot')
    c.emit('80be'); _imm(c, HUMAN_FLAG); c.emit('00'); c.branch('0f85', 'ai')
    # 5. wish of this slot: FLAG, KEY, CHECK, FLAG again
    _a(c, '8b0d', d(VIEW)); c.emit('89da' 'c1e204'); c.emit('8d8c11'); _imm(c, P_WISH)   # ecx = &wish[slot]
    c.emit('8b01' '85c0'); c.branch('0f84', 'not_set')
    _a(c, '3d', HOLD); c.branch('0f85', 'invalid')
    c.emit('8b5104' '8b7908')                                        # edx = key, edi = check
    c.emit('8139'); _imm(c, HOLD); c.branch('0f85', 'torn')
    c.emit('31d7' '83ffff'); c.branch('0f85', 'invalid')             # check == ~key
    c.emit('85d2'); c.branch('0f84', 'invalid')
    c.emit('83faff'); c.branch('0f84', 'invalid')
    # override: saved EAX = key, slot = tail
    c.emit('8954241c' 'c7442424'); _imm(c, code + ENTRY_TAIL)
    _a(c, 'ff05', d(OVERRIDES)); _a(c, '891d', d(LAST_SLOT)); _a(c, '8915', d(LAST_KEY))
    c.emit('89d0'); c.branch('e9', 'report')
    c.label('not_set'); _a(c, 'ff05', d(NOT_SET)); c.branch('e9', 'native_key')
    c.label('invalid'); _a(c, 'ff05', d(INVALID)); c.branch('e9', 'native_key')
    c.label('torn'); _a(c, 'ff05', d(TORN))
    c.label('native_key')
    c.emit('8b442418' '8b80'); _imm(c, KEY_FIELD)                    # what 13EAF90 returns here: [component+E0]
    c.label('report')                                                # eax = effective key, ebx = slot
    _a(c, '8b3d', d(VIEW)); c.emit('89da' 'c1e205' '01d7')           # edi = view + 32*slot
    c.emit('8987'); _imm(c, P_SLOT + S_EFFECTIVE)
    c.emit('ff87'); _imm(c, P_SLOT + S_GETS)
    _a(c, '8b15', d(CUR_TICK)); c.emit('8997'); _imm(c, P_SLOT + S_TICK)
    c.branch('e9', 'publish')
    c.label('debug'); _a(c, 'ff05', d(DEBUG)); c.branch('e9', 'out')
    c.label('helper'); _a(c, 'ff05', d(HELPER)); c.branch('e9', 'out')
    c.label('no_page'); _a(c, 'ff05', d(NO_PAGE)); c.branch('e9', 'out')
    c.label('bad_offset'); _a(c, 'ff05', d(BAD_OFFSET)); c.branch('e9', 'publish')
    c.label('no_slot'); _a(c, 'ff05', d(NO_SLOT)); c.branch('e9', 'publish')
    c.label('ai'); _a(c, 'ff05', d(AI))
    c.label('publish'); _publish(c, data)
    c.label('out')
    c.emit('619d' 'c3')                                              # popad; popfd; ret -> slot (getter or tail)


def _heartbeat(c, data):
    d = lambda off: data + off
    _a(c, 'ff15', TICK_IAT); _a(c, 'a3', d(CUR_TICK))
    _a(c, '8b15', d(VIEW)); c.emit('894214')                          # page +14 = tick
    _a(c, 'a1', d(CALLS)); _a(c, '0305', d(R_CALLS)); c.emit('894210')   # page +10 = stub calls


def _publish(c, data):
    """Counters -> page +040 (only reached with the page open). DF is restored by the caller's popfd."""
    c.emit('fc'); _a(c, 'be', data); _a(c, '8b3d', data + VIEW); c.emit('83c7%02x' % P_COUNTERS)
    _a(c, 'b9', COUNTER_BYTES // 4); c.emit('f3a5')


def _report(c, code, data):
    """Report stub (+400), entered by 'jmp' from the report wrapper: [esp] = 13CDFA5, [esp+4] = spawned key,
    ecx = component. Records the key of that slot, then jmp 13EAF50 with everything unchanged."""
    d = lambda off: data + off
    c.emit('9c60')
    _a(c, 'ff05', d(R_CALLS))
    c.branch('e8', code + ENTRY_ENSURE)
    _a(c, '833d', d(STATE)); c.emit('%02x' % ST_OPEN); c.branch('0f85', 'out')
    _heartbeat(c, data)
    _a(c, 'a1', OFFSET_VAR)
    c.emit('83f8%02x' % OFFSET_MIN); c.branch('0f82', 'publish')
    _a(c, '3d', OFFSET_MAX); c.branch('0f87', 'publish')
    c.emit('89c5' '8b742418' '29ee')
    c.branch('e8', code + ENTRY_SLOTS)
    c.emit('83fbff'); c.branch('0f84', 'publish')
    c.emit('8b442428')                                               # eax = spawned key ([esp+4] before pushfd/pushad)
    _a(c, '8b3d', d(VIEW)); c.emit('89da' 'c1e205' '01d7')
    c.emit('8987'); _imm(c, P_SLOT + S_SPAWNED)
    c.emit('8987'); _imm(c, P_SLOT + S_FIELD)                        # 13EAF50 writes exactly this into the field
    c.emit('ff87'); _imm(c, P_SLOT + S_SPAWNS)
    _a(c, 'ff05', d(R_REPORTED))
    c.label('publish'); _publish(c, data)
    c.label('out')
    c.emit('619d'); c.branch('e9', SETTER)


def _slots(c, code, data):
    """+500: in esi = player, ebp = offset (checked), page open. Snapshot of roster slots 0..7 to page +200, every
    pointer VirtualQuery-checked first. Out ebx = slot of esi or -1. Clobbers eax, ecx, edx, edi."""
    rd = code + ENTRY_READABLE
    c.emit('83cbff')                                                 # ebx = -1
    _a(c, 'a1', ROSTER_MGR); c.emit('85c0'); c.branch('0f84', 'done')
    _a(c, '05', ROSTER_ARRAY); _a(c, 'b9', 4); c.branch('e8', rd); c.branch('0f85', 'done')
    c.emit('8b10' '85d2'); c.branch('0f84', 'done')                  # edx = roster array
    c.emit('89d0'); _a(c, 'b9', 4 * SLOTS); c.branch('e8', rd); c.branch('0f85', 'done')
    c.emit('31ff')                                                   # edi = i
    c.label('loop')
    c.emit('89f9' 'c1e105'); _a(c, '030d', data + VIEW)              # ecx = view + 32*i
    c.emit('8b04ba' '85c0'); c.branch('0f85', 'present')             # eax = roster[i]
    c.emit('c781'); _imm(c, P_SLOT + S_PRESENT); _imm(c, 0); c.branch('e9', 'next')
    c.label('present')
    c.emit('51')                                                     # push slot record
    _a(c, '05', HUMAN_FLAG); _a(c, 'b9', 1); c.branch('e8', rd)
    c.emit('8d80'); _imm(c, -HUMAN_FLAG)                             # lea eax,[eax-260] (flags kept)
    c.branch('0f85', 'unreadable')
    c.emit('50' '01e8' '05'); _imm(c, KEY_FIELD); _a(c, 'b9', 4); c.branch('e8', rd)   # [player+offset+E0], 4 bytes
    c.emit('58'); c.branch('0f85', 'unreadable')
    c.emit('59')                                                     # ecx = slot record
    c.emit('c781'); _imm(c, P_SLOT + S_PRESENT); _imm(c, 1)
    c.emit('52' '31d2' '80b8'); _imm(c, HUMAN_FLAG); c.emit('00' '0f94c2')   # push edx; edx = ([p+260] == 0)
    c.emit('8991'); _imm(c, P_SLOT + S_HUMAN)
    c.emit('8b9428'); _imm(c, KEY_FIELD); c.emit('8991'); _imm(c, P_SLOT + S_FIELD)   # field [p+offset+E0]
    _a(c, '8b15', data + CUR_TICK); c.emit('8991'); _imm(c, P_SLOT + S_TICK)
    c.emit('5a')                                                     # pop edx (roster array)
    c.emit('39f0'); c.branch('0f85', 'next'); c.emit('89fb')         # this player -> ebx = i
    c.branch('e9', 'next')
    c.label('unreadable')
    c.emit('59' 'c781'); _imm(c, P_SLOT + S_PRESENT); _imm(c, 2)
    c.label('next')
    c.emit('47' '83ff%02x' % SLOTS); c.branch('0f82', 'loop')
    c.label('done'); c.emit('c3')


def _ensure(c, code, data):
    """+380: open the page once (lock cmpxchg STATE 0 -> 1). May clobber eax/ecx/edx (and ebx/esi/edi in the open)."""
    d = lambda off: data + off
    _a(c, '833d', d(STATE)); c.emit('00'); c.branch('0f85', 'have')
    c.emit('31c0' 'b901000000' 'f00fb10d'); _imm(c, d(STATE))
    c.branch('0f85', 'have')
    c.branch('e8', code + ENTRY_OPEN)
    c.label('have')
    _a(c, '833d', d(STATE)); c.emit('%02x' % ST_OPENING); c.branch('0f85', 'r')
    _a(c, 'ff05', d(BUSY))
    c.label('r'); c.emit('c3')


def _tail(c):
    """+0C0 override return: EDX and EFLAGS exactly as the native non-debug path of 13EAF90, EAX = the wish."""
    c.emit('50'); _a(c, 'a1', DEBUG_LIST); c.emit('8b5004' '2b10' '58' 'c3')


def _open(c, data):
    """Create-or-open of the named page (garage_unlock_native_adapter._open with ERROR_ALREADY_EXISTS allowed and a
    header check instead of 'magic and PID must be 0')."""
    d = lambda off: data + off
    c.emit('5589e5' '81ec20020000' '83e4f0' '0fae0424')             # push ebp; mov ebp,esp; aligned fxsave
    _a(c, 'ff05', d(OPEN_TRIES))
    c.emit('6a%02x' % NAME_MAX); _a(c, '68', d(NAME_BUF)); _a(c, '68', d(ENV_NAME_AT)); _a(c, 'ff15', fs.GETENV_IAT)
    c.emit('85c0'); c.branch('0f84', 'no_env')
    c.emit('83f8%02x' % NAME_MAX); c.branch('0f83', 'bad_name')
    c.emit('83f8%02x' % (len(PREFIX) + 1)); c.branch('0f82', 'bad_name')
    for i in range(0, len(PREFIX), 4):
        _a(c, '813d', d(NAME_BUF + i)); c.data += PREFIX[i:i + 4]; c.branch('0f85', 'bad_name')
    c.emit('89c1' '83e9%02x' % len(PREFIX)); _a(c, 'be', d(NAME_BUF + len(PREFIX)))
    c.label('chars')
    c.emit('8a06' '3c2d'); c.branch('0f84', 'ch_ok')
    c.emit('88c2' '80ea30' '80fa09'); c.branch('0f86', 'ch_ok')
    c.emit('88c2' '80e2df' '80ea41' '80fa19'); c.branch('0f87', 'bad_name')
    c.label('ch_ok'); c.emit('4649'); c.branch('0f85', 'chars')
    c.emit('c60600')
    _a(c, '68', d(NAME_BUF)); _a(c, '68', PAGE); c.emit('6a00' '6a%02x' % PAGE_READWRITE + '6a00' '6aff')
    _a(c, 'ff15', CFM_IAT)
    c.emit('85c0'); c.branch('0f84', 'create_failed')
    _a(c, 'a3', d(HANDLE)); c.emit('89c3')
    _a(c, 'ff15', LASTERR_IAT); _a(c, '3d', ERROR_ALREADY_EXISTS); c.branch('0f85', 'map')
    _a(c, 'c705', d(EXISTED)); _imm(c, 1)                            # the window created it first: allowed
    c.label('map')
    _a(c, '68', PAGE); c.emit('6a00' '6a00' '6a%02x' % FILE_MAP_RW + '53'); _a(c, 'ff15', MVF_IAT)
    c.emit('85c0'); c.branch('0f84', 'map_failed')
    c.emit('89c6'); _a(c, 'f7c6', PAGE - 1); c.branch('0f85', 'bad_view')
    c.emit('8b06' '85c0'); c.branch('0f84', 'hdr_zero')
    c.emit('3d'); c.data += MAGIC; c.branch('0f85', 'bad_header')
    c.emit('837e%02x%02x' % (P_VERSION, VERSION)); c.branch('0f85', 'bad_header')
    c.branch('e9', 'hdr_ok')
    c.label('hdr_zero')
    c.emit('837e%02x%02x' % (P_VERSION, VERSION)); c.branch('0f87', 'bad_header')   # 0 or 1 (window mid-init)
    c.label('hdr_ok')
    c.emit('c746%02x' % P_VERSION); _imm(c, VERSION)
    _a(c, 'ff15', PID_IAT); c.emit('8946%02x' % P_PID)
    c.emit('c746%02x' % P_DATA); _imm(c, data)
    c.emit('ff46%02x' % P_OPENS)
    c.emit('c706'); c.data += MAGIC                                  # magic last
    _a(c, '8935', d(VIEW))
    _a(c, 'c705', d(STATE)); _imm(c, ST_OPEN)
    c.branch('e9', 'out')
    def reason(r): _a(c, 'c705', d(REASON)); _imm(c, r)
    c.label('no_env'); reason(R_NO_ENV); c.branch('e9', 'failed')
    c.label('bad_name'); reason(R_BAD_NAME); c.branch('e9', 'failed')
    c.label('create_failed'); _a(c, 'ff15', LASTERR_IAT); _a(c, 'a3', d(LAST_ERROR)); reason(R_CREATE); c.branch('e9', 'failed')
    c.label('map_failed'); _a(c, 'ff15', LASTERR_IAT); _a(c, 'a3', d(LAST_ERROR)); reason(R_MAP); c.branch('e9', 'close')
    c.label('bad_view'); reason(R_BAD_VIEW); c.branch('e9', 'unmap')
    c.label('bad_header'); reason(R_BAD_HEADER)
    c.label('unmap'); c.emit('56'); _a(c, 'ff15', UNMAP_IAT)
    c.label('close'); c.emit('53'); _a(c, 'ff15', CLOSE_IAT)
    _a(c, 'c705', d(HANDLE)); _imm(c, 0)
    c.label('failed'); _a(c, 'c705', d(STATE)); _imm(c, ST_FAILED)
    c.label('out'); c.emit('0fae0c24' '89ec5d' 'c3')


def make_code(code, data):
    """Whole .garsrv section for code VA `code`, data VA `data`."""
    import experiment_switches as xs                                 # the usual wrapper form (read-only use)
    init, flags = code + INIT_OFFSET, data + fs.FLAGS
    parts = ((ENTRY_GET_SWITCH, xs.wrapper(code + ENTRY_GET_SWITCH, init, flags, BITS[CODE_OFF], data + SW_GET_ON,
                                           code + ENTRY_GET, GETTER)),
             (ENTRY_REPORT_SWITCH, xs.wrapper(code + ENTRY_REPORT_SWITCH, init, flags, BITS[CODE_OFF], data + SW_REP_ON,
                                              code + ENTRY_REPORT, SETTER)),
             (ENTRY_TAIL, None, _tail), (ENTRY_GET, None, lambda c: _getter(c, code, data)),
             (ENTRY_ENSURE, None, lambda c: _ensure(c, code, data)),
             (ENTRY_REPORT, None, lambda c: _report(c, code, data)), (ENTRY_SLOTS, None, lambda c: _slots(c, code, data)),
             (INIT_OFFSET, fs.init_code(code + INIT_OFFSET, data, bits=BITS, ready_last=True)),
             (ENTRY_READABLE, None, lambda c: gu.query_code(c, gu.READABLE_MASK, 'rd_')),
             (ENTRY_OPEN, None, lambda c: _open(c, data)))
    out = bytearray()
    for part in parts:
        entry = part[0]
        if len(out) > entry: raise ValueError('entry %X overlaps' % entry)
        out += b'\xcc' * (entry - len(out))
        if part[1] is not None: out += part[1]
        else: c = Code(code + entry); part[2](c); out += c.finish()
    return bytes(out)


def _call_target(read, site):
    b = read(site, 5)
    if b[0] != 0xE8: raise ValueError('%X is not a CALL rel32' % site)
    return site + 5 + struct.unpack('<i', b[1:])[0]


def _rel(site, target): return b'\xe8' + struct.pack('<i', target - site - 5)


def check(raw):
    """'native' (all four calls native) or 'patched' (all four into .garsrv, section bytes as make_code/data_init
    generate them); raises on anything else (partial patch, changed context, foreign getter, wrong IAT)."""
    import scene_load_hold_adapter as slh
    pe = PE32(bytes(raw))
    if pe.read(GETTER, len(GETTER_BYTES)) != GETTER_BYTES: raise ValueError('13EAF90 is not the native getter')
    if pe.read(SETTER, len(SETTER_BYTES)) != SETTER_BYTES: raise ValueError('13EAF50 is not the native setter')
    for iat, name in IAT_NAMES.items():
        if slh.iat_name(bytes(raw), iat) != name: raise ValueError('IAT %X is not %s' % (iat, name))
    for site, before, after in GET_SITES + (REPORT_SITE,):
        if pe.read(site - len(before), len(before)) != before or pe.read(site + 5, len(after)) != after:
            raise ValueError('%X call context changed' % site)
    own = [s for s in pe.sections if s['name'] == CODE_SECTION.decode()]
    dat = [s for s in pe.sections if s['name'] == DATA_SECTION.decode()]
    targets = [_call_target(pe.read, site) for site, _b, _after in GET_SITES] + [_call_target(pe.read, REPORT_SITE[0])]
    if not own:
        if dat: raise ValueError('.garsrvd without .garsrv')
        if targets != [GETTER] * 3 + [SETTER]: raise ValueError('getter/setter calls are not native: %s' % [hex(t) for t in targets])
        return 'native'
    if len(own) != 1 or len(dat) != 1: raise ValueError('.garsrv/.garsrvd not exactly once')
    code, data = pe.base + own[0]['rva'], pe.base + dat[0]['rva']
    if targets != [code + ENTRY_GET_SWITCH] * 3 + [code + ENTRY_REPORT_SWITCH]: raise ValueError('.garsrv present, calls not into it')
    blob = make_code(code, data)
    if pe.read(code, len(blob)) != blob: raise ValueError('.garsrv is not garage_server_shm_adapter.make_code')
    if pe.read(data, DATA_SIZE) != data_init(): raise ValueError('.garsrvd is not the initial data')
    return 'patched'


def patch_server(raw):
    """(patched image, info). Only the rel32 of the three getter calls and the setter call change in old sections;
    13EAF90/13EAF50 stay byte-identical (Garage-Core.ps1 still accepts the server as fallback)."""
    if check(raw) != 'native': raise ValueError('garage server shm adapter already applied')
    out, code, data = append_sections(bytes(raw), lambda c, d: make_code(c, d or c + 0x10000), data_init(),
                                      CODE_SECTION, DATA_SECTION)
    out = bytearray(out)
    view = PE32(bytes(out))
    for site, _b, _after in GET_SITES:
        off = view.offset(site, 5); out[off:off + 5] = _rel(site, code + ENTRY_GET_SWITCH)
    off = view.offset(REPORT_SITE[0], 5); out[off:off + 5] = _rel(REPORT_SITE[0], code + ENTRY_REPORT_SWITCH)
    return bytes(out), dict(code=hex(code), data=hex(data), getter_wrapper=hex(code + ENTRY_GET_SWITCH),
                            report_wrapper=hex(code + ENTRY_REPORT_SWITCH), getter_stub=hex(code + ENTRY_GET),
                            report_stub=hex(code + ENTRY_REPORT), tail=hex(code + ENTRY_TAIL),
                            routine=hex(code + INIT_OFFSET), flags=hex(data + fs.FLAGS), off_code=CODE_OFF,
                            sites=[hex(s) for s, _b, _a in GET_SITES], report_site=hex(REPORT_SITE[0]),
                            previous=dict(getter=hex(GETTER), setter=hex(SETTER)), env=ENV_SHM[:-1].decode(),
                            installed=False, wired=True, gameplay_verified=False)


def decode(raw):
    d = {name: struct.unpack_from('<I', raw, off)[0] for name, off in COUNTERS}
    d['last_slot'] = struct.unpack_from('<i', raw, LAST_SLOT)[0]
    d['flags'] = struct.unpack_from('<I', raw, fs.FLAGS)[0]
    d['ready'] = struct.unpack_from('<I', raw, fs.READY)[0]
    return d


def page_header(pid, data, opens=1):
    """The header the server leaves on a fresh page (+000..+01B)."""
    return MAGIC + struct.pack('<6I', VERSION, pid, data, 0, 0, opens)


def wish(key, seq=1, flag=HOLD):
    """One WISH entry as the window writes it."""
    return struct.pack('<4I', flag, key & 0xFFFFFFFF, (key ^ 0xFFFFFFFF) & 0xFFFFFFFF, seq)


def slot_record(raw_page, slot):
    names = ('present', 'human', 'field', 'effective', 'gets', 'spawned', 'spawns', 'tick')
    return dict(zip(names, struct.unpack_from('<8I', raw_page, P_SLOT + SLOT_SIZE * slot)))
