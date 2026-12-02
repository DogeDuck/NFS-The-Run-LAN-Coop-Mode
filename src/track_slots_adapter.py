"""CLIENT: F1 track side for every solo-slot challenge (Claude 25.11.2026, offline). Generalises start_grid_track_adapter
(T, 1.51 jump only) to start_grid_slots.SLOTS. See ATLAS-FIXES-TORE-2026-11-25.md section 2.

Atlas finding 5: scene tracks (Sequence TransformPartPropertyTracks, property 0xEEF4677F) still drive the solo-slot
spawner in 2.5 (#7), 3.3 (#9), 6.1 (#11), 6.21 (#4) besides 1.51 (#7). In co-op nobody sits there, so the scene
moves an empty/AI slot and the human car stands. Track data (campaign-atlas.json slots.bindings, kind property):
  1.51  #7   sm_1_51_sec_05 jump d2ceb322/c069b44c (mid-race, the T case) + racestart ea26f0f8/b37e0fda (G2's case)
  2.5   #7   only sm_2_5a_intro ca5030f0/f79a1e2c        (race-start intro, racer tracks also on #1..#12)
  3.3   #9   only sm_3_3_sec4 logic 9df78946             (mid-race scene, started by trigger 1c4194d9)
  6.1   #11  only sm_6_1a_intro e37f5183/fb54065f        (race-start intro, racer tracks on #1..#12)
  6.21  #4   only sm_6_21a_intro da89e815                (race-start intro, racer tracks on #1..#4)
Native route as in T: EF21D7 `call EF1B10` (shipped: `call 2B80000` .spnfix, maybe T/G2 stubs) -> stub; on a
redirect `jmp EF1B10` with ecx = X = [E+A0] (own car's own spawner, VT 25906A0, holds E), i.e. the route of
ClientPlayerInfoEntity 808E40. Everything else -> jmp <previous target> (chain: .spnfix, T, racestart G2, EF1B10).

Rows (TRACKS, 64 bytes, read-only after the code): challenge GUID, solo spawner GUID, kind, zone center, R^2, latch R^2.
  SCENE (1.51 jump): any client (MODE bit SCENE). First frame for this E/challenge: own car within R of the center;
         then latched for E + challenge pointer while within the latch radius (the jump flies out of R). Same rule
         and the same numbers as T.
  INTRO (2.5/6.1/6.21, MODE bit INTRO, OFF by default): every solo-slot track of these challenges sits in the
         race-start intro, so no zone: HOST role only (THERUN_COOP_ROLE, shared F1 gate), the guest stays held by
         .spnfix as today (two cars on one PlayerCar path would overlap). While latched, frames on X itself (the
         host slot's racer track, .spnfix would release the animation every frame) are swallowed (`ret 4`). The
         latch ends with the native release of X (EF0EE0 clears [X+760] bit 4): the next solo frame that finds the
         bit clear marks E/challenge RELEASED (no re-grab), as racestart151 review fix 6.
         Review 25.11. finding 8 (fixed): released / latched is per intro RUN, not per (E, challenge data). A retry
         keeps E and [[28824E8]+10] but replays the race-start intro (sm_2_5a_intro / sm_6_1a_intro / sm_6_21a_intro
         are the only solo-slot tracks of these races, so solo-slot frames come only from an intro). A solo-slot
         intro frame that follows the previous one after >= REARM_MS (8 s, RW) starts a new run: RELEASED and the
         latch are cleared (REARMS+1 when something was set) and the host car is grabbed again. Frames of one intro
         run come every frame, so a release inside a run is never undone; a retry within 8 s of the last intro frame
         stays native (the old behaviour).
  3.3 (#9) has no row: its start trigger 1c4194d9 is authored at (-2968.8, 0, 0) (moved at runtime), so there is no
         trustworthy zone; native until a live probe shows the scene position (see report).
Guards: MODE & row bit, connected LAN client ([2888F7C] +8 == 0, +A4 == 3), challenge data C = [[28824E8]+10],
own car E (VT 254D220) and V (VT 2400150). Not installed, not in the package, not live-tested.
Live: track_slots_live.py.
"""
import struct
import uuid
from checkpoint_humans_adapter import Code
import start_grid_alias_adapter as f1
import start_grid_slots
import start_grid_track_adapter as t

SITE, EF1B10, SPNFIX = t.SITE, t.EF1B10, t.SPNFIX
ONLINE, LOCAL, CHALLENGE = t.ONLINE, t.LOCAL, t.CHALLENGE
ENTITY_VT, VEHICLE_VT, SPAWNER_VT = t.ENTITY_VT, t.VEHICLE_VT, t.SPAWNER_VT
POSITION, OWN_SPAWNER = t.POSITION, t.OWN_SPAWNER
REGISTERED = 0x760                             # [X+760] bit 4: registered in the animation manager (EF0D80/EF0EE0)
SCENE, INTRO = 1, 2                            # row kind = MODE bit
DEFAULT_MODE = SCENE
# stats (RW); ROLE/ROLE_READS/NAME at the F1 offsets (shared role gate)
MODE, CALLS, MATCHED, REDIRECT, FAR, NO_OWN, LATCH_E = 0, 4, 8, 0xC, 0x10, 0x14, 0x18
ROLE, ROLE_READS = f1.ROLE, f1.ROLE_READS     # 0x1C, 0x20
LATCH_CHAL, UNLATCH, SWALLOWED = 0x24, 0x28, 0x2C
NAME = f1.NAME                                # 0x30 .. 0x41
LATCH_X, LATCH_ROW, RELEASED_E, RELEASED_CHAL, RELEASES, NOT_HOST = 0x44, 0x48, 0x4C, 0x50, 0x54, 0x58
LAST_INTRO, REARM, REARMS = 0x5C, 0x60, 0x64  # review 25.11.: tick of the last solo intro frame, gap (ms), re-arms
STATS_SIZE = 0x70
TICK_IAT = 0x2A8B8E4                          # KERNEL32!GetTickCount
REARM_MS = 8000
# row layout
R_CHAL, R_SPAWNER, R_KIND, R_CENTER, R_R2, R_LATCH_R2, ROW = 0, 0x10, 0x20, 0x24, 0x30, 0x34, 0x40

CHALLENGES = {race: chal for race, chal, _pos, _sp in start_grid_slots.SLOTS}
SPAWNERS = {race: sp for race, _chal, _pos, sp in start_grid_slots.SLOTS}
# (race, kind, center, radius, latch radius): 1.51 = T's numbers; intros without a zone
TRACKS = (
    ('1.51', SCENE, t.FINISH_151, t.RADIUS, t.LATCH_RADIUS),
    ('2.5', INTRO, (0.0, 0.0, 0.0), 0.0, 0.0),
    ('6.1', INTRO, (0.0, 0.0, 0.0), 0.0, 0.0),
    ('6.21', INTRO, (0.0, 0.0, 0.0), 0.0, 0.0),
)
NO_ROW = {'3.3': 'start trigger 1c4194d9 authored at (-2968.8, 0, 0): no trustworthy zone, native until a live probe'}


def rows_bytes(tracks=TRACKS):
    out = bytearray()
    for race, kind, center, radius, latch in tracks:
        out += CHALLENGES[race].bytes_le + SPAWNERS[race].bytes_le + struct.pack('<I', kind)
        out += struct.pack('<3fff', *center, radius * radius, latch * latch) + bytes(ROW - 0x38)
    return bytes(out)


def make_code(base, stats, original=SPNFIX, tracks=TRACKS):
    c = Code(base)

    def absolute(op, value):
        c.emit(op); c.data += struct.pack('<I', value)

    def match_guid(src_reg_modrm, row_off, fail):
        # [reg-10h+4i] vs [edx+row_off+4i] via eax
        for i in range(4):
            c.emit('8b' + src_reg_modrm + '%02x' % (0xF0 + 4 * i))   # mov eax,[reg-10h+4i]
            c.emit('3b42%02x' % (row_off + 4 * i)); c.branch('0f85', fail)   # cmp eax,[edx+off]

    def distance(r2_off, fail):
        # eax = V, edx = row; |pos - center|^2 vs [edx+r2_off]; far or NaN -> fail; xmm0/xmm1 preserved
        c.emit('83ec20f30f7f0424f30f7f4c2410')
        for axis in range(3):
            c.emit('f30f1088'); c.data += struct.pack('<I', POSITION + 4 * axis)
            c.emit('f30f5c4a%02x' % (R_CENTER + 4 * axis))          # subss xmm1,[edx+center]
            c.emit('f30f59c9'); c.emit('f30f10c1' if axis == 0 else 'f30f58c1')
        c.emit('0f2f42%02x' % r2_off)                                # comiss xmm0,[edx+r2]
        c.emit('f30f6f0424f30f6f4c24108d642420')
        c.branch('0f87', fail); c.branch('0f8a', fail)

    c.emit('9c60')                                   # pushfd; pushad ([esp+18] = ECX)
    absolute('ff05', stats + CALLS)
    c.emit('89ce')                                   # esi = spawner
    absolute('bb', stats)                            # ebx = stats
    c.emit('833b00'); c.branch('0f84', 'native')     # MODE 0
    absolute('a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('80780800'); c.branch('0f85', 'native')
    c.emit('83b8a400000003'); c.branch('0f85', 'native')
    absolute('a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('8b6810'); c.emit('85ed'); c.branch('0f84', 'native')            # ebp = C
    absolute('a1', LOCAL); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('8b80bc00000085c0'); c.branch('0f84', 'native')
    c.emit('8bb81803000085ff'); c.branch('0f84', 'native')                  # edi = E
    c.emit('813f'); c.data += struct.pack('<I', ENTITY_VT); c.branch('0f85', 'native')
    # INTRO latch: frames on the latched own spawner X are swallowed while X is registered
    c.emit('397b%02x' % LATCH_E); c.branch('0f85', 'rows')                              # cmp [ebx+LATCH_E],edi
    c.emit('396b%02x' % LATCH_CHAL); c.branch('0f85', 'rows')
    c.emit('3973%02x' % LATCH_X); c.branch('0f85', 'rows')                             # this spawner == X
    c.emit('8b53%02x' % LATCH_ROW); c.emit('837a%02x%02x' % (R_KIND, INTRO)); c.branch('0f85', 'rows')
    c.emit('f686%s04' % struct.pack('<I', REGISTERED).hex()); c.branch('0f84', 'rows')   # released: chain
    c.emit('ff43%02x' % SWALLOWED)
    c.emit('619dc20400')                             # popad; popfd; ret 4
    # row scan: spawner data GUID and challenge GUID
    c.label('rows')
    c.emit('8b4e1485c9'); c.branch('0f84', 'native')                        # ecx = spawner data
    c.branch('ba', 'table')                                                 # edx = rows (absolute, fixed below)
    absolute('b8', len(tracks)); c.emit('50')                               # push count
    c.label('scan')
    for i in range(4):
        c.emit('8b41%02x' % (0xF0 + 4 * i)); c.emit('3b42%02x' % (R_SPAWNER + 4 * i)); c.branch('0f85', 'next')
    for i in range(4):
        c.emit('8b45%02x' % (0xF0 + 4 * i)); c.emit('3b42%02x' % (R_CHAL + 4 * i)); c.branch('0f85', 'next')
    c.emit('58'); c.branch('e9', 'found')                                   # pop count
    c.label('next')
    c.emit('83c2%02x' % ROW); c.emit('ff0c24'); c.branch('0f85', 'scan')    # dec dword [esp]
    c.emit('58'); c.branch('e9', 'native')
    c.label('found')
    c.emit('ff43%02x' % MATCHED)
    c.emit('8b4a%02x' % R_KIND); c.emit('850b'); c.branch('0f84', 'native')    # MODE & kind (test [ebx],ecx)
    c.emit('837a%02x%02x' % (R_KIND, INTRO)); c.branch('0f84', 'intro')
    # ---- SCENE (T rule)
    c.emit('397b%02x' % LATCH_E); c.branch('0f85', 'fresh')
    c.emit('396b%02x' % LATCH_CHAL); c.branch('0f85', 'unlatch')
    c.emit('8b87e400000085c0'); c.branch('0f84', 'unlatch')
    c.emit('8138'); c.data += struct.pack('<I', VEHICLE_VT); c.branch('0f85', 'unlatch')
    distance(R_LATCH_R2, 'unlatch')
    c.branch('e9', 'own_spawner')
    c.label('unlatch')
    c.emit('c743%02x00000000' % LATCH_E); c.emit('ff43%02x' % UNLATCH)
    c.label('fresh')
    c.emit('8b87e400000085c0'); c.branch('0f84', 'no_own')
    c.emit('8138'); c.data += struct.pack('<I', VEHICLE_VT); c.branch('0f85', 'no_own')
    distance(R_R2, 'far')
    c.branch('e9', 'own_spawner')
    # ---- INTRO (host only, until the native release)
    c.label('intro')
    c.emit('52'); c.emit('ff15'); c.data += struct.pack('<I', TICK_IAT); c.emit('5a')   # eax = now (row kept)
    c.emit('89c1'); c.emit('2b4b%02x' % LAST_INTRO); c.emit('8943%02x' % LAST_INTRO)     # ecx = gap; LAST = now
    c.emit('3b4b%02x' % REARM); c.branch('0f82', 'same_run')
    c.emit('8b43%02x' % RELEASED_E); c.emit('0b43%02x' % LATCH_E); c.branch('0f84', 'same_run')   # nothing to re-arm
    c.emit('c743%02x00000000' % RELEASED_E); c.emit('c743%02x00000000' % LATCH_E)        # new intro run (retry)
    c.emit('ff43%02x' % REARMS)
    c.label('same_run')
    c.emit('397b%02x' % RELEASED_E); c.branch('0f85', 'not_released')
    c.emit('396b%02x' % RELEASED_CHAL); c.branch('0f84', 'native')          # released before: never re-grab
    c.label('not_released')
    c.emit('52')                                                            # push row (role gate clobbers)
    f1.emit_host_role_gate(c, 'not_host_pop', ROLE, ROLE_READS, NAME)
    c.emit('5a')                                                            # pop row
    absolute('8b2d', CHALLENGE); c.emit('8b6d10')                           # ebp = C again (checked above)
    c.emit('397b%02x' % LATCH_E); c.branch('0f85', 'own_spawner')           # fresh latch
    c.emit('396b%02x' % LATCH_CHAL); c.branch('0f85', 'own_spawner')
    c.emit('8b43%02x' % LATCH_X); c.emit('f680%s04' % struct.pack('<I', REGISTERED).hex())
    c.branch('0f85', 'own_spawner')                                         # still registered: keep animating
    c.emit('897b%02x' % RELEASED_E); c.emit('896b%02x' % RELEASED_CHAL); c.emit('ff43%02x' % RELEASES)
    c.emit('c743%02x00000000' % LATCH_E); c.branch('e9', 'native')
    c.label('not_host_pop')
    c.emit('5a'); c.emit('ff43%02x' % NOT_HOST); c.branch('e9', 'native')
    # ---- own spawner X = [E+A0]
    c.label('own_spawner')
    c.emit('8b87a000000085c0'); c.branch('0f84', 'no_own')
    c.emit('8138'); c.data += struct.pack('<I', SPAWNER_VT); c.branch('0f85', 'no_own')
    c.emit('39f0'); c.branch('0f84', 'no_own')
    c.emit('8b485c8b7060')                                                  # ecx = begin, esi = end
    c.label('vscan')
    c.emit('39f1'); c.branch('0f84', 'no_own')
    c.emit('3939'); c.branch('0f84', 'found_e')
    c.emit('83c104'); c.branch('e9', 'vscan')
    c.label('found_e')
    c.emit('897b%02x' % LATCH_E); c.emit('896b%02x' % LATCH_CHAL)
    c.emit('8943%02x' % LATCH_X); c.emit('8953%02x' % LATCH_ROW)
    c.emit('ff43%02x' % REDIRECT)
    c.emit('89442418')                                                      # ECX slot = X
    c.emit('619d'); c.branch('e9', EF1B10)
    c.label('far')
    c.emit('ff43%02x' % FAR); c.branch('e9', 'native')
    c.label('no_own')
    c.emit('ff43%02x' % NO_OWN)
    c.label('native')
    c.emit('619d'); c.branch('e9', original)
    while len(c.data) % 16: c.emit('cc')
    c.label('table')
    table_va = c.labels['table']
    code = bytearray(c.finish())
    for offset, target in c.fixups:
        if target == 'table':
            struct.pack_into('<I', code, offset, table_va)
    return bytes(code) + rows_bytes(tracks)


def stats_init(mode=DEFAULT_MODE, role=f1.ROLE_UNREAD):
    d = bytearray(STATS_SIZE)
    struct.pack_into('<I', d, MODE, mode); struct.pack_into('<I', d, ROLE, role); struct.pack_into('<I', d, REARM, REARM_MS)
    d[NAME:NAME + len(f1.ENV_NAME)] = f1.ENV_NAME
    return bytes(d)


def original_target(pe):
    """Target of the CALL at EF21D7: .spnfix, EF1B10 or another adapter's stub in an appended section (T, G2)."""
    b = pe.read(SITE, 5)
    if b[0] != 0xE8: raise ValueError('EF21D7 is not a CALL')
    target = SITE + 5 + struct.unpack('<i', b[1:])[0]
    if target in (SPNFIX, EF1B10):
        return target
    for s in pe.sections:
        if pe.base + s['rva'] <= target < pe.base + s['rva'] + max(s['size'], s['virtual_size']):
            if s['name'] not in ('.text', '.rdata', '.data') and s['flags'] & 0x20000000:
                return target
    raise ValueError('EF21D7 calls %x: neither .spnfix, EF1B10 nor an appended stub' % target)


def patch_client(raw, mode=DEFAULT_MODE):
    """Appends .trkslt/.trksls and turns the CALL at EF21D7 into a CALL to the stub (chained)."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    original = original_target(pe)
    if pe.read(SITE - 2, 2) != bytes.fromhex('8bcb'): raise ValueError('EF21D5 is not mov ecx,ebx')
    if pe.read(EF1B10, 6) != bytes.fromhex('83ec14535557'): raise ValueError('EF1B10 changed')
    if pe.read(t.PLAYERINFO_PROPERTY + 7, 6) != bytes.fromhex('81387f67f4ee'): raise ValueError('808E40 changed')

    def factory(code_va, data_va):
        return make_code(code_va, data_va or code_va + 0x10000, original)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode), b'.trkslt', b'.trksls')
    off = PE32(bytes(out)).offset(SITE, 5); out[off:off + 5] = t.site_call(SITE, code_va)
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), site=hex(SITE), original=hex(original), mode=mode,
                            rows=[(r[0], r[1]) for r in TRACKS], gameplay_verified=False)
