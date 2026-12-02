"""SERVER code '0': 3.52 Vegas traffic end - the two traffic EventSyncs fire only when EVERY current human reported, with a
timeout (Claude 29.11.2026; formerly vegas352_traffic_hold_candidate.py, which stays as an import alias). Wired in
experiment_switches.server on 29.11.2026 (VERDRAHTUNG-2026-11-29.md) AFTER the garage cars hold, registered as
experiment_switches.VEGAS_TRAFFIC_BITS; OFF in the launcher preset QEHO680. NOT live-tested.
Report: VEGAS-352-VERKEHRSHALT-2026-11-29.md (ALTFEHLER-2026-11-26.md section 3, draft '8' there, code '0' here).

Native [C][D][Emu]:
  TRAFFIC sublevel, ae_traffic_herorunsfromsemi (ReferenceObject 66af1e9f): OnFinished bb06a967 -> interface b19efa1a
  -> EventSync 98c1af74 (TRAFFIC_END) -> Out [NetworkedClientAndServer] -> vegasooc interface e7456de3 -> storymode
  gameflow -> Challenge_3_52_FootChase c0f7dee0 GameplayComplete 0x782dd6e6 (challenge 3.52 d92d87bd ends for all);
  ANT tag 5a848480 -> interface 68c6719f -> EventSync 87b1506a (TRAFFIC_TAG) -> Out -> interface 9930bd78, which has
  no consumer in the dumps [D].
  Server: the EventSync listener is the STATIC object 272E46C (vtable 2594CAC, ctor 12A82A0, slot 0 = 12A3AC0);
  every server EventSync entity (VT 2595150) registers key 44F110(entity) -> entity in the map 272E474 (12ACE7C..
  12ACED7) and erases itself in its dtor (12A3B00). 12A3AC0 fires Out 0x0B87DF4B (44BEF0) for EVERY
  EventSyncReachedClient (0x458F8B20) message: no counter, no wait, no dedupe (heli_native_flow_test 1). So the
  FIRST human at the traffic end ends 3.52 for everybody, a second report fires a second Out.
Experiment server e3e77294 (0.7.15): 12A3AC0 'jmp .csgc' (garage hold H1) -> V wrapper -> .racemile / shipped copy ->
  native 12A3ACB; 1404300 GameMode::update 'jmp 4 wrapper; nop x4' -> .csdl / replay -> 1404309; 13D0050 (Restart/
  LoadChallenge) 'jmp .racemile+800': the reset stub counts RETRIES (.racestat+18) on every RestartChallenge
  B1129783 / LoadChallenge 94CB6474.

Fix (code '0' of its own, own copy of fs.init_code like 6/7/8; new sections .v352t/.v352td):
  H  12A3AC0 'jmp .csgc' -> 'jmp .v352t+000' = new HEAD link in front of the shared chain (the same pattern as the
     garage hold H1). .v352t+000 is the experiment_switches.wrapper form: '0' in THERUN_FIX_OFF -> straight to .csgc
     (registers, EFLAGS, stack untouched), else the hold stub +080. Every message that is not one of the two rows
     goes on to .csgc with registers, flags and stack unchanged, so the rest of the chain sees exactly what it saw.
     A row = REACHED message to the static listener, server story context, current challenge 3.52, map entry with
     VT 2595150 and data GUID TRAFFIC_END or TRAFFIC_TAG. Sender = [msg+28] -> 12F2210 (as .racemil, C); humans =
     roster [[28A3220]+78..7C] with [p+260] == 0 (as .racemil, C); reported humans are player pointers (4 slots per
     row, pruned to the CURRENT roster on every report, as C departure). Per row, a round is
     (story context, challenge asset, .racestat RETRIES, map key):
       idle          -> new round: hold (ret 4, as the .racemile 'skip'), START_TICK = GetTickCount
       waiting       -> every current human reported -> this message goes on natively (ONE Out), state fired;
                        otherwise swallowed (WAITING, or DUP for a human who already reported)
       fired         -> a human not yet in the list (late after a timeout) is swallowed (LATE, no second Out);
                        a human who already reported starts a new round (REVISIT, as C)
       1 human / no sender / sender not a human / > 4 humans -> native at once, the row is cleared (no later fire)
       round of another context, challenge, RETRIES or key -> the old round is dropped (STALE), no fire
  T  1404300 'jmp 4 wrapper; nop x4' -> 'jmp .v352t+040; nop x4' = HEAD link in front of the 4 wrapper (the periodic
     path of the deadline 4). '0' off -> straight to the 4 wrapper. A waiting row whose round is still valid (MODE bit
     0, same story context, challenge, RETRIES) and whose GetTickCount - START_TICK >= TIMEOUT_MS is set to fired
     FIRST, then the entity is looked up again by its key in the static map 272E474 (it erases itself when it dies),
     VT and data GUID are checked, and Out is fired once through 44BEF0, exactly as 12A3AC0 does. An invalid round is
     dropped without a fire. Then popad/popfd and jmp to the 4 wrapper.
  Everything else (other EventSyncs, other challenges, other message types) runs the unchanged chain.
Clock: GetTickCount through IAT 2A8B8E4, the clock of C (.csgd START_TICK) and 4 (.csdl ELAPSED).
Limits [S]: the timeout needs GameMode::update to run during 3.52 (T_CALLS proves it live); a human who leaves while
  the others wait is noticed at the next report, otherwise the timeout releases; a report that arrives after the
  challenge already changed is not a row any more and fires natively (second Out, as today).
Nothing here installs, starts or writes anything outside the returned bytes.
"""
import hashlib
import struct
import uuid

from checkpoint_humans_adapter import Code, story_guard
from pe_image_readonly import PE32
import fix_switches as fs

U = uuid.UUID
TRAFFIC_END = U('98c1af74-a5e0-4ef6-8dca-05491760454f')     # Out -> e7456de3 -> 3.52 GameplayComplete
TRAFFIC_TAG = U('87b1506a-0db1-4c1f-bb4c-d8e14f943a79')     # Out -> 9930bd78, no consumer in the dumps
ROWS = (('end', TRAFFIC_END), ('tag', TRAFFIC_TAG))
CHALLENGE_352 = U('d92d87bd-af0a-4ee7-ad4a-1ea69c416d31')   # [ServerStoryModeContext+10], GUID at -10h

HANDLER, HANDLER_RESUME = 0x12A3AC0, 0x12A3ACB
NATIVE_HEAD = bytes.fromhex('8b442404817808208b8f45')     # LAN original 12A3AC0
MANAGER = 0x272E46C                                      # static EventSync listener (ecx at 12A3AC0)
MANAGER_VT, MANAGER_CTOR = 0x2594CAC, 0x12A82A0
MAP, MAP_END = MANAGER + 8, MANAGER + 0x0C                # 272E474 / anchor 272E478
MAP_FIND, FIRE, OUT = 0x12A2A10, 0x44BEF0, 0x0B87DF4B
REACHED, SYNC_VT = 0x458F8B20, 0x2595150
PEER_PLAYER, PLAYERS = 0x12F2210, 0x28A3220
GETTICK_IAT = 0x2A8B8E4                                  # KERNEL32!GetTickCount (as C / 4)
TICK_SITE, TICK_RESUME = 0x1404300, 0x1404309            # GameMode::update(float dt)
TICK_NATIVE = bytes.fromhex('83ec3cf30f10442440')
RESET_SITE = 0x13D0050                                   # RestartChallenge / LoadChallenge (.racemile reset stub)
RETRIES_OFFSET = 0x18                                    # qte_host_milestones_race.RETRIES in .racestat
DEADLINE_LETTER = '4'
CODE_SECTION, DATA_SECTION = b'.v352t', b'.v352td'
CODE_OFF = '0'
BITS = {CODE_OFF: 1}
ENTRY_HANDLER, ENTRY_TICK, HOLD_OFFSET, TICK_OFFSET, INIT_OFFSET = 0x000, 0x040, 0x080, 0x600, 0xA00
TIMEOUT_MS = 20000

# .v352td globals
(MODE, CALLS, OTHER, MODE_OFF, NO_SENDER, SINGLE, TOO_MANY, T_CALLS, T_ARMED, SW_ON, SW_OFF, TSW_ON, TSW_OFF,
 CUR_CTX, CUR_CHAL, CUR_KEY, SEEN, WAS_IN, TIMEOUT_COPY, NOW, LAST_ROW, FOREIGN) = range(0, 0x58, 4)
ROW_BASE, ROW_SIZE, SLOTS = 0x60, 0x60, 4
# per row
(STATE, CTX, CHAL, EPOCH, KEY, START_TICK, ELAPSED, HUMANS) = range(0, 0x20, 4)
REPORTED = 0x20
(HITS, HELD, WAITING, RELEASED, TIMEOUTS, LOST, LATE, STALE, DUP, REVISIT, SYNC, NATIVE) = range(0x30, 0x60, 4)
IDLE, WAIT, FIRED = 0, 1, 2
DATA_SIZE = 0x200
assert ROW_BASE + ROW_SIZE * len(ROWS) <= fs.FLAGS and fs.NAME + len(fs.ENV_NAME) <= DATA_SIZE
GLOBALS = (('mode', MODE), ('calls', CALLS), ('other', OTHER), ('mode_off', MODE_OFF), ('no_sender', NO_SENDER),
           ('single', SINGLE), ('too_many', TOO_MANY), ('t_calls', T_CALLS), ('t_armed', T_ARMED), ('sw_on', SW_ON),
           ('sw_off', SW_OFF), ('tsw_on', TSW_ON), ('tsw_off', TSW_OFF), ('timeout_ms', TIMEOUT_COPY),
           ('last_row', LAST_ROW), ('foreign', FOREIGN))
ROW_FIELDS = (('state', STATE), ('humans', HUMANS), ('elapsed', ELAPSED), ('hits', HITS), ('held', HELD),
              ('waiting', WAITING), ('released', RELEASED), ('timeouts', TIMEOUTS), ('lost', LOST), ('late', LATE),
              ('stale', STALE), ('dup', DUP), ('revisit', REVISIT), ('native', NATIVE))
_fs_codes = {k for n, v in vars(fs).items() if n.endswith('BITS') and isinstance(v, dict) for k in v}
if set(BITS) & (_fs_codes | set(fs.RESERVED)) or any(len(k) != 1 or k not in fs.CODES for k in BITS):
    raise ValueError('code 0 collides with a fix_switches code or is not a THERUN_FIX_OFF code')


def row_va(stats, k): return stats + ROW_BASE + ROW_SIZE * k


def data_init(timeout_ms=TIMEOUT_MS, mode=1):
    d = bytearray(DATA_SIZE)
    struct.pack_into('<I', d, MODE, mode); struct.pack_into('<I', d, TIMEOUT_COPY, timeout_ms)
    at, name = fs.data_patch(); d[at:at + len(name)] = name
    return bytes(d)


def _a(c, op, value, imm=None):
    c.emit(op); c.data += struct.pack('<I', value)
    if imm is not None: c.data += struct.pack('<I', imm)


def _guid(c, reg, value, miss):
    """cmp [reg-10h+4k], dword k of the GUID (bytes_le), as the .racemile gate and the garage hold."""
    for k, word in enumerate(struct.unpack('<4I', value.bytes_le)):
        c.emit('81' + format(0x78 + reg, '02x') + format(0xF0 + 4 * k, '02x')); c.data += struct.pack('<I', word)
        c.branch('0f85', miss)


def _clear_row(c):
    """ebp = row: state idle, no reported human (counters stay)."""
    c.emit('c745%02x' % STATE); c.data += bytes(4)
    for k in range(SLOTS): c.emit('c745%02x' % (REPORTED + 4 * k)); c.data += bytes(4)


def _lookup(c, key_lea, miss):
    """eax = node of the static map 272E474 for the key at key_lea ('8d4738' = [edi+38], '8d45..' = row KEY);
    the native call shape of 12A3AD0..12A3AE8. Jumps to miss when the key is not in the map."""
    c.emit('83ec04' + key_lea + '50' '8d442404' '50'); _a(c, 'b9', MAP); c.branch('e8', MAP_FIND)
    c.emit('8b00' '83c404'); _a(c, '3d', MAP_END); c.branch('0f84', miss)


def hold_code(base, stats, chain_next, retries, rows=ROWS):
    """12A3AC0 (via the code-0 wrapper): ecx = static EventSync listener, [esp+4] = message."""
    c = Code(base)
    c.emit('9c60'); _a(c, 'ff05', stats + CALLS)
    _a(c, 'f605', stats + MODE); c.emit('01'); c.branch('0f84', 'mode_off')
    _a(c, '81f9', MANAGER); c.branch('0f85', 'foreign')
    c.emit('8b7c2428')                                        # edi = message
    _a(c, '817f08', REACHED); c.branch('0f85', 'other')
    story_guard(c, 'other')                                   # eax = ServerStoryModeContext
    _a(c, 'a3', stats + CUR_CTX)
    c.emit('8b481085c9'); c.branch('0f84', 'other')           # ecx = current challenge asset
    _guid(c, 1, CHALLENGE_352, 'other')
    _a(c, '890d', stats + CUR_CHAL)
    c.emit('8b4738'); _a(c, 'a3', stats + CUR_KEY)
    _lookup(c, '8d4738', 'other')
    c.emit('8b581085db'); c.branch('0f84', 'other')           # ebx = EventSync entity
    _a(c, '813b', SYNC_VT); c.branch('0f85', 'other')
    c.emit('8b4b1085c9'); c.branch('0f84', 'other')           # ecx = EventSync data
    for k, (_name, guid) in enumerate(rows):
        nxt = 'row%d' % (k + 1)
        _guid(c, 1, guid, nxt)
        _a(c, 'bd', row_va(stats, k)); _a(c, 'c705', stats + LAST_ROW, k); c.branch('e9', 'matched')
        c.label(nxt)
    c.branch('e9', 'other')
    c.label('matched')
    c.emit('ff45%02x' % HITS + '895d%02x' % SYNC)
    c.emit('837d%02x00' % STATE); c.branch('0f84', 'epoch_ok')
    for glob, field in ((stats + CUR_CTX, CTX), (stats + CUR_CHAL, CHAL), (retries, EPOCH), (stats + CUR_KEY, KEY)):
        _a(c, 'a1', glob); c.emit('3b45%02x' % field); c.branch('0f85', 'stale')
    c.branch('e9', 'epoch_ok')
    c.label('stale'); c.emit('ff45%02x' % STALE); _clear_row(c)
    c.label('epoch_ok')
    _a(c, 'c705', stats + SEEN, 0); _a(c, 'c705', stats + WAS_IN, 0)
    c.emit('8b4f2885c9'); c.branch('0f84', 'no_sender')      # sender connection
    c.branch('e8', PEER_PLAYER)
    c.emit('85c0'); c.branch('0f84', 'no_sender'); c.emit('89c2')                 # edx = sender player
    _a(c, 'a1', PLAYERS); c.emit('85c0'); c.branch('0f84', 'no_sender')
    c.emit('8b70788b587c85f6'); c.branch('0f84', 'no_sender')                    # esi = begin, ebx = end
    c.emit('39f3'); c.branch('0f82', 'no_sender')
    c.emit('89d829f03d00010000'); c.branch('0f87', 'no_sender')
    c.emit('a803'); c.branch('0f85', 'no_sender')
    c.emit('83ec10' '31c0' '890424' '89442404' '89442408' '8944240c')            # new list on the stack
    c.emit('31c9' '31ff')                                     # ecx = humans, edi = humans still missing
    c.label('loop')
    c.emit('39de'); c.branch('0f83', 'done')
    c.emit('8b0683c60485c0'); c.branch('0f84', 'loop')
    c.emit('80b86002000000'); c.branch('0f85', 'loop')        # racer / AI
    c.emit('83f904'); c.branch('0f83', 'too_many')
    for k in range(SLOTS):
        c.emit('3b45%02x' % (REPORTED + 4 * k)); c.branch('0f84', 'in_old')
    c.emit('39d0'); c.branch('0f84', 'is_sender')
    c.emit('47'); c.branch('e9', 'next')
    c.label('in_old')
    c.emit('39d0'); c.branch('0f85', 'mark')
    _a(c, 'c705', stats + WAS_IN, 1)
    c.label('is_sender'); _a(c, 'c705', stats + SEEN, 1)
    c.label('mark'); c.emit('89048c')
    c.label('next'); c.emit('41'); c.branch('e9', 'loop')
    c.label('done')
    c.emit('83f902'); c.branch('0f82', 'single')
    _a(c, '833d', stats + SEEN); c.emit('00'); c.branch('0f84', 'no_sender_pop')
    c.emit('894d%02x' % HUMANS)
    c.emit('837d%02x%02x' % (STATE, WAIT)); c.branch('0f84', 'waiting')
    c.emit('837d%02x%02x' % (STATE, FIRED)); c.branch('0f84', 'fired')
    c.label('new_round')                                      # list still on the stack
    c.emit('83c410')
    c.emit('c745%02x' % STATE); c.data += struct.pack('<I', WAIT)
    for glob, field in ((stats + CUR_CTX, CTX), (stats + CUR_CHAL, CHAL), (retries, EPOCH), (stats + CUR_KEY, KEY)):
        _a(c, 'a1', glob); c.emit('8945%02x' % field)
    c.emit('8955%02x' % REPORTED)
    for k in range(1, SLOTS): c.emit('c745%02x' % (REPORTED + 4 * k)); c.data += bytes(4)
    _a(c, 'ff15', GETTICK_IAT); c.emit('8945%02x' % START_TICK); _a(c, 'a3', stats + NOW)
    c.emit('c745%02x' % ELAPSED); c.data += bytes(4)
    c.emit('ff45%02x' % HELD); c.branch('e9', 'swallow')

    def store_list():
        for k in range(SLOTS): c.emit('8b4424%02x' % (4 * k) + '8945%02x' % (REPORTED + 4 * k))
        c.emit('83c410')
    c.label('waiting')
    store_list()
    c.emit('85ff'); c.branch('0f84', 'release')
    _a(c, '833d', stats + WAS_IN); c.emit('00'); c.branch('0f85', 'dup')
    c.emit('ff45%02x' % WAITING); c.branch('e9', 'swallow')
    c.label('dup'); c.emit('ff45%02x' % DUP); c.branch('e9', 'swallow')
    c.label('release')
    c.emit('c745%02x' % STATE); c.data += struct.pack('<I', FIRED)
    c.emit('ff45%02x' % RELEASED); c.branch('e9', 'pass')
    c.label('fired')
    _a(c, '833d', stats + WAS_IN); c.emit('00'); c.branch('0f85', 'revisit')
    store_list()
    c.emit('ff45%02x' % LATE); c.branch('e9', 'swallow')
    c.label('revisit'); c.emit('ff45%02x' % REVISIT); c.branch('e9', 'new_round')
    c.label('too_many'); c.emit('83c410'); _a(c, 'ff05', stats + TOO_MANY); c.branch('e9', 'native_row')
    c.label('single'); c.emit('83c410'); _a(c, 'ff05', stats + SINGLE); c.branch('e9', 'native_row')
    c.label('no_sender_pop'); c.emit('83c410')
    c.label('no_sender'); _a(c, 'ff05', stats + NO_SENDER)
    c.label('native_row'); c.emit('ff45%02x' % NATIVE); _clear_row(c); c.branch('e9', 'pass')
    c.label('mode_off'); _a(c, 'ff05', stats + MODE_OFF); c.branch('e9', 'pass')
    c.label('foreign'); _a(c, 'ff05', stats + FOREIGN); c.branch('e9', 'pass')
    c.label('other'); _a(c, 'ff05', stats + OTHER)
    c.label('pass'); c.emit('619d'); c.branch('e9', chain_next)
    c.label('swallow'); c.emit('619dc20400')                  # as the .racemile 'skip'
    return c.finish()


def tick_code(base, stats, tick_next, retries, timeout_ms=TIMEOUT_MS, rows=ROWS):
    """1404300 (via the code-0 wrapper): ecx = GameMode, [esp+4] = dt. Only reads unless a waiting round timed out."""
    c = Code(base)
    c.emit('9c60'); _a(c, 'ff05', stats + T_CALLS)
    for k, (_name, guid) in enumerate(rows):
        nxt, stale, lost = 'next%d' % k, 'stale%d' % k, 'lost%d' % k
        _a(c, 'bd', row_va(stats, k))
        c.emit('837d%02x%02x' % (STATE, WAIT)); c.branch('0f85', nxt)
        _a(c, 'f605', stats + MODE); c.emit('01'); c.branch('0f84', stale)
        story_guard(c, stale)
        c.emit('3b45%02x' % CTX); c.branch('0f85', stale)
        c.emit('8b4010' '3b45%02x' % CHAL); c.branch('0f85', stale)
        _a(c, 'a1', retries); c.emit('3b45%02x' % EPOCH); c.branch('0f85', stale)
        _a(c, 'ff05', stats + T_ARMED)
        _a(c, 'ff15', GETTICK_IAT); _a(c, 'a3', stats + NOW)
        c.emit('2b45%02x' % START_TICK + '8945%02x' % ELAPSED)
        _a(c, '3d', timeout_ms); c.branch('0f82', nxt)
        c.emit('c745%02x' % STATE); c.data += struct.pack('<I', FIRED)   # fired BEFORE the call: at most once
        c.emit('ff45%02x' % TIMEOUTS)
        _lookup(c, '8d45%02x' % KEY, lost)
        c.emit('8b481085c9'); c.branch('0f84', lost)          # ecx = EventSync entity
        _a(c, '8139', SYNC_VT); c.branch('0f85', lost)
        c.emit('8b411085c0'); c.branch('0f84', lost)          # eax = data
        _guid(c, 0, guid, lost)
        _a(c, '68', OUT); c.branch('e8', FIRE)                # entity->fire(Out), as 12A3AF2
        c.branch('e9', nxt)
        c.label(lost); c.emit('ff45%02x' % LOST); c.branch('e9', nxt)
        c.label(stale); c.emit('ff45%02x' % STALE); _clear_row(c)
        c.label(nxt)
    c.emit('619d'); c.branch('e9', tick_next)
    return c.finish()


def make_code(code, stats, chain_next, tick_next, retries, timeout_ms=TIMEOUT_MS):
    """Whole .v352t: +000 handler wrapper, +040 tick wrapper (experiment_switches.wrapper form, own routine and flags),
    +080 hold stub, +600 tick stub, +A00 own copy of fs.init_code (code '0' = bit 1)."""
    import experiment_switches as xs                           # read-only use of the usual wrapper form
    init, flags = code + INIT_OFFSET, stats + fs.FLAGS
    parts = ((ENTRY_HANDLER, xs.wrapper(code + ENTRY_HANDLER, init, flags, BITS[CODE_OFF], stats + SW_ON,
                                        code + HOLD_OFFSET, chain_next)),
             (ENTRY_TICK, xs.wrapper(code + ENTRY_TICK, init, flags, BITS[CODE_OFF], stats + TSW_ON,
                                     code + TICK_OFFSET, tick_next)),
             (HOLD_OFFSET, hold_code(code + HOLD_OFFSET, stats, chain_next, retries)),
             (TICK_OFFSET, tick_code(code + TICK_OFFSET, stats, tick_next, retries, timeout_ms)),
             (INIT_OFFSET, fs.init_code(code + INIT_OFFSET, stats, bits=BITS, ready_last=True)))
    out = bytearray()
    for offset, blob in parts:
        if len(out) > offset: raise ValueError('.v352t part at +%X overlaps' % offset)
        out += b'\xcc' * (offset - len(out)) + blob
    return bytes(out)


def _sections(pe):
    return {s['name']: pe.base + s['rva'] for s in pe.sections}


def _jmp(pe, site, op=0xE9):
    b = pe.read(site, 5)
    if b[0] != op: raise ValueError('%X is not %02X rel32' % (site, op))
    return site + 5 + struct.unpack('<i', b[1:])[0]


def _rel(op, site, target): return bytes.fromhex(op) + struct.pack('<i', target - site - len(op) // 2 - 4)


def native_tail():
    """12A3ACB..12A3AFB of the LAN original: lookup by [msg+38] in the map, fire Out, ret 4."""
    t = bytes.fromhex('568bf1752783c038508d44240c508d4e08')
    t += _rel('e8', HANDLER + 0x1C, MAP_FIND) + bytes.fromhex('8b0083c60c3bc6740d8b4810684bdf870b')
    t += _rel('e8', HANDLER + 0x32, FIRE) + bytes.fromhex('5ec20400')
    return t


def layout(raw):
    """Anchors of the experiment server (e3e77294 layout); raises if anything differs. Returns the chain targets."""
    import experiment_switches as xs
    import qte_host_milestones_race as mile
    import review26b_images as rv
    pe = PE32(bytes(raw)); va = _sections(pe)
    for name in ('.csgc', '.expsv', '.expsvd', '.racemil', '.racesta', '.csdl'):
        if name not in va: raise ValueError('section %s missing (experiment server with garage hold and 4 required)' % name)
    if pe.read(HANDLER_RESUME, len(native_tail())) != native_tail(): raise ValueError('12A3ACB is not the native tail')
    if struct.unpack('<I', pe.read(MANAGER_VT, 4))[0] != HANDLER: raise ValueError('vtable 2594CAC slot 0 is not 12A3AC0')
    if pe.read(MANAGER_CTOR, 8) != bytes.fromhex('8bc1c700') + struct.pack('<I', MANAGER_VT):
        raise ValueError('12A82A0 is not the listener ctor')
    for site, blob in ((0x12ACE7C, 'c706' + struct.pack('<I', SYNC_VT).hex()),
                       (0x12ACE99, '68' + struct.pack('<I', MANAGER).hex()), (0x12ACECE, 'b9' + struct.pack('<I', MAP).hex()),
                       (0x12A3B28, '68' + struct.pack('<I', MANAGER).hex()), (0x12A3B0F, 'b9' + struct.pack('<I', MAP).hex())):
        if pe.read(site, len(blob) // 2) != bytes.fromhex(blob): raise ValueError('EventSync registration at %X changed' % site)
    for iat, name in ((fs.GETENV_IAT, 'GetEnvironmentVariableA'), (GETTICK_IAT, 'GetTickCount')):
        if xs.import_name(bytes(raw), iat) != ('KERNEL32.DLL', name): raise ValueError('IAT %X is not %s' % (iat, name))
    racemil, racesta = va['.racemil'], va['.racesta']
    if _jmp(pe, RESET_SITE) != racemil + mile.RESET_OFFSET: raise ValueError('13D0050 does not jump into the .racemile reset')
    reset = mile.reset(racemil + mile.RESET_OFFSET, racesta)
    if pe.read(racemil + mile.RESET_OFFSET, len(reset)) != reset or mile.RETRIES != RETRIES_OFFSET:
        raise ValueError('.racemile reset stub (RETRIES counter) differs')
    tick_bytes = pe.read(TICK_SITE, 9)
    four = va['.expsv'] + xs.ENTRY * [h[0] for h in xs.SERVER_HOOKS].index(DEADLINE_LETTER)
    w4 = rv.wrapper_at(pe, four)
    if w4['bit'] != fs.EXPERIMENT_SERVER_BITS[DEADLINE_LETTER] >> 8 or w4['on'] != va['.csdl']:
        raise ValueError('4 wrapper layout changed')
    if pe.read(TICK_RESUME, 3) != bytes.fromhex('538bd9'): raise ValueError('1404309 is not GameMode::update')
    return dict(pe=pe, va=va, retries=racesta + RETRIES_OFFSET, four=four, tick_bytes=tick_bytes)


def check(raw):
    """'native' (12A3AC0 -> .csgc, 1404300 -> 4 wrapper) | 'patched' (both into .v352t) | raises."""
    lay = layout(raw); pe, va = lay['pe'], lay['va']
    head, tick = _jmp(pe, HANDLER), _jmp(pe, TICK_SITE)
    if lay['tick_bytes'][5:] != b'\x90' * 4: raise ValueError('1404300 is not jmp + 4 nops')
    own = va.get(CODE_SECTION.decode())
    if own is None:
        if head != va['.csgc']: raise ValueError('12A3AC0 does not jump into .csgc (garage hold H1)')
        if tick != lay['four']: raise ValueError('1404300 does not jump into the 4 wrapper')
        return 'native'
    if head != own + ENTRY_HANDLER or tick != own + ENTRY_TICK: raise ValueError('.v352t present but not hooked')
    return 'patched'


def patch_server(raw, timeout_ms=TIMEOUT_MS):
    """Experiment server (e3e77294 layout) -> (image, info). Changes 5 bytes at 12A3AC0 and 5 bytes at 1404300."""
    from patch_cutscene_ai import append_sections
    import experiment_switches as xs
    raw = bytes(raw)
    if check(raw) != 'native': raise ValueError('3.52 traffic hold already installed')
    own = getattr(xs, 'QTE_SHM_BITS', {})                     # 29.11.: code 8 lives in experiment_switches
    # 29.11. (wired): code 0 is registered in experiment_switches (VEGAS_TRAFFIC_BITS, LETTERS['0']) for THIS module only
    registered = getattr(xs, 'VEGAS_TRAFFIC_BITS', None)
    if set(BITS) & set(own) or (registered is not None and registered != BITS) or \
            (set(BITS) & set(xs.LETTERS) and xs.LETTERS[CODE_OFF][1] != __name__):
        raise ValueError('code 0 already used')
    lay = layout(raw); pe = lay['pe']
    chain_next, tick_next, retries = _jmp(pe, HANDLER), _jmp(pe, TICK_SITE), lay['retries']

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000, chain_next, tick_next, retries, timeout_ms)
    out, code_va, data_va = append_sections(raw, factory, data_init(timeout_ms), CODE_SECTION, DATA_SECTION)
    out = bytearray(out); view = PE32(bytes(out))
    at = view.offset(HANDLER, 5); out[at:at + 5] = _rel('e9', HANDLER, code_va + ENTRY_HANDLER)
    at = view.offset(TICK_SITE, 5); out[at:at + 5] = _rel('e9', TICK_SITE, code_va + ENTRY_TICK)
    out = bytes(out)
    return out, dict(code=hex(code_va), stats=hex(data_va), handler_wrapper=hex(code_va + ENTRY_HANDLER),
                     tick_wrapper=hex(code_va + ENTRY_TICK), hold=hex(code_va + HOLD_OFFSET),
                     tick=hex(code_va + TICK_OFFSET), routine=hex(code_va + INIT_OFFSET),
                     flags=hex(data_va + fs.FLAGS), chain_next=hex(chain_next), tick_next=hex(tick_next),
                     retries=hex(retries), timeout_ms=timeout_ms, off_code=CODE_OFF,
                     rows=[(n, str(g)) for n, g in ROWS], challenge=str(CHALLENGE_352),
                     rows_va=[hex(row_va(data_va, k)) for k in range(len(ROWS))],
                     base_sha256=hashlib.sha256(raw).hexdigest(), sha256=hashlib.sha256(out).hexdigest(),
                     installed=False, wired=True, gameplay_verified=False)


def decode(data):
    """.v352td bytes -> counters (for a live reader)."""
    d = {name: struct.unpack_from('<I', data, off)[0] for name, off in GLOBALS}
    for k, (name, _g) in enumerate(ROWS):
        base = ROW_BASE + ROW_SIZE * k
        d[name] = {f: struct.unpack_from('<I', data, base + off)[0] for f, off in ROW_FIELDS}
    d['flags'] = struct.unpack_from('<I', data, fs.FLAGS)[0]
    return d
