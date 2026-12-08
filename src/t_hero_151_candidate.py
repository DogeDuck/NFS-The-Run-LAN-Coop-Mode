"""T variant for the 1.51 END scene: origin frame dropped, latch without the distance release (Claude 08.12.2026, offline).
CANDIDATE: not wired, not installed, not in the package, not live-tested. Report: ENDSPRUNG-151-2026-12-08.md (section 7).

Drop-in replacement for start_grid_track_adapter (same make_code / stats_init / patch_client / original_target /
site_call, same site CALL EF21D7, same section names .gridtrk/.gridtrs, the first 11 stats dwords unchanged, so
experiment_switches and experiment_live_stats read it like the old T). The two exclude each other (same sections).

Why (ENDSPRUNG-151-2026-12-08.md section 2, [C][L]): the old T redirects the jump track 'PlayerCar_01' (#7) to the own
car for exactly ONE frame. That frame is the identity transform at the world origin, so the own car is put to
(0 | 0.1 | 0), 3.5 km away from the finish; the next frame the 1200 m latch radius releases (unlatch 1), the 250 m test
fails (far ~200) and the rest of the scene animates the AI Camaro on #7.

Changes against the old T (everything before the latch is the same code: gates MODE, LAN client, challenge 1.51,
spawner GUID #7, HOST role in MODE 1, own car E; and the same target check X = [E+A0], VT, X != #7, E in X's vector):
  1. Origin frame: on the REDIRECT path only, a transform ([esp+4] = LinearTransform*, translation at +30 as in
     racestart151_adapter G2) whose translation lies within ORIGIN_RADIUS (100 m) of the world origin is dropped:
     `ret 4`, EF1B10 is not called for any car, the latch is taken (counter ORIGIN_DROP). The jump track itself runs
     at (2236 | 332 | -2705) ... (3459 | 318 | -2305), km away from the origin. NaN or a null pointer: not dropped.
     Native paths (far, no_own, other gates) are NOT filtered: there the frame goes to the original target as before.
  2. Latch without the distance release: once latched for (E, challenge data pointer) the redirect holds wherever the
     own car is. The latch is released only by
       - another challenge data pointer (UNLATCH_CHAL), or
       - a gap of more than GAP_MS (500 ms, GetTickCount IAT 2A8B8E4 as G2 REGRAB_GAP_MS) since the previous #7 frame
         that reached the latch logic (UNLATCH_GAP). The racestart PlayerCar tracks after a wreckretry come seconds
         after the jump track, so they are evaluated fresh (250 m test at the garage / hilltop: far, native).
     UNLATCH (old offset) still counts every release. A different car entity E is evaluated fresh as before.
  3. First frame unchanged: the own car must be within RADIUS (250 m) of the finish 8a528f12 to be latched.
Second pass 08.12. (section 7 of the report, 'Nachtrag'; native facts [C]: EF1B10 -> EF0D80 sets [X+760] |= 4 for a
non-empty vector, only EF0EE0 at EF1072 clears it, EF0EE0 returns at once when bit 4 is clear, so a double release
event is harmless natively; the release never comes through EF21D7, so this stub cannot see or replace it):
  4. Release seen (STATE): after the first frame that went to EF1B10 for X (STATE 1) a latched frame that finds
     [X+760] bit 4 clear means X was released natively (EF0EE0) since our last frame. RELEASES += 1, STATE 2, and this
     frame and every later frame of the latch are swallowed (`ret 4`, SWALLOWED): a trailing or repeated track frame
     never takes the released car again (as racestart151_adapter finding 6; there chained, here swallowed because an
     AI car sits on #7). STATE 2 ends with the latch (gap / other challenge instance).
  5. Hitch: a gap of more than GAP_MS but at most HOLD_MS (3000 ms) keeps the latch when X is still animated by us
     (STATE 1 and bit 4 set) and the own car is within HOLD_RADIUS (2000 m) of the finish (GAP_HELD). The track ends
     ~1300 m from the finish; garage 4.5 km, hilltop 5.5 km and the origin 3.5 km fail this test and release as before.
  6. Upper bound: MAX_MS (30000 ms, the track d2ceb322 lasts 19.467 s; 0 = off) after the latch was taken the redirect
     stops (TIMEOUT, STATE 2, frames swallowed). This only stops the redirect. It does NOT release the car: the stub
     never calls EF0EE0 (orphan_spawn_release_adapter: the full EF0EE0 on a live player car crashed) and gets no call
     when the track simply ends. Whether X is released at the end of the scene stays open (report).
Not in this candidate (plan 'T-Held' target in section 4 of the report): redirect to spawner #2 (the host car) on
  every client. The target stays the own car, so a client that is not near the finish at the first frame (the guest
  in the live runs) keeps the native #7 Camaro. See section 7 of the report.
Registers, EFLAGS, xmm0/xmm1 and the stack are preserved on the jmp paths (callee sees the caller's frame); the drop
  path returns like EF1B10 (`ret 4`, eax/ecx/edx restored to the entry values, which is inside the thiscall contract).
"""
import struct
from checkpoint_humans_adapter import Code
import start_grid_alias_adapter as f1
import start_grid_track_adapter as old

SITE, EF1B10, SPNFIX = old.SITE, old.EF1B10, old.SPNFIX
ONLINE, LOCAL, CHALLENGE = old.ONLINE, old.LOCAL, old.CHALLENGE
ENTITY_VT, VEHICLE_VT, SPAWNER_VT = old.ENTITY_VT, old.VEHICLE_VT, old.SPAWNER_VT
POSITION, OWN_SPAWNER = old.POSITION, old.OWN_SPAWNER
PLAYERINFO_PROPERTY = old.PLAYERINFO_PROPERTY
FINISH_151, RADIUS = old.FINISH_151, old.RADIUS
LATCH_RADIUS = old.LATCH_RADIUS              # unused here (no distance release); kept for importers of the old T
TICK_IAT = 0x2A8B8E4                          # KERNEL32 GetTickCount (as racestart151_adapter.TICK_IAT)
TRANSLATION = 0x30                            # LinearTransform: right, up, forward, trans (4 x 0x10)
GAP_DEFAULT_MS = 500
ORIGIN_RADIUS = 100.0
ANIMATED_FLAG = 4                             # [spawner+760]: set by EF0D80, cleared only by EF0EE0 (EF1072)
SPAWNER_FLAGS = 0x760
HOLD_DEFAULT_MS = 3000
HOLD_RADIUS = 2000.0
MAX_DEFAULT_MS = 30000
# stats layout (RW): +00..+54 as start_grid_track_adapter (LATCH_R2 kept, unused), new fields behind it
MODE, CALLS, MATCHED, REDIRECT, FAR, NO_OWN, LATCH_E = 0, 4, 8, 0xC, 0x10, 0x14, 0x18
ROLE, ROLE_READS = old.ROLE, old.ROLE_READS
LATCH_CHAL, UNLATCH = old.LATCH_CHAL, old.UNLATCH
CENTER, RADIUS2, LATCH_R2 = old.CENTER, old.RADIUS2, old.LATCH_R2
ORIGIN_DROP, UNLATCH_GAP, UNLATCH_CHAL, LAST_TICK, GAP_MS, ORIGIN_R2 = 0x58, 0x5C, 0x60, 0x64, 0x68, 0x6C
STATE, LATCH_TICK, MAX_MS, HOLD_MS, HOLD_R2 = 0x70, 0x74, 0x78, 0x7C, 0x80
RELEASES, TIMEOUT, SWALLOWED, GAP_HELD = 0x84, 0x88, 0x8C, 0x90
STATE_NONE, STATE_ANIM, STATE_DONE = 0, 1, 2  # nothing sent to EF1B10 yet / X animated by us / released or timed out
NAME = old.NAME
STATS_SIZE = 0xA0
OFF, HOST_ONLY, ALL_CLIENTS = old.OFF, old.HOST_ONLY, old.ALL_CLIENTS
SECTIONS = (b'.gridtrk', b'.gridtrs')


def make_code(base, stats, original=SPNFIX):
    c = Code(base)

    def absolute(op, value):
        c.emit(op); c.data += struct.pack('<I', value)

    def match_guid(modrm, guid, fail):
        for i, word in enumerate(struct.unpack('<4I', guid.bytes_le)):
            c.emit('81' + modrm + bytes([0xF0 + 4 * i]).hex()); c.data += struct.pack('<I', word)
            c.branch('0f85', fail)

    def save_xmm():
        c.emit('83ec10f30f7f0424')                              # sub esp,10; movdqu [esp],xmm0
        c.emit('83ec10f30f7f0c24')                              # sub esp,10; movdqu [esp],xmm1

    def restore_xmm():
        c.emit('f30f6f0c248d642410f30f6f04248d642410')          # restore xmm1, xmm0 (lea keeps flags)

    def distance2():                                            # xmm0 = |[eax+POSITION] - finish|^2 (eax = V)
        for axis in range(3):
            c.emit('f30f1088'); c.data += struct.pack('<I', POSITION + 4 * axis)   # movss xmm1,[eax+pos]
            absolute('f30f5c0d', stats + CENTER + 4 * axis)                       # subss xmm1,[center]
            c.emit('f30f59c9')                                                     # mulss xmm1,xmm1
            c.emit('f30f10c1' if axis == 0 else 'f30f58c1')                        # movss/addss xmm0,xmm1

    # --- gates: identical to start_grid_track_adapter ---
    c.emit('9c60')                                   # pushfd; pushad ([esp+18] = ECX, [esp+28] = transform*)
    absolute('ff05', stats + CALLS)
    c.emit('89ce')                                   # esi = spawner
    c.emit('8b561485d2'); c.branch('0f84', 'native')            # edx = spawner data
    match_guid('7a', f1.PLAYER_SLOT_151, 'native')
    absolute('a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('8b401085c0'); c.branch('0f84', 'native')
    match_guid('78', f1.CHALLENGE_151, 'native')
    absolute('ff05', stats + MATCHED)
    absolute('bb', stats)
    c.emit('8b1385d2'); c.branch('0f84', 'native')              # edx = MODE
    absolute('a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'native')
    c.emit('80780800'); c.branch('0f85', 'native')
    c.emit('83b8a400000003'); c.branch('0f85', 'native')
    c.emit('83fa01'); c.branch('0f85', 'any_client')
    f1.emit_host_role_gate(c, 'native', ROLE, ROLE_READS, NAME)
    c.label('any_client')
    absolute('a1', LOCAL); c.emit('85c0'); c.branch('0f84', 'no_own')
    c.emit('8b80bc00000085c0'); c.branch('0f84', 'no_own')
    c.emit('8bb81803000085ff'); c.branch('0f84', 'no_own')      # edi = E
    c.emit('813f'); c.data += struct.pack('<I', ENTITY_VT); c.branch('0f85', 'no_own')

    # --- latch: time gap and challenge instance instead of the distance ---
    absolute('ff15', TICK_IAT)                                  # eax = GetTickCount() (clobbers ecx/edx)
    c.emit('89c5')                                              # ebp = now
    absolute('8b0d', stats + LAST_TICK)                         # ecx = previous #7 frame
    absolute('892d', stats + LAST_TICK)
    absolute('393d', stats + LATCH_E); c.branch('0f85', 'fresh')         # not latched for this car
    absolute('8b15', CHALLENGE); c.emit('8b5210')               # edx = challenge data (checked above)
    absolute('3915', stats + LATCH_CHAL); c.branch('0f85', 'unlatch_chal')
    c.emit('89e829c8')                                          # eax = now - previous (wraps correctly)
    absolute('3b05', stats + GAP_MS); c.branch('0f87', 'gap')
    c.label('latched')                                          # keep redirecting, wherever the car is
    absolute('833d', stats + MAX_MS); c.emit('00'); c.branch('0f84', 'own_spawner')      # 0: no upper bound
    c.emit('89e8'); absolute('2b05', stats + LATCH_TICK)        # eax = now - latch time
    absolute('3b05', stats + MAX_MS); c.branch('0f86', 'own_spawner')
    absolute('833d', stats + STATE); c.emit('%02x' % STATE_DONE); c.branch('0f84', 'own_spawner')
    absolute('c705', stats + STATE); c.data += struct.pack('<I', STATE_DONE)
    absolute('ff05', stats + TIMEOUT)
    c.branch('e9', 'own_spawner')
    c.label('gap')                                              # eax = gap: a hitch inside our animation holds
    absolute('833d', stats + STATE); c.emit('%02x' % STATE_ANIM); c.branch('0f85', 'unlatch_gap')
    absolute('3b05', stats + HOLD_MS); c.branch('0f87', 'unlatch_gap')
    c.emit('8b87a000000085c0'); c.branch('0f84', 'unlatch_gap')                 # eax = X = [E+A0]
    c.emit('8138'); c.data += struct.pack('<I', SPAWNER_VT); c.branch('0f85', 'unlatch_gap')
    c.emit('f680'); c.data += struct.pack('<IB', SPAWNER_FLAGS, ANIMATED_FLAG); c.branch('0f84', 'unlatch_gap')
    c.emit('8b87e400000085c0'); c.branch('0f84', 'unlatch_gap')                 # eax = V
    c.emit('8138'); c.data += struct.pack('<I', VEHICLE_VT); c.branch('0f85', 'unlatch_gap')
    save_xmm()
    distance2()
    absolute('0f2f05', stats + HOLD_R2)
    restore_xmm()
    c.branch('0f87', 'unlatch_gap'); c.branch('0f8a', 'unlatch_gap')            # far or NaN: release as before
    absolute('ff05', stats + GAP_HELD); c.branch('e9', 'latched')
    c.label('unlatch_chal')
    absolute('ff05', stats + UNLATCH_CHAL); c.branch('e9', 'unlatch')
    c.label('unlatch_gap')
    absolute('ff05', stats + UNLATCH_GAP)
    c.label('unlatch')
    absolute('c705', stats + LATCH_E); c.data += struct.pack('<I', 0)
    absolute('ff05', stats + UNLATCH)
    c.label('fresh')
    absolute('c705', stats + STATE); c.data += struct.pack('<I', STATE_NONE)
    absolute('892d', stats + LATCH_TICK)                        # the upper bound counts from here
    c.emit('8b87e400000085c0'); c.branch('0f84', 'no_own')      # eax = V
    c.emit('8138'); c.data += struct.pack('<I', VEHICLE_VT); c.branch('0f85', 'no_own')
    save_xmm()                                                  # d^2 = |V position - finish|^2 vs RADIUS2
    distance2()
    absolute('0f2f05', stats + RADIUS2)
    restore_xmm()
    c.branch('0f87', 'far')                                     # d^2 > R^2
    c.branch('0f8a', 'far')                                     # NaN (PF): fail closed

    # --- target: the car's own spawner, as start_grid_track_adapter ---
    c.label('own_spawner')
    c.emit('8b87a000000085c0'); c.branch('0f84', 'no_own')      # eax = X = [E+A0]
    c.emit('8138'); c.data += struct.pack('<I', SPAWNER_VT); c.branch('0f85', 'no_own')
    c.emit('39f0'); c.branch('0f84', 'no_own')                  # X == this spawner
    c.emit('8b505c8b4860')                                      # edx = begin, ecx = end
    c.label('vscan')
    c.emit('39ca'); c.branch('0f84', 'no_own')                  # E not in X's vector
    c.emit('393a'); c.branch('0f84', 'found')
    c.emit('83c204'); c.branch('e9', 'vscan')
    c.label('found')
    absolute('893d', stats + LATCH_E)
    absolute('8b0d', CHALLENGE); c.emit('8b4910'); absolute('890d', stats + LATCH_CHAL)   # ecx free, eax = X

    # --- release seen / upper bound: never take X again inside this latch ---
    absolute('8b0d', stats + STATE)
    c.emit('83f9%02x' % STATE_DONE); c.branch('0f84', 'swallow')
    c.emit('83f9%02x' % STATE_ANIM); c.branch('0f85', 'origin')               # nothing sent to EF1B10 yet
    c.emit('f680'); c.data += struct.pack('<IB', SPAWNER_FLAGS, ANIMATED_FLAG); c.branch('0f85', 'origin')
    absolute('c705', stats + STATE); c.data += struct.pack('<I', STATE_DONE)  # EF0EE0 ran on X since our last frame
    absolute('ff05', stats + RELEASES)
    c.label('swallow')
    absolute('ff05', stats + SWALLOWED)
    c.emit('619dc20400')                                        # popad; popfd; ret 4
    c.label('origin')

    # --- origin frame: translation within ORIGIN_RADIUS of (0,0,0) -> swallow the call ---
    c.emit('8b54242885d2'); c.branch('0f84', 'redirect')        # edx = transform*
    save_xmm()
    for axis in range(3):
        c.emit('f30f104a%02x' % (TRANSLATION + 4 * axis))       # movss xmm1,[edx+30+4*axis]
        c.emit('f30f59c9')
        c.emit('f30f10c1' if axis == 0 else 'f30f58c1')
    absolute('0f2f05', stats + ORIGIN_R2)
    restore_xmm()
    c.branch('0f8a', 'redirect')                                # NaN: not the origin frame
    c.branch('0f83', 'redirect')                                # |t|^2 >= R^2: a real track frame
    absolute('ff05', stats + ORIGIN_DROP)
    c.emit('619dc20400')                                        # popad; popfd; ret 4 (as EF1B10 returns)
    c.label('redirect')
    absolute('ff05', stats + REDIRECT)
    absolute('c705', stats + STATE); c.data += struct.pack('<I', STATE_ANIM)
    c.emit('89442418')                                        # ECX slot = X
    c.emit('619d'); c.branch('e9', EF1B10)
    c.label('far')
    absolute('ff05', stats + FAR); c.branch('e9', 'native')
    c.label('no_own')
    absolute('ff05', stats + NO_OWN)
    c.label('native')
    c.emit('619d'); c.branch('e9', original)
    return c.finish()


def stats_init(mode=ALL_CLIENTS, role=f1.ROLE_UNREAD, radius=RADIUS, gap_ms=GAP_DEFAULT_MS, origin_radius=ORIGIN_RADIUS,
               hold_ms=HOLD_DEFAULT_MS, hold_radius=HOLD_RADIUS, max_ms=MAX_DEFAULT_MS):
    d = bytearray(STATS_SIZE)
    d[:old.STATS_SIZE] = old.stats_init(mode, role, radius)
    struct.pack_into('<I', d, GAP_MS, gap_ms); struct.pack_into('<f', d, ORIGIN_R2, origin_radius * origin_radius)
    struct.pack_into('<II', d, MAX_MS, max_ms, hold_ms); struct.pack_into('<f', d, HOLD_R2, hold_radius * hold_radius)
    return bytes(d)


site_call = old.site_call
original_target = old.original_target


def patch_client(raw, mode=ALL_CLIENTS):
    """Like start_grid_track_adapter.patch_client: appends .gridtrk/.gridtrs, CALL EF21D7 -> stub. Returns bytes + info."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    original = original_target(pe)
    if pe.read(SITE - 2, 2) != bytes.fromhex('8bcb'): raise ValueError('EF21D5 is not mov ecx,ebx')
    if pe.read(SITE - 3, 1) != bytes.fromhex('50'): raise ValueError('EF21D4 is not push eax (transform*)')
    if pe.read(EF1B10, 6) != bytes.fromhex('83ec14535557'): raise ValueError('EF1B10 changed')
    if pe.read(0xEF1C09, 3) != bytes.fromhex('c20400'): raise ValueError('EF1B10 does not end with ret 4')
    if pe.read(PLAYERINFO_PROPERTY + 7, 6) != bytes.fromhex('81387f67f4ee'): raise ValueError('808E40 changed')
    if pe.read(0xEF0EB3, 7) != bytes.fromhex('808f6007000004'): raise ValueError('EF0D80 does not set [+760] bit 4')
    if pe.read(0xEF1072, 7) != bytes.fromhex('80a660070000f9'): raise ValueError('EF0EE0 does not clear [+760] bits 2/4')
    if pe.read(0xEF0EE6, 13) != bytes.fromhex('f686600700000489742404') + bytes.fromhex('0f84'):
        raise ValueError('EF0EE0 does not test [+760] bit 4 first')
    from scene_load_hold_adapter import iat_name
    if iat_name(bytes(raw), TICK_IAT) != 'GetTickCount': raise ValueError('IAT 2A8B8E4 is not GetTickCount')
    layout = {}

    def factory(code_va, data_va):
        layout.update(code=code_va, stats=data_va)
        return make_code(code_va, data_va or code_va + 0x10000, original)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(mode), *SECTIONS)
    off = PE32(bytes(out)).offset(SITE, 5); out[off:off + 5] = site_call(SITE, code_va)
    return bytes(out), dict(code=hex(code_va), stats=hex(data_va), site=hex(SITE), original=hex(original), mode=mode,
                            variant='t_hero_151_candidate', gameplay_verified=False)
