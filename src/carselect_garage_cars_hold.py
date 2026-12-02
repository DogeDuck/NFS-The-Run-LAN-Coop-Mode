"""SERVER: the 5 garage cars of the in-fiction car select disappear only when the car select is over for EVERY human
(Claude 26.11.2026, offline candidate, not wired, not in a package, not live-tested). Report: AUTOWAHL-GARAGENAUTOS-2026-11-26.md.

Native [D][C] (outputs/event_path_trace_cache.pkl, campaign_atlas_cache, server 12A3AC0):
  prefab _c4/gameplay/therun/infictioncarselectinternal (SpatialPrefabBlueprint 7348dae7), referenced exactly by the
  layers of 1.3, 3.53, 11.C and 12.C: Fade 73eb7f24 OnDone (Client realm) -> EventSync 0a4e4b71-2d18-4b2e-9b4c-afdeed2ea708
  -> Out 0x0B87DF4B (Server) -> 5 GenericVehicleSpawner (cbaa9a72, 43583f8b, 34c97c8e, 1b10ee77, 153a7910).
  Server 12A3AC0 fires Out at EVERY EventSyncReachedClient message (heli_native_flow_test 1), so the FIRST OnDone removes
  the cars under the human who is still choosing, although gate C holds the challenge until the last confirmation.

Two places (experiment server only, needs the C wrapper at 13E7116 and the V wrapper at 12A3AC0):
  H1 12A3AC0 'jmp V wrapper' -> 'jmp .csgc+0' (head of the shared chain; every other message goes on to the V wrapper
     with registers, flags and stack untouched, so V / .racemile / the shipped copy see exactly what they saw before).
     Holds ONLY the garage EventSync (map lookup like the native handler, VT 2595150, data GUID as the .racemile gate)
     in the four car-select challenges (rows of carselect_all_humans_gate) while the car select is open (state 3 of the
     IntroNIS visit seen by H2). Own per-visit list of humans whose garage EventSync arrived (player pointers, 4 slots,
     pruned to the current roster). The message of the LAST current human goes on natively (fires Out once), earlier
     ones are swallowed (ret 4, like the .racemile 'skip') and one of them is kept PENDING (manager + entity key).
  H2 13E1110 (ServerChallenge SetState) entry, 8 bytes 'sub esp,6C; push esi; mov esi,[esp+74]' -> 'jmp .csgc+400; nop x3':
     tracks the IntroNIS visit (state 3 entered = new visit: own list and PENDING cleared) and, when that entity goes
     3 -> 4 (Active) by ANY path - C release (13E7134/13E714A), deadline code 4 (.csdl), native fallbacks of C - fires the
     pending Out ONCE (re-lookup in the manager map, VT and GUID checked) before the original 8 bytes run.
     Leaving IntroNIS otherwise (abort/retry), or another challenge, drops the pending message (the visit restarts and
     the cars are expected in the garage again).
     Review fixes 26.11. night (REVIEW-2026-11-26-NACHT.md A1.1/A1.2): a visit starts only in the four rows (else NOT_ROW); another
     entity entering IntroNIS while the visit is open is ignored (FOREIGN). H1 keeps the story context [28E5C80] of the
     hold (PCTX), H2 that of the visit (PHASE_CTX): H1 uses only a visit of the current context (else UNKNOWN), and a
     pending message of another context is dropped without touching its manager (STALE).
Switch: no own code. Both stubs call the experiment switch routine and test the C bit, the same test the C wrapper does,
  and read .csgd MODE (bit 0). C off (THERUN_FIX_OFF=C) or MODE 0 -> both stubs go straight on (native behaviour).
Unclear cases go native (fire at once, like today): no sender, sender not a current human, 1 or >4 humans, no IntroNIS
  visit seen for this challenge (UNKNOWN), car select already left (LATE: a late OnDone after the release fires as natively).
"""
import struct
import uuid
from checkpoint_humans_adapter import Code, story_guard
from pe_image_readonly import PE32
import carselect_all_humans_gate as csg

GARAGE_SYNC = uuid.UUID('0a4e4b71-2d18-4b2e-9b4c-afdeed2ea708')
PREFAB = '_c4/gameplay/therun/infictioncarselectinternal'
HANDLER, HANDLER_RESUME = 0x12A3AC0, 0x12A3ACB
NATIVE_HEAD = bytes.fromhex('8b442404817808208b8f45')       # 12A3AC0 in the LAN original
MAP_FIND, FIRE, OUT = 0x12A2A10, 0x44BEF0, 0x0B87DF4B
REACHED, SYNC_VT = 0x458F8B20, 0x2595150
PEER_PLAYER, PLAYERS = csg.PEER_PLAYER, csg.PLAYERS
SET_STATE, SET_STATE_RESUME = 0x13E1110, 0x13E1118
SET_STATE_BYTES = bytes.fromhex('83ec6c568b742474')          # sub esp,6C ; push esi ; mov esi,[esp+74]
SET_STATE_NEXT = bytes.fromhex('578bf9')                     # 13E1118: push edi ; mov edi,ecx
ENTITY_VT, INTRO, ACTIVE = 0x25B8428, 3, 4
CODE_SECTION, DATA_SECTION = b'.csgc', b'.csgcd'
RELEASE_OFFSET = 0x400
C_LETTER, C_ENTRY = 'C', 5                                   # experiment_switches.SERVER_HOOKS index of C
(CALLS, C_OFF, OTHER, GARAGE, HELD, ALL_IN, LATE, UNKNOWN, NATIVE_ROSTER, R_CALLS, FIRED, LOST, DROP_VISIT,
 DROP_ABORT, DROP_CHAL, MERGED, PENDING, PMGR, PKEY, PCHAL, PHASE_ENT, PHASE_CHAL, PHASE_STATE, SYNC) = range(0, 0x60, 4)
OWN, SLOTS = 0x60, 4                                         # player pointers of humans whose garage EventSync arrived
CUR_MGR, CUR_KEY, CUR_CHAL, HUMANS, MISSING, VISITS = range(0x70, 0x88, 4)
# review fixes 26.11. night (REVIEW-2026-11-26-NACHT.md A1.1/A1.2): story context of the hold and of the visit,
# other entity entering IntroNIS while the visit is open (ignored), stale drops (other context), IntroNIS of a
# challenge that is not a car-select row (ignored)
CUR_CTX, PCTX, PHASE_CTX, FOREIGN, STALE, NOT_ROW = range(0x88, 0xA0, 4)
STATS_SIZE = 0xA0


def _abs(c, op, value):
    c.emit(op); c.data += struct.pack('<I', value)


def _guid(c, reg, value, miss):
    """cmp [reg-10h+4k], dword k of the GUID (bytes_le), as the .racemile gate (qte_host_milestones_race.guid)."""
    for k, word in enumerate(struct.unpack('<4I', value.bytes_le)):
        c.emit('81' + format(0x78 + reg, '02x') + format(0xF0 + 4 * k, '02x')); c.data += struct.pack('<I', word)
        c.branch('0f85', miss)


def _switch(c, sw, stats, reject):
    """.csgd MODE bit 0 and the C bit of the experiment switch (same routine and test as the C wrapper)."""
    _abs(c, 'f605', sw['mode']); c.emit('01'); c.branch('0f84', reject)
    c.branch('e8', sw['init'])
    _abs(c, 'f605', sw['flags']); c.emit('%02x' % sw['bit']); c.branch('0f85', reject)


def hold_code(base, stats, sw, chain_next, rows=csg.CHALLENGES):
    """H1 at the head of 12A3AC0: ecx = EventSync manager, [esp+4] = message."""
    c = Code(base)
    c.emit('9c60'); _abs(c, 'ff05', stats + CALLS)
    _switch(c, sw, stats, 'c_off')
    c.emit('8b7c2428')                                        # edi = message
    c.emit('817f08'); c.data += struct.pack('<I', REACHED); c.branch('0f85', 'other')
    c.emit('89cd')                                            # ebp = manager
    story_guard(c, 'other')
    _abs(c, 'a3', stats + CUR_CTX)                            # story context of this message
    c.emit('8b481085c9'); c.branch('0f84', 'other')           # ecx = current challenge asset
    for i, (_label, guid) in enumerate(rows):
        nxt = 'row%d' % (i + 1)
        _guid(c, 1, guid, nxt); c.branch('e9', 'row_ok'); c.label(nxt)
    c.branch('e9', 'other')
    c.label('row_ok')
    c.emit('89ce')                                            # esi = challenge
    # native lookup (12A3AD0..12A3AEA): find(&slot, &[msg+38]) on manager+8, end = manager+0C
    c.emit('83ec04' '8d4738' '50' '8d442404' '50' '8d4d08'); c.branch('e8', MAP_FIND)
    c.emit('8b00' '83c404' '8d550c' '39d0'); c.branch('0f84', 'other')
    c.emit('8b581085db'); c.branch('0f84', 'other')           # ebx = EventSync entity
    c.emit('813b'); c.data += struct.pack('<I', SYNC_VT); c.branch('0f85', 'other')
    c.emit('8b4b1085c9'); c.branch('0f84', 'other')           # ecx = EventSync data
    _guid(c, 1, GARAGE_SYNC, 'other')
    _abs(c, 'ff05', stats + GARAGE); _abs(c, '891d', stats + SYNC)
    _abs(c, '892d', stats + CUR_MGR); _abs(c, '8935', stats + CUR_CHAL)
    c.emit('8b4738'); _abs(c, 'a3', stats + CUR_KEY)
    _abs(c, '3935', stats + PHASE_CHAL); c.branch('0f85', 'unknown')           # no IntroNIS visit seen for it
    _abs(c, '833d', stats + PHASE_ENT); c.emit('00'); c.branch('0f84', 'unknown')
    _abs(c, 'a1', stats + CUR_CTX); _abs(c, '3b05', stats + PHASE_CTX)
    c.branch('0f85', 'unknown')                               # visit of an older story context (A1.2)
    _abs(c, '833d', stats + PHASE_STATE); c.emit('%02x' % INTRO); c.branch('0f85', 'late')
    c.emit('8b4f2885c9'); c.branch('0f84', 'roster_native')   # sender connection
    c.branch('e8', PEER_PLAYER)
    c.emit('85c0'); c.branch('0f84', 'roster_native'); c.emit('89c2')          # edx = sender player
    _abs(c, 'a1', PLAYERS); c.emit('85c0'); c.branch('0f84', 'roster_native')
    c.emit('8b70788b587c85f6'); c.branch('0f84', 'roster_native')             # esi = begin, ebx = end
    c.emit('39f3'); c.branch('0f82', 'roster_native')
    c.emit('89d829f03d00010000'); c.branch('0f87', 'roster_native')
    c.emit('a803'); c.branch('0f85', 'roster_native')
    c.emit('83ec10' '31c0' '890424' '89442404' '89442408' '8944240c')         # new own list on the stack
    c.emit('31c9' '31ff' '31ed')                              # ecx humans, edi missing, ebp sender is a human
    c.label('loop')
    c.emit('39de'); c.branch('0f83', 'done')
    c.emit('8b0683c60485c0'); c.branch('0f84', 'loop')
    c.emit('80b86002000000'); c.branch('0f85', 'loop')        # racer / AI
    c.emit('83f904'); c.branch('0f83', 'too_many')
    c.emit('39d0'); c.branch('0f85', 'not_sender')
    c.emit('45'); c.branch('e9', 'mark')
    c.label('not_sender')
    for k in range(SLOTS):
        _abs(c, '3b05', stats + OWN + 4 * k); c.branch('0f84', 'mark')
    c.emit('47'); c.branch('e9', 'next')
    c.label('mark'); c.emit('89048c')
    c.label('next'); c.emit('41'); c.branch('e9', 'loop')
    c.label('done')
    c.emit('83f902'); c.branch('0f82', 'pop_native')
    c.emit('85ed'); c.branch('0f84', 'pop_native')
    _abs(c, '890d', stats + HUMANS); _abs(c, '893d', stats + MISSING)
    for k in range(SLOTS):
        c.emit('8b4424%02x' % (4 * k)); _abs(c, 'a3', stats + OWN + 4 * k)
    c.emit('83c410')
    c.emit('85ff'); c.branch('0f84', 'all_in')
    _abs(c, 'c705', stats + PENDING); c.data += struct.pack('<I', 1)            # hold, keep one pending
    for src, dst in ((CUR_MGR, PMGR), (CUR_KEY, PKEY), (CUR_CHAL, PCHAL), (CUR_CTX, PCTX)):
        _abs(c, 'a1', stats + src); _abs(c, 'a3', stats + dst)
    _abs(c, 'ff05', stats + HELD)
    c.emit('619dc20400')                                      # swallowed, as the .racemile 'skip'
    c.label('all_in')
    _abs(c, '833d', stats + PENDING); c.emit('00'); c.branch('0f84', 'no_merge')
    _abs(c, 'c705', stats + PENDING); c.data += bytes(4); _abs(c, 'ff05', stats + MERGED)
    c.label('no_merge'); _abs(c, 'ff05', stats + ALL_IN); c.branch('e9', 'chain')
    c.label('too_many'); c.emit('83c410'); c.branch('e9', 'roster_native')
    c.label('pop_native'); c.emit('83c410')
    c.label('roster_native'); _abs(c, 'ff05', stats + NATIVE_ROSTER); c.branch('e9', 'chain')
    c.label('unknown'); _abs(c, 'ff05', stats + UNKNOWN); c.branch('e9', 'chain')
    c.label('late'); _abs(c, 'ff05', stats + LATE); c.branch('e9', 'chain')
    c.label('other'); _abs(c, 'ff05', stats + OTHER); c.branch('e9', 'chain')
    c.label('c_off'); _abs(c, 'ff05', stats + C_OFF)
    c.label('chain'); c.emit('619d'); c.branch('e9', chain_next)
    return c.finish()


def release_code(base, stats, sw, rows=csg.CHALLENGES):
    """H2 at 13E1110 entry: ecx = ServerChallenge entity, [esp+4] = new state.
    Review fixes 26.11. night: a visit starts only in one of the four car-select rows ([ctx+10], same row test as H1);
    another entity entering IntroNIS while the visit is open in the same story context is ignored (FOREIGN), not taken
    as a new visit (A1.1). The story context of the visit and of the hold is kept; a pending message of another
    context is dropped without touching its manager pointer (STALE, A1.2)."""
    c = Code(base)
    c.emit('9c60')
    _switch(c, sw, stats, 'out')
    _abs(c, 'ff05', stats + R_CALLS)
    c.emit('8139'); c.data += struct.pack('<I', ENTITY_VT); c.branch('0f85', 'out')
    story_guard(c, 'out')
    c.emit('89c3')                                            # ebx = story context
    c.emit('8b501085d2'); c.branch('0f84', 'out')             # edx = current challenge
    c.emit('8b442428')                                        # eax = new state
    c.emit('83f8%02x' % INTRO); c.branch('0f85', 'not_enter')
    for i, (_label, guid) in enumerate(rows):
        nxt = 'row%d' % (i + 1)
        _guid(c, 2, guid, nxt); c.branch('e9', 'row_ok'); c.label(nxt)
    c.branch('e9', 'not_row')                                 # other challenge: no car-select visit
    c.label('row_ok')
    _abs(c, '3b0d', stats + PHASE_ENT); c.branch('0f84', 'visit')             # same entity again: new visit (retry)
    _abs(c, '833d', stats + PHASE_STATE); c.emit('%02x' % INTRO); c.branch('0f85', 'visit')   # no visit open
    _abs(c, '3b1d', stats + PHASE_CTX); c.branch('0f84', 'foreign')           # another entity, visit open: ignore
    c.label('visit')                                          # (an open visit of an older context is stale)
    _abs(c, '833d', stats + PENDING); c.emit('00'); c.branch('0f84', 'new_visit')
    _abs(c, 'c705', stats + PENDING); c.data += bytes(4)
    _abs(c, '3b1d', stats + PCTX); c.branch('0f85', 'visit_stale')
    _abs(c, 'ff05', stats + DROP_VISIT); c.branch('e9', 'new_visit')
    c.label('visit_stale'); _abs(c, 'ff05', stats + STALE)
    c.label('new_visit')
    _abs(c, '890d', stats + PHASE_ENT); _abs(c, '8915', stats + PHASE_CHAL)    # new IntroNIS visit
    _abs(c, 'a3', stats + PHASE_STATE); _abs(c, '891d', stats + PHASE_CTX)
    for k in range(SLOTS):
        _abs(c, 'c705', stats + OWN + 4 * k); c.data += bytes(4)
    _abs(c, 'ff05', stats + VISITS)
    c.branch('e9', 'out')
    c.label('foreign'); _abs(c, 'ff05', stats + FOREIGN); c.branch('e9', 'out')
    c.label('not_row'); _abs(c, 'ff05', stats + NOT_ROW); c.branch('e9', 'out')
    c.label('not_enter')
    _abs(c, '3b0d', stats + PHASE_ENT); c.branch('0f85', 'out')               # only the entity of the visit
    _abs(c, 'a3', stats + PHASE_STATE)
    _abs(c, '833d', stats + PENDING); c.emit('00'); c.branch('0f84', 'out')
    _abs(c, 'c705', stats + PENDING); c.data += bytes(4)                       # once, before any call
    c.emit('83f8%02x' % ACTIVE); c.branch('0f85', 'drop_abort')
    _abs(c, '3b1d', stats + PCTX); c.branch('0f85', 'stale')                  # other context: PMGR not touched
    _abs(c, '3b15', stats + PCHAL); c.branch('0f85', 'drop_chal')
    _abs(c, '8b2d', stats + PMGR); c.emit('85ed'); c.branch('0f84', 'lost')
    c.emit('83ec04'); _abs(c, '68', stats + PKEY)            # find(&slot, &PKEY) on manager+8
    c.emit('8d44240450' '8d4d08'); c.branch('e8', MAP_FIND)
    c.emit('8b00' '83c404' '8d550c' '39d0'); c.branch('0f84', 'lost')
    c.emit('8b481085c9'); c.branch('0f84', 'lost')            # ecx = EventSync entity
    c.emit('8139'); c.data += struct.pack('<I', SYNC_VT); c.branch('0f85', 'lost')
    c.emit('8b411085c0'); c.branch('0f84', 'lost')
    _guid(c, 0, GARAGE_SYNC, 'lost')
    c.emit('68'); c.data += struct.pack('<I', OUT); c.branch('e8', FIRE)       # entity->fire(Out), as 12A3AF2
    _abs(c, 'ff05', stats + FIRED); c.branch('e9', 'out')
    c.label('lost'); _abs(c, 'ff05', stats + LOST); c.branch('e9', 'out')
    c.label('stale'); _abs(c, 'ff05', stats + STALE); c.branch('e9', 'out')
    c.label('drop_abort'); _abs(c, 'ff05', stats + DROP_ABORT); c.branch('e9', 'out')
    c.label('drop_chal'); _abs(c, 'ff05', stats + DROP_CHAL)
    c.label('out'); c.emit('619d')
    c.data += SET_STATE_BYTES; c.branch('e9', SET_STATE_RESUME)
    return c.finish()


def make_code(base, stats, sw, chain_next, fire_on_release=True):
    hold = hold_code(base, stats, sw, chain_next)
    if len(hold) > RELEASE_OFFSET: raise ValueError('hold stub overlaps the release stub')
    if not fire_on_release: return hold
    return hold + b'\xcc' * (RELEASE_OFFSET - len(hold)) + release_code(base + RELEASE_OFFSET, stats, sw)


def _sections(pe):
    return {s['name']: pe.base + s['rva'] for s in pe.sections}


def _jmp_target(pe, site):
    b = pe.read(site, 5)
    if b[0] != 0xE9: raise ValueError('%X is not jmp rel32' % site)
    return site + 5 + struct.unpack('<i', b[1:])[0]


def decode_wrapper(pe, at):
    """experiment_switches.wrapper: call init; pushfd; test byte [flags],bit; jne off; ...; jmp on; ...; jmp off."""
    import review26b_images as rv
    return rv.wrapper_at(pe, at)


def switch_info(raw):
    """C wrapper and V wrapper of the built experiment server; raises if the layout is not the expected one."""
    import fix_switches as fs
    pe = PE32(raw); va = _sections(pe)
    for name in ('.csg', '.csgd', '.expsv', '.expsvd', '.racemil'):
        if name not in va: raise ValueError('section %s missing (experiment server with C and V required)' % name)
    c_wrapper = _jmp_target(pe, csg.SITE)
    if c_wrapper != va['.expsv'] + 0x40 * C_ENTRY or pe.read(csg.SITE + 5, 2) != b'\x90\x90':
        raise ValueError('13E7116 does not jump into the C wrapper')
    cw = decode_wrapper(pe, c_wrapper)
    if cw['on'] != va['.csg'] or cw['flags'] != va['.expsvd'] + fs.FLAGS or cw['bit'] != fs.EXPERIMENT_SERVER_BITS[C_LETTER]:
        raise ValueError('C wrapper layout changed')
    v_wrapper = _jmp_target(pe, HANDLER)
    vw = decode_wrapper(pe, v_wrapper)
    if vw['on'] != va['.racemil'] or vw['off'] != va['.expsv'] + 0x1000 or vw['bit'] != fs.EXPERIMENT_SERVER_BITS['V']:
        raise ValueError('12A3AC0 does not jump into the V wrapper (.racemile / shipped copy)')
    return dict(mode=va['.csgd'] + csg.MODE, init=cw['init'], flags=cw['flags'], bit=cw['bit'],
                c_wrapper=c_wrapper, v_wrapper=v_wrapper, racemile=va['.racemil'], shipped_copy=vw['off'])


def check(raw):
    """'native' (12A3AC0 -> V wrapper, 13E1110 native) | 'patched' (12A3AC0 -> .csgc) | raises."""
    pe = PE32(raw); va = _sections(pe)
    head = pe.read(SET_STATE, 8)
    if pe.read(SET_STATE_RESUME, 3) != SET_STATE_NEXT: raise ValueError('13E1118 is not SetState')
    if CODE_SECTION.decode() in va:
        if _jmp_target(pe, HANDLER) != va[CODE_SECTION.decode()]: raise ValueError('.csgc present but 12A3AC0 elsewhere')
        return 'patched'
    if head != SET_STATE_BYTES: raise ValueError('13E1110 already patched: ' + head.hex())
    switch_info(raw)
    return 'native'


def patch_server(raw, fire_on_release=True):
    """Built experiment server (C and V wrappers, e.g. 7ff97db8) -> (image, info). fire_on_release=False: only H1
    (swallowed messages are dropped; the last human's own message fires Out; no deadline/departure fire)."""
    from patch_cutscene_ai import append_sections
    raw = bytes(raw)
    if check(raw) != 'native': raise ValueError('garage hold already installed')
    sw = switch_info(raw)

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000, sw, sw['v_wrapper'], fire_on_release)
    out, code_va, data_va = append_sections(raw, factory, bytes(STATS_SIZE), CODE_SECTION, DATA_SECTION)
    out = bytearray(out); pe = PE32(bytes(out))
    at = pe.offset(HANDLER, 5); out[at:at + 5] = b'\xe9' + struct.pack('<i', code_va - HANDLER - 5)
    if fire_on_release:
        rel = code_va + RELEASE_OFFSET
        at = pe.offset(SET_STATE, 8); out[at:at + 8] = b'\xe9' + struct.pack('<i', rel - SET_STATE - 5) + b'\x90' * 3
    import hashlib
    out = bytes(out)
    return out, dict(hold=hex(code_va), release=hex(code_va + RELEASE_OFFSET) if fire_on_release else None,
                     stats=hex(data_va), chain_next=hex(sw['v_wrapper']), c_wrapper=hex(sw['c_wrapper']),
                     c_bit=hex(sw['bit']), switch_init=hex(sw['init']), switch_flags=hex(sw['flags']),
                     csgd_mode=hex(sw['mode']), guid=str(GARAGE_SYNC), rows=[r for r, _ in csg.CHALLENGES],
                     fire_on_release=fire_on_release, sha256=hashlib.sha256(out).hexdigest(),
                     installed=False, gameplay_verified=False)
