"""1.51 race start like single player for 2 humans (Claude 18.11.2026 night, offline). See RACESTART-1-51-2026-11-18.md.

Two separate moments, both measured in the solo reference outputs/solo-reference-20261117-212135 [L]:
  G1 garage exit (race active): the intro (ANT, link side) drives the hero out of the garage and releases it at
     ~27 m/s at (-2032, 301, -2582); control returns 0.2 s later. In co-op Codex' .spnfix then teleports every human
     ONCE (F1A850 at 2B8027A) to a fixed lane: garage orientation (crooked), velocity 0, no ghost. With F1 (host is
     the hero) this is a second teleport of a car that is already at the exit.
  G2 hilltop racestart (~95 s later, server trigger 8a3b63dd at (-3219, 466, -972), RunOnce): the PlayerCar tracks
     ea26f0f8/b37e0fda drive spawner #7 (empty in co-op), the racer tracks drive #1 (00d96881, dfb86201) and
     #2 (0ae5fb8f, 2c034ed0) - the human slots. .spnfix swallows #1/#2 (and before the trigger the looping hold
     sequence 7144f37e that parks the racers, ~60 calls/s from race active). Release at the end is native: each racer
     track's OnStopped -> SM_1_51 -> racedata 0x90a5ca40 (#1) / 0x90a5ca43 (#2) / 0x90a5ca42 (#3) -> spawner event
     0x32EDC051 -> EF1AC0 -> EF0EE0 (69D420(0): release with the animation's velocity). The #7 release
     (0xd898644c -> 0x0c8e5cd3 -> 0x90a5ca46) is a no-op on the empty #7 (EF0EE0 tests [+760]&4).

G1 stub (CALL F1A850 at 2B8027A inside .spnfix -> CALL <lanes>; F1A850 = thiscall E, matrix*, linvel*, angvel*,
  ghost, byte, ret 14h): LANE_MODE 0 -> F1A850 unchanged. Own car within KEEP_R of the solo control-return point ->
  no teleport (ret 14h; .spnfix still marks the entity as recovered): an F1 hero keeps its natural exit and speed.
  Otherwise rank = 0 for THERUN_COOP_ROLE HOST; a guest counts the humans in the player table [[2888F78]+C0]
  (count +8, at most 8 entries, VT 254F020, bot byte +260 == 0): idx = humans with a lower id, N = humans;
  rank = idx if idx > 0, else 1 (N <= 2) or N (N >= 3), at most 4. Guests never get rank 0 and never share a rank,
  whatever the host's id (25.11.: the old max(1, playerId & 3) put two guests on lane 1 when the host had id 2 or 3).
  2 humans: rank 1 as before. No player table: the old rule. matrix = solo exit path sample of that rank
  (5 samples 9 m apart, 21:26:46.9-48.1), linvel = solo exit velocity (27 m/s north), timed ghost 1.
G2 stub (CALL at EF21D7 -> CALL <track>, chains to whatever was there: .spnfix, F1 track stub or EF1B10), thiscall
  ecx = spawner, [esp+4] = LinearTransform*. Only TRACK_MODE != 0, connected LAN client, challenge 1.51, own car
  E/V, own spawner X = [E+A0] (VT 25906A0, holds E, data GUID #1/#2/#3 = slots with a native racestart release),
  own car within ZONE_R of the racestart centre. Then:
    #7 (PlayerCar) and TRACK_MODE bit 1 and role HOST -> latch E, ecx = X, jmp EF1B10 (own car = solo hero track);
    X itself (own slot racer track):
      latched E                                -> swallowed (ret 4, no .spnfix release, no AI kill);
      transform unchanged since the last call, or farther than TRACK_R from the own car (hold sequence 7144f37e)
                                               -> chained (.spnfix as today);
      role HOST and bit 1                      -> swallowed (the host waits for the PlayerCar track, native AI
                                                  slow-down like solo);
      bit 2                                    -> jmp EF1B10 natively (guest = that racer, released natively);
    everything else (other human's slot, #3, far away, other levels) -> chained, byte-identical.
Review fix 18.11. (REVIEW-NACHT-2026-11-18.md findings 6 and 7):
  6: the PlayerCar redirect only animates X inside a 'window'. EF1B10 -> EF0D80 sets [X+760] |= 4 (registered in the
     animation manager); the native release EF0EE0 clears it ([X+760] &= F9). A latched #7 frame that finds bit 4
     clear means X was released natively since our last frame: RELEASES += 1 (once per release), and the frame is
     NOT redirected (chained like any #7 frame in co-op: .spnfix/T -> EF1B10 on the empty #7, i.e. nothing).
     Only a new PlayerCar track after a pause of >= REGRAB_GAP_MS without #7 frames (GetTickCount, IAT 2A8B8E4)
     takes X again (b37e0fda after the PlayBook, the solo 'Zwischenfreigabe' at 5b240cbf), and at most
     MAX_WINDOWS (2 = ea26f0f8 + b37e0fda) windows per latch. Trailing frames right after a release refresh the
     pause timer, so a #7 track that keeps running after the final release (0x65945a79) never re-animates the car.
  7: the latch (LATCH_E) is bound to the challenge data pointer [[28824E8]+10] (LATCH_CHAL) and cleared when the own
     car is seen outside the zone (wreckretry/restart at the garage, driving away) or in another challenge instance
     (UNLATCH counter). A new car entity never matches the old latch.
Not installed, not in the package, not live-tested. Live: racestart151_live.py.
"""
import math
import struct
import uuid
from checkpoint_humans_adapter import Code
import start_grid_alias_adapter as f1

TRACK_SITE = 0xEF21D7
LANE_SITE = 0x2B8027A
EF1B10, F1A850, SPNFIX = 0xEF1B10, 0xF1A850, 0x2B80000
ONLINE, LOCAL, CHALLENGE = 0x2888F7C, 0x2888F78, 0x28824E8
ENTITY_VT, VEHICLE_VT, SPAWNER_VT = 0x254D220, 0x2400150, 0x25906A0
POSITION, OWN_SPAWNER, PLAYER_ID = 0x10A0, 0xA0, 0x334
SLOT7 = f1.PLAYER_SLOT_151
SLOT1, SLOT2 = f1.HUMAN_SLOTS
SLOT3 = uuid.UUID('24c4256b-3577-4591-8a71-b5f1df84ad4d')
RELEASE_SLOTS = (SLOT1, SLOT2, SLOT3)       # racedata 0x90a5ca40 / 43 / 42 -> 0x32EDC051 at the racer tracks' end
TRIGGER = (-3219.494, 466.3487, -972.4818)  # SimpleAreaTrigger 8a3b63dd (layer0_sm_1_51_cameras), RunOnce
ZONE_CENTER, ZONE_R = (-3050.0, 466.0, -980.0), 380.0
TRACK_R = 260.0
# solo exit path (outputs/solo-reference-20261117-212135, hero, 21:26:48.12 / 47.81 / 47.51 / 47.21): pos, heading
# 05.12.2026 night: the heading is the TRAVEL direction along the path (rank 0: the measured 48.02 -> 48.22 motion,
# rank k >= 1: towards the next lane ahead), not the solo car's yaw. The solo hero leaves the garage drifting: its yaw
# was up to 35 degrees off its motion (fwd 0.432/0.902 at 47.81 while it moved -0.17/0.98), so a car placed with that
# yaw stood crooked on the road ('schief'); each lane's velocity now points along its own heading (EXIT_SPEED).
EXIT_PATH = (((-2031.91, 301.40, -2581.67), (0.048, 0.999)),
             ((-2031.40, 301.39, -2591.00), (-0.055, 0.998)),
             ((-2029.34, 301.38, -2599.68), (-0.231, 0.973)),
             ((-2025.27, 301.38, -2607.92), (-0.443, 0.897)),
             ((-2019.73, 301.39, -2615.17), (-0.607, 0.794)))   # 46.91, 25.11.: 5th lane for 4 humans
EXIT_YAW_SOLO = ((0.291, 0.957), (0.432, 0.902), (0.225, 0.974), (-0.195, 0.981), (-0.490, 0.871))   # before 05.12.
PLAYER_VT, BOT_FLAG, MAX_PLAYERS = 0x254F020, 0x260, 8     # client player table [[2888F78]+C0], count +8
EXIT_VELOCITY = (1.3, 0.0, 27.1)            # 48.02 -> 48.22 position delta / 0.2 s (rank 0 before 05.12.)
EXIT_SPEED = 27.1                           # m/s along each lane's heading (solo speed at the control return)
KEEP_R = 35.0
TICK_IAT = 0x2A8B8E4                        # KERNEL32 GetTickCount (R2 dbf5aa0b, 0.7.14 56dfa7c9)
REGRAB_GAP_MS = 500                         # pause without #7 frames before a new PlayerCar track may take X again
MAX_WINDOWS = 2                             # ea26f0f8 and b37e0fda
ANIMATED_FLAG = 4                           # [spawner+760] bit set by EF0D80, cleared by the release EF0EE0
OFF = 0
HOST_TRACK, GUEST_TRACK = 1, 2
# stats (RW). ROLE/ROLE_READS/NAME at the F1 offsets (emit_host_role_gate, ebx = stats).
MODE, CALLS, REDIRECT, S7_GUEST, OWN_SWALLOW, OWN_NATIVE, HOST_WAIT = 0, 4, 8, 0xC, 0x10, 0x14, 0x18
ROLE, ROLE_READS, NAME = f1.ROLE, f1.ROLE_READS, f1.NAME          # 0x1C, 0x20, 0x30 (17 bytes)
LATCH_E, SCRATCH_X, STATIC, TRACK_FAR = 0x24, 0x28, 0x2C, 0x44
LAST_T, LAST_OWNER = 0x48, 0x54            # 3 floats, spawner
ZONE, ZONE_R2, TRACK_R2 = 0x58, 0x64, 0x68
OUTZONE, FIRST_T, FIRST_SET, NO_OWN = 0x6C, 0x70, 0x7C, 0x84   # FIRST_T: first accepted own-slot translation
# review fix 18.11.: latch binding and the PlayerCar window (absolute addressing only)
LATCH_CHAL, LAST_TICK, ANIM, RELEASES, TRAIL, REGRAB, UNLATCH = 0x88, 0x8C, 0x90, 0x94, 0x98, 0x9C, 0xA0
# every [ebx+disp8] access above stays below 0x80 (signed disp8); NO_OWN and later are only touched absolutely
LANE_MODE, TELEPORTS, KEPT, LAST_RANK, KEEP, KEEP_R2 = 0x100, 0x104, 0x108, 0x10C, 0x110, 0x11C
LANES, LINVEL, ANGVEL = 0x140, 0x280, 0x2D0          # 5 x 64-byte matrices, 5 x vec4 velocity, vec4 zero
STATS_SIZE = 0x300
LANE_CODE_OFFSET = 0x800


def _absolute(c, op, value):
    c.emit(op); c.data += struct.pack('<I', value)


def _match_guid(c, modrm, guid, fail):
    for i, word in enumerate(struct.unpack('<4I', guid.bytes_le)):
        c.emit('81' + modrm + bytes([0xF0 + 4 * i]).hex()); c.data += struct.pack('<I', word)
        c.branch('0f85', fail)


def _dist2(c, src_disp_reg, src_disp, center_abs):
    """xmm0 = |[reg+disp] - [center]|^2 (3 floats). Uses xmm0/xmm1 only; caller saves them."""
    for axis in range(3):
        c.emit('f30f10' + src_disp_reg); c.data += struct.pack('<I', src_disp + 4 * axis)    # movss xmm1,[reg+d]
        _absolute(c, 'f30f5c0d', center_abs + 4 * axis)                                    # subss xmm1,[c]
        c.emit('f30f59c9')                                                                 # mulss xmm1,xmm1
        c.emit('f30f10c1' if axis == 0 else 'f30f58c1')                                    # movss/addss xmm0,xmm1


def _host_gate(c, fail, tag):
    """Same bytes as start_grid_alias_adapter.emit_host_role_gate (ebx = stats, role read once from the launcher env
    THERUN_COOP_ROLE, exactly 'HOST' -> ROLE_HOST), but with unique labels so it can be emitted more than once.
    Clobbers eax/ecx/edx (getenv) and ebp (FXSAVE frame)."""
    have, done = '_have_role_' + tag, '_role_done_' + tag
    c.emit('837b%02x00' % ROLE); c.branch('0f85', have)
    c.emit('81ec300200008d6c241f83e5f00fae4500')
    c.emit('8d04246a1050')
    c.emit('8d43%02x50' % NAME)
    c.emit('ff15'); c.data += struct.pack('<I', f1.GETENV_IAT)
    c.emit('ff43%02x' % ROLE_READS)
    c.emit('c743%02x' % ROLE); c.data += struct.pack('<I', f1.ROLE_OTHER)
    c.emit('83f804'); c.branch('0f85', done)
    c.emit('8b042425dfdfdfdf3d484f5354'); c.branch('0f85', done)
    c.emit('c743%02x' % ROLE); c.data += struct.pack('<I', f1.ROLE_HOST)
    c.label(done)
    c.emit('0fae4d0081c430020000')
    c.label(have)
    c.emit('837b%02x%02x' % (ROLE, f1.ROLE_HOST)); c.branch('0f85', fail)


def _save_xmm(c):
    c.emit('83ec10f30f7f0424')                       # sub esp,10; movdqu [esp],xmm0
    c.emit('83ec10f30f7f0c24')                       # sub esp,10; movdqu [esp],xmm1


def _restore_xmm(c):
    c.emit('f30f6f0c248d642410f30f6f04248d642410')    # movdqu xmm1; lea esp; movdqu xmm0; lea esp (flags kept)


def make_track_code(base, stats, previous):
    c = Code(base)
    a = lambda op, v: _absolute(c, op, v)
    c.emit('9c60')                                   # pushfd; pushad: [esp+18] ECX, [esp+28] transform*
    a('ff05', stats + CALLS)
    a('bb', stats)
    c.emit('89ce')                                   # esi = spawner
    c.emit('833b00'); c.branch('0f84', 'chain')      # TRACK_MODE
    a('a1', ONLINE); c.emit('85c0'); c.branch('0f84', 'chain')
    c.emit('80780800'); c.branch('0f85', 'chain')
    c.emit('83b8a400000003'); c.branch('0f85', 'chain')
    a('a1', CHALLENGE); c.emit('85c0'); c.branch('0f84', 'chain')
    c.emit('8b401085c0'); c.branch('0f84', 'chain')
    _match_guid(c, '78', f1.CHALLENGE_151, 'chain')
    c.emit('8b561485d2'); c.branch('0f84', 'chain')               # edx = spawner data
    a('a1', LOCAL); c.emit('85c0'); c.branch('0f84', 'chain')
    c.emit('8b80bc00000085c0'); c.branch('0f84', 'chain')
    c.emit('8bb81803000085ff'); c.branch('0f84', 'chain')         # edi = E
    c.emit('813f'); c.data += struct.pack('<I', ENTITY_VT); c.branch('0f85', 'chain')
    c.emit('8baf' + struct.pack('<I', 0xE4).hex() + '85ed'); c.branch('0f84', 'chain')   # ebp = V
    c.emit('817d00'); c.data += struct.pack('<I', VEHICLE_VT); c.branch('0f85', 'chain')
    _match_guid(c, '7a', SLOT7, 'not7')
    c.emit('b907000000'); c.branch('e9', 'have_case')             # ecx = 7: PlayerCar
    c.label('not7')
    c.emit('31c9')
    c.emit('3bb7a0000000'); c.branch('0f85', 'chain')             # own slot only: esi == [E+A0]
    c.label('have_case')
    c.emit('8b87a000000085c0'); c.branch('0f84', 'no_own')        # eax = X
    c.emit('8138'); c.data += struct.pack('<I', SPAWNER_VT); c.branch('0f85', 'no_own')
    c.emit('85c9'); c.branch('0f84', 'x_ok')
    c.emit('39f0'); c.branch('0f84', 'no_own')                    # PlayerCar: X != #7
    c.label('x_ok')
    c.emit('8b501485d2'); c.branch('0f84', 'no_own')              # edx = X data
    for i, guid in enumerate(RELEASE_SLOTS):
        nxt = 'slot_%d' % (i + 1) if i + 1 < len(RELEASE_SLOTS) else 'no_own'
        _match_guid(c, '7a', guid, nxt)
        c.branch('e9', 'slot_ok')
        if nxt != 'no_own': c.label(nxt)
    c.label('slot_ok')
    c.emit('8b505c')                                              # edx = begin
    c.label('vscan')
    c.emit('3b5060'); c.branch('0f84', 'no_own')
    c.emit('393a'); c.branch('0f84', 'found')
    c.emit('83c204'); c.branch('e9', 'vscan')
    c.label('found')
    c.emit('894328')                                              # [ebx+SCRATCH_X] = X
    _save_xmm(c)
    _dist2(c, '8d', POSITION, stats + ZONE)                       # [ebp+10A0]
    a('0f2f05', stats + ZONE_R2)
    _restore_xmm(c)
    c.branch('0f87', 'outzone'); c.branch('0f8a', 'outzone')      # far or NaN -> native
    # latch only for this car in this challenge instance (finding 7); ecx (case) is kept
    c.emit('397b24'); c.branch('0f85', 'latch_ok')
    a('a1', CHALLENGE); c.emit('8b4010')                          # eax = challenge data (checked above)
    a('3b05', stats + LATCH_CHAL); c.branch('0f84', 'latch_ok')
    c.emit('c7432400000000'); a('ff05', stats + UNLATCH)          # LATCH_E = 0
    c.label('latch_ok')
    c.emit('85c9'); c.branch('0f84', 'own_slot')
    # --- PlayerCar on #7 ---
    c.emit('f60301'); c.branch('0f84', 's7_guest')
    _host_gate(c, 's7_guest', 's7')
    c.emit('ff15'); c.data += struct.pack('<I', TICK_IAT)       # eax = GetTickCount() (clobbers ecx/edx)
    c.emit('89c5')                                                # ebp = now
    c.emit('397b24'); c.branch('0f85', 'new_latch')               # first PlayerCar frame for this car
    c.emit('8b4328')                                              # eax = X
    c.emit('f68060070000%02x' % ANIMATED_FLAG); c.branch('0f85', 'animate')   # X still ours: same window
    # X was released natively since our last redirected frame (finding 6)
    a('833d', stats + ANIM); c.emit('00'); c.branch('0f84', 'counted')
    a('c705', stats + ANIM); c.data += struct.pack('<I', 0)
    a('ff05', stats + RELEASES)
    c.label('counted')
    a('833d', stats + RELEASES); c.emit('%02x' % MAX_WINDOWS); c.branch('0f83', 'trail')   # windows used up
    c.emit('89e8'); a('2b05', stats + LAST_TICK)                  # eax = now - last #7 frame
    c.emit('3d'); c.data += struct.pack('<I', REGRAB_GAP_MS); c.branch('0f82', 'trail')     # no pause: trailing
    a('ff05', stats + REGRAB); c.branch('e9', 'animate')          # new PlayerCar track after a pause
    c.label('trail')
    a('892d', stats + LAST_TICK)
    a('ff05', stats + TRAIL); c.branch('e9', 'chain')             # do not animate X again
    c.label('new_latch')
    c.emit('897b24')                                              # LATCH_E = E
    a('a1', CHALLENGE); c.emit('8b4010'); a('a3', stats + LATCH_CHAL)
    a('c705', stats + RELEASES); c.data += struct.pack('<I', 0)
    c.label('animate')
    a('892d', stats + LAST_TICK)
    a('c705', stats + ANIM); c.data += struct.pack('<I', 1)
    a('ff05', stats + REDIRECT)
    c.emit('8b432889442418')                                   # mov eax,[ebx+28]; mov [esp+18],eax (ECX = X)
    c.emit('619d'); c.branch('e9', EF1B10)
    c.label('s7_guest')
    a('ff05', stats + S7_GUEST); c.branch('e9', 'chain')
    # --- own slot racer track ---
    c.label('own_slot')
    c.emit('397b24'); c.branch('0f84', 'swallow')                 # latched host car
    c.emit('8b54242885d2'); c.branch('0f84', 'chain')             # edx = transform* (translation at +30)
    c.emit('397354'); c.branch('0f85', 'first_value')             # LAST_OWNER != this spawner
    c.emit('8b4230394348'); c.branch('0f85', 'moved')             # translation x/y/z vs LAST_T (bitwise)
    c.emit('8b423439434c'); c.branch('0f85', 'moved')
    c.emit('8b4238394350'); c.branch('0f85', 'moved')
    a('ff05', stats + STATIC); c.branch('e9', 'chain')            # unchanged: hold sequence 7144f37e
    c.label('first_value')                                        # no previous value: never 'moved' (hold safety)
    c.emit('897354')
    c.emit('8b4230894348' '8b423489434c' '8b4238894350')
    a('ff05', stats + STATIC); c.branch('e9', 'chain')
    c.label('moved')
    c.emit('8b4230894348' '8b423489434c' '8b4238894350')          # LAST_T = translation
    _save_xmm(c)
    _dist2(c, '8d', POSITION, stats + LAST_T)                     # |own car - track|^2
    a('0f2f05', stats + TRACK_R2)
    _restore_xmm(c)
    c.branch('0f87', 'track_far'); c.branch('0f8a', 'track_far')
    c.emit('837b7c00'); c.branch('0f85', 'first_done')            # diagnostics: first accepted translation
    c.emit('8b4348894370' '8b434c894374' '8b4350894378')
    c.emit('c7437c01000000')
    c.label('first_done')
    c.emit('f60301'); c.branch('0f84', 'guest_path')
    _host_gate(c, 'guest_path', 'own')
    a('ff05', stats + HOST_WAIT); c.branch('e9', 'swallow_quiet')
    c.label('guest_path')
    c.emit('f60302'); c.branch('0f84', 'chain')
    a('ff05', stats + OWN_NATIVE)
    c.emit('619d'); c.branch('e9', EF1B10)                        # ecx is still the own spawner
    c.label('track_far')
    a('ff05', stats + TRACK_FAR); c.branch('e9', 'chain')
    c.label('swallow')
    a('ff05', stats + OWN_SWALLOW)
    c.label('swallow_quiet')
    c.emit('619dc20400')
    c.label('outzone')
    a('ff05', stats + OUTZONE)
    c.emit('837b2400'); c.branch('0f84', 'chain')                 # leaving the zone ends a latch (retry, drive-off)
    c.emit('c7432400000000'); a('ff05', stats + UNLATCH); c.branch('e9', 'chain')
    c.label('no_own')
    a('ff05', stats + NO_OWN)
    c.label('chain')
    c.emit('619d'); c.branch('e9', previous)
    return c.finish()


def make_lane_code(base, stats):
    c = Code(base)
    a = lambda op, v: _absolute(c, op, v)
    c.emit('9c60')                                   # [esp+24] ret, +28 matrix*, +2C linvel*, +30 angvel*, +34 ghost
    a('bb', stats)
    a('833d', stats + LANE_MODE); c.emit('00'); c.branch('0f84', 'native')
    c.emit('89ce')                                   # esi = E
    c.emit('8bae' + struct.pack('<I', 0xE4).hex() + '85ed'); c.branch('0f84', 'native')
    c.emit('817d00'); c.data += struct.pack('<I', VEHICLE_VT); c.branch('0f85', 'native')
    _save_xmm(c)
    _dist2(c, '8d', POSITION, stats + KEEP)
    a('0f2f05', stats + KEEP_R2)
    _restore_xmm(c)
    c.branch('0f87', 'teleport'); c.branch('0f8a', 'teleport')
    a('ff05', stats + KEPT)
    c.emit('619dc21400')                             # car already at the exit: no second teleport (F1A850 is ret 14h)
    c.label('teleport')
    _host_gate(c, 'guest', 'lane')
    c.emit('31c0'); c.branch('e9', 'rank')
    c.label('guest')
    # 3-4 players (SPIELER-3-4-2026-11-25.md): rank from the player table, not from playerId & 3.
    # idx = humans with a lower id, N = humans; rank = idx, idx 0 -> 1 (N <= 2) or N (N >= 3); capped at 4.
    a('a1', LOCAL); c.emit('8b80bc000000'); c.emit('8b90' + struct.pack('<I', PLAYER_ID).hex())   # edx = own id
    a('8b0d', LOCAL); c.emit('8b7108'); c.emit('8b89c000000085c9'); c.branch('0f84', 'g_fallback')  # esi = count
    c.emit('85f6'); c.branch('0f84', 'g_fallback')
    c.emit('83fe%02x' % MAX_PLAYERS); c.branch('0f86', 'g_capped')
    c.emit('be'); c.data += struct.pack('<I', MAX_PLAYERS)
    c.label('g_capped')
    c.emit('31ff31ed')                               # edi = idx, ebp = N
    c.label('g_loop')
    c.emit('85f6'); c.branch('0f84', 'g_counted')
    c.emit('4e8b04b185c0'); c.branch('0f84', 'g_loop')            # eax = table[esi]
    c.emit('8138'); c.data += struct.pack('<I', PLAYER_VT); c.branch('0f85', 'g_loop')
    c.emit('80b8' + struct.pack('<I', BOT_FLAG).hex() + '00'); c.branch('0f85', 'g_loop')
    c.emit('45')                                     # N += 1
    c.emit('3990' + struct.pack('<I', PLAYER_ID).hex()); c.branch('0f83', 'g_loop')
    c.emit('47'); c.branch('e9', 'g_loop')           # lower id: idx += 1
    c.label('g_counted')
    c.emit('85ed'); c.branch('0f84', 'g_fallback')
    c.emit('89f885c0'); c.branch('0f85', 'g_clamp')
    c.emit('b801000000')
    c.emit('83fd03'); c.branch('0f82', 'g_clamp')
    c.emit('89e8')
    c.label('g_clamp')
    c.emit('83f8%02x' % (len(EXIT_PATH) - 1)); c.branch('0f86', 'rank')
    c.emit('b8'); c.data += struct.pack('<I', len(EXIT_PATH) - 1); c.branch('e9', 'rank')
    c.label('g_fallback')                            # no player table: the old rule max(1, playerId & 3)
    c.emit('89d083e003'); c.branch('0f85', 'rank')
    c.emit('b801000000')
    c.label('rank')
    a('a3', stats + LAST_RANK)
    c.emit('89c2c1e206')                             # edx = rank * 64
    c.emit('8d8c13' + struct.pack('<I', LANES).hex())          # lea ecx,[ebx+edx+LANES]
    c.emit('894c2428')                               # matrix*
    c.emit('c1e004')                                 # eax = rank * 16
    c.emit('8d8c03' + struct.pack('<I', LINVEL).hex())         # lea ecx,[ebx+eax+LINVEL]
    c.emit('894c242c')                               # linvel*
    c.emit('8d8b' + struct.pack('<I', ANGVEL).hex() + '894c2430')   # angvel* = zero
    c.emit('c744243401000000')                       # timed ghost
    a('ff05', stats + TELEPORTS)
    c.label('native')
    c.emit('619d'); c.branch('e9', F1A850)
    return c.finish()


def lane_matrix(pos, heading):
    hx, hz = heading; n = math.hypot(hx, hz); hx, hz = hx / n, hz / n
    return struct.pack('<16f', hz, 0, -hx, 0, 0, 1, 0, 0, hx, 0, hz, 0, pos[0], pos[1], pos[2], 1)


def lane_velocity(heading, speed=EXIT_SPEED):
    """Velocity along the lane's own heading (05.12.: was the fixed EXIT_VELOCITY for every rank)."""
    hx, hz = heading; n = math.hypot(hx, hz)
    return (speed * hx / n, 0.0, speed * hz / n)


def stats_init(track_mode=HOST_TRACK | GUEST_TRACK, lane_mode=1, role=f1.ROLE_UNREAD):
    d = bytearray(STATS_SIZE)
    struct.pack_into('<I', d, MODE, track_mode); struct.pack_into('<I', d, ROLE, role)
    d[NAME:NAME + len(f1.ENV_NAME)] = f1.ENV_NAME
    struct.pack_into('<3f', d, ZONE, *ZONE_CENTER)
    struct.pack_into('<2f', d, ZONE_R2, ZONE_R * ZONE_R, TRACK_R * TRACK_R)
    struct.pack_into('<I', d, LANE_MODE, lane_mode)
    struct.pack_into('<3f', d, KEEP, *EXIT_PATH[0][0]); struct.pack_into('<f', d, KEEP_R2, KEEP_R * KEEP_R)
    for rank, (pos, heading) in enumerate(EXIT_PATH):
        d[LANES + 64 * rank:LANES + 64 * rank + 64] = lane_matrix(pos, heading)
        struct.pack_into('<4f', d, LINVEL + 16 * rank, *lane_velocity(heading), 0.0)
    return bytes(d)


def site_call(site, target):
    return b'\xe8' + struct.pack('<i', target - site - 5)


def call_target(pe, site):
    b = pe.read(site, 5)
    if b[0] != 0xE8: raise ValueError('%X is not a CALL' % site)
    return site + 5 + struct.unpack('<i', b[1:])[0]


def make_code(base, stats, previous):
    track = make_track_code(base, stats, previous)
    if len(track) > LANE_CODE_OFFSET: raise ValueError('track stub too large')
    return track + b'\xcc' * (LANE_CODE_OFFSET - len(track)) + make_lane_code(base + LANE_CODE_OFFSET, stats)


def patch_client(raw, track_mode=HOST_TRACK | GUEST_TRACK, lane_mode=1):
    """Appends .rs151c/.rs151d; EF21D7 -> track stub (chains to the CALL target found there), 2B8027A -> lane stub."""
    from patch_cutscene_ai import append_sections
    from pe_image_readonly import PE32
    pe = PE32(bytes(raw))
    if pe.read(TRACK_SITE - 2, 2) != bytes.fromhex('8bcb'): raise ValueError('EF21D5 is not mov ecx,ebx')
    if pe.read(EF1B10, 6) != bytes.fromhex('83ec14535557'): raise ValueError('EF1B10 changed')
    previous = call_target(pe, TRACK_SITE)
    if previous != EF1B10 and not any(s['name'] in ('.spnfix', '.gridtrk', '.expsw') and
                                      pe.base + s['rva'] <= previous < pe.base + s['rva'] + s['size'] for s in pe.sections):
        raise ValueError('EF21D7 calls %X, expected .spnfix, .gridtrk, .expsw or EF1B10' % previous)
    if pe.read(LANE_SITE, 5) != site_call(LANE_SITE, F1A850): raise ValueError('2B8027A is not call F1A850 (.spnfix)')
    if pe.read(LANE_SITE - 2, 2) != bytes.fromhex('89f9'): raise ValueError('2B80278 is not mov ecx,edi')
    layout = {}

    def factory(code_va, data_va):
        layout.update(code=code_va)
        return make_code(code_va, data_va or code_va + 0x10000, previous)
    out, code_va, data_va = append_sections(bytes(raw), factory, stats_init(track_mode, lane_mode), b'.rs151c', b'.rs151d')
    pe2 = PE32(bytes(out))
    off = pe2.offset(TRACK_SITE, 5); out[off:off + 5] = site_call(TRACK_SITE, code_va)
    off = pe2.offset(LANE_SITE, 5); out[off:off + 5] = site_call(LANE_SITE, code_va + LANE_CODE_OFFSET)
    return bytes(out), dict(code=hex(code_va), lanes=hex(code_va + LANE_CODE_OFFSET), stats=hex(data_va),
                            previous=hex(previous), track_mode=track_mode, lane_mode=lane_mode, gameplay_verified=False)
